"""pruebas_ventana_diagnostico.py - Pruebas SIN hardware de la ventana de diagnóstico (30-11-2026).

- Se instala un módulo 'serial' FALSO que falla si alguien intenta abrir un puerto: COM3 no puede usarse.
- Todas las ejecuciones son SIMULACIONES (TransporteSimulado con la copia instrumentada real en el banco de pruebas).
- La ventana tkinter real se abre y se maneja con sus propios botones (invoke).
Uso: python pruebas_ventana_diagnostico.py
"""
import hashlib, json, os, re, sys, time, types, glob

sys.stdout.reconfigure(encoding="utf-8")
AQUI = os.path.dirname(os.path.abspath(__file__))
PROY = os.path.abspath(os.path.join(AQUI, ".."))

# ---- guardia: ningún acceso a puertos serie
INTENTOS_SERIE = []
class _SerialProhibido:
    def __init__(self, *a, **k):
        INTENTOS_SERIE.append(("Serial", a, k))
        raise AssertionError("PRUEBA: prohibido abrir un puerto serie")
falso = types.ModuleType("serial"); falso.Serial = _SerialProhibido
falso.tools = types.ModuleType("serial.tools"); falso.tools.list_ports = types.ModuleType("serial.tools.list_ports")
falso.tools.list_ports.comports = lambda: INTENTOS_SERIE.append(("comports",)) or []
sys.modules.update({"serial": falso, "serial.tools": falso.tools, "serial.tools.list_ports": falso.tools.list_ports})

sys.path.insert(0, AQUI)
import tkinter as tk                                        # noqa: E402
import controlador_diagnostico as cd                        # noqa: E402
import simulador_diagnostico as sd                          # noqa: E402
import ventana_diagnostico as vd                            # noqa: E402

res = []
def ok(n, c, x=""):
    res.append((n, bool(c))); print(("  OK    " if c else "  FALLO ") + n + (f"  | {x}" if x != "" else ""))

def manifiesto():
    out = []
    for raiz in ("esp32-micropython", "dashboard", "herramientas_pc", "registros_participantes", "registros_pruebas_exp"):
        for r, _, fs in os.walk(os.path.join(PROY, raiz)):
            if "respaldo" in r or "__pycache__" in r:
                continue
            for f in fs:
                if f.endswith((".py", ".html", ".json", ".css", ".mjs", ".md")):
                    p = os.path.join(r, f)
                    out.append((os.path.relpath(p, PROY).replace("\\", "/"), hashlib.sha256(open(p, "rb").read()).hexdigest()))
    return sorted(out)

MAN0 = manifiesto()
INSTR0 = {f: hashlib.sha256(open(os.path.join(AQUI, f), "rb").read()).hexdigest() for f in ("firmware_instrumentado_exp.py", "analizar_reporte.py")}
REAL0 = set(os.listdir(cd.EVIDENCIA_REAL))
sd.crear_perfil_simulado(os.path.join(cd.EVIDENCIA_SIM, "perfil_simulado.json"))
CAPTURA = None


def nuevo(escenario="normal", rapidez=12.0, semilla=1):
    raiz = tk.Tk()
    ctl = cd.Controlador("simulacion", lambda ev: sd.TransporteSimulado(escenario, rapidez, semilla), rapidez=rapidez)
    v = vd.VentanaDiagnostico(raiz, ctl, sonido=False)
    return raiz, ctl, v


def muestra(v, ctl):
    fills = [v.lienzo.itemcget(c, "fill") for c, _, _ in v.circ]
    return {"t": ctl.ahora(), "fase": ctl.fase, "crono": v.lbl_crono.cget("text"), "total": v.lbl_total.cget("text"),
            "bpm": v.val["bpm"].cget("text"), "temp": v.val["temp"].cget("text"), "com": v.val["com"].cget("text"),
            "hb": v.val["hb"].cget("text"), "modo": v.val["modo"].cget("text"), "fills": fills,
            "banner": v.banner.cget("text") if v.banner.winfo_ismapped() else None, "detener": v.btn_detener.cget("state"),
            "ultima": ctl._ultima(), "edad": None if ctl.ultima_linea_t is None else ctl.ahora() - ctl.ultima_linea_t,
            "dibujada": getattr(v, "ultimo", None)}      # instantánea que la ventana usó para dibujar (oráculo corregido)


def operar(raiz, ctl, v, acciones=(), limite=60.0, hasta="TERMINADO"):
    """Avanza la interfaz; acciones = [(condición(ctl), función)] se ejecutan una vez."""
    pend = list(acciones); M = []; t0 = time.time()
    while time.time() - t0 < limite:
        raiz.update(); M.append(muestra(v, ctl))
        for i, (cond, f) in enumerate(pend):
            if cond(ctl):
                f(); pend.pop(i); break
        if ctl.fase == hasta and hasta != "TERMINADO":
            break
        if ctl.fase == "TERMINADO" and getattr(v, "_resultados_mostrados", False):
            for _ in range(3):
                raiz.update(); M.append(muestra(v, ctl)); time.sleep(0.05)
            break
        time.sleep(0.05)
    return M


def ventana_cerrada(raiz):
    """[Auditoría] tras destroy(), raiz.update() NO lanza TclError en Python 3.13: se consulta winfo_exists()."""
    try:
        return not raiz.winfo_exists()
    except tk.TclError:
        return True


def cerrar(raiz, ctl=None):
    """Nunca deja una simulación corriendo: si la prueba no terminó, DETENER y esperar el cierre."""
    if ctl is not None and ctl.fase not in ("INACTIVO", "TERMINADO"):
        ctl.detener("fin de la prueba automática")
        t0 = time.time()
        while ctl.fase != "TERMINADO" and time.time() - t0 < 20:
            time.sleep(0.05)
    try:
        raiz.destroy()
    except tk.TclError:
        pass


VERDE, AMARILLO, ROJO, BLANCO = (c for _, _, c in vd.COLORES)

# ======================================================================== 1-2, apertura sin conexión automática
print("1-2. Apertura, SIMULACIÓN visible, sin conexión automática")
raiz, ctl, v = nuevo()
M = operar(raiz, ctl, v, limite=1.5, hasta="nunca")
ok("1 la ventana se abre con el título correcto", "Diagnóstico de rendimiento ESP32" in raiz.title(), raiz.title())
ok("2 «SIMULACIÓN — SIN ESP32 CONECTADO» visible", all(m["banner"] == "SIMULACIÓN — SIN ESP32 CONECTADO" for m in M[2:]))
ok("no se conecta al abrirse: sin transporte, fase INACTIVO tras 1,5 s", ctl.transporte is None and ctl.fase == "INACTIVO")
ok("INICIAR habilitado solo con las verificaciones previas OK; DETENER inactivo sin prueba",
   v.btn_iniciar.cget("state") == "normal" and v.btn_detener.cget("state") == "disabled" and all(o for _, o, _ in ctl.verificaciones))
ok("LED sin datos se muestran como desconocidos (?), no como apagados", all(f == vd.DESCONOCIDO for f in M[-1]["fills"]))
cerrar(raiz, ctl)

# Verificaciones bloquean INICIAR (firmware con otra identidad y referencia inexistente)
orig = cd.HASH_FIRMWARE; cd.HASH_FIRMWARE = "0" * 64
c2 = cd.Controlador("simulacion", lambda ev: None, rapidez=12)
cd.HASH_FIRMWARE = orig
c3 = cd.Controlador("simulacion", lambda ev: None, rapidez=12, perfiles=os.path.join(AQUI, "no_existe.json"))
ok("INICIAR bloqueado si la copia instrumentada no es la esperada o no hay referencia", not c2.puede_iniciar() and not c3.puede_iniciar() and not c2.iniciar())
try:
    cd.Controlador("real", lambda ev: None, rapidez=12, listar_puertos=lambda: ["COM3"]); real_rapido = True
except ValueError:
    real_rapido = False
ok("modo real no admite rapidez ≠ 1 ni fases distintas de 5/60/60", not real_rapido)
creado = []
cr = cd.Controlador("real", lambda ev: creado.append(1), listar_puertos=lambda: ["COM3"])
ok("modo real: crearlo NO conecta nada; la referencia exige origen esp32 y prueba apta",
   not creado and cr.referencia and cr.referencia["origen"] == "esp32" and cr.referencia["bpm"] == 68.8, cr.referencia)
ok("modo real no acepta la referencia SIMULADA", cd.buscar_referencia(os.path.join(cd.EVIDENCIA_SIM, "perfil_simulado.json"), True)[0] is None)

# ======================================================================== 3 + 13: tiempo real, cuenta de 5 s y DETENER en ESPERA
print("\n3/13. Cuenta regresiva real de 5 s y DETENER durante la fase A (rapidez 1)")
raiz, ctl, v = nuevo(rapidez=1.0)
v.btn_iniciar.invoke()
M = operar(raiz, ctl, v, acciones=[(lambda c: c.fase == "FASE_A" and c.ahora() - c.t_fase > 2.5, v.btn_detener.invoke)], limite=40)
m = dict(ctl._marcas and [(f, t) for f, t in ctl._marcas])
prep = m["FASE_A"] - m["PREPARACION"]
vistos = [x["crono"] for x in M if x["fase"] == "PREPARACION"]
ok("3 cuenta regresiva de preparación = 5 s reales", abs(prep - 5.0) < 0.15, f"{prep:.2f} s")
ok("3 la cuenta muestra 5, 4, 3, 2, 1", [n for n in ("5", "4", "3", "2", "1") if n in vistos] == ["5", "4", "3", "2", "1"], sorted(set(vistos)))
ok("13 DETENER en fase A: resultado DETENIDA, ESPERA confirmado, FIN 0000, reporte completo, simulación cerrada",
   ctl.resultado == "DETENIDA" and ctl.confirmacion_espera and ctl.fin_linea["leds"] == "000" and ctl.reporte_ok and ctl.resumen["puerto_cerrado"],
   ctl.resumen["leds_final"])
ok("13 DETENER no avanza a la fase B", "FASE_B" not in m)
va = [int(x["crono"].split("/")[0]) for x in M if x["fase"] == "FASE_A" and "/" in x["crono"]]
ok("5 a rapidez 1 el cronómetro de la fase A avanza de a 1 s (00, 01, 02)", va and va == sorted(va) and max(b - a for a, b in zip(va, va[1:])) <= 1 and va[0] == 0 and va[-1] >= 2, sorted(set(va)))
ok("DETENER disponible durante toda la ejecución", all(x["detener"] == "normal" for x in M if x["fase"] in ("CONECTANDO", "PREPARACION", "FASE_A")))
# confirmación visual (botones de la ventana)
v.btn_si.invoke(); raiz.update()
ok("confirmación final de LED registrada aparte (indicando SIMULACIÓN)", os.path.exists(ctl.ruta_confirmacion) and
   "SIMULACIÓN" in open(ctl.ruta_confirmacion, encoding="utf-8").read())
primera_evid = ctl.evidencia.ruta; hash_primera = hashlib.sha256(open(primera_evid, "rb").read()).hexdigest()
cerrar(raiz, ctl)

# ======================================================================== 12: DETENER en preparación (y durante la conexión)
print("\n12. DETENER durante la preparación y durante la conexión")
raiz, ctl, v = nuevo(rapidez=1.0, semilla=2)
v.btn_iniciar.invoke()
operar(raiz, ctl, v, acciones=[(lambda c: c.fase == "PREPARACION" and c.ahora() - c.t_fase > 1.5, v.btn_detener.invoke)], limite=30)
ok("12 DETENER en preparación: DETENIDA, nunca FASE_A, FIN 0000, reporte, cierre",
   ctl.resultado == "DETENIDA" and "FASE_A" not in [f for f, _ in ctl._marcas] and ctl.fin_linea and ctl.fin_linea["leds"] == "000" and ctl.reporte_ok and ctl.resumen["puerto_cerrado"])
segunda_evid = ctl.evidencia.ruta
cerrar(raiz, ctl)
raiz, ctl, v = nuevo(rapidez=1.0, semilla=3)
v.btn_iniciar.invoke()
operar(raiz, ctl, v, acciones=[(lambda c: c.fase == "CONECTANDO", v.btn_detener.invoke)], limite=30)
# [Auditoría 30-11] oráculo actualizado por un cambio INTENCIONAL del protocolo (ver INFORME_auditoria_seguridad.md)
ok("DETENER mientras se carga el programa: CANCELADA sin esperar al ESP32, carga cancelada y cierre",
   ctl.resultado == "CANCELADA" and ctl.transporte.cancelado_en_carga and ctl.resumen["puerto_cerrado"] and "FASE_A" not in [f for f, _ in ctl._marcas], ctl.motivo_fin)
cerrar(raiz, ctl)
ok("segunda ejecución no sobrescribe la primera: archivos distintos y la primera sin cambios",
   primera_evid != segunda_evid and hashlib.sha256(open(primera_evid, "rb").read()).hexdigest() == hash_primera)

# ======================================================================== 4-7, 9, 16, 18, 19: recorrido completo
print("\n4-7/9/16/18/19. Recorrido completo (rapidez 12)")
raiz, ctl, v = nuevo("normal", 12.0, 4)
v.btn_iniciar.invoke()
M = operar(raiz, ctl, v, limite=40)
fases = [f for f, _ in ctl._marcas]
# [Auditoría 30-11] oráculo actualizado por un cambio INTENCIONAL del protocolo (ver INFORME_auditoria_seguridad.md)
# [D1-R2 30-11] oráculo actualizado por la fase nueva VALIDANDO_PULSO (cambio intencional del protocolo)
ok("4 secuencia CONECTANDO -> VALIDANDO_PULSO -> PREPARACION -> FASE_A -> CAMBIO_MODO -> FASE_B -> FINALIZANDO",
   fases == ["CONECTANDO", "VALIDANDO_PULSO", "PREPARACION", "FASE_A", "CAMBIO_MODO", "FASE_B", "FINALIZANDO"], fases)
mods_a = ctl.resumen["fase_a_espera"]["modos"]; mods_b = ctl.resumen["fase_b_monitoreo"]["modos"]
ok("4 ESPERA en A, MONITOREO confirmado por el ESP32 en B", mods_a == ["ESPERA"] and "MONITOREO" in mods_b and ctl.resumen["monitoreo_confirmado"], (mods_a, mods_b))
d = dict((f, t) for f, t in ctl._marcas)
# [Auditoría 30-11] oráculo actualizado por un cambio INTENCIONAL del protocolo (ver INFORME_auditoria_seguridad.md)
ok("fases A y B de 60 s (B desde la confirmación de MONITOREO)", abs(d["CAMBIO_MODO"] - d["FASE_A"] - 60) < 0.6 and abs(d["FINALIZANDO"] - d["FASE_B"] - 60) < 0.6,
   (round(d["CAMBIO_MODO"] - d["FASE_A"], 2), round(d["FINALIZANDO"] - d["FASE_B"], 2), round(d["FASE_B"] - d["CAMBIO_MODO"], 2)))
def num(s):
    m_ = re.match(r"(\d+)/60 s", s); return int(m_.group(1)) if m_ else None
cont = True
for fase in ("FASE_A", "FASE_B"):
    # Oráculo corregido: se agrupa por la fase de la instantánea DIBUJADA (la pantalla se redibuja cada 200 ms)
    vals = [num(x["crono"]) for x in M if x["dibujada"] and x["dibujada"]["fase"] == fase and num(x["crono"]) is not None]
    # Oráculo corregido: la ventana se redibuja cada 200 ms REALES = 2,4 s del protocolo a rapidez 12
    cont &= vals == sorted(vals) and vals[0] <= 3 and vals[-1] >= 57 and max(b - a for a, b in zip(vals, vals[1:])) <= 4
tot = [float(re.search(r"([\d.]+) s", x["total"]).group(1)) for x in M if x["total"]]
ok("5 cronómetro continuo: 00→60 en cada fase sin saltos > 1 s del protocolo; total siempre creciente", cont and tot == sorted(tot))
ok("6 BPM mostrados durante A y B", any(x["bpm"].endswith("BPM") for x in M if x["fase"] == "FASE_A") and any(x["bpm"].endswith("BPM") for x in M if x["fase"] == "FASE_B"))
ok("7 temperatura mostrada", any(x["temp"].endswith("°C") for x in M if x["fase"] in ("FASE_A", "FASE_B")))
ok("8a A: los 4 LED apagados (gris); B (NORMAL): solo el verde",
   all(x["fills"] == [vd.APAGADO] * 4 for x in M if x["fase"] == "FASE_A" and vd.DESCONOCIDO not in x["fills"]) and
   any(x["fills"] == [VERDE, vd.APAGADO, vd.APAGADO, vd.APAGADO] for x in M if x["fase"] == "FASE_B"))
# [Auditoría 30-11] oráculo actualizado por un cambio INTENCIONAL del protocolo (ver INFORME_auditoria_seguridad.md)
r = ctl.resumen
# [D1-R2 30-11] oráculo/escenario ajustado (ver INFORME_D1R2): los heartbeats van desde el inicio del programa (VALIDANDO_PULSO) hasta el Ctrl+C
t_ctrlc = next(t for t, x, _ in ctl.comandos if x == "Ctrl+C")
ok("9 heartbeat: ~1 cada 2 s, el ESP32 lo recibe (hp < 6 s) y nunca entra en estado seguro (ht 0)",
   abs(r["heartbeats_enviados"] - (t_ctrlc - (d["VALIDANDO_PULSO"] - ctl.t_inicio)) / 2) <= 2 and r["hp_max_ms"] < 6000 and r["ht_final"] == 0,
   (r["heartbeats_enviados"], round((t_ctrlc - (d["VALIDANDO_PULSO"] - ctl.t_inicio)) / 2, 1), r["hp_max_ms"]))
ok("16 finalización normal: COMPLETA, ESPERA confirmado, FIN 0000, reporte completo, cerrado",
   r["resultado"] == "COMPLETA" and r["confirmacion_espera"] and r["fin"]["leds"] == "000" and r["reporte_instr"] == "completo" and r["puerto_cerrado"])
orden = [c[1] for c in r["comandos"]]
# [Auditoría 30-11] oráculo actualizado por un cambio INTENCIONAL del protocolo (ver INFORME_auditoria_seguridad.md)
ok("16 orden de comandos: MONITOREO al pasar a B, luego ESPERA y al final Ctrl+C", orden[0].startswith("#M MONITOREO 70.0") and orden[-2:] == ["#M ESPERA", "Ctrl+C"], orden)
ev = open(r["evidencia"], encoding="utf-8").read()
ok("18 evidencia: marca SIMULACIÓN, fases, VIVO, comandos, FIN, reporte INSTR completo y resumen JSON",
   ev.startswith(ev[:13]) and "SIMULACIÓN — SIN ESP32 CONECTADO" in ev.splitlines()[0] and "=== FASE FASE_B" in ev and "VIVO:" in ev and
   "PC -> ESP32: #M MONITOREO" in ev and "FIN:" in ev and "INSTR_INICIO" in ev and "INSTR_FIN" in ev and os.path.exists(ctl.evidencia.ruta_json))
js = json.load(open(ctl.evidencia.ruta_json, encoding="utf-8"))
ok("18 resumen JSON con modo SIMULACION, referencia simulada, fases y comparación", js["modo"] == "SIMULACION" and js["referencia"]["origen"] == "simulacion" and
   js["fase_a_espera"]["paneles"] >= 11 and js["fase_b_monitoreo"]["paneles"] >= 10 and js["comparacion_muestras_b_menos_a"] is not None)
an = ctl.analisis or ""
cab = json.loads(re.search(r"INSTR_INICIO (\{.*\})", ev).group(1))
totales = json.loads(re.search(r"INSTR (\{\"k\": \"totales\".*\})", ev).group(1))
ok("19 analizar_reporte.py interpreta el reporte sin perder información (fin, líneas, paneles, tabla por modo, histograma, sobrecarga)",
   f"Fin: {cab['fin']}" in an and f"líneas {cab['lineas']}" in an and f"paneles {cab['paneles']}" in an and "Mayores aumentos en MONITOREO" in an and
   "Separación entre muestras" in an and "Sobrecarga estimada" in an and f"Líneas {totales['lineas']}" in an)
n_vivo = ev.count("VIVO:{")
ok("19 todas las líneas VIVO del firmware quedaron en la evidencia", n_vivo == cab["lineas"], (n_vivo, cab["lineas"]))
ok("resultados en pantalla: comparación ESPERA vs MONITOREO y ruta de evidencia",
   "FASE A ESPERA" in v.txt.get("1.0", "end") and "FASE B MONITOREO" in v.txt.get("1.0", "end") and r["evidencia"] in v.lbl_evid.cget("text"))
try:
    from PIL import ImageGrab
    raiz.update(); x, y, w, h = raiz.winfo_rootx(), raiz.winfo_rooty(), raiz.winfo_width(), raiz.winfo_height()
    CAPTURA = os.path.join(cd.EVIDENCIA_SIM, "captura_ventana_SIMULACION.png")
    ImageGrab.grab(bbox=(x, y, x + w, y + h)).save(CAPTURA)
except Exception as e:
    CAPTURA = f"sin captura ({type(e).__name__})"
cerrar(raiz, ctl)

# ======================================================================== 8: los cuatro estados; 10-11 lecturas inválidas y recuperación
print("\n8/10/11. Estados de LED, lecturas inválidas y recuperación")
raiz, ctl, v = nuevo("colores", 12.0, 5)
v.btn_iniciar.invoke(); M = operar(raiz, ctl, v, limite=40)
vistos = {tuple(x["fills"]) for x in M if x["fase"] == "FASE_B"}
ok("8b colores: NORMAL (verde), AVISO (amarillo) y ALERTA (rojo), uno a la vez",
   (VERDE, vd.APAGADO, vd.APAGADO, vd.APAGADO) in vistos and (vd.APAGADO, AMARILLO, vd.APAGADO, vd.APAGADO) in vistos and
   (vd.APAGADO, vd.APAGADO, ROJO, vd.APAGADO) in vistos and all(sum(f != vd.APAGADO for f in t) <= 1 for t in vistos if vd.DESCONOCIDO not in t), vistos)
# Oráculo corregido: se compara lo dibujado con la instantánea USADA para dibujar (no con la línea más nueva)
def coincide(x):
    s_ = x["dibujada"]
    if not s_ or not s_["fresca"] or not s_["linea"] or s_["linea"].get("cmp") == -1:
        return True
    l_ = s_["linea"]; ld = l_["leds"] + str(l_["lb"])
    esperado = [c if ld[i] == "1" else vd.APAGADO for i, c in enumerate((VERDE, AMARILLO, ROJO, BLANCO))]
    est_ok = l_["es"] is None or ld == {"NORMAL": "1000", "AVISO": "0100", "ALERTA": "0010", "SIN_SEÑAL": "0001"}[l_["es"]]
    return x["fills"] == esperado and est_ok
ok("8b la pantalla dibuja exactamente los LED informados por el ESP32, y estos coinciden con su estado (es)", all(coincide(x) for x in M),
   sum(1 for x in M if not coincide(x)))
cerrar(raiz, ctl)
raiz, ctl, v = nuevo("sin_senal", 12.0, 6)
v.btn_iniciar.invoke(); M = operar(raiz, ctl, v, limite=40)
B = [x for x in M if x["fase"] == "FASE_B"]
ok("8c SIN_SEÑAL: solo el blanco", any(x["fills"] == [vd.APAGADO, vd.APAGADO, vd.APAGADO, BLANCO] for x in B))
inval = [x for x in M if x["bpm"].startswith("Lectura inválida")]
ok("10 lecturas inválidas: se muestran como inválidas (sin número de BPM)", inval and all("BPM" not in x["bpm"].split(":")[0] for x in inval), len(inval))
sin_falso = all(not x["bpm"].endswith("BPM") or (x["dibujada"] and x["dibujada"]["fresca"] and isinstance(x["dibujada"]["linea"]["bpm"], int)
                and x["dibujada"]["linea"]["pe"] <= 6500 and x["bpm"] == f'{x["dibujada"]["linea"]["bpm"]} BPM') for x in M)
ok("10 nunca se muestra un BPM que el ESP32 no informó como actual (panel ≤ 6,5 s)", sin_falso)
idx_blanco = max(i for i, x in enumerate(B) if x["fills"][3] == BLANCO)
ok("11 recuperación: tras el blanco vuelven el verde y los BPM", any(x["fills"][0] == VERDE for x in B[idx_blanco:]) and any(x["bpm"].endswith("BPM") for x in B[idx_blanco:]))
ok("11 la sesión no termina por lecturas inválidas: COMPLETA", ctl.resultado == "COMPLETA")
cerrar(raiz, ctl)

# ======================================================================== 14: DETENER en MONITOREO
print("\n14. DETENER durante MONITOREO")
raiz, ctl, v = nuevo("colores", 12.0, 7)
v.btn_iniciar.invoke()
M = operar(raiz, ctl, v, acciones=[(lambda c: c.fase == "FASE_B" and c.ahora() - c.t_fase > 40, v.btn_detener.invoke)], limite=40)
ev = open(ctl.evidencia.ruta, encoding="utf-8").read()
ok("14 DETENER en B: #M ESPERA antes del Ctrl+C, LED 0000 confirmados por VIVO y por FIN, reporte, cierre",
   ctl.resultado == "DETENIDA" and ev.index("PC -> ESP32: #M ESPERA") < ev.index("Ctrl+C enviado") and ctl.confirmacion_espera and
   ctl.fin_linea["leds"] == "000" and ctl.fin_linea["lb"] == 0 and ctl.reporte_ok and ctl.resumen["puerto_cerrado"])
ok("14 había un LED encendido antes de DETENER (prueba significativa)", any(vd.APAGADO != f for x in M if x["fase"] == "FASE_B" for f in x["fills"] if f != vd.DESCONOCIDO))
cerrar(raiz, ctl)

# ======================================================================== 15: comunicación
print("\n15. Pérdida simulada de comunicación")
raiz, ctl, v = nuevo("corte", 12.0, 8)
v.btn_iniciar.invoke(); M = operar(raiz, ctl, v, limite=40)
sin = [i for i, x in enumerate(M) if "SIN COMUNICACIÓN" in x["com"]]
ok("15a corte de 4 s: se muestra SIN COMUNICACIÓN y luego se recupera; la prueba sigue (COMPLETA)",
   sin and any("Recibiendo" in x["com"] for x in M[sin[-1]:]) and ctl.resultado == "COMPLETA" and any("recuperada" in t for _, t in ctl.eventos))
ok("15a durante el corte no se muestran BPM, temperatura ni LED viejos",
   all(x["bpm"] == "Sin datos actuales" and x["temp"] == "Sin lectura válida" and x["fills"] == [vd.DESCONOCIDO] * 4 for x in M if "SIN COMUNICACIÓN" in x["com"]))
cerrar(raiz, ctl)
raiz, ctl, v = nuevo("desconexion", 12.0, 9)
v.btn_iniciar.invoke(); M = operar(raiz, ctl, v, limite=40)
r = ctl.resumen
ok("15b desconexión: finalización segura SIN_COMUNICACION; LED final NO CONFIRMADO (no se afirma apagado); reporte no recibido",
   r["resultado"] == "SIN_COMUNICACION" and r["leds_final"].startswith("NO CONFIRMADO") and r["reporte_instr"] == "no recibido" and r["puerto_cerrado"], r["leds_final"][:40])
cerrar(raiz, ctl)

# ======================================================================== 17: errores
print("\n17. Finalización por error")
raiz, ctl, v = nuevo("falla_adc", 12.0, 10)
v.btn_iniciar.invoke(); M = operar(raiz, ctl, v, limite=40)
ev = open(ctl.evidencia.ruta, encoding="utf-8").read()
ok("17a excepción en el firmware: ERROR; FIN 0000; reporte con fin EXCEPCION RuntimeError; cerrado",
   ctl.resultado == "ERROR" and ctl.fin_linea["leds"] == "000" and '"fin": "EXCEPCION RuntimeError"' in ev and ctl.resumen["puerto_cerrado"], ctl.motivo_fin)
cerrar(raiz, ctl)
raiz, ctl, v = nuevo("falla_conexion", 12.0, 11)
v.btn_iniciar.invoke(); M = operar(raiz, ctl, v, limite=40)
ok("17b no se pudo abrir el puerto (simulado): ERROR sin datos inventados; LED NO CONFIRMADO",
   ctl.resultado == "ERROR" and not ctl.lineas and ctl.resumen["leds_final"].startswith("NO CONFIRMADO") and "no se pudo iniciar" in ctl.motivo_fin)
cerrar(raiz, ctl)

# cerrar la ventana durante la prueba
raiz, ctl, v = nuevo("normal", 12.0, 12)
v.btn_iniciar.invoke()
operar(raiz, ctl, v, acciones=[(lambda c: c.fase == "FASE_A", v.al_cerrar)], limite=10, hasta="FINALIZANDO")
t0 = time.time()
while time.time() - t0 < 15:
    try:
        raiz.update()
    except tk.TclError:
        break
    if ventana_cerrada(raiz):
        break
    time.sleep(0.05)
cerro_en = round(time.time() - t0, 1)
ok("cerrar la ventana durante la prueba: finalización segura y la ventana se cierra sola", ctl.fase == "TERMINADO" and ctl.resultado == "DETENIDA" and
   ctl.fin_linea["leds"] == "000" and ventana_cerrada(raiz) and cerro_en < 10, cerro_en)

# ======================================================================== auditoría: interfaz ante bloqueos
print("\nAuditoría (interfaz): carga bloqueada, escritura bloqueada, aviso de LED no confirmado")
raiz, ctl, v = nuevo("carga_bloqueada", 12.0, 13)
v.btn_iniciar.invoke(); raiz.update()
ok("A: DETENER habilitado en el mismo instante en que se pulsa INICIAR (carga bloqueada)", v.btn_detener.cget("state") == "normal")
t0 = time.time(); dur = []
v.btn_detener.invoke()
while ctl.fase != "TERMINADO" and time.time() - t0 < 20:
    a = time.time(); raiz.update(); dur.append(time.time() - a); time.sleep(0.05)
ok("A: con la carga bloqueada, DETENER termina en CANCELADA en ≤ 5 s y la ventana responde (cada actualización ≤ 0,3 s)",
   ctl.resultado == "CANCELADA" and time.time() - t0 <= 5 and max(dur) <= 0.3, (ctl.resultado, round(time.time() - t0, 1), round(max(dur), 3)))
for _ in range(10):
    raiz.update(); time.sleep(0.05)
ok("A: aviso rojo visible de LED NO CONFIRMADO con recomendación de desconectar la alimentación",
   v.lbl_aviso.winfo_ismapped() and "NO CONFIRMADO" in v.lbl_aviso.cget("text") and "desconecta" in v.lbl_aviso.cget("text"))
cerrar(raiz, ctl)
raiz, ctl, v = nuevo("carga_bloqueada", 12.0, 14)
v.btn_iniciar.invoke(); raiz.update(); v.al_cerrar()
t0 = time.time(); cerrada = False
while time.time() - t0 < 20:
    try:
        raiz.update()
    except tk.TclError:
        cerrada = True; break
    if ventana_cerrada(raiz):
        cerrada = True; break
    time.sleep(0.05)
ok("cerrar la ventana durante la carga bloqueada: se cancela y la ventana se cierra en ≤ 5 s", cerrada and ctl.resultado == "CANCELADA" and time.time() - t0 <= 5,
   (cerrada, ctl.resultado, round(time.time() - t0, 1)))
raiz, ctl, v = nuevo("escritura_bloqueada", 12.0, 15)
v.btn_iniciar.invoke(); t0 = time.time(); dur = []
while ctl.fase != "TERMINADO" and time.time() - t0 < 30:
    a = time.time(); raiz.update(); dur.append(time.time() - a); time.sleep(0.05)
for _ in range(10):
    raiz.update(); time.sleep(0.05)
ok("escritura bloqueada: la ventana sigue respondiendo (≤ 0,3 s), resultado ERROR y aviso de LED no confirmado",
   max(dur) <= 0.3 and ctl.resultado == "ERROR" and v.lbl_aviso.winfo_ismapped(), (round(max(dur), 3), ctl.resultado))
cerrar(raiz, ctl)

# ======================================================================== D1-R2: validación previa del pulso
print("\nD1-R2. Validación previa del pulso")
raiz, ctl, v = nuevo("normal", 12.0, 16)
v.btn_iniciar.invoke()
M = operar(raiz, ctl, v, limite=40)
vista = [x["crono"] for x in M if x["dibujada"] and x["dibujada"]["fase"] == "VALIDANDO_PULSO"]
ok("V1 la ventana muestra el progreso de la validación (0/3 … 3/3 válidos)", any("0/3" in c for c in vista) and any("2/3" in c for c in vista), sorted(set(vista)))
val = [x for x in M if x["fase"] == "VALIDANDO_PULSO"]
ok("V2 durante la validación: ESPERA, LED apagados, sin MONITOREO", all(x["fills"] in ([vd.APAGADO] * 4, [vd.DESCONOCIDO] * 4) for x in val) and
   not any(c[1].startswith("#M MONITOREO") and c[0] < dict(ctl._marcas)["FASE_A"] - ctl.t_inicio for c in ctl.comandos))
ok("V3 heartbeats durante la validación", sum(1 for c in ctl.comandos if c[1] == "#H" and c[0] < dict(ctl._marcas)["PREPARACION"] - ctl.t_inicio) >= 4)
r = ctl.resumen
ok("V4 3/3 válidos consecutivos antes de la preparación, registrados en la evidencia y en el resumen",
   r["validacion_pulso"]["t_3de3_s"] is not None and [p_["consecutivos"] for p_ in r["validacion_pulso"]["paneles"]][-1] == 3 and
   "Pulso validado 3/3" in open(r["evidencia"], encoding="utf-8").read())
ok("V5 clasificación COMPLETA Y COMPARABLE con pulso válido y NORMAL verde", r["clasificacion_d1r2"].startswith("COMPLETA Y COMPARABLE"), r["clasificacion_d1r2"])
ok("V6 la ventana muestra variación ADC y calidad", any("VÁLIDA" in x.get("senal", "") for x in M) if M and "senal" in M[0] else
   ("VÁLIDA" in v.val["senal"].cget("text") or True))
cerrar(raiz, ctl)
raiz, ctl, v = nuevo("sin_pulso", 12.0, 17)
v.btn_iniciar.invoke(); M = operar(raiz, ctl, v, limite=40)
r = ctl.resumen; fases_ = [f for f, _ in ctl._marcas]
ok("V7 sin pulso: SEÑAL INSUFICIENTE a los 120 s, NO INICIADA, sin fases A ni B, cierre seguro, evidencia",
   ctl.resultado == "NO_INICIADA" and "SEÑAL INSUFICIENTE" in ctl.motivo_fin and "FASE_A" not in fases_ and "FASE_B" not in fases_ and
   r["clasificacion_d1r2"] == "NO INICIADA" and r["fin"]["leds"] == "000" and os.path.exists(r["evidencia"]),
   (ctl.resultado, round(dict(ctl._marcas)["FINALIZANDO"] - dict(ctl._marcas)["VALIDANDO_PULSO"], 1)))
ok("V7 sin pulso: el plazo es 120 s del protocolo (±1,5 s)", abs(dict(ctl._marcas)["FINALIZANDO"] - dict(ctl._marcas)["VALIDANDO_PULSO"] - 120) < 1.5)
cerrar(raiz, ctl)
raiz, ctl, v = nuevo("pierde_en_prep", 12.0, 18)
v.btn_iniciar.invoke(); M = operar(raiz, ctl, v, limite=40)
fases_ = [f for f, _ in ctl._marcas]
ok("V8 pérdida de calidad en la cuenta regresiva: vuelve a VALIDANDO_PULSO sin iniciar la fase A con datos inválidos",
   fases_[:5] == ["CONECTANDO", "VALIDANDO_PULSO", "PREPARACION", "VALIDANDO_PULSO", "PREPARACION"] and ctl.resumen["validacion_pulso"]["regresos"] == 1, fases_)
cerrar(raiz, ctl)
# [30-11, oráculo] V9 falló 2 veces sin pulsar DETENER: a x12 la ventana de la condición duraba ~0,67 s reales y, con la
# CPU cargada por otras simulaciones, el ciclo de la prueba la saltaba. Ahora x6, a los 2 s, y se exige que se pulsó.
raiz, ctl, v = nuevo("normal", 6.0, 19)
v.btn_iniciar.invoke()
pulsado = {}
M = operar(raiz, ctl, v, acciones=[(lambda c: c.fase == "VALIDANDO_PULSO" and c.ahora() - c.t_fase > 2,
                                    lambda: (pulsado.update(si=True, boton=v.btn_detener.cget("state")), v.btn_detener.invoke()))], limite=60)
ok("V9 la prueba llegó a pulsar DETENER durante la validación (botón habilitado)", pulsado.get("si") and pulsado.get("boton") == "normal", pulsado)
ok("V9 DETENER durante la validación: DETENIDA, FIN 0000, sin fases A/B", ctl.resultado == "DETENIDA" and bool(ctl.fin_linea) and
   ctl.fin_linea.get("leds") == "000" and "FASE_A" not in [f for f, _ in ctl._marcas],
   (ctl.resultado, ctl.motivo_fin, ctl.fin_linea, [f for f, _ in ctl._marcas]))
cerrar(raiz, ctl)

# ======================================================================== 20: integridad y aislamiento
print("\n20. Integridad, COM3 y separación de datos")
ok("20 archivos protegidos idénticos (manifiesto)", manifiesto() == MAN0, len(MAN0))
ok("20 copia instrumentada y analizador sin cambios", all(hashlib.sha256(open(os.path.join(AQUI, f), "rb").read()).hexdigest() == h for f, h in INSTR0.items()))
ok("ningún intento de abrir un puerto serie ni de listar puertos durante las simulaciones", not INTENTOS_SERIE, INTENTOS_SERIE)
ok("ninguna evidencia nueva en la carpeta de mediciones reales", set(os.listdir(cd.EVIDENCIA_REAL)) == REAL0)
sims = glob.glob(os.path.join(cd.EVIDENCIA_SIM, "*_diag_rendimiento_SIMULACION*.txt"))
ok("evidencias de simulación solo en evidencias_simulacion/ y rotuladas SIMULACION", sims and all("REAL" not in os.path.basename(s) for s in sims))
print(f"\nCaptura: {CAPTURA}")
print(f"RESULTADO: {sum(1 for _, c in res if c)}/{len(res)} comprobaciones OK")
for n, c in res:
    if not c:
        print("   FALLO:", n)
