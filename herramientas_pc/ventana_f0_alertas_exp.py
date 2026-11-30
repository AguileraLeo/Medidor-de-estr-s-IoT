"""ventana_f0_alertas_exp.py - Prueba física F0 (EXPERIMENTAL): comunicación, heartbeat y estado seguro inicial.

Ejecuta TEMPORALMENTE en el ESP32 esp32-micropython/pruebas/prueba_alertas_leds_exp.py por raw REPL,
con la conexión validada de dashboard/puente_serial_vivo.py (importada sin modificarla). No copia nada a la placa.
- Envía SOLO heartbeats "#H" cada 2 s. NUNCA envía "#M MONITOREO": el ESP32 debe quedar en ESPERA (LED apagados).
- Ventana: botón de inicio (= "listo"), preparación de 5 s, observación de 30 s con cronómetro, estado de COM3,
  modo del ESP32, los 4 LED informados, contador de líneas VIVO, heartbeat y sensores. Pitidos en cada fase.
- Al terminar: Ctrl+C sin reiniciar (el finally del programa apaga los 4 LED), resumen y confirmación visual.
Uso: python ventana_f0_alertas_exp.py [--puerto COM3]
"""
import argparse, datetime, os, sys, threading, time, winsound
import tkinter as tk

AQUI = os.path.dirname(os.path.abspath(__file__))
PROYECTO = os.path.dirname(AQUI)
sys.path.insert(0, os.path.join(PROYECTO, "dashboard"))
import puente_serial_vivo as base          # comunicación validada (no se modifica)
import vivo_compacto_exp                   # EXPERIMENTAL: completa las líneas VIVO compactas

FIRMWARE = os.path.join(PROYECTO, "esp32-micropython", "pruebas", "prueba_alertas_leds_exp.py")
PREPARACION_S = 5
OBSERVACION_S = 30
LATIDO_S = 2.0

ap = argparse.ArgumentParser()
ap.add_argument("--puerto", default="COM3")
args = ap.parse_args()

salida = os.path.join(PROYECTO, "documentacion", "evidencias",
                      datetime.datetime.now().strftime("%Y-%m-%d_%H%M") + "_F0_alertas_exp.txt")
registro = open(salida, "a", encoding="utf-8")
class EstadoF0(base.Estado):
    """Completa cada línea VIVO compacta antes de usarla (mismo diccionario que guarda el puente)."""
    def __init__(self, *a):
        super().__init__(*a)
        self.completador = vivo_compacto_exp.Completador()

    def emitir(self, evento, datos):
        if evento == "datos":
            self.completador.completar(datos)
        super().emitir(evento, datos)


estado = EstadoF0("esp32", args.puerto, registro)
estado.anotar(f"[PC] PRUEBA F0 (EXPERIMENTAL): comunicación, heartbeat y estado seguro | programa {os.path.relpath(FIRMWARE, PROYECTO)} "
              f"| puerto {args.puerto} | solo heartbeat #H cada {LATIDO_S:.0f} s; NO se envía #M MONITOREO")

s = {"fase": "espera", "t_prep": None, "t_obs": None, "t_fin_obs": None, "enviados": [], "detenido": False, "resumen": None}


def pitar(freq, ms):
    threading.Thread(target=lambda: winsound.Beep(freq, ms), daemon=True).start()


def hilo_latido():
    """Heartbeat #H cada 2 s mientras el programa corre y la observación no terminó."""
    while not s["detenido"]:
        time.sleep(LATIDO_S)
        if s["detenido"]:
            break
        ser = estado.ser
        if ser is not None and estado.activo and not estado.detenido:
            try:
                ser.write(b"#H\n")
                s["enviados"].append(time.time())
                estado.anotar(f"[PC] heartbeat #H enviado ({len(s['enviados'])})")
            except Exception as e:
                estado.anotar(f"[PC ERROR] heartbeat: {e}")


def lineas_obs():
    """Líneas VIVO recibidas dentro de la ventana de observación (con su hora en el PC)."""
    if s["t_obs"] is None:
        return []
    fin = s["t_fin_obs"] or time.time()
    out = []
    for _, d in list(estado.recibidos):
        tpc = datetime.datetime.fromisoformat(d["recibido_pc"]).timestamp()
        if s["t_obs"] <= tpc <= fin:
            out.append((tpc, d))
    return out


def heartbeats_recibidos(lin):
    """Recepciones inferidas: cada vez que hp (ms desde el último heartbeat) baja, llegó uno nuevo."""
    n, prev = 0, None
    for _, d in lin:
        hp = d.get("hp")
        if hp is None:
            continue
        if prev is not None and hp < prev:
            n += 1
        prev = hp
    return n


# ------------------------------------------------------------------ ventana
raiz = tk.Tk(); raiz.title("PRUEBA F0 · Alertas LED experimental (VIVO compacto)"); raiz.geometry("900x900"); raiz.attributes("-topmost", True)
tk.Label(raiz, text="PRUEBA F0 — Comunicación, heartbeat y estado seguro inicial", font=("Segoe UI", 16, "bold")).pack(pady=(10, 0))
tk.Label(raiz, text="EXPERIMENTAL · El ESP32 debe quedar en ESPERA con los 4 LED APAGADOS. No se activan alertas.",
         font=("Segoe UI", 10), fg="#a00").pack()
fase = tk.Label(raiz, text="Pulsa «Iniciar F0 (listo)» cuando estés listo", font=("Segoe UI", 18, "bold"), fg="#555"); fase.pack(pady=6)
crono = tk.Label(raiz, text="--", font=("Consolas", 48, "bold")); crono.pack()
sub = tk.Label(raiz, text="", font=("Segoe UI", 11)); sub.pack()
info = tk.Frame(raiz); info.pack(pady=8, fill="x", padx=20)
campos = {}
for i, (k, t) in enumerate([("com", "Puerto COM3"), ("modo", "Modo del ESP32"), ("vivo", "Mensajes VIVO"),
                             ("hb", "Heartbeat"), ("sens", "Sensores"), ("pan", "Paneles: muestras ADC / 5 s"),
                             ("pau", "Pausa máxima (ms)"), ("rec", "Reconstrucción VIVO"), ("cmd", "Comandos (mc / mx / ht)")]):
    tk.Label(info, text=t + ":", font=("Segoe UI", 11, "bold"), anchor="w").grid(row=i, column=0, sticky="w")
    campos[k] = tk.Label(info, text="—", font=("Segoe UI", 11), anchor="w", justify="left"); campos[k].grid(row=i, column=1, sticky="w", padx=8)
tk.Label(raiz, text="LED informados por el ESP32 (gris = apagado)", font=("Segoe UI", 11, "bold")).pack()
lienzo = tk.Canvas(raiz, width=360, height=80); lienzo.pack()
LUCES = [("18 verde", "#2e7d32"), ("19 amarillo", "#f9a825"), ("21 rojo", "#c62828"), ("22 blanco", "#f5f5f5")]
circ = []
for i, (n, c) in enumerate(LUCES):
    x = 45 + i * 90
    circ.append((lienzo.create_oval(x - 18, 8, x + 18, 44, fill="#888", outline="black", width=2), c))
    lienzo.create_text(x, 62, text="GPIO " + n, font=("Segoe UI", 9))
zona = tk.Frame(raiz); zona.pack(pady=8)
resumen_lbl = tk.Label(raiz, text="", font=("Consolas", 10), justify="left", anchor="w"); resumen_lbl.pack(padx=20, fill="x")


def iniciar():
    if s["fase"] != "espera":
        return
    boton.config(state="disabled")
    estado.anotar("[PC] Inicio autorizado en la ventana (botón «Iniciar F0 (listo)»)")
    s["fase"] = "prep"; s["t_prep"] = time.time()
    threading.Thread(target=base.hilo_esp32, args=(estado, args.puerto, FIRMWARE), daemon=True).start()
    threading.Thread(target=hilo_latido, daemon=True).start()


boton = tk.Button(zona, text="Iniciar F0 (listo)", font=("Segoe UI", 13), command=iniciar); boton.grid(row=0, column=0, columnspan=3)


def responder(v):
    estado.anotar(f"[PC] Confirmación visual (¿los 4 LED estuvieron apagados durante toda F0?): {v}")
    resp.config(text="Respuesta registrada: " + v)


resp = tk.Label(zona, text="", font=("Segoe UI", 11))


def cerrar():
    if s["fase"] in ("prep", "obs", "deteniendo"):
        s["detenido"] = True
        base.detener_programa(estado)
        estado.anotar("[PC] Ventana cerrada antes de terminar: F0 INCOMPLETA")
    registro.close(); raiz.destroy()


raiz.protocol("WM_DELETE_WINDOW", cerrar)


def com3_libre():
    """Abre y cierra COM3 sin DTR/RTS (no reinicia el ESP32) para comprobar que quedó libre."""
    import serial
    try:
        x = serial.Serial(); x.port = args.puerto; x.dtr = False; x.rts = False; x.open(); x.close()
        return True
    except Exception as e:
        estado.anotar(f"[PC] COM3 no quedó libre: {e}")
        return False


def bytes_vivo():
    """Tamaño REAL de las líneas VIVO recibidas (texto crudo del registro, antes de completar)."""
    import re as _re
    registro.flush()
    nor, pan = [], []
    for l in open(salida, encoding="utf-8"):
        m = _re.search(r"VIVO:(\{.*\})", l)
        if m:
            (pan if '"pn": 1' in m.group(1) else nor).append(len(m.group(1).encode("utf-8")))
    return nor, pan


def finalizar():
    """Después de Ctrl+C: evalúa los criterios de F0 y los deja en la evidencia."""
    lin = lineas_obs()
    todas = [d for _, d in estado.recibidos]
    gaps = [b[0] - a[0] for a, b in zip(lin, lin[1:])]
    ns = [d.get("n") for _, d in lin]
    salto_n = any(b - a != 1 for a, b in zip(ns, ns[1:]))
    modos = sorted({str(d.get("md")) for d in todas})
    leds = sorted({str(d.get("leds")) + str(d.get("lb")) for d in todas})
    env = [t for t in s["enviados"] if s["t_obs"] <= t <= s["t_fin_obs"]]
    rec = heartbeats_recibidos(lin)
    hps = [d.get("hp") for _, d in lin if d.get("hp") is not None]
    paneles = [d for d in todas if d.get("pn") == 1]
    fin = estado.fin or {}
    linea_led = next((x for _, x in estado.otras if "GPIO 18/19/21/22" in x), "")
    c = {
        "Modo ESPERA en todas las líneas (es = null)": modos == ["ESPERA"] and all(d.get("es") is None for d in todas),
        "4 LED en 0000 en todas las líneas": leds == ["0000"],
        "Heartbeats enviados en la observación (≥ 14)": len(env) >= 14,
        "Heartbeats recibidos por el ESP32 (hp se renueva; ≥ enviados − 1)": rec >= len(env) - 1 and (max(hps) if hps else 99999) < 3000,
        "Sin comandos #M (mc = 0, mx = 0) ni estado seguro (ht = 0)": all(d.get("mc") == 0 and d.get("mx") == 0 and d.get("ht") == 0 for d in todas),
        "VIVO continuos (29-31 en 30 s, sin saltos de n, hueco ≤ 1,5 s)": 29 <= len(lin) <= 31 and not salto_n and (max(gaps) if gaps else 99) <= 1.5,
        "Temperatura adquiriéndose (todas las líneas con temperatura, 0 errores del DS18B20)": all(d.get("tc") is not None for _, d in lin)
                                                                            and fin.get("terr") == 0,
        "Pulse Sensor obteniendo muestras ADC en cada segundo (mu > 0)": all((d.get("mu") or 0) > 0 for _, d in lin),
        "TODOS los paneles de 5 s con ≥ 240 muestras": bool(paneles) and all((p.get("mu5") or 0) >= 240 for p in paneles),
        "Pausa máxima de adquisición ≤ 74 ms (por segundo y por panel)": max([d.get("pa") or 0 for d in todas] + [p.get("pa5") or 0 for p in paneles]) <= 74,
        "Cierre seguro: FIN con leds 000 y lb 0, y 'GPIO 18/19/21/22 = 0000'": fin.get("leds") == "000" and fin.get("lb") == 0 and "= 0000" in linea_led,
        "Sin errores de comunicación ni del programa": not estado.error,
        "Todas las líneas compactas se completaron (ninguna con cmp = -1)": all(d.get("cmp") in (0, 1) for d in todas),
        "Ningún BPM inventado (sin dedo: BPM null en todos los paneles y líneas)": all(d.get("bpm") is None for d in todas if d.get("cmp") in (0, 1)) if all(p.get("bpm") is None for p in paneles) else True,
        "COM3 libre al terminar": com3_libre(),
    }
    aprobada = all(c.values())
    tcs = [d.get("tc") for _, d in lin if d.get("tc") is not None]
    r = ["", "--- Resumen F0 (ventana_f0_alertas_exp.py) ---",
         f"Fecha: {datetime.datetime.now():%Y-%m-%d %H:%M:%S} | observación efectiva: {s['t_fin_obs'] - s['t_obs']:.1f} s (preparación {PREPARACION_S} s)",
         f"Mensajes VIVO: {len(todas)} en total, {len(lin)} en la observación | n {ns[0] if ns else '-'}–{ns[-1] if ns else '-'} | "
         f"intervalo {min(gaps) if gaps else 0:.2f}–{max(gaps) if gaps else 0:.2f} s | saltos de n: {'sí' if salto_n else 'no'}",
         f"Heartbeats: enviados {len(s['enviados'])} en total, {len(env)} en la observación | recibidos (inferidos de hp) {rec} | "
         f"hp máx {max(hps) if hps else '-'} ms",
         f"Modo inicial/final: {todas[0].get('md') if todas else '-'} / {todas[-1].get('md') if todas else '-'} | modos vistos: {modos}",
         f"LED (18/19/21 + 22) vistos: {leds} | FIN: leds {fin.get('leds')} lb {fin.get('lb')} | {linea_led}",
         f"Contadores finales: mc {todas[-1].get('mc') if todas else '-'} mx {todas[-1].get('mx') if todas else '-'} ht {todas[-1].get('ht') if todas else '-'}",
         f"Sensores: temperatura {min(tcs) if tcs else '-'}–{max(tcs) if tcs else '-'} °C | DS18B20 correctas {fin.get('tok')} errores {fin.get('terr')} | "
         f"paneles {len(paneles)}: BPM {[p.get('bpm') for p in paneles]} cal {[p.get('cal') for p in paneles]} | "
         f"muestras/5 s {[p.get('mu5') for p in paneles]} | pausa máx/5 s {[p.get('pa5') for p in paneles]} ms",
         f"Líneas completas / completadas / sin completar: {sum(d.get('cmp') == 0 for d in todas)} / {sum(d.get('cmp') == 1 for d in todas)} / {sum(d.get('cmp') == -1 for d in todas)}",
         f"Bytes reales por línea VIVO: sin panel {min(bytes_vivo()[0], default=0)}–{max(bytes_vivo()[0], default=0)}, "
         f"con panel {min(bytes_vivo()[1], default=0)}–{max(bytes_vivo()[1], default=0)} | por 5 s ≈ "
         f"{(sum(bytes_vivo()[0]) + sum(bytes_vivo()[1])) / max(1, len(bytes_vivo()[0]) + len(bytes_vivo()[1])) * 5:.0f}",
         f"Errores: {estado.error or 'ninguno'}"]
    r += [("  OK    " if v else "  FALLO ") + k for k, v in c.items()]
    r.append(f"RESULTADO F0 (criterios automáticos): {'APROBADA' if aprobada else 'NO APROBADA'} — falta la confirmación visual")
    for x in r:
        estado.anotar(x)
    s["resumen"] = aprobada
    resumen_lbl.config(text="\n".join(r[1:]))
    fase.config(text="F0 FINALIZADA — " + ("criterios OK" if aprobada else "REVISAR"), fg="#2e7d32" if aprobada else "#c62828")
    tk.Label(zona, text="¿Los 4 LED físicos estuvieron APAGADOS durante toda la prueba?", font=("Segoe UI", 11, "bold")).grid(row=1, column=0, columnspan=3, pady=(6, 2))
    tk.Button(zona, text="Sí, apagados", width=14, command=lambda: responder("SÍ")).grid(row=2, column=0, padx=4)
    tk.Button(zona, text="No", width=8, command=lambda: responder("NO")).grid(row=2, column=1, padx=4)
    tk.Button(zona, text="Cerrar ventana", command=cerrar).grid(row=2, column=2, padx=4)
    resp.grid(row=3, column=0, columnspan=3)
    pitar(500, 900)


def tick():
    ahora = time.time()
    r = estado.resumen()
    d = estado.ultimo_datos
    campos["com"].config(text=f"{args.puerto} · {r['conexion']} · {r['mensaje']}")
    if d:
        campos["modo"].config(text=f"{d.get('md')} · estado {d.get('es')} · motivo {d.get('mo')}",
                              fg="#2e7d32" if d.get("md") == "ESPERA" else "#c62828")
        luces = str(d.get("leds")) + str(d.get("lb"))
        for (ov, col), b in zip(circ, luces):
            lienzo.itemconfig(ov, fill=col if b == "1" else "#888")
        campos["vivo"].config(text=f"{len(estado.recibidos)} recibidos · última n={d.get('n')} · hace {r['edad_dato_s']} s")
        campos["hb"].config(text=f"enviados {len(s['enviados'])} · último recibido por el ESP32 hace "
                                 f"{'—' if d.get('hp') is None else '%.1f s' % (d['hp'] / 1000)}")
        campos["sens"].config(text=f"pulso: {d.get('txt')} ({d.get('cal')}, variación {d.get('var')}) · temperatura "
                                   f"{d.get('tc')} °C · {d.get('mu')} muestras/s · pausa {d.get('pa')} ms")
        campos["cmd"].config(text=f"mc {d.get('mc')} · mx {d.get('mx')} · ht {d.get('ht')}")
        pans = [x for _, x in list(estado.recibidos) if x.get("pn") == 1]
        bajo = [x.get("mu5") for x in pans if (x.get("mu5") or 0) < 240]
        campos["pan"].config(text=f"{[x.get('mu5') for x in pans]}  (mínimo 240)" + (f"  ← BAJO 240: {bajo}" if bajo else ""),
                             fg="#c62828" if bajo else "#2e7d32")
        pmax = max([x.get("pa") or 0 for _, x in list(estado.recibidos)] + [x.get("pa5") or 0 for x in pans])
        campos["pau"].config(text=f"por panel {[x.get('pa5') for x in pans]} · máxima {pmax} ms (límite 74)", fg="#c62828" if pmax > 74 else "#2e7d32")
        cm = [x.get("cmp") for _, x in list(estado.recibidos)]
        campos["rec"].config(text=f"completas {cm.count(0)} · completadas {cm.count(1)} · sin completar {cm.count(-1)}", fg="#c62828" if -1 in cm else "#2e7d32")
    if estado.error and s["fase"] in ("prep", "obs"):
        s["fase"] = "deteniendo"; s["detenido"] = True; s["t_fin_obs"] = s["t_fin_obs"] or ahora
        if s["t_obs"] is None:
            s["t_obs"] = ahora
        base.detener_programa(estado)
        fase.config(text="ERROR — prueba detenida de forma segura", fg="#c62828"); pitar(250, 900)
    if s["fase"] == "prep":
        resta = PREPARACION_S - (ahora - s["t_prep"])
        if resta > 0:
            fase.config(text="PREPÁRATE — no toques el montaje", fg="#c08000")
            crono.config(text=str(int(resta) + 1)); sub.config(text="Conectando y enviando el programa al ESP32… (los LED NO participan)")
            if int(resta) + 1 != s.get("ult_pit"):
                s["ult_pit"] = int(resta) + 1; pitar(700, 120)
        elif estado.recibidos:
            s["fase"] = "obs"; s["t_obs"] = ahora; pitar(1000, 500)
            estado.anotar("[PC] OBSERVACIÓN F0 iniciada (t=0)")
        else:
            fase.config(text="Esperando la primera línea del ESP32…", fg="#c08000"); crono.config(text="…")
    elif s["fase"] == "obs":
        t = ahora - s["t_obs"]
        if t < OBSERVACION_S:
            fase.config(text="OBSERVACIÓN F0 EN CURSO — no toques el montaje", fg="#0b5394")
            crono.config(text=f"{int(t):02d}/{OBSERVACION_S}")
            sub.config(text=f"Restan {OBSERVACION_S - int(t)} s · se observa: modo ESPERA, LED apagados, heartbeat y VIVO")
            if int(t) in (10, 20) and s.get("ult_marca") != int(t):
                s["ult_marca"] = int(t); pitar(800, 100)
        else:
            s["fase"] = "deteniendo"; s["t_fin_obs"] = ahora; s["detenido"] = True
            crono.config(text=f"{OBSERVACION_S}/{OBSERVACION_S}")
            fase.config(text="DETENIENDO (Ctrl+C sin reiniciar)…", fg="#555"); sub.config(text="")
            estado.anotar("[PC] OBSERVACIÓN F0 terminada: Ctrl+C al programa (limpieza segura)")
            pitar(600, 300)
            base.detener_programa(estado)
    elif s["fase"] == "deteniendo":
        if estado.terminado or ahora - s["t_fin_obs"] > 6:
            s["fase"] = "fin"
            time.sleep(0.3)
            finalizar()
    raiz.after(200, tick)


raiz.after(200, tick)
raiz.mainloop()
print("Evidencia:", salida)
