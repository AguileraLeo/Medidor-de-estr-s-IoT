"""auditoria_seguridad.py - Auditoría de seguridad de la ventana de diagnóstico (30-11-2026). SOLO SIMULACIÓN.

Cada escenario se ejecuta con un plazo máximo real; si el controlador no termina, se registra BLOQUEO y se libera la
simulación. Se mide además que la consulta de estado (lo que usa la ventana) y DETENER respondan en ≤ 0,5 s.
Un módulo 'serial' falso impide abrir puertos. Evidencia: evidencias_simulacion/auditoria_*_SIMULACION.txt.
Uso: python auditoria_seguridad.py
"""
import datetime, glob, hashlib, json, os, sys, threading, time, types

sys.stdout.reconfigure(encoding="utf-8")
AQUI = os.path.dirname(os.path.abspath(__file__))
INTENTOS_SERIE = []
class _Prohibido:
    def __init__(self, *a, **k):
        INTENTOS_SERIE.append("Serial"); raise AssertionError("prohibido abrir puertos")
falso = types.ModuleType("serial"); falso.Serial = _Prohibido
falso.tools = types.ModuleType("serial.tools"); falso.tools.list_ports = types.ModuleType("serial.tools.list_ports")
falso.tools.list_ports.comports = lambda: INTENTOS_SERIE.append("comports") or []
sys.modules.update({"serial": falso, "serial.tools": falso.tools, "serial.tools.list_ports": falso.tools.list_ports})
sys.path.insert(0, AQUI)
import controlador_diagnostico as cd     # noqa: E402
import simulador_diagnostico as sd       # noqa: E402

sd.crear_perfil_simulado(os.path.join(cd.EVIDENCIA_SIM, "perfil_simulado.json"))
REG = open(os.path.join(cd.EVIDENCIA_SIM, datetime.datetime.now().strftime("auditoria_%Y-%m-%d_%H%M%S_SIMULACION.txt")), "x", encoding="utf-8")
REG.write("### AUDITORÍA DE SEGURIDAD — SIMULACIÓN — SIN ESP32 CONECTADO. Ningún dato es una medición física. ###\n")
res = []


def ok(n, c, x=""):
    res.append((n, bool(c)))
    print(("  OK    " if c else "  FALLO ") + n + (f"  | {x}" if x != "" else ""))
    REG.write(("  OK    " if c else "  FALLO ") + n + (f"  | {x}" if x != "" else "") + "\n"); REG.flush()


def con_plazo(f, plazo=0.5):
    """Ejecuta f en otro hilo; devuelve (terminó_a_tiempo, segundos, resultado)."""
    r = {}
    def h():
        r["v"] = f()
    t0 = time.time(); th = threading.Thread(target=h, daemon=True); th.start(); th.join(plazo)
    return (not th.is_alive()), time.time() - t0, r.get("v")


def correr(nombre, escenario, rapidez=12.0, acciones=(), limite=60.0, iniciar=True, preparar=None, condicion="", accion_txt=""):
    """acciones: [(condición(ctl), etiqueta, función(ctl))]. Devuelve un dict con todo lo observado."""
    tr_ref = {}
    def fab(ev):
        tr_ref["t"] = sd.TransporteSimulado(escenario, rapidez, 7)
        return tr_ref["t"]
    ctl = cd.Controlador("simulacion", fab, rapidez=rapidez)
    if preparar:
        preparar(ctl)
    o = {"ctl": ctl, "lento_inst": 0, "max_inst": 0.0, "acciones": [], "bloqueo": False, "t_accion": None}
    if iniciar:
        ctl.iniciar()
    pend = list(acciones); t0 = time.time()
    while time.time() - t0 < limite:
        a_tiempo, dt, _ = con_plazo(ctl.instantanea, 0.5)
        o["max_inst"] = max(o["max_inst"], dt)
        if not a_tiempo:
            o["lento_inst"] += 1
        for i, (cond, etiqueta, f) in enumerate(pend):
            if cond(ctl):
                a, dt2, v = con_plazo(lambda: f(ctl), 0.5)
                o["acciones"].append((etiqueta, a, round(dt2, 3), v)); o["t_accion"] = o["t_accion"] or time.time()
                pend.pop(i); break
        if ctl.fase == "TERMINADO":
            break
        time.sleep(0.05)
    o["segundos"] = round(time.time() - t0, 1)
    o["seg_desde_accion"] = round(time.time() - o["t_accion"], 1) if o["t_accion"] else None
    if ctl.fase != "TERMINADO":
        o["bloqueo"] = True
        t = tr_ref.get("t")
        if t:
            t._matar.set()                         # libera la simulación para poder seguir con la auditoría
    o["tr"] = tr_ref.get("t")
    r = ctl.resumen or {}
    ev_txt = open(ctl.evidencia.ruta, encoding="utf-8").read() if ctl.evidencia and os.path.exists(ctl.evidencia.ruta) else ""
    o["ev"] = ev_txt
    REG.write(f"\n=== {nombre} ===\nCondición simulada: {condicion or escenario}\nAcción: {accion_txt or [a[0] for a in o['acciones']]}\n"
              f"Respuesta (acciones: etiqueta, a tiempo, s): {[(a[0], a[1], a[2]) for a in o['acciones']]}\n"
              f"Tiempo hasta TERMINADO: {o['segundos']} s reales (desde la acción: {o['seg_desde_accion']} s) | rapidez {rapidez}\n"
              f"Consulta de estado: máx {o['max_inst']:.3f} s, {o['lento_inst']} veces > 0,5 s\n"
              f"Estado final: fase {ctl.fase} | resultado {getattr(ctl, 'resultado', None)} | motivo {getattr(ctl, 'motivo_fin', None)}\n"
              f"LED conocidos: {r.get('leds_final')}\nReporte INSTR: {r.get('reporte_instr')} | puerto/transporte cerrado: {r.get('puerto_cerrado')}\n"
              f"Integridad: evidencia {ctl.evidencia.ruta if ctl.evidencia else None} ({ev_txt.count('VIVO:')} líneas VIVO)\n"
              f"Errores/advertencias: {r.get('advertencias')}\nBLOQUEO: {o['bloqueo']}\n")
    REG.flush()
    return o


def fase_es(f):
    return lambda c: c.fase == f
def tras(f, s):
    return lambda c: c.fase == f and c.ahora() - c.t_fase > s
DET = lambda c: c.detener()
r_ = lambda o: (o["ctl"].resumen or {})
EVID0 = set(glob.glob(os.path.join(cd.EVIDENCIA_SIM, "*_diag_rendimiento_SIMULACION*.txt")))
inicios = [0]


def comunes(nombre, o, limite_s):
    ok(f"[{nombre}] sin bloqueo: TERMINADO en {o['segundos']} s (≤ {limite_s} s reales)", not o["bloqueo"] and o["segundos"] <= limite_s)
    ok(f"[{nombre}] interfaz responsiva: consulta de estado siempre ≤ 0,5 s", o["lento_inst"] == 0, f"máx {o['max_inst']:.3f} s")
    ok(f"[{nombre}] DETENER / acciones responden ≤ 0,5 s", all(a[1] for a in o["acciones"]), o["acciones"])
    ok(f"[{nombre}] transporte e hilos liberados", o["tr"] is None or (not (o["tr"].hilo and o["tr"].hilo.is_alive())))
    inicios[0] += 1


# ======================================================================== A. carga bloqueada
print("A. Carga bloqueada")
o = correr("A1 carga bloqueada + DETENER", "carga_bloqueada", acciones=[(lambda c: c.ahora() - c.t_inicio > 6, "DETENER", DET)], limite=30,
           condicion="la carga del programa nunca termina ni llega ninguna línea VIVO", accion_txt="DETENER a los 6 s del protocolo")
c = o["ctl"]; r = r_(o)
comunes("A1", o, 10)
ok("[A1] la cancelación no espera respuesta serial: se cancela la carga directamente", o["tr"].cancelado_en_carga)
ok("[A1] resultado CANCELADA (distinto de apagado confirmado); LED NO CONFIRMADO; sin reporte", c.resultado == "CANCELADA" and
   str(r.get("leds_final")).startswith("NO CONFIRMADO") and r.get("reporte_instr") == "no recibido", (c.resultado, r.get("leds_final", "")[:30]))
o = correr("A2 carga bloqueada sin DETENER", "carga_bloqueada", limite=30, condicion="carga bloqueada, el usuario no hace nada")
c = o["ctl"]; r = r_(o)
comunes("A2", o, 10)
ok("[A2] plazo máximo de carga (ESPERA_CONEXION_S) -> ERROR por tiempo agotado; carga cancelada; LED NO CONFIRMADO",
   c.resultado == "ERROR" and "tiempo" in str(c.motivo_fin) and o["tr"].cancelado_en_carga and str(r.get("leds_final")).startswith("NO CONFIRMADO"), c.motivo_fin)

# ======================================================================== B. MONITOREO sin confirmación
print("\nB. MONITOREO sin confirmación válida")
for nombre, esc, txt in (("B1 responde ESPERA", "mon_responde_espera", "el ESP32 sigue informando ESPERA"),
                         ("B2 no responde", "mon_sin_respuesta", "tras el comando el ESP32 no envía nada"),
                         ("B3 confirmación antigua", "mon_confirmacion_antigua", "llega una línea VIVO antigua (n menor) que dice MONITOREO"),
                         ("B5 referencia distinta", "mon_ref_distinta", "el ESP32 confirma MONITOREO con referencia 75,0 (se envió 70,0)")):
    o = correr(nombre, esc, limite=40, condicion=txt, accion_txt="fin de la fase A -> #M MONITOREO 70.0")
    c = o["ctl"]; r = r_(o)
    comunes(nombre[:2], o, 20)
    marcas = [f for f, _ in c._marcas]
    ok(f"[{nombre[:2]}] la fase B NO empieza sin confirmación válida", "FASE_B" not in marcas, marcas)
    ok(f"[{nombre[:2]}] fallo del cambio de modo: resultado ERROR_MODO, se pide ESPERA y se cierra; motivo en la evidencia",
       c.resultado == "ERROR_MODO" and "#M ESPERA" in [x[1] for x in r.get("comandos", [])] and "MONITOREO no confirmado" in o["ev"], (c.resultado, c.motivo_fin))
    ok(f"[{nombre[:2]}] heartbeats durante la espera de confirmación", any(f == "CAMBIO_MODO" for f, _, _ in getattr(c, "latidos_fase", [])) or
       any(t > 0 for t in [sum(1 for x in c.comandos if x[1] == "#H" and x[0] > (dict(c._marcas).get("CAMBIO_MODO", 1e9) - c.t_inicio))]))
    if esc == "mon_confirmacion_antigua":
        ok("[B3] la línea antigua (n menor) se registra como rechazada", "rechazada" in o["ev"] and "antigua" in o["ev"])
    if esc == "mon_ref_distinta":
        ok("[B5] el motivo indica la referencia distinta", "75.0" in str(c.motivo_fin) or "75.0" in o["ev"].split("MONITOREO no confirmado")[-1][:400])
o = correr("B4 línea incompleta", "mon_linea_incompleta", limite=40, condicion="se pierde la línea completa del cambio de modo (las compactas quedan cmp -1)")
c = o["ctl"]; d = dict(c._marcas)
comunes("B4", o, 20)
conf = [t for t, x in c.eventos if "confirma MONITOREO" in x]
ok("[B4] líneas incompletas no confirman; se confirma con la siguiente línea completa y recién ahí empieza B",
   "FASE_B" in d and "CAMBIO_MODO" in d and conf and d["FASE_B"] - d["CAMBIO_MODO"] > 1.5, (round(d.get("FASE_B", 0) - d.get("CAMBIO_MODO", 0), 2), conf))
ok("[B4] B dura 60 s desde la confirmación y la prueba termina COMPLETA", c.resultado == "COMPLETA" and "FASE_B" in d and abs(d["FINALIZANDO"] - d["FASE_B"] - 60) < 0.8)
o = correr("B6 normal", "normal", limite=40)
c = o["ctl"]; d = dict(c._marcas)
comunes("B6", o, 20)
ok("[B6] normal: cronómetro de B empieza en la confirmación (después del envío), no en el envío",
   "CAMBIO_MODO" in d and d["FASE_B"] > d["CAMBIO_MODO"] and abs(d["FINALIZANDO"] - d["FASE_B"] - 60) < 0.8 and c.resultado == "COMPLETA",
   (round(d.get("FASE_B", 0) - d.get("CAMBIO_MODO", 0), 2)))

# ======================================================================== C. cierre sin respuesta
print("\nC. Cierre sin respuesta")
o = correr("C-A no confirma ESPERA", "no_confirma_espera", acciones=[(tras("FASE_A", 10), "DETENER", DET)], limite=40,
           condicion="el ESP32 nunca recibe #M ESPERA", accion_txt="DETENER en la fase A")
c = o["ctl"]; r = r_(o)
comunes("C-A", o, 15)
ok("[C-A] se intenta ESPERA, no se confirma, se envía Ctrl+C igual; LED 0000 solo por la línea FIN del firmware",
   "#M ESPERA" in [x[1] for x in r.get("comandos", [])] and "ESPERA sin confirmación" in o["ev"] and str(r.get("leds_final")).startswith("0000 según el firmware"))
o = correr("C-B firmware congelado", "congelado", limite=40, condicion="a los 30 s el firmware deja de enviar VIVO y de leer")
c = o["ctl"]; r = r_(o)
comunes("C-B", o, 15)
ok("[C-B] SIN_COMUNICACION; se intentan ESPERA y Ctrl+C; LED NO CONFIRMADO; sin reporte inventado; evidencia previa conservada",
   c.resultado == "SIN_COMUNICACION" and o["tr"].intentos_ctrl_c >= 1 and str(r.get("leds_final")).startswith("NO CONFIRMADO") and
   r.get("reporte_instr") == "no recibido" and "INSTR_INICIO" not in o["ev"] and o["ev"].count("VIVO:") >= 20)
o = correr("C-C Ctrl+C falla", "ctrl_c_falla", acciones=[(tras("FASE_A", 10), "DETENER", DET)], limite=40,
           condicion="escribir Ctrl+C lanza una excepción del puerto", accion_txt="DETENER en la fase A")
c = o["ctl"]; r = r_(o)
comunes("C-C", o, 15)
ok("[C-C] el fallo del Ctrl+C se registra y no traba el cierre; resultado ERROR; sin reporte inventado",
   c.resultado == "ERROR" and "Ctrl+C" in str(r.get("advertencias")) and r.get("reporte_instr") == "no recibido", (c.resultado, r.get("advertencias")))
ok("[C-C] no se declara el programa detenido: LED indicados como 0000 solo por la última línea VIVO en ESPERA, con aviso",
   "FIN no recibido" in str(r.get("leds_final")) or str(r.get("leds_final")).startswith("NO CONFIRMADO"), r.get("leds_final"))
o = correr("C-D escritura bloqueada", "escritura_bloqueada", limite=40, condicion="a los 30 s, write() del PC no vuelve nunca (puerto trabado)")
c = o["ctl"]; r = r_(o)
comunes("C-D", o, 15)
ok("[C-D] escritura bloqueada detectada -> ERROR; cierre local; LED NO CONFIRMADO con recomendación de desconectar la alimentación",
   c.resultado == "ERROR" and "bloquead" in str(c.motivo_fin) and str(r.get("leds_final")).startswith("NO CONFIRMADO") and
   "desconect" in str(r.get("leds_final")).lower(), (c.resultado, c.motivo_fin))

# ======================================================================== fallos combinados
print("\nFallos combinados")
o = correr("X1 DETENER al conectar", "normal", rapidez=1.0, acciones=[(lambda c: c.ahora() - c.t_inicio > 0.3, "DETENER", DET)], limite=20)
c = o["ctl"]; comunes("X1", o, 8)
ok("[X1] DETENER durante la conexión: CANCELADA sin esperar al ESP32", c.resultado == "CANCELADA" and o["tr"].cancelado_en_carga, c.resultado)
# [D1-R2 30-11] oráculo actualizado por la fase nueva VALIDANDO_PULSO (cambio intencional del protocolo)
o = correr("X2 DETENER en la cuenta", "normal", rapidez=1.0, acciones=[(tras("PREPARACION", 1.5), "DETENER", DET)], limite=40)
c = o["ctl"]; comunes("X2", o, 30)
ok("[X2] DETENER en la cuenta: DETENIDA, FIN 0000", c.resultado == "DETENIDA" and c.fin_linea and c.fin_linea["leds"] == "000")
o = correr("X3 DETENER en ESPERA", "normal", acciones=[(tras("FASE_A", 20), "DETENER", DET)], limite=30)
c = o["ctl"]; comunes("X3", o, 15)
ok("[X3] DETENER en ESPERA: DETENIDA, FIN 0000, reporte", c.resultado == "DETENIDA" and c.fin_linea["leds"] == "000" and c.reporte_ok)
o = correr("X4 DETENER en MONITOREO", "colores", acciones=[(tras("FASE_B", 30), "DETENER", DET)], limite=40)
c = o["ctl"]; comunes("X4", o, 20)
ok("[X4] DETENER en MONITOREO: ESPERA antes del Ctrl+C, FIN 0000, reporte", c.resultado == "DETENIDA" and c.fin_linea["leds"] == "000" and
   o["ev"].index("PC -> ESP32: #M ESPERA") < o["ev"].index("Ctrl+C enviado") and c.reporte_ok)
o = correr("X5 desconexión en el cambio de modo", "desconexion_cambio_modo", limite=40)
c = o["ctl"]; r = r_(o); comunes("X5", o, 20)
ok("[X5] desconexión en el cambio de modo: no empieza B; cierre seguro; LED NO CONFIRMADO", "FASE_B" not in [f for f, _ in c._marcas] and
   c.resultado in ("ERROR_MODO", "SIN_COMUNICACION") and str(r.get("leds_final")).startswith("NO CONFIRMADO"), c.resultado)
o = correr("X6 pérdida de heartbeat", "perder_hb", limite=40, condicion="desde los 80 s el ESP32 no recibe #H (en MONITOREO)")
c = o["ctl"]; comunes("X6", o, 20)
ok("[X6] el ESP32 pasa a estado seguro (SIN_PC); se detecta, se finaliza INCOMPLETA con el motivo", c.resultado == "INCOMPLETA" and "SIN_PC" in str(c.motivo_fin), c.motivo_fin)
o = correr("X7 reinicio del ESP32", "reinicio", limite=40, condicion="a los 85 s el programa del ESP32 vuelve a empezar")
c = o["ctl"]; comunes("X7", o, 20)
ok("[X7] reinicio detectado (contador de líneas retrocede): INCOMPLETA; datos previos conservados", c.resultado == "INCOMPLETA" and
   "reinicio" in str(c.motivo_fin).lower() and o["ev"].count("VIVO:") > 60, c.motivo_fin)
def error_en_paso(ctl):
    orig = ctl.paso; marca = {"n": 0}
    def paso():
        if ctl.fase == "FASE_A" and marca["n"] == 0:
            marca["n"] += 1; raise RuntimeError("excepción de prueba en el controlador")
        return orig()
    ctl.paso = paso
o = correr("X8a excepción en el controlador", "normal", preparar=error_en_paso, limite=30)
c = o["ctl"]; comunes("X8a", o, 15)
ok("[X8a] excepción en el controlador: finalización segura ERROR, FIN 0000", c.resultado == "ERROR" and c.fin_linea and c.fin_linea["leds"] == "000")
def error_en_cierre(ctl):
    def falla():
        raise RuntimeError("excepción de prueba al cerrar")
    ctl._cerrar_todo = falla
o = correr("X8b excepción durante el cierre", "normal", preparar=error_en_cierre, acciones=[(tras("FASE_A", 5), "DETENER", DET)], limite=30)
c = o["ctl"]; comunes("X8b", o, 15)
ok("[X8b] excepción durante el cierre: cierre de emergencia, TERMINADO con ERROR y evidencia escrita", c.fase == "TERMINADO" and
   c.resultado == "ERROR" and "emergencia" in o["ev"].lower())
def doble(ctl):
    a = ctl.detener(); b = ctl.detener(); return (a, b)
o = correr("X10 dos DETENER seguidos", "normal", acciones=[(tras("FASE_A", 5), "DETENER x2", doble)], limite=30)
c = o["ctl"]; comunes("X10", o, 15)
ok("[X10] dos DETENER: una sola finalización y una sola evidencia", o["acciones"][0][3] == (True, False) and
   sum(1 for _, x in c.eventos if x.startswith("Finalización")) == 1, o["acciones"][0][3])
def doble_inicio(ctl):
    pass
c2 = cd.Controlador("simulacion", lambda ev: sd.TransporteSimulado("normal", 12.0, 3), rapidez=12.0)
a1 = c2.iniciar(); a2 = c2.iniciar()
c2.detener(); t0 = time.time()
while c2.fase != "TERMINADO" and time.time() - t0 < 20:
    time.sleep(0.05)
ok("[X11] doble INICIAR: una sola sesión (el segundo se rechaza)", a1 is True and a2 is False and c2.fase == "TERMINADO"); inicios[0] += 1

# ======================================================================== evidencias e integridad
nuevas = set(glob.glob(os.path.join(cd.EVIDENCIA_SIM, "*_diag_rendimiento_SIMULACION*.txt"))) - EVID0
ok(f"una evidencia NUEVA por sesión, sin sobrescribir ({len(nuevas)} archivos para {inicios[0]} sesiones)", len(nuevas) == inicios[0])
ok("ningún intento de abrir o listar puertos serie", not INTENTOS_SERIE, INTENTOS_SERIE)
print(f"\nRESULTADO AUDITORÍA: {sum(1 for _, x in res if x)}/{len(res)} comprobaciones OK")
REG.write(f"\nRESULTADO AUDITORÍA: {sum(1 for _, x in res if x)}/{len(res)} comprobaciones OK\n")
for n, x in res:
    if not x:
        print("   FALLO:", n); REG.write("   FALLO: " + n + "\n")
print("Registro:", REG.name); REG.close()
