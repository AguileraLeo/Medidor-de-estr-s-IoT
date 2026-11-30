"""prueba_app_alertas_exp.py - Prueba EN EL PC (modo simulación, sin ESP32 ni COM3) de app_monitoreo_alertas_exp.py.
Recorre: preparación y prueba inicial (LED apagados) -> monitoreo (NORMAL, AVISO, ALERTA, SIN_SEÑAL, recuperación,
corte de comunicación, reinicio del ESP32 y reconciliación) -> finalización (LED apagados) -> historial.
Uso: python prueba_app_alertas_exp.py CARPETA_TEMPORAL [PUERTO_HTTP]
"""
import json, os, subprocess, sys, time, urllib.request, urllib.error

sys.stdout.reconfigure(encoding="utf-8")
AQUI = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(AQUI, "..", "app_monitoreo_alertas_exp.py")
datos, puerto = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 8797
URL = f"http://127.0.0.1:{puerto}"
res = []
muestras = []          # (momento, md, es, leds) de cada consulta


def ok(nombre, cond, extra=""):
    res.append(bool(cond))
    print(("  OK    " if cond else "  FALLO ") + nombre + (f"  | {extra}" if extra != "" else ""))


def get(r):
    with urllib.request.urlopen(URL + r, timeout=5) as f:
        return json.loads(f.read())


def post(r, cuerpo):
    req = urllib.request.Request(URL + r, data=json.dumps(cuerpo).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=5) as f:
            return f.status, json.loads(f.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def ultimo():
    d = get("/api/estado")["ultimo"] or {}
    if d:
        muestras.append((time.time(), d.get("md"), d.get("es"), str(d.get("leds")) + str(d.get("lb")), d.get("cmp")))
    return d


def esperar(cond, max_s, paso=0.5):
    fin = time.time() + max_s
    while time.time() < fin:
        d = ultimo()
        if cond(d):
            return d
        time.sleep(paso)
    return None


def observar(segundos):
    fin = time.time() + segundos
    vistos = []
    while time.time() < fin:
        vistos.append(ultimo())
        time.sleep(0.5)
    return vistos


proc = subprocess.Popen([sys.executable, APP, "--simulacion", "--datos", datos, "--duracion-prueba", "20",
                         "--http", str(puerto), "--no-navegador"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
t_ini = time.time()
try:
    esperar(lambda d: d.get("n"), 20)
    vistos = observar(4)
    ok("8 PREPARACIÓN: modo ESPERA y 4 LED apagados", all(d.get("md") == "ESPERA" and d.get("leds") + str(d.get("lb")) == "0000" for d in vistos if d))
    c, r = post("/api/participantes", {"nombre": "sim alertas"}); pid = r["participante"]["id"]
    esperar(lambda d: get("/api/estado")["senal"]["listo_prueba"], 40)
    c, r = post("/api/prueba/iniciar", {"participante_id": pid})
    ok("prueba inicial iniciada", c == 200, r)
    durante = []
    while True:
        durante.append(ultimo())
        p = get("/api/prueba")["prueba"]
        if p and p["terminada"]:
            break
        time.sleep(0.5)
    ok("8 PRUEBA INICIAL: ESPERA y 4 LED apagados todo el tiempo",
       all(d.get("md") == "ESPERA" and d.get("leds") + str(d.get("lb")) == "0000" for d in durante if d), f"{len(durante)} muestras")
    ok("prueba inicial apta", p["resultado"]["apto"], p["resultado"]["bpm_prom"])
    ref = next(x for x in get("/api/participantes")["participantes"] if x["id"] == pid)["verificacion"]["bpm_prom"]
    c, r = post("/api/sesion/iniciar", {"participante_id": pid})
    ok("monitoreo iniciado", c == 200, f"referencia {ref} BPM")
    d = esperar(lambda d: d.get("md") == "MONITOREO" and d.get("es") == "NORMAL", 20)
    ok("1 NORMAL con la referencia de la prueba inicial: LED verde (1000)", d and d["leds"] + str(d["lb"]) == "1000" and d["ref"] == round(ref, 1),
       d and {k: d[k] for k in ("es", "mo", "dv", "ref")})
    t0 = time.time(); post("/api/simulacion", {"escenario": "aviso"})
    d = esperar(lambda d: d.get("es") == "AVISO", 90)
    ok("2 AVISO (pulso +22 %): LED amarillo (0100)", d and d["leds"] + str(d["lb"]) == "0100", d and f"{time.time() - t0:.0f} s, dv {d['dv']} %")
    t0 = time.time(); post("/api/simulacion", {"escenario": "alerta"})
    d = esperar(lambda d: d.get("es") == "ALERTA", 90)
    ok("3 ALERTA (pulso +42 %): LED rojo (0010)", d and d["leds"] + str(d["lb"]) == "0010", d and f"{time.time() - t0:.0f} s, dv {d['dv']} %")
    t0 = time.time(); post("/api/simulacion", {"escenario": "sin_dedo"})
    d = esperar(lambda d: d.get("es") == "SIN_SEÑAL", 30)
    ok("4 pérdida de señal: SIN_SEÑAL, LED blanco (0001)", d and d["leds"] + str(d["lb"]) == "0001", d and f"{time.time() - t0:.0f} s, motivo {d['mo']}")
    vistos = observar(12)
    ok("4 sin señal: sin BPM inventado, sesión abierta", all(x.get("bpm") is None for x in vistos) and get("/api/sesion")["sesion"] is not None)
    t0 = time.time(); post("/api/simulacion", {"escenario": "dedo"})
    d = esperar(lambda d: d.get("es") in ("NORMAL", "AVISO", "ALERTA"), 40)
    ok("5 recuperación con 3 paneles válidos nuevos: apaga el blanco", d and d["lb"] == 0, d and f"{time.time() - t0:.0f} s -> {d['es']}")
    d = esperar(lambda d: d.get("es") == "NORMAL", 90)
    ok("5 vuelve a NORMAL cuando el pulso vuelve a su nivel", d is not None)
    t_corte = time.time(); post("/api/simulacion", {"escenario": "corte"}); time.sleep(8); post("/api/simulacion", {"escenario": "dedo"}); t_corte_fin = time.time()
    fin = time.time() + 15
    while time.time() < fin:
        s = get("/api/sesion")["sesion"]
        if s and any("Conexión recuperada" in e[1] for e in s["eventos"]):
            break
        time.sleep(0.5)
    ok("corte de comunicación: sesión abierta, pérdida y recuperación registradas",
       s and any("Pérdida de conexión" in e[1] for e in s["eventos"]) and any("Conexión recuperada" in e[1] for e in s["eventos"]))
    post("/api/simulacion", {"escenario": "reinicio"})
    d = esperar(lambda d: d.get("md") == "ESPERA", 10)
    ok("reinicio del ESP32 detectado (informa ESPERA)", d is not None)
    d = esperar(lambda d: d.get("md") == "MONITOREO" and d.get("ref") == round(ref, 1), 15)
    s = get("/api/sesion")["sesion"]
    ok("reconciliación: el PC reenvía MONITOREO con la misma referencia, sin cerrar la sesión",
       d is not None and any("reconciliado" in e[1] for e in s["eventos"]))
    d = esperar(lambda d: d.get("es") == "NORMAL", 40)
    ok("tras el reinicio exige 3 paneles válidos nuevos y vuelve a NORMAL", d is not None)
    t0 = time.time(); post("/api/simulacion", {"escenario": "sin_heartbeat"})
    d = esperar(lambda d: d.get("mo") == "SIN_PC", 15)
    ok("PC sin heartbeat (colgado): estado seguro ESPERA/SIN_PC con los 4 LED apagados",
       d and d["md"] == "ESPERA" and d["leds"] + str(d["lb"]) == "0000", d and f"{time.time() - t0:.0f} s sin heartbeat")
    ok("estado seguro: la sesión sigue abierta en el PC", get("/api/sesion")["sesion"] is not None)
    d = esperar(lambda d: d.get("md") == "MONITOREO" and d.get("es") == "NORMAL", 30)
    s = get("/api/sesion")["sesion"]
    ok("vuelve el heartbeat: reconciliación a MONITOREO y LED verde", d and d["leds"] + str(d["lb"]) == "1000" and d["ht"] >= 1,
       d and f"ht={d['ht']}, {time.time() - t0:.0f} s desde la pausa")
    ok("el paso a estado seguro y la reconciliación quedan en la sesión",
       any("SIN_PC" in e[1] for e in s["eventos"]) and any("reconciliado" in e[1] for e in s["eventos"]))
    c, r = post("/api/sesion/finalizar", {})
    ok("11 finalización manual", c == 200)
    d = esperar(lambda d: d.get("md") == "ESPERA", 6)
    vistos = observar(4)
    ok("11 MONITOREO FINALIZADO: ESPERA y 4 LED apagados", d and all(x.get("leds") + str(x.get("lb")) == "0000" for x in vistos))
    pid_ses = get(f"/api/sesiones?pid={pid}")["sesiones"]
    ses = get(f"/api/sesiones/{pid}/{pid_ses[0]['id']}")["sesion"]
    seq = [e[1] for e in ses["estados"]]
    ok("historial: cambios de estado guardados", all(x in seq for x in ("NORMAL", "AVISO", "ALERTA", "SIN_SEÑAL")), seq)
    ok("historial: referencia y criterios guardados", ses["alertas"]["ref_bpm"] == round(ref, 1) and "AVISO_ENTRA" in ses["alertas"]["criterios"],
       ses["alertas"]["criterios"])
    ok("historial: segundos por estado", ses.get("resumen_estados", {}).get("segundos_por_estado"), ses.get("resumen_estados"))
    ok("historial: BPM inválidos como null (sin inventar)", any(b[1] is None for b in ses["bpm"]))
    tb = [x[0] for x in ses["bpm"]]
    ok("historial: un BPM por panel (cada ~5 s); los campos completados NO se repiten como datos nuevos",
       tb and all(y - x >= 3.5 for x, y in zip(tb, tb[1:])) and abs(len(tb) - ses["duracion_s"] / 5) <= 6, f"{len(tb)} paneles en {ses['duracion_s']} s")
    dobles = [m for m in muestras if m[3].count("1") > 1]
    ok("nunca dos LED encendidos a la vez", not dobles, f"{len(muestras)} muestras revisadas")
    ok("fuera de MONITOREO los 4 LED siempre apagados", all(m[3] == "0000" for m in muestras if m[1] != "MONITOREO"))
    # ---- cierre abrupto de la aplicación durante un monitoreo y recuperación del programa
    esperar(lambda d: d.get("bpm"), 15)
    c, r = post("/api/sesion/iniciar", {"participante_id": pid})
    ok("segundo monitoreo iniciado (para el cierre abrupto)", c == 200, r)
    esperar(lambda d: d.get("es") == "NORMAL", 30)
    time.sleep(33)                                   # deja pasar un respaldo parcial (cada 30 s)
    proc.kill(); proc.wait(timeout=10)
    ok("cierre abrupto de la aplicación (proceso terminado a la fuerza)", proc.returncode != 0, f"código {proc.returncode}")
    proc = subprocess.Popen([sys.executable, APP, "--simulacion", "--datos", datos, "--duracion-prueba", "20",
                             "--http", str(puerto), "--no-navegador"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    d = esperar(lambda d: d.get("n"), 20)
    vistos = observar(4)
    ok("recuperación del programa: arranca en ESPERA con los 4 LED apagados y sin monitoreo activo",
       vistos and all(x.get("md") == "ESPERA" and x.get("leds") + str(x.get("lb")) == "0000" for x in vistos if x) and get("/api/sesion")["sesion"] is None)
    ses_l = get(f"/api/sesiones?pid={pid}")["sesiones"]
    inter = [x for x in ses_l if x.get("interrumpida")]
    ok("la sesión cortada se recupera del respaldo como 'interrumpida' (no se pierde ni se cierra sola)",
       len(ses_l) == 2 and len(inter) == 1, [(x["id"], x.get("interrumpida"), x.get("duracion_s")) for x in ses_l])
    ses_i = get(f"/api/sesiones/{pid}/{inter[0]['id']}")["sesion"] if inter else {}
    ok("la sesión interrumpida conserva sus estados y referencia", ses_i.get("estados") and ses_i.get("alertas", {}).get("ref_bpm") == round(ref, 1))
    sin_comp = [m for m in muestras if m[4] == -1]
    ok("VIVO compacto: casi todas las consultas ven la línea completa o completada (cmp 0/1)",
       len(sin_comp) <= 3 and all(t_corte <= m[0] <= t_corte_fin + 6 for m in sin_comp),
       f"{sum(m[4] in (0, 1) for m in muestras)} de {len(muestras)} consultas; sin completar solo tras el corte: {len(sin_comp)}")
    ok("VIVO compacto: en MONITOREO nunca falta el modo ni el estado en pantalla (salvo tras el corte)",
       all(m[1] is not None for m in muestras if m[4] != -1))
    ok("todo el recorrido: nunca dos LED encendidos", not [m for m in muestras if m[3].count("1") > 1], f"{len(muestras)} muestras")
    ok("todo el recorrido: fuera de MONITOREO los 4 LED apagados (estado seguro)", all(m[3] == "0000" for m in muestras if m[1] != "MONITOREO"))
    c, r = post("/api/apagar", {})
    proc.wait(timeout=15)
    ok("cierre seguro", proc.returncode == 0, f"código {proc.returncode}")
finally:
    if proc.poll() is None:
        proc.kill()
    salida = proc.stdout.read().decode("utf-8", "replace")
    if "Traceback" in salida:
        print(salida[-3000:])
print(f"RESULTADO: {sum(res)}/{len(res)} comprobaciones OK ({time.time() - t_ini:.0f} s)")
sys.exit(0 if all(res) else 1)
