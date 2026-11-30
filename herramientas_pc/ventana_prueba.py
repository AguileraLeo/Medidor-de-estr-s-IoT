# ventana_prueba.py - Interfaz visual (PC) para las pruebas físicas supervisadas del Medidor de Estrés IoT
# Regla permanente del proyecto (28-11-2026). Se ejecuta en el COMPUTADOR, no en el ESP32.
#
# Flujo:
#   1) Preparación 5 s (5, 4, 3, 2, 1): "PREPÁRATE: coloca el dedo sobre el sensor". No consume medición.
#   2) Se envía el programa al ESP32 por el modo "raw REPL" (como hace mpremote run) y la medición
#      empieza (t = 0) con la primera línea que imprime el programa. Pitido de inicio.
#   3) Medición: muestra transcurrido/total (00/60 ... 60/60) y segundos restantes, cada 0,2 s.
#      Si --conteo: "CUENTA TUS LATIDOS AHORA" de t = 0 a t = 30 s, con pitido al empezar y al terminar.
#   4) Fin: pitido largo, "PRUEBA FINALIZADA". Se envía Ctrl+C al programa (NO se reinicia el ESP32),
#      para que su bloque finally/except se ejecute y su salida quede registrada.
#      Resumen, campo para los latidos contados (BPM manual = latidos x 2) y pregunta visual opcional.
#
# La lectura del puerto serie va en un hilo aparte: la ventana no bloquea la comunicación y no
# cambia el muestreo del ESP32. No modifica ningún archivo del proyecto; solo AGREGA texto al
# archivo de evidencia indicado.
#
# Uso (Python 3.13, que tiene pyserial):
#   python ventana_prueba.py --programa RUTA.py --salida EVIDENCIA.txt --duracion 60 [--conteo]
#                            [--titulo "..."] [--pregunta "¿Se encendió el LED verde?"]

import argparse, re, threading, time, queue, winsound
import tkinter as tk
import serial

ap = argparse.ArgumentParser()
ap.add_argument("--programa", required=True)
ap.add_argument("--salida", required=True)
ap.add_argument("--duracion", type=float, default=60)
ap.add_argument("--conteo", action="store_true", help="incluye conteo manual de 30 s (t = 0 a 30)")
ap.add_argument("--titulo", default="Prueba física")
ap.add_argument("--pregunta", default="", help="pregunta de confirmación visual (Sí/No)")
ap.add_argument("--puerto", default="COM3")
ap.add_argument("--preparacion", type=int, default=5)
ap.add_argument("--temperatura", action="store_true", help="agrega al resumen temperatura, errores, variación y pausa máxima")
args = ap.parse_args()

CONTEO_S = 30
LECTURA_EXTRA_S = 1.5          # tras el final se sigue leyendo 1,5 s para no cortar el último panel
codigo = open(args.programa, encoding="utf-8").read()

log = open(args.salida, "a", encoding="utf-8")
def registrar(texto):
    log.write(texto + "\n"); log.flush()

lineas = queue.Queue()          # (momento, texto) desde el hilo serie
estado = {"t0": None, "fin_programa": False, "error": None, "detenido": False}
ser = None

# ---------------- Comunicación serie (hilo aparte) ----------------
def esperar(patron, limite):
    """Lee hasta encontrar 'patron' (bytes) o agotar 'limite' segundos."""
    datos = b""; fin = time.time() + limite
    while time.time() < fin:
        datos += ser.read(ser.in_waiting or 1)
        if patron in datos:
            return datos
    raise RuntimeError("tiempo agotado esperando " + repr(patron) + " | recibido: " + repr(datos[-200:]))

def hilo_serie():
    global ser
    try:
        ser = serial.Serial()
        ser.port = args.puerto; ser.baudrate = 115200; ser.timeout = 0.05
        ser.dtr = False; ser.rts = False          # intenta no reiniciar el ESP32 al abrir
        ser.open()
        time.sleep(0.2)
        ser.write(b"\r\x03\x03"); time.sleep(0.3)  # detiene lo que esté corriendo
        ser.reset_input_buffer()
        ser.write(b"\r\x01")                       # entra al modo raw REPL
        try:
            esperar(b"raw REPL; CTRL-B to exit\r\n>", 3)
        except RuntimeError:
            # La placa pudo reiniciarse al abrir el puerto: esperar a que arranque y reintentar
            lineas.put((time.time(), "[PC] La placa no respondió a la primera; reintento (posible reinicio)"))
            time.sleep(2.5); ser.write(b"\r\x03\x03"); time.sleep(0.3); ser.reset_input_buffer()
            ser.write(b"\r\x01"); esperar(b"raw REPL; CTRL-B to exit\r\n>", 4)
        datos = codigo.encode("utf-8")
        for i in range(0, len(datos), 256):        # se envía en trozos para no saturar la placa
            ser.write(datos[i:i + 256]); time.sleep(0.03)
        ser.write(b"\x04")                         # ejecutar
        esperar(b"OK", 3)
        pendiente = b""
        while True:
            pendiente += ser.read(ser.in_waiting or 1)
            if b"\x04" in pendiente:               # fin del programa: salida \x04 errores \x04>
                salida, _, resto = pendiente.partition(b"\x04")
                for l in salida.decode("utf-8", "replace").splitlines():
                    if l.strip(): lineas.put((time.time(), l))
                resto += esperar(b"\x04>", 3) if b"\x04>" not in resto else b""
                errores = resto.split(b"\x04")[0].decode("utf-8", "replace").strip()
                if errores:
                    estado["error"] = errores
                    for l in errores.splitlines(): lineas.put((time.time(), "[ESP32 ERROR] " + l))
                estado["fin_programa"] = True
                ser.write(b"\x02")                 # vuelve al REPL normal (sin reiniciar)
                break
            while b"\n" in pendiente:
                l, _, pendiente = pendiente.partition(b"\n")
                texto = l.decode("utf-8", "replace").rstrip("\r")
                if texto.strip(): lineas.put((time.time(), texto))
    except Exception as e:
        estado["error"] = "PC/serie: " + str(e)
        lineas.put((time.time(), "[PC ERROR] " + str(e)))
        estado["fin_programa"] = True
    finally:
        try: ser.close()
        except Exception: pass

def detener_programa():
    """Envía Ctrl+C al programa del ESP32 (sin reiniciar), para que ejecute su finally."""
    if not estado["detenido"]:
        estado["detenido"] = True
        try: ser.write(b"\x03")
        except Exception as e: lineas.put((time.time(), "[PC ERROR] al enviar Ctrl+C: " + str(e)))

def pitar(freq, ms):
    threading.Thread(target=winsound.Beep, args=(freq, ms), daemon=True).start()

# ---------------- Ventana ----------------
raiz = tk.Tk(); raiz.title(args.titulo); raiz.geometry("820x760" if args.temperatura else "820x600"); raiz.attributes("-topmost", True)
tk.Label(raiz, text=args.titulo, font=("Segoe UI", 15, "bold")).pack(pady=(10, 0))
fase = tk.Label(raiz, font=("Segoe UI", 22, "bold")); fase.pack(pady=8)
grande = tk.Label(raiz, font=("Consolas", 90, "bold")); grande.pack()
sub = tk.Label(raiz, font=("Segoe UI", 16)); sub.pack()
barra = tk.Canvas(raiz, width=700, height=22, bg="#dddddd", highlightthickness=0); barra.pack(pady=8)
ultimo = tk.Label(raiz, font=("Consolas", 11), justify="left", fg="#333"); ultimo.pack()
zona_final = tk.Frame(raiz); zona_final.pack(pady=6)

paneles = []                    # (t, texto_bpm) de cada panel
salida_completa = []
pitados = set()
inicio_prep = [None]; fin_t = [None]

def una_vez(clave, freq, ms):
    if clave not in pitados:
        pitados.add(clave); pitar(freq, ms)

def procesar_lineas():
    while not lineas.empty():
        momento, texto = lineas.get()
        if estado["t0"] is None and not texto.startswith("[PC"):
            estado["t0"] = momento
        t = momento - estado["t0"] if estado["t0"] else 0.0
        registrar(f"{time.strftime('%H:%M:%S', time.localtime(momento))}  t={t:5.1f}s  {texto}")
        salida_completa.append((t, texto))
        m = re.search(r"Frecuencia cardíaca:\s*(.*)", texto) or re.search(r"^(BPM: \d+.*|Sin dedo.*|Lectura NO valida.*)", texto)
        if m:
            paneles.append((t, m.group(1).strip()))
            ultimo.config(text=f"Último panel (t={t:4.1f} s): {m.group(1).strip()}")

def bpm_de(texto):
    m = re.search(r"(\d+)\s*BPM", texto) or re.search(r"BPM:\s*(\d+)", texto)
    return int(m.group(1)) if m else None

def tick():
    procesar_lineas()
    ahora = time.time()
    if inicio_prep[0] is None:
        inicio_prep[0] = ahora
    prep_restante = args.preparacion - (ahora - inicio_prep[0])
    if prep_restante > 0:
        fase.config(text="PREPÁRATE: coloca el dedo sobre el sensor", fg="#c08000")
        grande.config(text=str(int(prep_restante) + 1), fg="#c08000")
        sub.config(text="La medición empieza al terminar la cuenta")
        una_vez(f"p{int(prep_restante)+1}", 600, 120)
    elif estado["t0"] is None:
        if not hasattr(tick, "lanzado"):
            tick.lanzado = True
            threading.Thread(target=hilo_serie, daemon=True).start()
        fase.config(text="Iniciando el programa en el ESP32...", fg="gray"); grande.config(text="--", fg="gray")
        sub.config(text="Mantén el dedo quieto")
        if estado["fin_programa"]:
            return finalizar()
    else:
        t = ahora - estado["t0"]
        una_vez("inicio", 1200, 400)
        dur = args.duracion
        tt = min(int(t), int(dur))
        grande.config(text=f"{tt:02d}/{int(dur)}")
        barra.delete("all"); barra.create_rectangle(0, 0, 700 * min(t / dur, 1), 22, fill="#2a7fd4", width=0)
        restante = max(0, int(dur) - tt)
        if args.conteo and t < CONTEO_S:
            fase.config(text="CUENTA TUS LATIDOS AHORA", fg="#1a8f2a")
            sub.config(text=f"Conteo manual: {int(t):02d}/30 s (termina en {CONTEO_S - int(t)} s) · Restan {restante} s de prueba")
        elif args.conteo and t < CONTEO_S + 3:
            una_vez("fin_conteo", 1500, 500)
            fase.config(text="DETÉN EL CONTEO · recuerda el número", fg="#b02020")
            sub.config(text=f"Mantén el dedo quieto · Restan {restante} s de prueba")
        else:
            if args.conteo: una_vez("fin_conteo", 1500, 500)
            fase.config(text="MIDIENDO · mantén el dedo quieto", fg="#2a7fd4")
            sub.config(text=f"Restan {restante} s")
        if t >= dur and fin_t[0] is None:
            fin_t[0] = ahora
            una_vez("final", 1800, 1000)
        if fin_t[0] is not None and ahora - fin_t[0] >= LECTURA_EXTRA_S:
            detener_programa()
            if estado["fin_programa"] or ahora - fin_t[0] > LECTURA_EXTRA_S + 4:
                return finalizar()
        if estado["fin_programa"] and fin_t[0] is None:
            return finalizar(incompleta=True)
    raiz.after(200, tick)

def finalizar(incompleta=False):
    procesar_lineas()
    validos = [(t, bpm_de(x)) for t, x in paneles if bpm_de(x) is not None]
    finally_ok = any("LED apagados" in x or "terminada" in x.lower() or "detenida" in x.lower() for _, x in salida_completa)
    esperados = int(args.duracion // 5)
    if estado["error"]:
        veredicto = "CON ERRORES"
    elif incompleta or len(paneles) < esperados:
        veredicto = "INCOMPLETA"
    else:
        veredicto = "VÁLIDA (ejecución completa)"
    fase.config(text="PRUEBA FINALIZADA", fg="black"); grande.config(text=f"{int(args.duracion)}/{int(args.duracion)}", fg="gray")
    lista = ", ".join(str(b) for _, b in validos) or "ninguno"
    prom = sum(b for _, b in validos) / len(validos) if validos else None
    resumen = (f"Ejecución: {veredicto}\nPaneles: {len(paneles)} | BPM válidos: {len(validos)} ({lista})"
               + (f"\nPromedio BPM: {prom:.1f}" if prom else "")
               + f"\nCierre del programa en el ESP32 (finally/except): {'SÍ, registrado' if finally_ok else 'NO registrado'}")
    if args.temperatura:   # Opcional (28-11-2026): resumen de temperatura, calidad, pausas y errores
        temps = [float(m.group(1)) for _, x in salida_completa
                 for m in [re.search(r"^Temperatura:\s*(-?\d+(?:\.\d+)?)\s*°C", x)] if m]
        temp_inval = sum(1 for _, x in salida_completa if re.search(r"^Temperatura:\s*Sin lectura", x))
        pausas = [int(m.group(1)) for _, x in salida_completa for m in [re.search(r"pausa máxima:\s*(\d+)", x)] if m]
        variaciones = [int(m.group(1)) for _, x in salida_completa for m in [re.search(r"variación\s*(\d+)", x)] if m]
        tot = [x for _, x in salida_completa if x.startswith("DS18B20 total:")]
        leds = [x for _, x in salida_completa if x.startswith("LED GPIO 18/19/21:") or x.startswith("LED apagados")]
        leds_ok = bool(leds) and all("0 0 0" in x for x in leds)
        invalidos = [x for _, x in paneles if bpm_de(x) is None]
        resumen += (f"\nPaneles de pulso NO válidos: {len(invalidos)}"
                    + (f" ({'; '.join(invalidos)})" if invalidos else "")
                    + (f"\nTemperatura: {len(temps)} paneles con lectura, {min(temps):.1f}–{max(temps):.1f} °C, prom {sum(temps)/len(temps):.2f} °C" if temps else "\nTemperatura: sin lecturas válidas")
                    + f" | paneles sin temperatura: {temp_inval}"
                    + (f"\n{tot[-1]}" if tot else "")
                    + (f"\nVariación de señal: {min(variaciones)}–{max(variaciones)}" if variaciones else "")
                    + (f" | Pausa máx. de muestreo: {max(pausas)} ms" if pausas else "")
                    + f"\nLED 18/19/21 en 0 en todos los registros: {'SÍ' if leds_ok else 'NO / sin dato'}")
    sub.config(text=""); ultimo.config(text=resumen, font=("Consolas", 12))
    registrar("\n--- Resumen automático (ventana_prueba.py) ---\n" + resumen)
    if estado["error"]: registrar("Error: " + estado["error"])

    if args.conteo:
        tk.Label(zona_final, text="Latidos contados en 30 s:", font=("Segoe UI", 13)).grid(row=0, column=0)
        entrada = tk.Entry(zona_final, width=6, font=("Segoe UI", 14)); entrada.grid(row=0, column=1, padx=6)
        resultado = tk.Label(zona_final, font=("Segoe UI", 13)); resultado.grid(row=1, column=0, columnspan=3)
        def calcular():
            try: n = int(entrada.get())
            except ValueError: resultado.config(text="Escribe un número entero"); return
            manual = n * 2
            ventana = [b for t, b in validos if t <= CONTEO_S + 0.5]   # paneles que cubren t = 0-30 s
            texto = f"BPM manual = {n} × 2 = {manual}"
            if ventana:
                p = sum(ventana) / len(ventana)
                texto += f" | Programa (t≤30 s): {p:.1f} | Diferencia: {p - manual:+.1f} BPM ({(p - manual) / manual * 100:+.1f} %)"
            else:
                texto += " | Sin BPM válidos del programa en t≤30 s"
            resultado.config(text=texto); registrar("Conteo manual (ingresado en la ventana): " + texto)
        tk.Button(zona_final, text="Calcular", command=calcular, font=("Segoe UI", 12)).grid(row=0, column=2)
    if args.pregunta:
        fila = tk.Frame(raiz); fila.pack(pady=4)
        tk.Label(fila, text=args.pregunta, font=("Segoe UI", 13)).pack(side="left")
        r = tk.Label(raiz, font=("Segoe UI", 12)); r.pack()
        def responder(v):
            registrar(f"Confirmación visual ({args.pregunta}): {v}"); r.config(text="Respuesta registrada: " + v)
        tk.Button(fila, text="Sí", width=5, command=lambda: responder("SÍ")).pack(side="left", padx=4)
        tk.Button(fila, text="No", width=5, command=lambda: responder("NO")).pack(side="left", padx=4)
    tk.Button(raiz, text="Cerrar ventana", command=cerrar, font=("Segoe UI", 12)).pack(pady=8)

def cerrar():
    registrar("Ventana cerrada: " + time.strftime("%Y-%m-%d %H:%M:%S")); log.close(); raiz.destroy()

def al_cerrar_antes():
    detener_programa(); time.sleep(1.5); procesar_lineas()
    registrar("[PC] Ventana cerrada antes de terminar: prueba INCOMPLETA"); log.close(); raiz.destroy()

raiz.protocol("WM_DELETE_WINDOW", lambda: cerrar() if fase.cget("text") == "PRUEBA FINALIZADA" else al_cerrar_antes())
tick(); raiz.mainloop()
