"""comparar_mediana.py - Herramienta de PC (no corre en el ESP32). Solo LEE archivos.

Ejecuta la función calcular_bpm() REAL de dos versiones del script del ESP32 (validada y
experimental) sobre los intervalos registrados en las evidencias, simulando los módulos de
MicroPython. Sirve para comparar el BPM original y el corregido (P8) sin tocar la placa.

Uso:
  python comparar_mediana.py EVIDENCIA.txt HH:MM:SS_inicio HH:MM:SS_fin LATIDOS [EVIDENCIA ...]
  (sin argumentos: pruebas 29, 30 y 31 del 25-11-2026)
"""
import contextlib, datetime, io, json, os, sys, time as _time, types

AQUI = os.path.dirname(os.path.abspath(__file__))
PROY = os.path.dirname(os.path.dirname(AQUI))
PRUEBAS = os.path.join(PROY, "esp32-micropython", "pruebas")
EVID = os.path.join(PROY, "documentacion", "evidencias")


def simular_micropython():
    machine = types.ModuleType("machine")
    class ADC:
        ATTN_11DB = 3
        def __init__(self, pin): pass
        def atten(self, a): pass
        def read_u16(self): return 30000
    class Pin:
        def __init__(self, *a): pass
    machine.ADC, machine.Pin = ADC, Pin
    onewire = types.ModuleType("onewire"); onewire.OneWire = lambda p: None
    ds = types.ModuleType("ds18x20")
    class DS:
        def __init__(self, bus): pass
        def scan(self): return []
    ds.DS18X20 = DS
    sys.modules.update(machine=machine, onewire=onewire, ds18x20=ds)
    import time
    time.ticks_ms = lambda: int(_time.monotonic() * 1000)
    time.ticks_diff = lambda a, b: a - b
    time.ticks_add = lambda a, b: a + b
    time.sleep_ms = lambda ms: None


def cargar(nombre):
    """Ejecuta el script hasta antes del programa principal y devuelve sus funciones y variables."""
    codigo = io.open(os.path.join(PRUEBAS, nombre), encoding="utf-8").read()
    codigo = codigo.split("# ---------------- Programa principal ----------------")[0]
    g = {"__name__": nombre}
    with contextlib.redirect_stdout(io.StringIO()):
        exec(compile(codigo, nombre, "exec"), g)
    return g


def evaluar(g, intervalos):
    """Llama a calcular_bpm() con esos intervalos, como si hubiera dedo y latidos nuevos."""
    g["intervalos"][:] = list(intervalos)
    g["nuevos"] = 6
    g["minimo"], g["maximo"] = 0, 5000
    r = g["calcular_bpm"]()
    return r[2], r[0]


def paneles(archivo, ini, fin):
    P = lambda h: datetime.datetime.strptime(h, "%H:%M:%S.%f")
    t_ini, t_fin = P(ini + ".000"), P(fin + ".000")
    for l in io.open(archivo, encoding="utf-8", errors="replace"):
        h, _, r = l.rstrip("\n").partition("  ")
        if not r.startswith("DATOS:"):
            continue
        t = P(h)
        if t_ini <= t <= t_fin:
            yield h, t, json.loads(r[6:])


def main():
    simular_micropython()
    val, exp = cargar("prueba_integracion_dashboard.py"), cargar("prueba_integracion_dashboard_exp.py")
    if len(sys.argv) > 1:
        a = sys.argv[1:]
        casos = [(a[i], a[i + 1], a[i + 2], int(a[i + 3]), "") for i in range(0, len(a), 4)]
    else:
        # Ventanas de 5 s completas dentro del conteo: panel con hora entre inicio+5 s y fin
        casos = [("2026-11-25_0033_dashboard_esp32.txt", "00:45:07", "00:45:32", 31, "29"),
                 ("2026-11-25_0033_dashboard_esp32.txt", "01:17:04", "01:17:29", 29, "30"),
                 ("2026-11-25_0135_dashboard_esp32.txt", "01:40:04", "01:40:29", 30, "31")]
    reproducido = total = 0
    for archivo, ini, fin, latidos, nombre in casos:
        ruta = archivo if os.path.isabs(archivo) else os.path.join(EVID, archivo)
        manual = latidos * 2
        print("\nPrueba %s  (%s, %s-%s)  manual = %d x 2 = %d BPM" % (nombre, archivo, ini, fin, latidos, manual))
        print("  %-12s %-9s %-9s %-9s %-34s" % ("panel", "registrado", "validado", "corregido", "intervalos"))
        orig, corr = [], []
        for h, t, d in paneles(ruta, ini, fin):
            bv, tv = evaluar(val, d["intervalos"]) if d["intervalos"] else (None, "")
            be, te = evaluar(exp, d["intervalos"]) if d["intervalos"] else (None, "")
            if d["bpm"] is not None:
                total += 1
                reproducido += (bv == d["bpm"])
                orig.append(bv); corr.append(be)
            print("  %-12s %-10s %-9s %-9s %s" % (h, d["bpm"] if d["bpm"] is not None else "—", bv if d["bpm"] is not None else "—",
                                                 be if d["bpm"] is not None else "—", d["intervalos"] or d["bpm_texto"]))
        if orig:
            po, pc = sum(orig) / len(orig), sum(corr) / len(corr)
            print("  promedio validado  %.2f -> diferencia %+.2f BPM (%+.1f %%)" % (po, po - manual, (po - manual) / manual * 100))
            print("  promedio corregido %.2f -> diferencia %+.2f BPM (%+.1f %%)" % (pc, pc - manual, (pc - manual) / manual * 100))
    print("\nControl: la versión validada reproduce el BPM registrado en %d de %d paneles válidos." % (reproducido, total))


if __name__ == "__main__":
    main()
