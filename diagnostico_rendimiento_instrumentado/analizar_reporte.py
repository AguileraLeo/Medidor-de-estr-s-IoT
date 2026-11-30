"""analizar_reporte.py - Lee las líneas INSTR del final de un registro (evidencia de la app, del puente o de una
ventana de prueba) y arma la tabla ESPERA vs MONITOREO. Solo LEE el archivo. Uso:
    python analizar_reporte.py REGISTRO.txt
Notas de interpretación:
  - Las categorías "cmd_leer", "watchdog", "vuelta" y "pausa_sleep" se midieron 1 de cada INSTR_CADA vueltas: su
    total se ESTIMA como media x vueltas del modo.
  - Solapamientos: "panel" incluye bpm + armar + eval + led + json + print (de la línea del panel); "cmd_proc"
    incluye la escritura de LED del comando; "vuelta" incluye todo el trabajo de esa vuelta. No se suman entre sí.
  - El tiempo de cada modo se aproxima con las líneas VIVO (1 por segundo).
"""
import json, re, sys

sys.stdout.reconfigure(encoding="utf-8")
cab, sec = None, {}
for l in open(sys.argv[1], encoding="utf-8"):
    m = re.search(r"(INSTR_INICIO|INSTR) (\{.*\})\s*$", l)
    if not m:
        continue
    d = json.loads(m.group(2))
    if m.group(1) == "INSTR_INICIO":
        cab, sec = d, {}
    else:
        sec[d["k"]] = d
if not cab:
    sys.exit("No hay reporte INSTR en el archivo (¿finalización por reinicio, desconexión o corte de energía?)")
tot = sec["totales"]
seg = tot["lineas"]
MUESTREADAS = {"cmd_leer", "watchdog", "vuelta", "pausa_sleep"}
print(f"Fin: {cab['fin']} | LED al reportar: {cab['leds_al_reportar']} | líneas {cab['lineas']} | paneles {cab['paneles']} "
      f"| medición 1/{cab['cada']} | temperatura medida: {cab['temp_medida']} | memoria libre al final: {cab['mem_libre']}")
print(f"Tiempo por modo (≈ líneas VIVO): ESPERA {seg[0]} s, MONITOREO {seg[1]} s | vueltas/s: "
      + ", ".join(f"{m} {tot['vueltas'][i] / seg[i]:.0f}" if seg[i] else f"{m} -" for i, m in enumerate(("ESPERA", "MONITOREO"))))
print(f"Costo de medir (calibrado en la placa al final): ticks_us {cab['us_ticks']:.1f} µs, acumular {cab['us_acumular']:.1f} µs\n")
print(f"{'categoría':12s} | {'ESPERA: llamadas  media  máx  µs/s':36s} | {'MONITOREO: llamadas  media  máx  µs/s':38s} | dif µs/s")
filas = []
for k in ("adc", "p7", "cmd_leer", "watchdog", "heartbeat", "cmd_proc", "led", "json", "print", "temp_conv", "temp_leer",
          "temp_scan", "bpm", "armar", "eval", "panel", "vuelta", "pausa_sleep"):
    if k not in sec:
        continue
    r = []
    for i, modo in ((0, "e"), (1, "m")):
        n, t, mx = sec[k][modo]
        media = t / n if n else 0
        total = media * tot["vueltas"][i] if k in MUESTREADAS else t
        por_s = total / seg[i] if seg[i] else 0
        r.append((n, media, mx, por_s))
    dif = r[1][3] - r[0][3]
    filas.append((k, dif))
    print(f"{k + ('*' if k in MUESTREADAS else ''):12s} | {r[0][0]:9d} {r[0][1]:7.1f} {r[0][2]:6d} {r[0][3]:8.0f} ({r[0][3] / 1e4:4.1f} %) "
          f"| {r[1][0]:9d} {r[1][1]:7.1f} {r[1][2]:6d} {r[1][3]:8.0f} ({r[1][3] / 1e4:4.1f} %) | {dif:+8.0f}")
print("  (* estimado: medido 1 de cada", cab["cada"], "vueltas; % = fracción de cada segundo)")
print("\nMayores aumentos en MONITOREO (µs por segundo):", ", ".join(f"{k} {d:+.0f}" for k, d in sorted(filas, key=lambda x: -x[1])[:5]))
h = sec["huecos"]; lim = h["lim"]
etiquetas = [f"<={lim[0]}"] + [f"{lim[i - 1] + 1}-{lim[i]}" for i in range(1, len(lim))] + [f">{lim[-1]}"]
for i, modo in ((0, "e"), (1, "m")):
    n = sum(h[modo])
    if n:
        print(f"Separación entre muestras {('ESPERA', 'MONITOREO')[i]:9s} (ms): " +
              "  ".join(f"{e}: {100 * c / n:.1f} %" for e, c in zip(etiquetas, h[modo])))
p = sec["paneles"]
for i, modo in ((0, "e"), (1, "m")):
    v = p[modo]
    if v[0]:
        print(f"Paneles {('ESPERA', 'MONITOREO')[i]:9s}: {v[0]} | muestras media {v[1] / v[0]:.1f} (mín {v[2]}, máx {v[3]}) | pausa máx {v[4]} ms"
              + (f" | duración {v[5]}–{v[6]} ms" if v[6] else ""))
print("Estados evaluados:", sec["eval_estado"]["v"], "| cambios en panel:", sec["eval_estado"]["trans"])
print(f"Líneas {tot['lineas']}, bytes {tot['bytes']}, mc {tot['mc']}, mx {tot['mx']}, ht {tot['ht']}, hp al final {tot['hp']} ms, "
      f"DS18B20 ok {tot['tok']} / fallos {tot['terr']}")
print("Eventos de modo:", tot["eventos"])
llam = sum(sec[k]["e"][0] + sec[k]["m"][0] for k in ("adc",)) * 3 + \
       sum(sec["vuelta"]["e"][0] + sec["vuelta"]["m"][0] for _ in (0,)) * 6 + sum(tot["lineas"]) * 3 + \
       (sec["panel"]["e"][0] + sec["panel"]["m"][0]) * 9 + (sec["heartbeat"]["e"][0] + sec["heartbeat"]["m"][0] + sec["cmd_proc"]["e"][0] + sec["cmd_proc"]["m"][0]) * 2
acum = (sec["adc"]["e"][0] + sec["adc"]["m"][0]) * 2 + sum(tot["vueltas"]) * 0.5
s_tot = sum(seg) or 1
print(f"Sobrecarga estimada de la instrumentación: {(llam * cab['us_ticks'] + acum * cab['us_acumular']) / s_tot:.0f} µs por segundo "
      f"({(llam * cab['us_ticks'] + acum * cab['us_acumular']) / s_tot / 1e4:.2f} % del tiempo)")
