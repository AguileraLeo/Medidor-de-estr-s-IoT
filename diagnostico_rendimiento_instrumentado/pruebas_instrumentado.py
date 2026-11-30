"""pruebas_instrumentado.py - DIAGNÓSTICO (30-11-2026), solo en el PC: sin ESP32, sin COM3.

1) Suite existente del firmware (dashboard/pruebas_pc/prueba_alertas_leds_exp.py) contra la copia instrumentada.
2) Equivalencia EXACTA con A2: mismas líneas VIVO (byte a byte en el simulador), mismo estado interno, mismas líneas
   de texto (salvo las INSTR nuevas), mismos LED, en 10 escenarios.
3) Reporte de instrumentación: aparece solo al final, después de FIN y con los LED apagados; sus contadores
   cuadran con lo que realmente pasó; Ctrl+C, excepción y reporte interrumpido.
4) Compatibilidad con el puente (puente_serial_vivo.procesar_linea) y con vivo_compacto_exp.py.
5) Costo de la instrumentación en CPython (solo indicativo; NO representa al ESP32).

El banco de pruebas se usa SIN modificar su archivo: en memoria se agrega time.ticks_us (reloj real del PC, en µs),
que el banco no tenía. El reloj en ms sigue siendo VIRTUAL: el trabajo no consume tiempo de muestreo.
"""
import io, os, sys, json, random, time as _time, contextlib, types

sys.stdout.reconfigure(encoding="utf-8")
AQUI = os.path.dirname(os.path.abspath(__file__))
PROY = os.path.abspath(os.path.join(AQUI, ".."))
SUITE = os.path.join(PROY, "dashboard", "pruebas_pc", "prueba_alertas_leds_exp.py")
A2 = os.path.join(PROY, "esp32-micropython", "pruebas", "prueba_alertas_leds_exp.py")
INS = os.path.join(AQUI, "firmware_instrumentado_exp.py")
sys.path.insert(0, os.path.join(PROY, "dashboard"))
import vivo_compacto_exp, puente_serial_vivo as puente  # noqa: E402

TUS = "ticks_us=lambda: _time_real.perf_counter_ns() // 1000, "
VIEJO = '"time": types.SimpleNamespace(ticks_ms=ticks_ms, '
resultados = []


def ok(nombre, cond, extra=""):
    resultados.append((nombre, bool(cond)))
    print(("  OK    " if cond else "  FALLO ") + nombre + (f"  | {extra}" if extra != "" else ""))


def fuente_suite(firmware, completa):
    s = open(SUITE, encoding="utf-8").read()
    assert s.count(VIEJO) == 1
    s = s.replace(VIEJO, '"time": types.SimpleNamespace(' + TUS + 'ticks_ms=ticks_ms, ')
    s = "import time as _time_real\n" + s
    linea = 'FIRMWARE = os.path.join(AQUI, "..", "..", "esp32-micropython", "pruebas", "prueba_alertas_leds_exp.py")'
    assert s.count(linea) == 1
    s = s.replace(linea, "FIRMWARE = " + repr(firmware))
    if not completa:
        s = s.split("random.seed(11)")[0]
    return s.replace('sys.stdout.reconfigure(encoding="utf-8")', "")


# ======================================================================== 1. Suite existente
print("1. Suite existente del firmware (archivo sin modificar; ticks_us agregado en memoria)")
for nombre, fw in (("A2", A2), ("INSTRUMENTADO", INS)):
    g = {"__name__": "__main__", "__file__": SUITE}
    real = sys.stdout
    sys.stdout = open(os.path.join(AQUI, f"salida_suite_{nombre}.txt"), "w", encoding="utf-8")
    try:
        exec(compile(fuente_suite(fw, True), SUITE, "exec"), g)
    finally:
        sys.stdout.close(); sys.stdout = real
    r = g["resultados"]; f = [n for n, c in r if not c]
    ok(f"suite existente con {nombre}: {len(r) - len(f)}/{len(r)}", not f, f[:3])

# ======================================================================== banco en memoria
H = {"__name__": "banco", "__file__": SUITE}
with contextlib.redirect_stdout(io.StringIO()):
    exec(compile(fuente_suite(A2, False), SUITE, "exec"), H)
cmd, poner = H["cmd"], H["poner"]


def correr(fw, plan, fin_s, semilla, **kw):
    H["FUENTE"] = open(fw, encoding="utf-8").read(); H["FIRMWARE"] = fw
    random.seed(semilla)
    return H["correr"](plan, fin_s, **kw)


def instr(e):
    """Líneas del reporte (después de FIN) y su contenido."""
    otras = [l for _, l in e.otras]
    idx_fin = next((i for i, l in enumerate(otras) if l.startswith("FIN:")), None)
    ini = next((i for i, l in enumerate(otras) if l.startswith("INSTR_INICIO ")), None)
    cab = json.loads(otras[ini][len("INSTR_INICIO "):]) if ini is not None else None
    sec = {}
    for l in otras:
        if l.startswith("INSTR "):
            d = json.loads(l[6:]); sec[d["k"]] = d
    return otras, idx_fin, ini, cab, sec


ESC = {
    "recorrido completo (NORMAL, AVISO, ALERTA, SIN_SEÑAL, recuperación, falla de temperatura, comando inválido, fin)":
        ([(65, cmd("#M MONITOREO 70")), (125, poner(bpm=84.0)), (215, poner(bpm=98.0)), (305, poner(dedo=False)),
          (365, poner(dedo=True, bpm=70.0)), (440, poner(temp_ok=False)), (480, poner(temp_ok=True)),
          (500, cmd("#M FORMATO INVALIDO")), (510, cmd("#M ESPERA"))], 540, 31, {}),
    "heartbeat perdido -> estado seguro -> reconciliación": ([(5, cmd("#M MONITOREO 70")), (90.5, cmd("#M MONITOREO 70"))], 140, 21,
                                                             {"latidos": ((0, 60), (90, None))}),
    "sin dedo (condición F0), solo ESPERA": ([(0.001, poner(dedo=False))], 60, 5, {}),
    "DS18B20 ausente desde el inicio (búsquedas repetidas)": ([(0.0005, poner(temp_ok=False))], 40, 6, {}),
    "trama partida, ruido, línea larga y ráfaga de comandos": ([(10, cmd("#M MONITOREO 70")),
        (20, lambda: setattr(H["esc"], "stdin", H["esc"].stdin + "#M ESP")), (20.03, lambda: setattr(H["esc"], "stdin", H["esc"].stdin + "ERA\n")),
        (25, lambda: setattr(H["esc"], "stdin", H["esc"].stdin + "x" * 70 + "\n")), (26, cmd("zz#\x00?")),
        (30, lambda: setattr(H["esc"], "stdin", H["esc"].stdin + "#H\n#H\n#M MONITOREO 70\n#H\n#M ESPERA\n#H\n#M MONITOREO 65\n"))], 45, 50, {"latidos": ()}),
    "heartbeats irregulares (huecos de hasta 5,9 s)": ([(5, cmd("#M MONITOREO 70"))] + [(s, cmd("#H")) for s in (8, 13.5, 19, 24.8, 30, 35.9, 41, 46.5)],
                                                        50, 22, {"latidos": ()}),
    "referencia inválida rechazada": ([(5, cmd("#M MONITOREO 30")), (10, cmd("#M MONITOREO 200")), (15, cmd("#M MONITOREO abc"))], 25, 7, {}),
    "sesión larga 30 min en MONITOREO": ([(5, cmd("#M MONITOREO 70"))], 1800, 3, {}),
    "Ctrl+C con LED rojo encendido": ([(5, cmd("#M MONITOREO 70")), (400, poner(bpm=95.0))], 460, 5, {}),
    "MONITOREO -> ESPERA -> MONITOREO (no arrastra estado)": ([(5, cmd("#M MONITOREO 70")), (100, poner(bpm=96.0)), (180, cmd("#M ESPERA")),
                                                              (190, poner(bpm=70.0)), (230, cmd("#M MONITOREO 70"))], 280, 8, {}),
}

print("\n2. Equivalencia con A2 (mismo escenario y semilla)")
ejec = {}
for nombre, (plan, fin, sem, kw) in ESC.items():
    a = correr(A2, plan, fin, sem, **kw)
    b = correr(INS, plan, fin, sem, **kw)
    ejec[nombre] = b
    crudas_ig = [(t, d) for t, d, _ in a.crudas] == [(t, d) for t, d, _ in b.crudas]
    bytes_ig = [x for _, _, x in a.crudas] == [x for _, _, x in b.crudas]
    verdad_ig = a.verdad == b.verdad
    otras_a = [(t, l) for t, l in a.otras]
    otras_b = [(t, l) for t, l in b.otras if not l.startswith("INSTR")]
    leds_ig = a.leds == b.leds and a.violaciones == b.violaciones == 0
    ok(f"[{nombre}] VIVO idénticas ({len(a.crudas)}), bytes, estado interno, textos, LED finales",
       crudas_ig and bytes_ig and verdad_ig and otras_a == otras_b and leds_ig,
       {"vivo": crudas_ig, "bytes": bytes_ig, "estado": verdad_ig, "textos": otras_a == otras_b, "leds": leds_ig})

# Reinicio con el mismo completador (como la app al reconectar)
e1 = ejec["Ctrl+C con LED rojo encendido"]; e2 = correr(INS, [(12, cmd("#M MONITOREO 70"))], 40, 34)
C = vivo_compacto_exp.Completador(); [C.completar(dict(d)) for _, d, _ in e1.crudas]
mal = sum(1 for (t, d, _), v in zip(e2.crudas, e2.verdad)
          if (lambda c: c.get("cmp") == -1 or any(c.get(k) != x for k, x in v.items()))(C.completar(dict(d))))
ok("reinicio del firmware tras ALERTA: el completador no hereda estado ni BPM (0 diferencias)", mal == 0, mal)

# Líneas perdidas: sin valores obsoletos
e = ejec[list(ESC)[0]]; random.seed(99); C = vivo_compacto_exp.Completador(); viejos = 0
for (t, d, _), v in zip(e.crudas, e.verdad):
    if random.random() < 0.10:
        continue
    c = C.completar(dict(d))
    if c["cmp"] != -1 and any(c.get(k) != x for k, x in v.items()):
        viejos += 1
ok("10 % de líneas perdidas: 0 valores obsoletos con vivo_compacto_exp.py", viejos == 0)

# ======================================================================== 3. Reporte
print("\n3. Reporte de instrumentación")
for nombre, e in ejec.items():
    otras, i_fin, i_ini, cab, sec = instr(e)
    vivo_desp = False                     # ¿alguna línea VIVO después del reporte? (no debe)
    ok(f"[{nombre[:40]}] reporte presente, después de FIN y de 'LED apagados', con LED 0000 y fin CTRL_C",
       cab and i_fin is not None and i_ini > i_fin and any("LED apagados" in l for l in otras[:i_ini]) and
       cab["leds_al_reportar"] == "0000" and cab["fin"] == "CTRL_C" and otras[-1] == "INSTR_FIN", cab and cab["fin"])
e = ejec[list(ESC)[0]]
otras, i_fin, i_ini, cab, sec = instr(e)
tot = sec["totales"]
ok("ningún dato de instrumentación durante la adquisición: 0 líneas INSTR antes de FIN; VIVO sin campos nuevos",
   not any(l.startswith("INSTR") for l in otras[:i_fin]) and all(set(d) <= set(c) for (_, d, _), (_, c, _) in zip(e.crudas, correr(A2, *ESC[list(ESC)[0]][:3]).crudas)))
lin_mon = sum(1 for v in e.verdad if v["md"] == "MONITOREO")
ok("líneas por modo = líneas reales en cada modo", tot["lineas"] == [len(e.crudas) - lin_mon, lin_mon], (tot["lineas"], lin_mon))
by = sum(b + 7 for _, _, b in e.crudas)
ok("bytes contados = bytes de las líneas VIVO (+'VIVO:' y \\r\\n)", sum(tot["bytes"]) == by, (sum(tot["bytes"]), by))
adc = sec["adc"]; p7 = sec["p7"]; hue = sec["huecos"]
n_adc = adc["e"][0] + adc["m"][0]
ok("ADC y P7: una medición por muestra; histograma de separaciones con el mismo total",
   n_adc == p7["e"][0] + p7["m"][0] == sum(hue["e"]) + sum(hue["m"]) and n_adc > 0, n_adc)
pan = sec["paneles"]
ok("paneles por modo = paneles reales; suma de muestras por panel = suma de mu5",
   pan["e"][0] + pan["m"][0] == cab["paneles"] and pan["e"][1] + pan["m"][1] == sum(d["mu5"] for _, d, _ in e.crudas if d["pn"] == 1))
ok("vueltas medidas = 1 de cada 16 (watchdog, comandos, vuelta)",
   abs((sec["watchdog"]["e"][0] + sec["watchdog"]["m"][0]) * 16 - sum(tot["vueltas"])) <= 16 and
   sec["watchdog"]["e"][0] + sec["watchdog"]["m"][0] == sec["cmd_leer"]["e"][0] + sec["cmd_leer"]["m"][0] == sec["vuelta"]["e"][0] + sec["vuelta"]["m"][0])
n_hb_env = len([1 for t in range(0, 540, 2)])
ok("heartbeats procesados = heartbeats enviados por el PC", sec["heartbeat"]["e"][0] + sec["heartbeat"]["m"][0] == n_hb_env,
   (sec["heartbeat"]["e"][0] + sec["heartbeat"]["m"][0], n_hb_env))
ok("comandos procesados = 3 (MONITOREO, inválido, ESPERA); mc/mx coinciden", sec["cmd_proc"]["e"][0] + sec["cmd_proc"]["m"][0] == 3 and tot["mc"] == 2 and tot["mx"] == 1)
ok("eventos de cambio de modo: ESPERA->MONITOREO y MONITOREO->ESPERA", [x[2:] for x in tot["eventos"]] == [[0, 1], [1, 0]], tot["eventos"])
ev = sec["eval_estado"]["v"]
ok("evaluación de estados separada por estado (NORMAL, AVISO, ALERTA, SIN_SEÑAL, ESPERA)",
   {"NORMAL", "AVISO", "ALERTA", "SIN_SEÑAL", "ESPERA"} <= set(ev), sorted(ev))
# Corrección (30-11): la 1.ª versión esperaba ">= 5", pero el primer NORMAL lo produce el COMANDO MONITOREO (se
# clasifica al recibirlo), no un panel. Se compara ahora con el valor EXACTO calculado del estado interno real.
# 2.ª corrección: en t=65 s y t=510 s el comando se aplica en el mismo ms que el panel, antes de la línea; esos
# cambios los produce el comando (no la evaluación del panel) y se excluyen del valor esperado.
T_COMANDOS = {65000, 510000}
esperado = sum(1 for i, ((t, d, _), v) in enumerate(zip(e.crudas, e.verdad))
               if i and d["pn"] == 1 and v["es"] != e.verdad[i - 1]["es"] and t not in T_COMANDOS)
ok("cambios de estado en evaluaciones de panel = cambios reales en líneas de panel", sec["eval_estado"]["trans"][0] == esperado,
   (sec["eval_estado"]["trans"][0], esperado))
ok("temperatura instrumentada (envoltura aceptada): conversiones y lecturas contadas",
   cab["temp_medida"] and sec["temp_conv"]["e"][0] + sec["temp_conv"]["m"][0] > 200 and sec["temp_leer"]["e"][0] + sec["temp_leer"]["m"][0] > 200)
ok("LED: escrituras medidas (cada panel + cada comando)", sec["led"]["e"][0] + sec["led"]["m"][0] == cab["paneles"] + 3, sec["led"])
e = ejec["heartbeat perdido -> estado seguro -> reconciliación"]
tot = instr(e)[4]["totales"]
ok("estado seguro por falta de heartbeat registrado como evento sin_pc", any(x[1] == "sin_pc" for x in tot["eventos"]) and tot["ht"] == 1, tot["eventos"])

# Excepción durante la adquisición
class FallaADC(RuntimeError):
    pass
def falla():
    def leer():
        raise FallaADC("simulada")
    H["esc"].g["sensor_pulso"].read_u16 = leer
for fw in (A2, INS):
    try:
        correr(fw, [(5, cmd("#M MONITOREO 70")), (30, falla)], 60, 9)
        lanzo = False
    except FallaADC:
        lanzo = True
    if fw == A2:
        ea = H["esc"]; lanzo_a = lanzo
    else:
        eb = H["esc"]; lanzo_b = lanzo
otras, i_fin, i_ini, cab, sec = instr(eb)
ok("excepción en la adquisición: se relanza igual que en A2; LED 0000; FIN; reporte con fin 'EXCEPCION FallaADC'",
   lanzo_a and lanzo_b and sum(eb.leds.values()) == 0 and i_fin is not None and cab and cab["fin"] == "EXCEPCION FallaADC" and cab["leds_al_reportar"] == "0000",
   cab and cab["fin"])
ok("excepción: mismas líneas VIVO y de texto que A2", [(t, d) for t, d, _ in ea.crudas] == [(t, d) for t, d, _ in eb.crudas] and
   [l for _, l in ea.otras] == [l for _, l in eb.otras if not l.startswith("INSTR")])

# Segundo Ctrl+C durante el reporte
class SalidaCorte(H["Salida"]):
    cortado = False
    def write(self, s):
        if s.startswith("INSTR_INICIO") and not SalidaCorte.cortado:
            SalidaCorte.cortado = True
            raise KeyboardInterrupt
        return super().write(s)
H["Salida"] = SalidaCorte
e = correr(INS, [(5, cmd("#M MONITOREO 70"))], 30, 10)
H["Salida"] = SalidaCorte.__mro__[1]
otras = [l for _, l in e.otras]
ok("2.º Ctrl+C durante el reporte: LED ya en 0000, FIN emitido, 'INSTR_INCOMPLETO KeyboardInterrupt', sin excepción",
   sum(e.leds.values()) == 0 and any(l.startswith("FIN:") for l in otras) and "INSTR_INCOMPLETO KeyboardInterrupt" in otras, otras[-3:])

# ======================================================================== 4. Puente
print("\n4. Compatibilidad con el puente de la aplicación")
e = ejec[list(ESC)[0]]
est = puente.Estado("simulacion", None, io.StringIO())
est.emitir = lambda *a, **k: None
lineas_txt = ["VIVO:" + json.dumps(d) for _, d, _ in e.crudas] + [l for _, l in e.otras]
with contextlib.redirect_stdout(io.StringIO()):
    for l in lineas_txt:
        puente.procesar_linea(est, l)
ok("puente: procesa VIVO + FIN + INSTR sin errores; FIN leído; INSTR solo como texto", est.fin is not None and est.fin["leds"] == "000" and
   len(est.recibidos) == len(e.crudas) and sum(1 for _, l in est.otras if l.startswith("INSTR")) == sum(1 for _, l in e.otras if l.startswith("INSTR")),
   (len(est.recibidos), est.fin))
ok("puente: las líneas INSTR no contienen palabras que la app muestre como alarma ('Error', 'Traceback')",
   not any(("Error" in l or "Traceback" in l) for _, l in e.otras if l.startswith("INSTR")))
tam = sum(len(l.encode()) + 2 for _, l in e.otras if l.startswith("INSTR"))
ok(f"reporte breve: {tam} bytes ≈ {tam / 11.52:.0f} ms a 115200 baudios (la app espera hasta 4 s tras Ctrl+C)", tam / 11.52 < 1000)

# ======================================================================== 5. Costo en CPython (indicativo)
print("\n5. Costo de la instrumentación en CPython (indicativo; NO es el ESP32)")
t = {}
for nombre, fw in (("A2", A2), ("INSTR", INS)):
    v = []
    for r in range(3):
        a = _time.perf_counter(); correr(fw, [(5, cmd("#M MONITOREO 70"))], 300, 40 + r); v.append(_time.perf_counter() - a)
    t[nombre] = min(v)
print(f"   300 s virtuales: A2 {t['A2']:.2f} s, instrumentado {t['INSTR']:.2f} s de CPU del PC (+{(t['INSTR'] / t['A2'] - 1) * 100:.1f} %)")
e = correr(INS, [(5, cmd("#M MONITOREO 70"))], 300, 40); s = instr(e)[4]
vu = sum(s["totales"]["vueltas"]); mu = s["adc"]["e"][0] + s["adc"]["m"][0]
llamadas = mu * 3 + (s["vuelta"]["e"][0] + s["vuelta"]["m"][0]) * 6 + sum(s["totales"]["lineas"]) * 3 + (s["panel"]["e"][0] + s["panel"]["m"][0]) * 9 + \
           (s["heartbeat"]["e"][0] + s["heartbeat"]["m"][0]) * 2
print(f"   llamadas a ticks_us por segundo: {llamadas / 300:.0f} (muestras {mu / 300:.0f}/s, vueltas {vu / 300:.0f}/s)")
json.dump({"llamadas_ticks_us_por_s": llamadas / 300, "vueltas_por_s_sim": vu / 300, "cpython_A2_s": t["A2"], "cpython_instr_s": t["INSTR"]},
          open(os.path.join(AQUI, "costo_sim.json"), "w"))

print(f"\nRESULTADO: {sum(1 for _, c in resultados if c)}/{len(resultados)} comprobaciones OK")
for n, c in resultados:
    if not c:
        print("   FALLO:", n)
