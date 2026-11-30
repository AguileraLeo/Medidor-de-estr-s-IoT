"""puente_serial_vivo.py - Puente EXPERIMENTAL ESP32 (USB, COM3) -> dashboard en vivo (28-11-2026).

Copia ampliada de puente_serial.py (que NO se modifica). Se ejecuta en el PC, no en el ESP32.
Diferencias con puente_serial.py:
  1. Envía el programa al ESP32 por el modo "raw REPL" con pyserial (igual que
     herramientas_pc/ventana_prueba.py) y lo detiene con Ctrl+C SIN reiniciar la placa, para que
     su bloque finally apague los LED y quede registrado. (puente_serial.py usaba mpremote y lo
     cerraba con terminate(): el programa seguía corriendo en la placa.)
  2. Lee las líneas "VIVO:{json}" (una por segundo) de esp32-micropython/pruebas/prueba_dashboard_vivo.py.
  3. Sirve dashboard/index_esp32_vivo.html y acepta POST /visto: el dashboard informa lo que
     MOSTRÓ en pantalla; el puente lo compara con lo que envió el ESP32 y lo anota en la evidencia.
  4. Con --prueba abre la ventana de prueba supervisada (espera autorización, preparación de 5 s,
     cronómetro 00/60, conteo manual de 30 s, pitidos, resumen).
  Conexión: "sin_datos" si no llega una línea VIVO en 3 s (antes 12 s con paneles de 5 s).

Requiere Python 3.13 del proyecto (tiene pyserial):
  python puente_serial_vivo.py --prueba --conteo            # prueba supervisada de 60 s
  python puente_serial_vivo.py                              # uso normal (Ctrl+C para detener)
  python puente_serial_vivo.py --reproducir salida.txt      # sin ESP32: reproduce líneas VIVO guardadas
Dashboard: http://127.0.0.1:8765/
"""

import argparse
import datetime
import json
import os
import queue
import re
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CARPETA = os.path.dirname(os.path.abspath(__file__))
PROYECTO = os.path.dirname(CARPETA)
SCRIPT_ESP32 = os.path.join(PROYECTO, "esp32-micropython", "pruebas", "prueba_dashboard_vivo.py")
DASHBOARD = os.path.join(CARPETA, "index_esp32_vivo.html")
EVIDENCIAS = os.path.join(PROYECTO, "documentacion", "evidencias")

DATO_VIEJO_S = 3.0     # Sin una línea VIVO en 3 s (se espera una por segundo) = ESP32 sin datos
CONTEO_S = 30
LECTURA_EXTRA_S = 1.5  # Tras el final se sigue leyendo 1,5 s para no cortar la última línea


# ---------------------------------------------------------------- estado compartido
class Estado:
    def __init__(self, origen, puerto, registro):
        self.lock = threading.Lock()
        self.clientes = []             # Una cola por navegador conectado (SSE)
        self.origen = origen           # "esp32" o "reproduccion"
        self.puerto = puerto
        self.activo = False            # El programa está corriendo en el ESP32 (o la reproducción)
        self.ultimo_dato = None        # time.time() de la última línea VIVO
        self.ultimo_datos = None
        self.mensaje = "Puente iniciado; el programa del ESP32 aún no se ha enviado"
        self.registro = registro
        self.t0 = None                 # time.time() de la primera línea del programa
        self.recibidos = []            # (t_rel, dict) de cada línea VIVO
        self.fin = None                # dict de la línea FIN
        self.otras = []                # (t_rel, texto) de las demás líneas
        self.vistos = []               # (t_rel, dict) informes /visto del dashboard
        self.error = None
        self.terminado = False         # El programa del ESP32 terminó (raw REPL devolvió el control)
        self.ser = None
        self.detenido = False

    def anotar(self, texto):
        if self.registro:
            with self.lock:
                self.registro.write(datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3] + "  " + texto + "\n")
                self.registro.flush()

    def t_rel(self):
        return 0.0 if self.t0 is None else time.time() - self.t0

    def resumen(self):
        with self.lock:
            edad = None if self.ultimo_dato is None else round(time.time() - self.ultimo_dato, 1)
            if not self.activo:
                conexion = "desconectado"
            elif edad is None:
                conexion = "esperando"
            elif edad > DATO_VIEJO_S:
                conexion = "sin_datos"
            else:
                conexion = "conectado"
            return {"conexion": conexion, "origen": self.origen, "puerto": self.puerto,
                    "edad_dato_s": edad, "mensaje": self.mensaje, "dato_viejo_s": DATO_VIEJO_S}

    def emitir(self, evento, datos):
        texto = "event: " + evento + "\ndata: " + json.dumps(datos, ensure_ascii=False) + "\n\n"
        with self.lock:
            for cola in list(self.clientes):
                try:
                    cola.put_nowait(texto)
                except queue.Full:
                    pass

    def cambiar(self, mensaje=None, activo=None):
        with self.lock:
            if mensaje is not None:
                self.mensaje = mensaje
            if activo is not None:
                self.activo = activo
        if mensaje:
            print("[puente]", mensaje)
            self.anotar("[PC] " + mensaje)
        self.emitir("estado", self.resumen())

    def n_dashboards(self):
        with self.lock:
            return len(self.clientes)


def procesar_linea(estado, linea):
    linea = linea.rstrip("\r\n")
    if not linea.strip():
        return
    if estado.t0 is None and not linea.startswith("[PC"):
        estado.t0 = time.time()
    t = estado.t_rel()
    estado.anotar(f"t={t:5.1f}s  {linea}")
    if linea.startswith("VIVO:"):
        try:
            datos = json.loads(linea[5:])
        except ValueError:
            estado.otras.append((t, "LÍNEA VIVO ILEGIBLE: " + linea[:80]))
            return
        datos["origen"] = estado.origen
        datos["recibido_pc"] = datetime.datetime.now().isoformat(timespec="milliseconds")
        with estado.lock:
            estado.ultimo_dato = time.time()
            estado.ultimo_datos = datos
            estado.recibidos.append((t, datos))
        estado.emitir("estado", estado.resumen())   # primero el estado ("conectado"), luego el dato
        estado.emitir("datos", datos)
    elif linea.startswith("FIN:"):
        try:
            estado.fin = json.loads(linea[4:])
        except ValueError:
            pass
        estado.otras.append((t, linea))
    else:
        estado.otras.append((t, linea))
        print(linea)
        claves = ("DS18B20 encontrado", "iniciado", "detenido", "Traceback", "Error", "LED apagados")
        if any(c in linea for c in claves):
            estado.emitir("linea", {"texto": linea, "origen": estado.origen})


# ---------------------------------------------------------------- ESP32 por raw REPL
def hilo_esp32(estado, puerto, script):
    import serial
    codigo = open(script, encoding="utf-8").read()

    def esperar(patron, limite):
        datos = b""
        fin = time.time() + limite
        while time.time() < fin:
            datos += ser.read(ser.in_waiting or 1)
            if patron in datos:
                return datos
        raise RuntimeError("tiempo agotado esperando " + repr(patron) + " | recibido: " + repr(datos[-200:]))

    ser = None
    try:
        estado.cambiar("Conectando con el ESP32 en " + puerto + "...")
        ser = serial.Serial()
        ser.port = puerto; ser.baudrate = 115200; ser.timeout = 0.05
        ser.dtr = False; ser.rts = False            # intenta no reiniciar el ESP32 al abrir
        ser.open()
        estado.ser = ser
        time.sleep(0.2)
        ser.write(b"\r\x03\x03"); time.sleep(0.3)
        ser.reset_input_buffer()
        ser.write(b"\r\x01")
        try:
            esperar(b"raw REPL; CTRL-B to exit\r\n>", 3)
        except RuntimeError:
            estado.cambiar("La placa no respondió a la primera; reintento (posible reinicio)")
            time.sleep(2.5); ser.write(b"\r\x03\x03"); time.sleep(0.3); ser.reset_input_buffer()
            ser.write(b"\r\x01"); esperar(b"raw REPL; CTRL-B to exit\r\n>", 4)
        datos = codigo.encode("utf-8")
        for i in range(0, len(datos), 256):
            ser.write(datos[i:i + 256]); time.sleep(0.03)
        ser.write(b"\x04")
        esperar(b"OK", 3)
        estado.cambiar("Programa en ejecución en el ESP32 (" + puerto + ")", activo=True)
        pendiente = b""
        while True:
            pendiente += ser.read(ser.in_waiting or 1)
            if b"\x04" in pendiente:                 # fin del programa: salida \x04 errores \x04>
                salida, _, resto = pendiente.partition(b"\x04")
                for l in salida.decode("utf-8", "replace").splitlines():
                    procesar_linea(estado, l)
                if b"\x04>" not in resto:
                    resto += esperar(b"\x04>", 3)
                errores = resto.split(b"\x04")[0].decode("utf-8", "replace").strip()
                if errores:
                    estado.error = errores
                    for l in errores.splitlines():
                        procesar_linea(estado, "[ESP32 ERROR] " + l)
                ser.write(b"\x02")                    # vuelve al REPL normal (sin reiniciar)
                break
            while b"\n" in pendiente:
                l, _, pendiente = pendiente.partition(b"\n")
                procesar_linea(estado, l.decode("utf-8", "replace"))
    except Exception as e:
        estado.error = "PC/serie: " + str(e)
        procesar_linea(estado, "[PC ERROR] " + str(e))
    finally:
        estado.terminado = True
        estado.cambiar("El programa del ESP32 terminó", activo=False)
        try:
            ser.close()
        except Exception:
            pass


def detener_programa(estado):
    """Ctrl+C al programa del ESP32 (sin reiniciar), para que ejecute su finally."""
    if not estado.detenido and estado.ser is not None:
        estado.detenido = True
        try:
            estado.ser.write(b"\x03")
        except Exception as e:
            procesar_linea(estado, "[PC ERROR] al enviar Ctrl+C: " + str(e))


def hilo_reproduccion(estado, archivo, pausa_s):
    limite = time.time() + 60                    # espera (máx. 60 s) a que se abra un dashboard
    while estado.n_dashboards() == 0 and time.time() < limite:
        time.sleep(0.2)
    time.sleep(1)
    estado.cambiar("Reproduciendo salida guardada: " + os.path.basename(archivo), activo=True)
    with open(archivo, encoding="utf-8", errors="replace") as f:
        for linea in f:
            m = re.search(r"(VIVO:\{.*\}|FIN:\{.*\})", linea)
            if not m:
                continue
            procesar_linea(estado, m.group(1))
            if m.group(1).startswith("VIVO:"):
                time.sleep(pausa_s)
    estado.terminado = True
    estado.cambiar("Reproducción terminada", activo=False)


# ---------------------------------------------------------------- comparación pantalla vs ESP32
def esperado_en_pantalla(d):
    """Lo que el dashboard DEBE mostrar para la línea d (si está vigente)."""
    bpm = d.get("bpm")
    tc = d.get("tc")
    return {"hr": str(bpm) if isinstance(bpm, int) else "—",
            "temp": f"{tc:.1f}" if isinstance(tc, (int, float)) else "—",
            "cal": d.get("cal") or ""}


def comparar_visto(estado, visto):
    """Compara un informe /visto con la línea VIVO número visto['n']."""
    n = visto.get("n")
    with estado.lock:
        d = next((x for _, x in reversed(estado.recibidos) if x.get("n") == n), None)
    if d is None:
        return "sin_referencia"
    e = esperado_en_pantalla(d)
    ok = visto.get("hr") == e["hr"] and visto.get("temp") == e["temp"] and e["cal"] in (visto.get("cal") or "")
    return "coincide" if ok else f"DIFERENTE (esperado hr={e['hr']} temp={e['temp']} cal={e['cal']})"


# ---------------------------------------------------------------- servidor web
def crear_manejador(estado):
    class Manejador(BaseHTTPRequestHandler):
        def log_message(self, formato, *args):
            pass

        def do_GET(self):
            ruta = self.path.split("?")[0]
            if ruta in ("/", "/index_esp32_vivo.html"):
                try:
                    with open(DASHBOARD, "rb") as f:
                        self.responder(200, "text/html; charset=utf-8", f.read())
                except OSError:
                    self.responder(500, "text/plain; charset=utf-8", "Falta index_esp32_vivo.html".encode())
            elif ruta == "/estado":
                cuerpo = json.dumps({"estado": estado.resumen(), "ultimo": estado.ultimo_datos}, ensure_ascii=False)
                self.responder(200, "application/json; charset=utf-8", cuerpo.encode("utf-8"))
            elif ruta == "/eventos":
                self.flujo_eventos()
            else:
                self.responder(404, "text/plain; charset=utf-8", "No encontrado".encode())

        def do_POST(self):
            ruta = self.path.split("?")[0]
            if ruta not in ("/marca", "/visto"):
                self.responder(404, "text/plain; charset=utf-8", "No encontrado".encode())
                return
            origen = self.headers.get("Origin")
            permitido = "http://" + self.headers.get("Host", "")
            largo = int(self.headers.get("Content-Length") or 0)
            if (origen and origen != permitido) or "application/json" not in (self.headers.get("Content-Type") or "") or largo > 2048:
                self.responder(403, "text/plain; charset=utf-8", "Rechazado".encode())
                return
            try:
                cuerpo = json.loads(self.rfile.read(largo).decode("utf-8"))
                if not isinstance(cuerpo, dict):
                    raise ValueError
            except ValueError:
                self.responder(400, "text/plain; charset=utf-8", "JSON inválido".encode())
                return
            if ruta == "/visto":
                visto = {}
                for k in ("n", "hr", "temp", "cal", "conn", "pts", "ult_pt", "tpts"):
                    v = cuerpo.get(k)
                    numero = isinstance(v, (int, float)) and not isinstance(v, bool)
                    visto[k] = v if numero or v is None else str(v)[:80]
                resultado = comparar_visto(estado, visto)
                visto["resultado"] = resultado
                estado.vistos.append((estado.t_rel(), visto))
                estado.anotar(f"t={estado.t_rel():5.1f}s  MOSTRADO n={visto.get('n')} BPM={visto.get('hr')} "
                              f"Temp={visto.get('temp')} Calidad={visto.get('cal')} Conexión={visto.get('conn')} "
                              f"puntos_BPM={visto.get('pts')} ult_punto={visto.get('ult_pt')} puntos_temp={visto.get('tpts')} -> {resultado}")
            else:
                estado.anotar("MARCA: " + str(cuerpo.get("fase", ""))[:40] + " | " + str(cuerpo.get("texto", ""))[:120])
            self.responder(200, "application/json; charset=utf-8", b'{"ok": true}')

        def responder(self, codigo, tipo, cuerpo):
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(cuerpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(cuerpo)

        def flujo_eventos(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "keep-alive")
            self.end_headers()
            cola = queue.Queue(maxsize=200)
            with estado.lock:
                estado.clientes.append(cola)
            try:
                self.wfile.write(("event: estado\ndata: " + json.dumps(estado.resumen(), ensure_ascii=False) + "\n\n").encode("utf-8"))
                self.wfile.flush()
                while True:
                    try:
                        texto = cola.get(timeout=1)
                    except queue.Empty:
                        texto = "event: estado\ndata: " + json.dumps(estado.resumen(), ensure_ascii=False) + "\n\n"
                    self.wfile.write(texto.encode("utf-8"))
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
                pass
            finally:
                with estado.lock:
                    if cola in estado.clientes:
                        estado.clientes.remove(cola)
    return Manejador


# ---------------------------------------------------------------- resumen de la prueba
def resumen_prueba(estado, duracion):
    rec = [(t, d) for t, d in estado.recibidos if t <= duracion + LECTURA_EXTRA_S]
    lineas = [d for _, d in rec]
    paneles = [(t, d) for t, d in rec if d.get("pn")]
    validos = [(t, d["bpm"]) for t, d in paneles if isinstance(d.get("bpm"), int)]
    invalidos = [(t, d.get("txt")) for t, d in paneles if not isinstance(d.get("bpm"), int)]
    temps = [d["tc"] for d in lineas if isinstance(d.get("tc"), (int, float))]
    sin_temp = sum(1 for d in lineas if d.get("tc") is None)
    ns = [d.get("n") for d in lineas]
    perdidas = sorted(set(range(min(ns), max(ns) + 1)) - set(ns)) if ns else []
    tiempos = [t for t, _ in rec]
    hueco = max((b - a for a, b in zip(tiempos, tiempos[1:])), default=None)
    mu = [d.get("mu") for d in lineas[1:] if isinstance(d.get("mu"), int)]   # la 1.ª puede ser parcial
    pa = [d.get("pa") for d in lineas if isinstance(d.get("pa"), int)]
    pa5 = [d.get("pa5") for _, d in paneles if isinstance(d.get("pa5"), int)]
    mu5 = [d.get("mu5") for _, d in paneles if isinstance(d.get("mu5"), int)]
    calidades = {}
    for _, d in paneles:
        calidades[d.get("cal")] = calidades.get(d.get("cal"), 0) + 1
    leds = {d.get("leds") for d in lineas} | ({estado.fin.get("leds")} if estado.fin else set())
    vistos = [v for _, v in estado.vistos]
    coinciden = sum(1 for v in vistos if v.get("resultado") == "coincide")
    distintos = [v for v in vistos if str(v.get("resultado", "")).startswith("DIFERENTE")]
    n_vistos = {v.get("n") for v in vistos if v.get("resultado") == "coincide"}
    pts = [v.get("pts") for v in vistos if isinstance(v.get("pts"), int)]
    tpts = [v.get("tpts") for v in vistos if isinstance(v.get("tpts"), int)]
    esperados = int(duracion)
    if estado.error:
        veredicto = "CON ERRORES"
    elif len(lineas) < esperados - 1 or len(paneles) < int(duracion // 5):
        veredicto = "INCOMPLETA"
    else:
        veredicto = "VÁLIDA (ejecución completa)"
    r = []
    r.append(f"Ejecución: {veredicto}")
    r.append(f"Líneas VIVO recibidas por el puente: {len(lineas)} (esperadas ~{esperados}) | perdidas: {perdidas or 'ninguna'} | mayor hueco: {hueco:.2f} s" if hueco else f"Líneas VIVO: {len(lineas)}")
    r.append(f"Paneles BPM: {len(paneles)} | válidos: {len(validos)} ({', '.join(str(b) for _, b in validos) or 'ninguno'})"
             + (f" | promedio {sum(b for _, b in validos) / len(validos):.1f}" if validos else ""))
    r.append(f"Paneles NO válidos: {len(invalidos)}" + (" (" + "; ".join(f"t={t:.0f}s {x}" for t, x in invalidos) + ")" if invalidos else ""))
    r.append("Calidad de señal por panel: " + ", ".join(f"{k} x{v}" for k, v in calidades.items()))
    vars_ = [d.get("var") for _, d in paneles if isinstance(d.get("var"), int)]
    if vars_:
        r.append(f"Variación de señal: {min(vars_)}–{max(vars_)}")
    if temps:
        r.append(f"Temperatura: {min(temps):.1f}–{max(temps):.1f} °C, prom {sum(temps) / len(temps):.2f} | líneas sin temperatura: {sin_temp}")
    else:
        r.append("Temperatura: sin lecturas válidas")
    if estado.fin:
        r.append(f"DS18B20 (FIN del ESP32): correctas {estado.fin.get('tok')} | errores {estado.fin.get('terr')} | latidos detectados {estado.fin.get('lat')}")
    if mu:
        r.append(f"Muestreo: {min(mu)}–{max(mu)} muestras/s | pausa máx 1 s: {max(pa)} ms"
                 + (f" | por panel: {min(mu5)}–{max(mu5)} muestras/5 s, pausa máx {max(pa5)} ms" if pa5 else ""))
    r.append(f"LED 18/19/21: {', '.join(sorted(str(x) for x in leds))} -> {'SIEMPRE APAGADOS' if leds == {'000'} else 'REVISAR'}")
    r.append(f"Dashboard: {len(vistos)} informes de pantalla | coinciden {coinciden} | diferentes {len(distintos)} | "
             f"líneas mostradas {len(n_vistos)}/{len(lineas)}"
             + (f" | puntos gráfico BPM {min(pts)}→{max(pts)}" if pts else "")
             + (f" | puntos gráfico temp {min(tpts)}→{max(tpts)}" if tpts else ""))
    for v in distintos[:5]:
        r.append(f"  diferencia: n={v.get('n')} mostrado hr={v.get('hr')} temp={v.get('temp')} cal={v.get('cal')} -> {v.get('resultado')}")
    cierre = any("LED apagados" in x for _, x in estado.otras)
    r.append(f"Cierre del programa en el ESP32 (finally): {'SÍ, registrado' if cierre else 'NO registrado'}")
    if estado.error:
        r.append("Error: " + estado.error)
    return "\n".join(r), validos


# ---------------------------------------------------------------- ventana de prueba supervisada
def ventana_prueba(estado, args, url):
    import tkinter as tk
    import winsound

    def pitar(freq, ms):
        threading.Thread(target=winsound.Beep, args=(freq, ms), daemon=True).start()

    raiz = tk.Tk(); raiz.title("Dashboard en vivo · prueba supervisada"); raiz.geometry("860x780")
    raiz.attributes("-topmost", True)
    tk.Label(raiz, text="Dashboard en vivo: Pulse Sensor + DS18B20 (LED apagados)", font=("Segoe UI", 15, "bold")).pack(pady=(10, 0))
    fase = tk.Label(raiz, font=("Segoe UI", 20, "bold"), wraplength=820); fase.pack(pady=8)
    grande = tk.Label(raiz, font=("Consolas", 84, "bold")); grande.pack()
    sub = tk.Label(raiz, font=("Segoe UI", 14), wraplength=820); sub.pack()
    barra = tk.Canvas(raiz, width=720, height=20, bg="#dddddd", highlightthickness=0); barra.pack(pady=8)
    ultimo = tk.Label(raiz, font=("Consolas", 11), justify="left", fg="#333", wraplength=840); ultimo.pack()
    zona = tk.Frame(raiz); zona.pack(pady=6)
    s = {"modo": "espera", "prep0": None, "fin_t": None, "pitados": set()}

    def una_vez(clave, f, ms):
        if clave not in s["pitados"]:
            s["pitados"].add(clave); pitar(f, ms)

    def autorizar():
        boton.config(state="disabled")
        estado.anotar(f"[PC] Cuenta regresiva iniciada con el botón de autorización ({estado.n_dashboards()} dashboard(s) conectados)")
        s["modo"] = "prep"; s["prep0"] = time.time()

    boton = tk.Button(zona, text="Iniciar cuenta regresiva", font=("Segoe UI", 13), command=autorizar)
    boton.grid(row=0, column=0, columnspan=3, pady=4)

    def linea_estado():
        d = estado.ultimo_datos
        if not d:
            return ""
        return (f"Última línea n={d.get('n')}: BPM {d.get('bpm') if d.get('bpm') is not None else '—'} ({d.get('txt')}) · "
                f"Temp {d.get('tc') if d.get('tc') is not None else '—'} °C · {d.get('cal')} · "
                f"{d.get('mu')} muestras/s · pausa {d.get('pa')} ms · LED {d.get('leds')}")

    def tick():
        ahora = time.time()
        if s["modo"] == "espera":
            n = estado.n_dashboards()
            fase.config(text="Abre el dashboard: " + url, fg="#555")
            grande.config(text="--", fg="gray")
            sub.config(text=f"Dashboards conectados: {n}. Cuando la persona esté lista (dedo preparado), pulsa el botón.")
            boton.config(state="normal" if n > 0 else "disabled")
        elif s["modo"] == "prep":
            resta = args.preparacion - (ahora - s["prep0"])
            if resta > 0:
                fase.config(text="PREPÁRATE: coloca el dedo sobre el sensor", fg="#c08000")
                grande.config(text=str(int(resta) + 1), fg="#c08000")
                sub.config(text="La medición empieza al terminar la cuenta (no consume medición)")
                una_vez(f"p{int(resta) + 1}", 600, 120)
            else:
                s["modo"] = "arranque"
                threading.Thread(target=hilo_esp32, args=(estado, args.puerto, args.script), daemon=True).start()
        elif s["modo"] == "arranque":
            fase.config(text="Iniciando el programa en el ESP32...", fg="gray"); grande.config(text="--", fg="gray")
            sub.config(text="Mantén el dedo quieto")
            if estado.t0 is not None:
                s["modo"] = "midiendo"
            elif estado.terminado:
                return finalizar()
        elif s["modo"] == "midiendo":
            t = ahora - estado.t0
            dur = args.duracion
            una_vez("inicio", 1200, 400)
            tt = min(int(t), int(dur))
            grande.config(text=f"{tt:02d}/{int(dur)}", fg="black")
            barra.delete("all"); barra.create_rectangle(0, 0, 720 * min(t / dur, 1), 20, fill="#2a7fd4", width=0)
            restante = max(0, int(dur) - tt)
            if args.conteo and t < CONTEO_S:
                fase.config(text="CUENTA TUS LATIDOS AHORA", fg="#1a8f2a")
                sub.config(text=f"Conteo manual: {int(t):02d}/30 s (termina en {CONTEO_S - int(t)} s) · Restan {restante} s de prueba")
            elif args.conteo and t < CONTEO_S + 3:
                una_vez("fin_conteo", 1500, 500)
                fase.config(text="DETÉN EL CONTEO · recuerda el número", fg="#b02020")
                sub.config(text=f"Mantén el dedo quieto · Restan {restante} s de prueba")
            else:
                if args.conteo:
                    una_vez("fin_conteo", 1500, 500)
                fase.config(text="MIDIENDO · mantén el dedo quieto", fg="#2a7fd4")
                sub.config(text=f"Restan {restante} s")
            ultimo.config(text=linea_estado())
            if t >= dur and s["fin_t"] is None:
                s["fin_t"] = ahora; una_vez("final", 1800, 1000)
            if s["fin_t"] is not None and ahora - s["fin_t"] >= LECTURA_EXTRA_S:
                detener_programa(estado)
                if estado.terminado or ahora - s["fin_t"] > LECTURA_EXTRA_S + 4:
                    return finalizar()
            if estado.terminado and s["fin_t"] is None:
                return finalizar()
        raiz.after(200, tick)

    def finalizar():
        time.sleep(0.5)
        texto, validos = resumen_prueba(estado, args.duracion)
        fase.config(text="PRUEBA FINALIZADA", fg="black"); grande.config(text=f"{int(args.duracion)}/{int(args.duracion)}", fg="gray")
        sub.config(text="")
        ultimo.config(text=texto, font=("Consolas", 10))
        estado.anotar("\n--- Resumen automático (puente_serial_vivo.py) ---\n" + texto)
        boton.grid_forget()
        if args.conteo:
            tk.Label(zona, text="Latidos contados en 30 s:", font=("Segoe UI", 13)).grid(row=1, column=0)
            entrada = tk.Entry(zona, width=6, font=("Segoe UI", 14)); entrada.grid(row=1, column=1, padx=6)
            res = tk.Label(zona, font=("Segoe UI", 12), wraplength=820); res.grid(row=2, column=0, columnspan=3)

            def calcular():
                try:
                    n = int(entrada.get())
                except ValueError:
                    res.config(text="Escribe un número entero"); return
                manual = n * 2
                ventana = [b for t, b in validos if t <= CONTEO_S + 0.5]
                txt = f"BPM manual = {n} × 2 = {manual}"
                if ventana:
                    p = sum(ventana) / len(ventana)
                    txt += f" | Programa (t≤30 s): {p:.1f} | Diferencia: {p - manual:+.1f} BPM ({(p - manual) / manual * 100:+.1f} %)"
                else:
                    txt += " | Sin BPM válidos del programa en t≤30 s"
                res.config(text=txt); estado.anotar("Conteo manual (ingresado en la ventana): " + txt)
            tk.Button(zona, text="Calcular", command=calcular, font=("Segoe UI", 12)).grid(row=1, column=2)
        tk.Button(raiz, text="Cerrar ventana", command=cerrar, font=("Segoe UI", 12)).pack(pady=8)

    def cerrar():
        estado.anotar("Ventana cerrada: " + time.strftime("%Y-%m-%d %H:%M:%S"))
        raiz.destroy()

    def cerrar_antes():
        detener_programa(estado); time.sleep(1.5)
        estado.anotar("[PC] Ventana cerrada antes de terminar: prueba INCOMPLETA")
        raiz.destroy()

    raiz.protocol("WM_DELETE_WINDOW", lambda: cerrar() if fase.cget("text") == "PRUEBA FINALIZADA" else cerrar_antes())
    tick(); raiz.mainloop()


# ---------------------------------------------------------------- principal
def main():
    ap = argparse.ArgumentParser(description="Puente experimental ESP32 -> dashboard en vivo")
    ap.add_argument("--puerto", default="COM3")
    ap.add_argument("--http", type=int, default=8765)
    ap.add_argument("--script", default=SCRIPT_ESP32)
    ap.add_argument("--prueba", action="store_true", help="ventana de prueba supervisada")
    ap.add_argument("--duracion", type=float, default=60)
    ap.add_argument("--conteo", action="store_true", help="conteo manual de 30 s (t = 0 a 30)")
    ap.add_argument("--preparacion", type=int, default=5)
    ap.add_argument("--reproducir", metavar="ARCHIVO", help="reproduce líneas VIVO guardadas, sin ESP32")
    ap.add_argument("--pausa", type=float, default=1.0)
    ap.add_argument("--salida", help="archivo de evidencia (por defecto evidencias/AAAA-MM-DD_hhmm_dashboard_vivo.txt)")
    ap.add_argument("--no-navegador", action="store_true")
    args = ap.parse_args()
    try:                                   # Que un carácter raro en la consola no detenga el puente
        sys.stdout.reconfigure(errors="replace")
    except Exception:
        pass

    origen = "reproduccion" if args.reproducir else "esp32"
    os.makedirs(EVIDENCIAS, exist_ok=True)
    salida = args.salida or os.path.join(EVIDENCIAS, datetime.datetime.now().strftime("%Y-%m-%d_%H%M") + "_dashboard_vivo.txt")
    registro = open(salida, "a", encoding="utf-8")
    estado = Estado(origen, args.puerto if origen == "esp32" else None, registro)
    estado.anotar(f"[PC] puente_serial_vivo.py | origen={origen} | programa={os.path.relpath(args.script, PROYECTO)} | evidencia={os.path.relpath(salida, PROYECTO)}")
    print("[puente] Evidencia:", salida)

    servidor = ThreadingHTTPServer(("127.0.0.1", args.http), crear_manejador(estado))
    servidor.daemon_threads = True
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    url = "http://127.0.0.1:" + str(args.http) + "/"
    print("[puente] Dashboard disponible en", url)
    if not args.no_navegador:
        webbrowser.open(url)

    try:
        if args.reproducir:
            hilo_reproduccion(estado, args.reproducir, args.pausa)
            time.sleep(2)
        elif args.prueba:
            ventana_prueba(estado, args, url)
        else:
            threading.Thread(target=hilo_esp32, args=(estado, args.puerto, args.script), daemon=True).start()
            while not estado.terminado:
                time.sleep(0.5)
    except KeyboardInterrupt:
        print("\n[puente] Deteniendo...")
    finally:
        detener_programa(estado)
        fin = time.time() + 4
        while estado.ser is not None and not estado.terminado and time.time() < fin:
            time.sleep(0.1)
        servidor.shutdown()
        registro.close()


if __name__ == "__main__":
    sys.exit(main())
