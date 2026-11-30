# ventana_ps1_estabilidad_pulso.py - P-S1 (30-11-2026): estabilidad del Pulse Sensor tras mejorar su fijación.
# COPIA ADAPTADA de ventana_extension_cables.py (que no se modifica), generada por _generar_ventana_ps1.py.
# Cambios: conteo manual guiado (t = 0-30 s), botón DETENER, criterio >= 10/12 BPM válidos, pregunta final exacta.
# Firmware, comunicación (raw REPL, Ctrl+C sin reinicio, GPIO 22 fijado/leído aparte) y análisis: sin cambios.
# ventana_extension_cables.py - Prueba física supervisada tras extender (soldar) los cables de los sensores
# Creada el 30-11-2026. Herramienta NUEVA del PC: no modifica ventana_prueba.py, el firmware ni main.py.
#
# Ejecuta SIN CAMBIOS el firmware de adquisición validado (prueba_sensores_simultaneos_sin_leds.py)
# por raw REPL y lo detiene con Ctrl+C sin reiniciar el ESP32 (mismo método que ventana_prueba.py).
# Ese firmware fija GPIO 18/19/21 en 0 pero no toca GPIO 22 (LED blanco). Por eso, ANTES del programa,
# la ventana ejecuta un fragmento aparte que pone GPIO 18/19/21/22 en 0 y lo informa, y DESPUÉS de
# detenerlo lee los cuatro pines. No usa el firmware experimental de alertas ni envía comandos #M.
#
# Flujo: lista de comprobación (dedo izquierdo / muñeca izquierda) -> botón INICIAR (lo pulsa el usuario)
#   -> cuenta regresiva 5 s con pitidos -> 60 s de medición con cronómetro -> Ctrl+C -> lectura final
#   de LED -> pitido largo -> resumen con criterios -> confirmación visual de LED -> cerrar.
#
# Uso (Python 3.13 con pyserial):
#   python ventana_extension_cables.py --programa RUTA.py --salida EVIDENCIA.txt
#   python ventana_extension_cables.py --programa RUTA.py --salida X.txt --simular EVIDENCIA_ANTIGUA.txt --auto
#     (--simular reproduce una evidencia antigua SIN abrir COM3; solo para comprobar la ventana)

import argparse, re, threading, time, queue, hashlib
import tkinter as tk

ap = argparse.ArgumentParser()
ap.add_argument("--programa", required=True)
ap.add_argument("--salida", required=True)
ap.add_argument("--puerto", default="COM3")
ap.add_argument("--duracion", type=float, default=60)
ap.add_argument("--preparacion", type=int, default=5)
ap.add_argument("--simular", default="", help="archivo de evidencia a reproducir (no usa el puerto)")
ap.add_argument("--auto", action="store_true", help="solo con --simular: marca la lista y pulsa INICIAR")
ap.add_argument("--acelerar", type=float, default=1.0, help="solo con --simular")
ap.add_argument("--detener-en", type=float, default=None, help="solo con --simular: pulsa DETENER a los N s de medición")
args = ap.parse_args()
if args.auto and not args.simular:
    raise SystemExit("--auto solo se permite con --simular")

try:
    import winsound
    def pitar(freq, ms):
        threading.Thread(target=winsound.Beep, args=(freq, ms), daemon=True).start()
except ImportError:
    def pitar(freq, ms): pass

PANELES = int(args.duracion // 5)          # 12 paneles de 5 s
LECTURA_EXTRA_S = 1.5
CLAVES_PANEL = ("Frecuencia cardíaca:", "Temperatura:", "Calidad de señal:", "Estado de sensores:",
                "LED GPIO 18/19/21:", "DS18B20 lecturas:", "Muestras de pulso:")   # 7 mensajes esperados por panel

codigo = open(args.programa, encoding="utf-8").read()
sha = hashlib.sha256(open(args.programa, "rb").read()).hexdigest()

PRE = ("from machine import Pin\n"
       "_p=[Pin(18,Pin.OUT,value=0),Pin(19,Pin.OUT,value=0),Pin(21,Pin.OUT,value=0),Pin(22,Pin.OUT,value=0)]\n"
       "print('LED4_PRE', ' '.join(str(x.value()) for x in _p))\n")
POST = ("from machine import Pin\n"
        "print('LED4_POST', ' '.join(str(Pin(n).value()) for n in (18,19,21,22)))\n")

log = open(args.salida, "a", encoding="utf-8")
def registrar(texto):
    log.write(texto + "\n"); log.flush()

lineas = queue.Queue()
estado = {"t0": None, "fin_programa": False, "fin_total": False, "error": None, "detenido": False,
          "com": "Sin conectar", "ultima_linea": None, "pre": None, "post": None, "puerto_cerrado": False}
ser = None

# ---------------- Comunicación serie (hilo aparte) ----------------
def esperar(patron, limite):
    datos = b""; fin = time.time() + limite
    while time.time() < fin:
        datos += ser.read(ser.in_waiting or 1)
        if patron in datos:
            return datos
    raise RuntimeError("tiempo agotado esperando " + repr(patron) + " | recibido: " + repr(datos[-200:]))

def ejecutar_corto(texto, etiqueta):
    """Ejecuta un fragmento corto en raw REPL (ya dentro de él) y devuelve su salida."""
    ser.write(texto.encode("utf-8")); ser.write(b"\x04")
    esperar(b"OK", 3)
    datos = esperar(b"\x04>", 4)
    salida, _, resto = datos.partition(b"\x04")
    err = resto.split(b"\x04")[0].decode("utf-8", "replace").strip()
    if err:
        raise RuntimeError(etiqueta + ": " + err)
    return salida.decode("utf-8", "replace").strip()

def hilo_serie():
    global ser
    import serial
    try:
        estado["com"] = "Abriendo " + args.puerto
        ser = serial.Serial(); ser.port = args.puerto; ser.baudrate = 115200; ser.timeout = 0.05
        ser.dtr = False; ser.rts = False
        ser.open(); time.sleep(0.2)
        ser.write(b"\r\x03\x03"); time.sleep(0.3); ser.reset_input_buffer()
        ser.write(b"\r\x01")
        try:
            esperar(b"raw REPL; CTRL-B to exit\r\n>", 3)
        except RuntimeError:
            lineas.put((time.time(), "[PC] La placa no respondió a la primera; reintento (posible reinicio)"))
            time.sleep(2.5); ser.write(b"\r\x03\x03"); time.sleep(0.3); ser.reset_input_buffer()
            ser.write(b"\r\x01"); esperar(b"raw REPL; CTRL-B to exit\r\n>", 4)
        estado["com"] = "Conectado (raw REPL)"
        pre = ejecutar_corto(PRE, "fragmento previo LED")
        lineas.put((time.time(), "[PC] " + pre))
        datos = codigo.encode("utf-8")
        for i in range(0, len(datos), 256):
            ser.write(datos[i:i + 256]); time.sleep(0.03)
        ser.write(b"\x04"); esperar(b"OK", 3)
        estado["com"] = "Recibiendo datos"
        pendiente = b""
        while True:
            pendiente += ser.read(ser.in_waiting or 1)
            if b"\x04" in pendiente:
                salida, _, resto = pendiente.partition(b"\x04")
                for l in salida.decode("utf-8", "replace").splitlines():
                    if l.strip(): lineas.put((time.time(), l.rstrip("\r")))
                resto += esperar(b"\x04>", 3) if b"\x04>" not in resto else b""
                errores = resto.split(b"\x04")[0].decode("utf-8", "replace").strip()
                if errores:
                    estado["error"] = errores
                    for l in errores.splitlines(): lineas.put((time.time(), "[ESP32 ERROR] " + l))
                estado["fin_programa"] = True
                break
            while b"\n" in pendiente:
                l, _, pendiente = pendiente.partition(b"\n")
                texto = l.decode("utf-8", "replace").rstrip("\r")
                if texto.strip(): lineas.put((time.time(), texto))
        estado["com"] = "Programa detenido; lectura final de LED"
        post = ejecutar_corto(POST, "fragmento final LED")
        lineas.put((time.time(), "[PC] " + post))
        ser.write(b"\x02")                     # vuelve al REPL normal sin reiniciar
        time.sleep(0.2)
    except Exception as e:
        estado["error"] = (estado["error"] + " | " if estado["error"] else "") + "PC/serie: " + str(e)
        lineas.put((time.time(), "[PC ERROR] " + str(e)))
        estado["fin_programa"] = True
    finally:
        try:
            ser.close(); estado["puerto_cerrado"] = not ser.is_open
        except Exception:
            pass
        estado["com"] = "COM3 liberado" if estado["puerto_cerrado"] else "Cierre del puerto NO confirmado"
        estado["fin_total"] = True

def hilo_simulado():
    """Reproduce una evidencia antigua (líneas 'HH:MM:SS  t=  x.xs  texto') sin usar el puerto."""
    estado["com"] = "SIMULACIÓN (sin puerto)"
    lineas.put((time.time(), "[PC] LED4_PRE 0 0 0 0"))
    filas = []
    for l in open(args.simular, encoding="utf-8"):
        m = re.match(r"^\d\d:\d\d:\d\d\s+t=\s*(-?[\d.]+)s\s{2}(.*)$", l.rstrip("\n"))
        if m and not m.group(2).startswith("[PC"):
            filas.append((float(m.group(1)), m.group(2)))
    inicio = time.time()
    for t, texto in filas:
        if "detenida por el usuario" in texto:
            while not estado["detenido"]: time.sleep(0.05)
        else:
            while time.time() - inicio < t / args.acelerar and not estado["detenido"]: time.sleep(0.01)
            if estado["detenido"] and not texto.startswith(("DS18B20 total", "LED apagados")):
                continue                   # (solo simulación) el programa ya fue detenido: no hay más paneles
        lineas.put((time.time(), texto))
    while not estado["detenido"]: time.sleep(0.05)
    estado["fin_programa"] = True
    lineas.put((time.time(), "[PC] LED4_POST 0 0 0 0"))
    estado["puerto_cerrado"] = True; estado["com"] = "SIMULACIÓN terminada"; estado["fin_total"] = True

def detener_programa():
    if not estado["detenido"]:
        estado["detenido"] = True
        lineas.put((time.time(), "[PC] Ctrl+C enviado al ESP32"))
        if not args.simular:
            try: ser.write(b"\x03")
            except Exception as e: lineas.put((time.time(), "[PC ERROR] al enviar Ctrl+C: " + str(e)))

# ---------------- Análisis de las líneas ----------------
paneles = []          # dict por panel
salida = []           # (t, texto)
otros = {"finally_leds": None, "detenida": False, "total": None, "rom": None, "reemplazos": 0}

def procesar_lineas():
    while not lineas.empty():
        momento, texto = lineas.get()
        es_pc = texto.startswith("[PC")
        if estado["t0"] is None and not es_pc:
            estado["t0"] = momento
        t = momento - estado["t0"] if estado["t0"] else 0.0
        registrar(f"{time.strftime('%H:%M:%S', time.localtime(momento))}  t={t:5.1f}s  {texto}")
        salida.append((t, texto))
        if not es_pc:
            estado["ultima_linea"] = momento
            otros["reemplazos"] += texto.count("\ufffd")
        m = re.search(r"LED4_PRE ([01 ]+)", texto)
        if m: estado["pre"] = m.group(1).strip()
        m = re.search(r"LED4_POST ([01 ]+)", texto)
        if m: estado["post"] = m.group(1).strip()
        if texto.startswith("Frecuencia cardíaca:"):
            paneles.append({"t": t, "claves": set(), "bpm": None, "texto": texto.split(":", 1)[1].strip(),
                            "temp": None, "calidad": "", "var": None, "leds": None, "muestras": None,
                            "pausa": None, "estado": ""})
            m = re.search(r"(\d+)\s*BPM", texto)
            if m: paneles[-1]["bpm"] = int(m.group(1))
        p = paneles[-1] if paneles else None
        if p is not None:
            for c in CLAVES_PANEL:
                if texto.startswith(c): p["claves"].add(c)
            m = re.match(r"^Temperatura:\s*(-?\d+(?:\.\d+)?)\s*°C", texto)
            if m: p["temp"] = float(m.group(1))
            m = re.match(r"^Calidad de señal:\s*(.*?)\s*\(variación\s*(\d+|None)", texto)
            if m:
                p["calidad"] = m.group(1)
                p["var"] = int(m.group(2)) if m.group(2).isdigit() else None
            m = re.match(r"^Estado de sensores:\s*(.*)", texto)
            if m: p["estado"] = m.group(1).strip()
            m = re.match(r"^LED GPIO 18/19/21:\s*([01]) ([01]) ([01])", texto)
            if m: p["leds"] = "".join(m.groups())
            m = re.match(r"^Muestras de pulso:\s*(\d+) en 5 s \| pausa máxima:\s*(\d+)", texto)
            if m: p["muestras"], p["pausa"] = int(m.group(1)), int(m.group(2))
        if "detenida por el usuario" in texto: otros["detenida"] = True
        m = re.match(r"^DS18B20 total: correctas (\d+) \| errores (\d+)", texto)
        if m: otros["total"] = (int(m.group(1)), int(m.group(2)))
        m = re.match(r"^LED apagados\. GPIO 18/19/21 = ([01]) ([01]) ([01])", texto)
        if m: otros["finally_leds"] = "".join(m.groups())
        m = re.search(r"Direccion ROM:\s*(\w+)", texto)
        if m: otros["rom"] = m.group(1)
        if p is not None and texto.startswith("Muestras de pulso:"):
            refrescar_tabla()

# ---------------- Ventana ----------------
CONTEO_S = 30
detencion = {"usuario": False, "t": None}
raiz = tk.Tk(); raiz.title("P-S1 · Estabilidad del Pulse Sensor"); raiz.geometry("980x960")
raiz.attributes("-topmost", True)
tk.Label(raiz, text="P-S1 · Estabilidad del Pulse Sensor (60 s)" + ("  [SIMULACIÓN]" if args.simular else ""),
         font=("Segoe UI", 15, "bold")).pack(pady=(8, 0))
tk.Label(raiz, text="Firmware validado sin cambios · LED deben permanecer APAGADOS · Alertas NO activas",
         font=("Segoe UI", 10), fg="#555").pack()
fase = tk.Label(raiz, font=("Segoe UI", 20, "bold")); fase.pack(pady=4)
grande = tk.Label(raiz, font=("Consolas", 72, "bold")); grande.pack()
sub = tk.Label(raiz, font=("Segoe UI", 14)); sub.pack()
barra = tk.Canvas(raiz, width=800, height=18, bg="#dddddd", highlightthickness=0); barra.pack(pady=4)

zona_lista = tk.Frame(raiz); zona_lista.pack(pady=4)
v_dedo = tk.BooleanVar(); v_muneca = tk.BooleanVar()
boton = tk.Button(zona_lista, text="INICIAR PRUEBA", font=("Segoe UI", 14, "bold"), state="disabled",
                  bg="#2a7fd4", fg="white", width=18)
def revisar_lista():
    boton.config(state="normal" if v_dedo.get() and v_muneca.get() else "disabled")
tk.Checkbutton(zona_lista, text="Pulse Sensor colocado en un dedo de la mano IZQUIERDA", variable=v_dedo,
               command=revisar_lista, font=("Segoe UI", 12)).pack(anchor="w")
tk.Checkbutton(zona_lista, text="DS18B20 en contacto con la muñeca IZQUIERDA", variable=v_muneca,
               command=revisar_lista, font=("Segoe UI", 12)).pack(anchor="w")
boton.pack(pady=6)
boton_detener = tk.Button(raiz, text="DETENER", font=("Segoe UI", 13, "bold"), bg="#c62828", fg="white", width=14, state="disabled")
boton_detener.pack(pady=2)


def detener_usuario():
    if detencion["usuario"] or fase.cget("text").startswith("PRUEBA FINALIZADA"):
        return
    detencion["usuario"] = True; detencion["t"] = time.time()
    registrar("[PC] DETENER pulsado por el usuario: " + time.strftime("%H:%M:%S"))
    boton_detener.config(text="DETENER (solicitado)")
    if lanzado[0]:
        detener_programa()                 # Ctrl+C sin reinicio: el finally del firmware deja los LED en 0


boton_detener.config(command=detener_usuario)

vivo = tk.Frame(raiz); vivo.pack(pady=4, fill="x", padx=20)
def celda(fila, col, titulo):
    tk.Label(vivo, text=titulo, font=("Segoe UI", 10), fg="#555").grid(row=fila * 2, column=col, sticky="w", padx=8)
    v = tk.Label(vivo, text="—", font=("Consolas", 14, "bold")); v.grid(row=fila * 2 + 1, column=col, sticky="w", padx=8)
    return v
L_bpm = celda(0, 0, "Pulso (último panel)"); L_var = celda(0, 1, "Variación de señal"); L_temp = celda(0, 2, "Temperatura DS18B20")
L_adc = celda(1, 0, "Muestras ADC / pausa máx."); L_com = celda(1, 1, "Comunicación"); L_led = celda(1, 2, "LED 18 / 19 / 21 / 22")

tabla = tk.Text(raiz, width=110, height=15, font=("Consolas", 10)); tabla.pack(pady=4)
zona_final = tk.Frame(raiz); zona_final.pack(pady=4)

def refrescar_tabla():
    tabla.delete("1.0", "end")
    tabla.insert("end", f"{'#':>2} {'t(s)':>5}  {'Pulso':<24} {'Calidad':<12} {'Var.':>5} {'Temp':>6} {'Muestras':>8} {'Pausa':>6} {'LED':>4} {'Msj':>4}\n")
    for i, p in enumerate(paneles[:PANELES + 2], 1):
        tabla.insert("end", f"{i:>2} {p['t']:5.1f}  {p['texto'][:24]:<24} {p['calidad'][:12]:<12} {str(p['var']):>5} "
                     f"{(str(p['temp']) if p['temp'] is not None else 'sin'):>6} {str(p['muestras']):>8} {str(p['pausa']):>6} "
                     f"{str(p['leds']):>4} {len(p['claves'])}/7\n")
    if paneles:
        p = paneles[-1]
        L_bpm.config(text=f"{p['bpm']} BPM" if p["bpm"] is not None else f"Señal inválida: {p['texto'][:28]}",
                     fg="#1a8f2a" if p["bpm"] is not None else "#b02020")
        L_var.config(text=str(p["var"]))
        L_temp.config(text=f"{p['temp']} °C" if p["temp"] is not None else "Sin lectura válida")
        L_adc.config(text=f"{p['muestras']} / {p['pausa']} ms")

def texto_leds():
    ult = paneles[-1]["leds"] if paneles and paneles[-1]["leds"] else None
    if estado["post"]:
        return "final: " + estado["post"].replace(" ", " / ")
    g22 = estado["pre"].split()[3] if estado["pre"] else "?"
    a = " / ".join(ult) if ult else ("/".join(estado["pre"].split()[:3]) if estado["pre"] else "? / ? / ?")
    return f"{a} / {g22}" + ("" if ult else "")

pitados = set(); inicio_prep = [None]; fin_t = [None]; lanzado = [False]
def una_vez(clave, freq, ms):
    if clave not in pitados:
        pitados.add(clave); pitar(freq, ms)

def iniciar():
    registrar(f"Lista confirmada por el usuario en la ventana: dedo mano izquierda = SÍ, DS18B20 muñeca izquierda = SÍ"
              f" ({time.strftime('%H:%M:%S')})")
    registrar("Botón INICIAR pulsado: " + time.strftime("%Y-%m-%d %H:%M:%S"))
    zona_lista.pack_forget(); inicio_prep[0] = time.time(); boton_detener.config(state="normal"); tick()
boton.config(command=iniciar)

def tick():
    procesar_lineas()
    ahora = time.time()
    L_com.config(text=estado["com"] + ("" if not estado["ultima_linea"] or estado["fin_programa"]
                                       else f" · última línea hace {ahora - estado['ultima_linea']:.1f} s"),
                 fg="#b02020" if estado["error"] else "black")
    L_led.config(text=texto_leds())
    prep = args.preparacion - (ahora - inicio_prep[0])
    if detencion["usuario"] and not lanzado[0]:
        registrar("[PC] Detenida durante la preparación: el programa no llegó a enviarse al ESP32")
        return finalizar(incompleta=True)
    if detencion["usuario"] and estado["fin_total"]:
        return finalizar(incompleta=True)
    if prep > 0:
        fase.config(text="PREPÁRATE: dedo izquierdo en el sensor, DS18B20 en la muñeca", fg="#c08000")
        grande.config(text=str(int(prep) + 1), fg="#c08000"); sub.config(text="La medición empieza al terminar la cuenta")
        una_vez(f"p{int(prep) + 1}", 600, 120)
    elif estado["t0"] is None:
        if not lanzado[0]:
            lanzado[0] = True
            threading.Thread(target=hilo_simulado if args.simular else hilo_serie, daemon=True).start()
        fase.config(text="Iniciando el programa en el ESP32...", fg="gray"); grande.config(text="--", fg="gray")
        sub.config(text="Mantén la mano quieta")
        if estado["fin_total"]:
            return finalizar()
    else:
        t = ahora - estado["t0"]; dur = args.duracion
        una_vez("inicio", 1200, 400)
        tt = min(int(t), int(dur))
        grande.config(text=f"{tt:02d}/{int(dur)}", fg="black")
        barra.delete("all"); barra.create_rectangle(0, 0, 800 * min(t / dur, 1), 18, fill="#2a7fd4", width=0)
        if args.simular and args.detener_en is not None and t >= args.detener_en and not detencion["usuario"]:
            detener_usuario()
        if fin_t[0] is None and t < CONTEO_S:
            fase.config(text=f"CUENTA TUS LATIDOS AHORA · {int(t):02d}/{CONTEO_S} s (con la otra mano, en silencio)", fg="#1a8f2a")
            sub.config(text=f"Restan {max(0, int(dur) - tt)} s · paneles recibidos: {min(len(paneles), PANELES)}/{PANELES}")
        elif fin_t[0] is None and t < CONTEO_S + 3:
            una_vez("fin_conteo", 1500, 500)
            fase.config(text="DETÉN EL CONTEO · recuerda el número", fg="#b02020")
            sub.config(text=f"Mantén la mano quieta · Restan {max(0, int(dur) - tt)} s")
        elif fin_t[0] is None:
            una_vez("fin_conteo", 1500, 500)
            fase.config(text="MIDIENDO · mantén la mano quieta", fg="#2a7fd4")
            sub.config(text=f"Restan {max(0, int(dur) - tt)} s · paneles recibidos: {min(len(paneles), PANELES)}/{PANELES}")
        if t >= dur and fin_t[0] is None:
            fin_t[0] = ahora
        if fin_t[0] is not None and ahora - fin_t[0] >= LECTURA_EXTRA_S:
            fase.config(text="Deteniendo con Ctrl+C y comprobando el cierre...", fg="gray")
            detener_programa()
            if estado["fin_total"] or ahora - fin_t[0] > LECTURA_EXTRA_S + 8:
                return finalizar()
        if estado["fin_total"] and fin_t[0] is None:
            return finalizar(incompleta=True)
    raiz.after(200, tick)

def finalizar(incompleta=False):
    procesar_lineas(); refrescar_tabla(); L_led.config(text=texto_leds())
    L_com.config(text=estado["com"])
    pitar(1800, 1000)
    ps = paneles[:PANELES]
    validos = [p["bpm"] for p in ps if p["bpm"] is not None]
    temps = [p["temp"] for p in ps if p["temp"] is not None]
    mensajes = sum(len(p["claves"]) for p in ps); esperados = PANELES * len(CLAVES_PANEL)
    tot = otros["total"]
    pct_temp = tot[0] / (tot[0] + tot[1]) * 100 if tot and sum(tot) else 0.0
    pct_msj = mensajes / esperados * 100
    huecos = [b["t"] - a["t"] for a, b in zip(ps, ps[1:])]
    leds_paneles = [p["leds"] for p in ps]
    leds_ok = (len(leds_paneles) == PANELES and all(x == "000" for x in leds_paneles)
               and estado["pre"] == "0 0 0 0" and estado["post"] == "0 0 0 0" and otros["finally_leds"] == "000")
    cierre_ok = (otros["detenida"] and otros["finally_leds"] == "000" and estado["post"] is not None
                 and estado["puerto_cerrado"] and not estado["error"])
    com_ok = (not estado["error"] and otros["reemplazos"] == 0 and len(ps) == PANELES
              and (not huecos or max(huecos) <= 6.0))
    crit = [
        (f"Paneles con BPM válido ≥ 10/12", len(validos) >= 10, f"{len(validos)}/{PANELES}"),
        ("Lecturas de temperatura válidas ≥ 90 %", pct_temp >= 90 and len(temps) >= 0.9 * PANELES,
         (f"{tot[0]} correctas / {tot[1]} errores = {pct_temp:.1f} %" if tot else "sin total") + f"; paneles con temp {len(temps)}/{PANELES}"),
        ("Mensajes seriales esperados ≥ 90 %", pct_msj >= 90, f"{mensajes}/{esperados} = {pct_msj:.1f} %"),
        ("Muestras ADC y pausas registradas en los 12 paneles", all(p["muestras"] is not None for p in ps) and len(ps) == PANELES,
         f"{[p['muestras'] for p in ps]}"),
        ("Ningún LED encendido (18/19/21 cada panel; 22 antes; 4 al final)", leds_ok,
         f"previo {estado['pre']} | paneles {set(leds_paneles)} | finally {otros['finally_leds']} | final {estado['post']}"),
        ("Sin errores de comunicación", com_ok,
         f"error={estado['error'] or 'ninguno'}; caracteres dañados {otros['reemplazos']}; hueco máx entre paneles "
         f"{max(huecos):.1f} s" if huecos else f"error={estado['error'] or 'ninguno'}"),
        ("El usuario pudo detener (DETENER habilitado durante la medición)", True,
         "pulsado: " + ("SÍ (prueba incompleta)" if detencion["usuario"] else "no fue necesario")),
        ("Cierre seguro (Ctrl+C, finally, LED en 0, COM3 liberado)", cierre_ok,
         f"detenida={otros['detenida']}; finally LED={otros['finally_leds']}; COM3 liberado={estado['puerto_cerrado']}"),
    ]
    aprobada = all(ok for _, ok, _ in crit) and not incompleta and not detencion["usuario"]
    boton_detener.config(state="disabled")
    general = "APROBADA" if aprobada else "NO APROBADA"
    r = ["", "=" * 70, "INFORME — P-S1 Estabilidad del Pulse Sensor (ventana_ps1_estabilidad_pulso.py)",
         f"Fecha y hora de cierre: {time.strftime('%Y-%m-%d %H:%M:%S')}" + ("  [SIMULACIÓN, no es una prueba física]" if args.simular else ""),
         f"Firmware: {args.programa} (sha256 {sha})", f"ROM DS18B20: {otros['rom']}", "",
         f"{'#':>2} {'t(s)':>5}  {'Pulso':<26} {'Var.':>5} {'Temp °C':>7} {'Muestras':>8} {'Pausa ms':>8} {'LED':>4}"]
    for i, p in enumerate(ps, 1):
        r.append(f"{i:>2} {p['t']:5.1f}  {p['texto'][:26]:<26} {str(p['var']):>5} {str(p['temp']):>7} "
                 f"{str(p['muestras']):>8} {str(p['pausa']):>8} {str(p['leds']):>4}")
    vars_ = [p["var"] for p in ps if p["var"] is not None]
    mu = [p["muestras"] for p in ps if p["muestras"] is not None]; pa = [p["pausa"] for p in ps if p["pausa"] is not None]
    r += ["", f"BPM válidos: {len(validos)}/{PANELES} ({', '.join(map(str, validos)) or 'ninguno'})"
          + (f" | promedio {sum(validos) / len(validos):.1f}" if validos else ""),
          f"Paneles NO válidos: {[p['texto'] for p in ps if p['bpm'] is None] or 'ninguno'}",
          (f"Temperatura: {min(temps):.1f}–{max(temps):.1f} °C, promedio {sum(temps) / len(temps):.2f} °C" if temps else "Temperatura: sin lecturas"),
          (f"Variación de señal: {min(vars_)}–{max(vars_)}" if vars_ else "Variación: sin datos"),
          (f"Muestras ADC por panel: {min(mu)}–{max(mu)} | pausas máximas: {min(pa)}–{max(pa)} ms" if mu and pa else "Muestras: sin datos"),
          f"Errores: {estado['error'] or 'ninguno'}", "", "Criterios:"]
    for nombre, ok, det in crit:
        r.append(f"  [{'OK' if ok else 'NO'}] {nombre}: {det}")
    if incompleta: r.append("  [NO] El programa terminó antes de completar la medición")
    if detencion["usuario"]: r.append("  [NO] Prueba detenida por el usuario (DETENER)")
    r += [f"RESULTADO GENERAL: {general}", "=" * 70]
    registrar("\n".join(r))
    fase.config(text="PRUEBA FINALIZADA — " + general, fg="#1a8f2a" if aprobada else "#b02020")
    grande.config(text=f"{int(args.duracion)}/{int(args.duracion)}", fg="gray"); sub.config(text="")
    tabla.delete("1.0", "end"); tabla.insert("end", "\n".join(r[7:]))
    PREGUNTA = ("Una vez finalizada la prueba, ¿los cuatro LEDs físicos están completamente apagados? "
                "No consideres los que se hayan encendido durante la medición")
    cont = tk.Frame(zona_final); cont.pack(pady=4)
    tk.Label(cont, text="Latidos contados en 30 s:", font=("Segoe UI", 12)).pack(side="left")
    entrada = tk.Entry(cont, width=6, font=("Segoe UI", 13)); entrada.pack(side="left", padx=6)
    res_conteo = tk.Label(zona_final, font=("Segoe UI", 11), wraplength=900); res_conteo.pack()
    def calcular():
        try:
            n = int(entrada.get())
        except ValueError:
            res_conteo.config(text="Escribe un número entero"); return
        manual = n * 2
        auto = [p["bpm"] for p in ps if p["bpm"] is not None and p["t"] <= CONTEO_S + 0.5]
        texto = f"BPM manual = {n} × 2 = {manual}"
        if auto:
            m = sum(auto) / len(auto)
            texto += (f" | Automático (paneles válidos con t ≤ 30 s: {len(auto)} de {sum(1 for p in ps if p['t'] <= CONTEO_S + 0.5)}): "
                      f"{m:.1f} | Diferencia: {m - manual:+.1f} BPM ({(m - manual) / manual * 100:+.1f} %)")
        else:
            texto += " | Sin BPM automáticos válidos en t ≤ 30 s: no se puede comparar"
        res_conteo.config(text=texto); registrar("Conteo manual (ingresado en la ventana): " + texto)
    tk.Button(cont, text="Calcular", command=calcular, font=("Segoe UI", 11)).pack(side="left")
    fila = tk.Frame(zona_final); fila.pack()
    tk.Label(fila, text=PREGUNTA, font=("Segoe UI", 11), wraplength=760, justify="left").pack(side="left")
    resp = tk.Label(zona_final, font=("Segoe UI", 11)); resp.pack()
    def responder(v):
        registrar(f"Confirmación visual («{PREGUNTA}»): {v} ({time.strftime('%H:%M:%S')})")
        resp.config(text="Respuesta registrada: " + v)
    tk.Button(fila, text="Sí", width=5, command=lambda: responder("SÍ")).pack(side="left", padx=4)
    tk.Button(fila, text="No", width=5, command=lambda: responder("NO")).pack(side="left", padx=4)
    tk.Button(zona_final, text="Cerrar ventana", command=cerrar, font=("Segoe UI", 12)).pack(pady=6)
    if args.auto:
        raiz.after(1500, lambda: (responder("SÍ (automático, simulación)"), cerrar()))

def cerrar():
    registrar("Ventana cerrada: " + time.strftime("%Y-%m-%d %H:%M:%S")); log.close(); raiz.destroy()

def al_cerrar_antes():
    if inicio_prep[0] is not None:
        detener_programa(); time.sleep(1.5); procesar_lineas()
    registrar("[PC] Ventana cerrada antes de terminar: prueba INCOMPLETA"); log.close(); raiz.destroy()

raiz.protocol("WM_DELETE_WINDOW", lambda: cerrar() if fase.cget("text").startswith("PRUEBA FINALIZADA") else al_cerrar_antes())
fase.config(text="Marca la lista y pulsa INICIAR cuando estés listo", fg="black"); grande.config(text="--", fg="gray")
registrar(f"\nVentana abierta: {time.strftime('%Y-%m-%d %H:%M:%S')} | firmware sha256 {sha}" + (" | SIMULACIÓN" if args.simular else ""))
if args.auto:
    v_dedo.set(True); v_muneca.set(True); raiz.after(500, iniciar)
raiz.mainloop()
