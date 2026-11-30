"""comparar_tamano_vivo_exp.py - Análisis EN EL PC del tamaño de las líneas VIVO (sin ESP32 ni COM3).

Ejecuta, con el mismo hardware simulado de prueba_alertas_leds_exp.py, cuatro versiones del programa del ESP32 y mide
los bytes por línea, por panel de 5 s y en las 5 primeras líneas (primer panel), en las mismas condiciones:
  - VALIDADO:                esp32-micropython/pruebas/prueba_dashboard_vivo.py
  - EXP. ANTERIOR (1.ª F0):  dashboard/respaldo/2026-11-29_pre_vivo_compacto/firmware_prueba_alertas_leds_exp.py
  - EXP. COMPACTO (2.ª F0):  dashboard/respaldo/2026-11-30_pre_a2/firmware_prueba_alertas_leds_exp.py
  - EXP. COMPACTO + A2:      esp32-micropython/pruebas/prueba_alertas_leds_exp.py
Las muestras se ESTIMAN con un modelo lineal (HIPÓTESIS: el envío por USB retrasa el muestreo) calibrado con 4
mediciones físicas reales. Solo una prueba física puede confirmar las muestras reales.
"""
import io, os, random, sys, contextlib

sys.stdout.reconfigure(encoding="utf-8")
AQUI = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(AQUI, "..", "..")
VERSIONES = {
    "VALIDADO": os.path.join(P, "esp32-micropython", "pruebas", "prueba_dashboard_vivo.py"),
    "EXP. ANTERIOR (1.ª F0)": os.path.join(P, "dashboard", "respaldo", "2026-11-29_pre_vivo_compacto", "firmware_prueba_alertas_leds_exp.py"),
    "EXP. COMPACTO (2.ª F0)": os.path.join(P, "dashboard", "respaldo", "2026-11-30_pre_a2", "firmware_prueba_alertas_leds_exp.py"),
    "EXP. COMPACTO + A2": os.path.join(P, "esp32-micropython", "pruebas", "prueba_alertas_leds_exp.py"),
}
src = open(os.path.join(AQUI, "prueba_alertas_leds_exp.py"), encoding="utf-8").read().split("random.seed(11)")[0]
src = src.replace('sys.stdout.reconfigure(encoding="utf-8")', "")
g = {"__name__": "analisis", "__file__": os.path.join(AQUI, "prueba_alertas_leds_exp.py")}
with contextlib.redirect_stdout(io.StringIO()):
    exec(compile(src, "harness", "exec"), g)

BAUDIOS_MS = 115200 / 10 / 1000          # bytes por ms (8N1 = 10 bits por byte)
ESCENARIOS = {
    "ESPERA con dedo": ([], True),
    "ESPERA sin dedo (condición de F0)": ([], False),
    "MONITOREO con dedo": ([(5, g["cmd"]("#M MONITOREO 70"))], True),
}
res, res1 = {}, {}
for nv, ruta in VERSIONES.items():
    g["FUENTE"] = open(ruta, encoding="utf-8").read(); g["FIRMWARE"] = ruta
    for ne, (plan, dedo) in ESCENARIOS.items():
        random.seed(5)
        pl = list(plan) + ([] if dedo else [(0.001, g["poner"](dedo=False))])
        e = g["correr"](pl, 120)
        lin = [(d, b) for t, d, b in e.crudas if t > 20000]
        pan = [b for d, b in lin if d["pn"] == 1]; nor = [b for d, b in lin if d["pn"] == 0]
        res[(nv, ne)] = (sum(nor) / len(nor), sum(pan) / len(pan), sum(b for _, b in lin) / (len(lin) / 5))
        res1[(nv, ne)] = [b for t, d, b in e.crudas[:5]]

# Modelo calibrado con mediciones físicas reales (bytes por panel medidos en los registros; muestras medidas)
REAL = [("validado 29-11 01:14, paneles", 1208, 244.5), ("1.ª F0 29-11 23:23, paneles 2-6", 2165, 238.2),
        ("2.ª F0 30-11 00:14, panel 1", 2122, 238.0), ("2.ª F0 30-11 00:14, paneles 2-6", 1241, 242.8)]
xs = [b for _, b, _ in REAL]; ys = [m for _, _, m in REAL]
mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
pend = -sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
orig = my + pend * mx
est = lambda b: orig - pend * b

print("Bytes por línea VIVO (media) y por panel de 5 s, desde el 2.º panel — mismo hardware simulado\n")
print(f"{'versión':24s} {'escenario':36s} {'normal':>7s} {'panel':>7s} {'por 5 s':>8s} {'muestras est.':>14s}")
for (nv, ne), (n, p, c) in res.items():
    print(f"{nv:24s} {ne:36s} {n:7.0f} {p:7.0f} {c:8.0f} {est(c):14.1f}")

print("\nPRIMER PANEL: bytes de las 5 primeras líneas, total y muestras estimadas")
for (nv, ne), v in res1.items():
    print(f"{nv:24s} {ne:36s} {str(v):28s} = {sum(v):5d} B -> ~{est(sum(v)):.1f}")

print(f"\nModelo (HIPÓTESIS, 4 puntos físicos): muestras/5 s ≈ {orig:.1f} − {pend:.5f} × bytes/5 s"
      f" (≈ 1 muestra cada {1 / pend:.0f} bytes ≈ {1 / pend / BAUDIOS_MS:.1f} ms de envío)")
print("Residuos en los puntos reales:", [(n, round(y - est(x), 1)) for (n, x, y) in REAL])
a1 = sum(res1[("EXP. COMPACTO (2.ª F0)", "ESPERA sin dedo (condición de F0)")])
b1 = sum(res1[("EXP. COMPACTO + A2", "ESPERA sin dedo (condición de F0)")])
print(f"\nA2 en la condición de F0: 5 primeras líneas {a1} -> {b1} bytes ({a1 - b1} bytes menos, {100 * (a1 - b1) / a1:.0f} %, "
      f"~{(a1 - b1) / BAUDIOS_MS:.0f} ms menos de envío) -> primer panel estimado ~{est(b1):.1f} muestras (2.ª F0 real: 238)")
