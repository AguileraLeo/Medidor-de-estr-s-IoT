"""analizar_calidad_pulso.py - Diagnóstico comparativo de la señal del Pulse Sensor (30-11-2026). SOLO LECTURA.

Lee registros físicos REALES de documentacion/evidencias/ (no los modifica; verifica su SHA-256 contra el
manifiesto) y genera en esta carpeta: paneles.csv, intervalos.csv, tabla_comparativa.csv, resumen.json y gráficos SVG.
No usa COM3 ni el ESP32. No modifica P7: cuando recalcula la regularidad lo hace con la misma regla, solo para describir.
Uso: python analizar_calidad_pulso.py
"""
import csv, hashlib, json, os, re, statistics as st, sys

sys.stdout.reconfigure(encoding="utf-8")
AQUI = os.path.dirname(os.path.abspath(__file__))
EV = os.path.join(AQUI, "..", "documentacion", "evidencias")
UMBRAL_VAR = 1500                      # RANGO_MINIMO de P7 (solo como referencia; no se cambia)
INT_MIN, INT_MAX, TOL = 300, 1500, 0.25

# ---------------------------------------------------------------- integridad de las fuentes
manif = {}
for l in open(os.path.join(AQUI, "MANIFIESTO_fuentes_sha256.txt"), encoding="utf-8"):
    h, n = l.split()
    manif[n.lstrip("*")] = h
for n, h in manif.items():
    real = hashlib.sha256(open(os.path.join(EV, n), "rb").read()).hexdigest()
    assert real == h, f"{n} cambió: {real} != {h}"
print(f"Fuentes verificadas: {len(manif)} archivos, SHA-256 iguales al manifiesto")

R_VIVO = re.compile(r"^(\d\d:\d\d:\d\d)(?:\.\d+)?\s+(?:\[(\w+)\]\s+)?(?:t=\s*[\d.]+s\s+)?VIVO:(\{.*\})\s*$")
R_TXT = re.compile(r"^(\d\d:\d\d:\d\d)\s+t=\s*([\d.]+)s\s{2}(.*)$")


def leer_vivo(arch):
    out = []
    for l in open(os.path.join(EV, arch), encoding="utf-8"):
        m = R_VIVO.match(l.rstrip("\n"))
        if m:
            out.append((m.group(1), m.group(2), json.loads(m.group(3))))
    return out


def paneles_vivo(arch, filtro):
    """Paneles (pn=1) de un registro VIVO; filtro(hora, fase, d) decide si entra en el segmento."""
    res = []
    for hora, fase, d in leer_vivo(arch):
        if d.get("pn") != 1 or not filtro(hora, fase, d):
            continue
        res.append({"hora": hora, "np": d.get("np"), "bpm": d["bpm"] if isinstance(d.get("bpm"), int) else None,
                    "cal": d.get("cal"), "txt": d.get("txt"), "var": d.get("var"), "mu5": d.get("mu5"), "pa5": d.get("pa5"),
                    "iv": d.get("iv"), "nuevos": None, "tc": d.get("tc"), "md": d.get("md"), "es": d.get("es"),
                    "leds": (str(d.get("leds")) + str(d.get("lb"))) if d.get("leds") is not None else None})
    return res


CAL_TXT = {"VÁLIDA": "VÁLIDA", "SEÑAL DÉBIL": "SEÑAL DÉBIL", "INESTABLE": "INESTABLE", "SIN DATOS": "SIN DATOS", "CALCULANDO": "CALCULANDO"}


def paneles_texto(arch):
    res = []; p = None
    for l in open(os.path.join(EV, arch), encoding="utf-8"):
        m = R_TXT.match(l.rstrip("\n"))
        if not m:
            continue
        hora, texto = m.group(1), m.group(3)
        if texto.startswith("Frecuencia cardíaca:"):
            v = texto.split(":", 1)[1].strip()
            mb = re.match(r"(\d+) BPM", v)
            p = {"hora": hora, "np": len(res) + 1, "bpm": int(mb.group(1)) if mb else None, "cal": None, "txt": v, "var": None,
                 "mu5": None, "pa5": None, "iv": None, "nuevos": None, "tc": None, "md": "ESPERA", "es": None, "leds": None}
            res.append(p)
            continue
        if p is None:
            continue
        if texto.startswith("Calidad de señal:"):
            mc = re.match(r"Calidad de señal:\s*(.*?)\s*\(variación\s*(\d+|None)", texto)
            if mc:
                p["cal"] = mc.group(1); p["var"] = int(mc.group(2)) if mc.group(2).isdigit() else None
        elif texto.startswith("Temperatura:"):
            mt = re.search(r"(-?\d+\.\d+)\s*°C", texto)
            p["tc"] = float(mt.group(1)) if mt else None
        elif texto.startswith("Muestras de pulso:"):
            mm = re.search(r"(\d+) en 5 s \| pausa máxima:\s*(\d+)", texto)
            p["mu5"], p["pa5"] = int(mm.group(1)), int(mm.group(2))
        elif texto.startswith("Control:"):
            mi = re.search(r"intervalos \(ms\): \[([\d, ]*)\] nuevos: (\d+)", texto)
            if mi:
                p["iv"] = [int(x) for x in mi.group(1).split(",") if x.strip()]
                p["nuevos"] = int(mi.group(2))
        elif texto.startswith("LED GPIO 18/19/21:"):
            ml = re.search(r"([01]) ([01]) ([01])", texto)
            p["leds"] = "".join(ml.groups()) + "?" if ml else None
    # Si "Calidad" no existía (formato viejo), se deriva del texto del panel
    for p in res:
        if p["cal"] is None:
            p["cal"] = "VÁLIDA" if p["bpm"] else ("SEÑAL DÉBIL" if p["txt"].startswith("Sin lectura") else p["txt"])
    return res


def entre(h0, h1):
    return lambda hora, fase, d: h0 <= hora <= h1


SEGMENTOS = [
    # nombre, grupo, firmware, instrumentado, paneles
    ("REF 28-11 19:37", "referencia previa a la extensión", "prueba_sensores_simultaneos_sin_leds", False, paneles_texto("2026-11-28_1937_sensores_simultaneos_sin_leds.txt")),
    ("REF 29-11 01:14", "referencia previa a la extensión", "prueba_dashboard_vivo", False, paneles_vivo("2026-11-29_0113_dashboard_vivo.txt", lambda h, f, d: True)),
    ("EXT-1 03:27", "tras extender cables", "prueba_sensores_simultaneos_sin_leds", False, paneles_texto("2026-11-30_0326_extension_cables_sensores.txt")),
    ("EXT-2 03:31", "tras extender cables", "prueba_sensores_simultaneos_sin_leds", False, paneles_texto("2026-11-30_0330_extension_cables_sensores_2.txt")),
    ("F1 03:44", "app experimental", "prueba_alertas_leds_exp (A2)", False,
     paneles_vivo("2026-11-30_0342_app_monitoreo.txt", lambda h, f, d: 5 <= d.get("np", 0) <= 16 and h <= "03:45:44")),
    ("F2 ESPERA previa", "app experimental", "prueba_alertas_leds_exp (A2)", False, paneles_vivo("2026-11-30_0352_app_monitoreo.txt", entre("00:00:00", "03:54:30"))),
    ("F2 MONITOREO", "app experimental", "prueba_alertas_leds_exp (A2)", False, paneles_vivo("2026-11-30_0352_app_monitoreo.txt", entre("03:54:31", "03:57:16"))),
    ("F2 ESPERA posterior", "app experimental", "prueba_alertas_leds_exp (A2)", False, paneles_vivo("2026-11-30_0352_app_monitoreo.txt", entre("03:57:17", "23:59:59"))),
    ("D1 A ESPERA", "instrumentada", "firmware_instrumentado_exp", True, paneles_vivo("2026-11-30_054451_diag_rendimiento_REAL.txt", lambda h, f, d: f == "FASE_A")),
    ("D1 B MONITOREO", "instrumentada", "firmware_instrumentado_exp", True, paneles_vivo("2026-11-30_054451_diag_rendimiento_REAL.txt", lambda h, f, d: f == "FASE_B")),
    ("D1-R2 VALIDACIÓN", "instrumentada", "firmware_instrumentado_exp", True, paneles_vivo("2026-11-30_061137_diag_rendimiento_REAL.txt", lambda h, f, d: f == "VALIDANDO_PULSO")),
    ("D1-R2 A ESPERA", "instrumentada", "firmware_instrumentado_exp", True, paneles_vivo("2026-11-30_061137_diag_rendimiento_REAL.txt", lambda h, f, d: f == "FASE_A")),
    ("D1-R2 B MONITOREO", "instrumentada", "firmware_instrumentado_exp", True, paneles_vivo("2026-11-30_061137_diag_rendimiento_REAL.txt", lambda h, f, d: f == "FASE_B")),
    ("P-S1 #1 06:28", "P-S1 (fijación nueva)", "prueba_sensores_simultaneos_sin_leds", False, paneles_texto("2026-11-30_062758_PS1_estabilidad_pulso.txt")),
    ("P-S1 #2 06:31", "P-S1 (fijación nueva)", "prueba_sensores_simultaneos_sin_leds", False, paneles_texto("2026-11-30_063106_PS1_estabilidad_pulso_2.txt")),
]


def nuevos_intervalos(paneles):
    """Intervalos NUEVOS de cada panel (sin repetir los arrastrados del panel anterior)."""
    prev = []
    for p in paneles:
        iv = p["iv"] or []
        if p["nuevos"] is not None:
            p["iv_nuevos"] = iv[-p["nuevos"]:] if p["nuevos"] else []
        else:
            k = 0
            for j in range(min(len(prev), len(iv)), 0, -1):
                if prev[-j:] == iv[:j]:
                    k = j; break
            p["iv_nuevos"] = iv[k:] if iv else []
        prev = iv


def regularidad_p7(iv):
    """Misma regla de P7 (solo descriptiva): intervalos fuera de 300-1500 ms y a más de ±25 % de la mediana."""
    if not iv:
        return 0, 0
    val = [i for i in iv if INT_MIN <= i <= INT_MAX]
    fuera = len(iv) - len(val)
    if not val:
        return fuera, 0
    med = sorted(val)[len(val) // 2]
    irreg = sum(1 for i in val if abs(i - med) > med * TOL)
    return fuera, irreg


filas_pan, filas_int, tabla, resumen = [], [], [], {}
for nombre, grupo, fw, instr, pans in SEGMENTOS:
    nuevos_intervalos(pans)
    n = len(pans)
    val = [p for p in pans if p["bpm"] is not None]
    bpms = [p["bpm"] for p in val]
    vars_ = [p["var"] for p in pans if isinstance(p["var"], int)]
    mu = [p["mu5"] for p in pans if isinstance(p["mu5"], int)]
    pa = [p["pa5"] for p in pans if isinstance(p["pa5"], int)]
    tcs = [p["tc"] for p in pans if isinstance(p["tc"], (int, float))]
    ints = [i for p in pans for i in p["iv_nuevos"]]
    med_int = st.median(ints) if ints else None
    med_bpm = st.median(bpms) if bpms else None
    causas = {}
    for p in pans:
        if p["bpm"] is None:
            c = p["cal"] or "?"
            causas[c] = causas.get(c, 0) + 1
    racha = mx = 0
    for p in pans:
        racha = racha + 1 if p["bpm"] is None else 0
        mx = max(mx, racha)
    cerca_abajo = sum(1 for v in vars_ if 1200 <= v < UMBRAL_VAR)
    cerca_arriba = sum(1 for v in vars_ if UMBRAL_VAR <= v < 1800)
    amp_ok_irreg = sum(1 for p in pans if p["bpm"] is None and isinstance(p["var"], int) and p["var"] >= UMBRAL_VAR)
    dobles_bpm = [p["bpm"] for p in val if med_bpm and p["bpm"] > 1.5 * med_bpm]
    cortos = [i for i in ints if med_int and i < 0.6 * med_int]
    largos = [i for i in ints if med_int and i > 1.6 * med_int]
    pa_val = [p["pa5"] for p in val if isinstance(p["pa5"], int)]
    pa_inv = [p["pa5"] for p in pans if p["bpm"] is None and isinstance(p["pa5"], int)]
    prim = pans[:3]; resto = pans[3:]
    est = {}
    for p in pans:
        if p["es"]:
            est[p["es"]] = est.get(p["es"], 0) + 1
    fila = {
        "segmento": nombre, "grupo": grupo, "firmware": fw, "instrumentado": "sí" if instr else "no",
        "paneles": n, "validos": len(val), "invalidos": n - len(val), "pct_validos": round(100 * len(val) / n, 1) if n else None,
        "bpm_prom": round(st.mean(bpms), 1) if bpms else None, "bpm_min": min(bpms) if bpms else None, "bpm_max": max(bpms) if bpms else None,
        "var_min": min(vars_) if vars_ else None, "var_media": round(st.mean(vars_)) if vars_ else None,
        "var_mediana": round(st.median(vars_)) if vars_ else None, "var_max": max(vars_) if vars_ else None,
        "var_bajo_1500": sum(1 for v in vars_ if v < UMBRAL_VAR), "var_1200_1499": cerca_abajo, "var_1500_1799": cerca_arriba,
        "invalidos_con_var_ok": amp_ok_irreg, "causas_invalidez": "; ".join(f"{k} {v}" for k, v in sorted(causas.items())),
        "racha_invalida_max": mx, "validos_primeros3": sum(1 for p in prim if p["bpm"] is not None),
        "pct_validos_resto": round(100 * sum(1 for p in resto if p["bpm"] is not None) / len(resto), 1) if resto else None,
        "intervalos_nuevos": len(ints), "intervalo_mediana_ms": med_int,
        "intervalos_fuera_300_1500": sum(1 for i in ints if not INT_MIN <= i <= INT_MAX),
        "intervalos_cortos_<0.6med": len(cortos), "intervalos_largos_>1.6med": len(largos),
        "bpm_>1.5x_mediana": ",".join(map(str, dobles_bpm)),
        "muestras_min": min(mu) if mu else None, "muestras_media": round(st.mean(mu), 1) if mu else None, "muestras_max": max(mu) if mu else None,
        "pausa_max_ms": max(pa) if pa else None, "pausa_media_validos": round(st.mean(pa_val), 1) if pa_val else None,
        "pausa_media_invalidos": round(st.mean(pa_inv), 1) if pa_inv else None,
        "temp_min": min(tcs) if tcs else None, "temp_max": max(tcs) if tcs else None,
        "estados": "; ".join(f"{k} {v}" for k, v in est.items()), "duracion_s": n * 5,
    }
    tabla.append(fila)
    resumen[nombre] = {"fila": fila, "var": [p["var"] for p in pans], "valido": [p["bpm"] is not None for p in pans],
                       "bpm": bpms, "intervalos": ints, "pa5": [p["pa5"] for p in pans]}
    for i, p in enumerate(pans, 1):
        fuera, irreg = regularidad_p7(p["iv"])
        filas_pan.append({"segmento": nombre, "i": i, "hora": p["hora"], "np": p["np"], "bpm": p["bpm"], "calidad": p["cal"],
                          "variacion": p["var"], "dist_1500": (p["var"] - UMBRAL_VAR) if isinstance(p["var"], int) else None,
                          "muestras": p["mu5"], "pausa_ms": p["pa5"], "temp": p["tc"], "modo": p["md"], "estado": p["es"], "leds": p["leds"],
                          "intervalos": " ".join(map(str, p["iv"] or [])), "nuevos": " ".join(map(str, p["iv_nuevos"])),
                          "fuera_300_1500": fuera, "irregulares_p7_recalc": irreg})
        for x in p["iv_nuevos"]:
            filas_int.append({"segmento": nombre, "panel": i, "intervalo_ms": x})


def a_csv(nombre, filas):
    with open(os.path.join(AQUI, nombre), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader(); w.writerows(filas)


a_csv("paneles.csv", filas_pan); a_csv("intervalos.csv", filas_int); a_csv("tabla_comparativa.csv", tabla)
json.dump(resumen, open(os.path.join(AQUI, "resumen.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---------------------------------------------------------------- análisis transversales
todos = [p for _, _, _, _, ps in SEGMENTOS for p in ps]
con_dedo = [s for s in SEGMENTOS if s[0] not in ("F2 ESPERA posterior",)]
def media(x):
    return round(st.mean(x), 1) if x else None
pv = [p["pa5"] for _, _, _, _, ps in con_dedo for p in ps if p["bpm"] is not None and isinstance(p["pa5"], int)]
pi = [p["pa5"] for _, _, _, _, ps in con_dedo for p in ps if p["bpm"] is None and isinstance(p["pa5"], int)]
trans = {
    "pausa_media_validos": media(pv), "pausa_media_invalidos": media(pi), "n_validos": len(pv), "n_invalidos": len(pi),
    "instrumentadas_pct_validos": None, "no_instrumentadas_pct_validos": None,
}
for clave, cond in (("instrumentadas_pct_validos", True), ("no_instrumentadas_pct_validos", False)):
    ps = [p for n, g, f, i, pp in con_dedo for p in pp if i == cond]
    trans[clave] = round(100 * sum(1 for p in ps if p["bpm"] is not None) / len(ps), 1) if ps else None
json.dump(trans, open(os.path.join(AQUI, "analisis_transversal.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---------------------------------------------------------------- gráficos SVG (solo datos reales)
def svg(nombre, ancho, alto, cuerpo, titulo):
    with open(os.path.join(AQUI, "graficos", nombre), "w", encoding="utf-8") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{ancho}" height="{alto}" font-family="Segoe UI, Arial" font-size="11">'
                f'<rect width="100%" height="100%" fill="white"/><text x="10" y="18" font-size="14" font-weight="bold">{titulo}</text>'
                + cuerpo + '</svg>')


# 1) variación por panel (pequeños múltiplos), eje 0-4000; los valores mayores se marcan arriba con su número
segs = [s for s in SEGMENTOS if s[4]]
cols, cw, ch = 3, 330, 150
filas_n = (len(segs) + cols - 1) // cols
c = ""
for k, (nombre, _, _, _, ps) in enumerate(segs):
    x0, y0 = 10 + (k % cols) * cw, 30 + (k // cols) * (ch + 20)
    W, Hh, ymax = cw - 40, ch - 40, 4000
    c += f'<text x="{x0}" y="{y0 + 12}" font-weight="bold">{nombre}</text>'
    c += f'<rect x="{x0 + 30}" y="{y0 + 18}" width="{W}" height="{Hh}" fill="none" stroke="#999"/>'
    yu = y0 + 18 + Hh * (1 - UMBRAL_VAR / ymax)
    c += f'<line x1="{x0 + 30}" x2="{x0 + 30 + W}" y1="{yu}" y2="{yu}" stroke="#d32f2f" stroke-dasharray="4,3"/><text x="{x0 + 2}" y="{yu + 4}" fill="#d32f2f">1500</text>'
    for yv in (0, 2000, 4000):
        yy = y0 + 18 + Hh * (1 - yv / ymax)
        c += f'<text x="{x0 + 2}" y="{yy + 4}" fill="#666">{yv if yv != 1500 else ""}</text>' if yv != 0 else ""
    n = len(ps)
    for i, p in enumerate(ps):
        if not isinstance(p["var"], int):
            continue
        x = x0 + 30 + (i + 0.5) * W / n
        v = min(p["var"], ymax)
        y = y0 + 18 + Hh * (1 - v / ymax)
        color = "#2e7d32" if p["bpm"] is not None else "#c62828"
        c += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="{color}"/>'
        if p["var"] > ymax:
            c += f'<text x="{x - 8:.1f}" y="{y0 + 30}" font-size="8" fill="#c62828">▲{p["var"]}</text>'
c += f'<text x="10" y="{40 + filas_n * (ch + 20)}" fill="#444">Verde: panel con BPM válido · Rojo: sin BPM · Línea roja: RANGO_MINIMO 1500 · Eje 0-4000 (▲ = valor real fuera de escala). Fuente: paneles.csv</text>'
svg("variacion_por_panel.svg", cols * cw + 20, 60 + filas_n * (ch + 20), c, "Variación ADC por panel de 5 s (registros físicos reales)")

# 2) porcentaje de paneles válidos
c = ""; W = 620
for k, f in enumerate(tabla):
    y = 35 + k * 22
    w = W * (f["pct_validos"] or 0) / 100
    color = "#7b1fa2" if f["instrumentado"] == "sí" else "#1565c0"
    c += f'<text x="10" y="{y + 12}">{f["segmento"]}</text><rect x="190" y="{y}" width="{w:.1f}" height="15" fill="{color}"/>'
    c += f'<text x="{195 + w:.1f}" y="{y + 12}">{f["validos"]}/{f["paneles"]} ({f["pct_validos"]} %)</text>'
c += f'<text x="10" y="{45 + len(tabla) * 22}" fill="#444">Azul: firmware sin instrumentar · Violeta: copia instrumentada. Fuente: tabla_comparativa.csv</text>'
svg("porcentaje_validos.svg", 900, 60 + len(tabla) * 22, c, "Paneles con BPM válido por prueba")

# 3) BPM válidos por prueba
c = ""; x0, W = 190, 640; bmin, bmax = 40, 150
for k, f in enumerate(tabla):
    y = 35 + k * 22 + 8
    c += f'<text x="10" y="{y + 4}">{f["segmento"]}</text><line x1="{x0}" x2="{x0 + W}" y1="{y}" y2="{y}" stroke="#eee"/>'
    for b in resumen[f["segmento"]]["bpm"]:
        x = x0 + W * (b - bmin) / (bmax - bmin)
        c += f'<circle cx="{x:.1f}" cy="{y}" r="3.2" fill="#2e7d32" fill-opacity="0.6"/>'
for b in range(40, 151, 10):
    x = x0 + W * (b - bmin) / (bmax - bmin)
    c += f'<text x="{x - 6:.1f}" y="{50 + len(tabla) * 22}" fill="#666">{b}</text>'
svg("bpm_validos.svg", 860, 75 + len(tabla) * 22, c, "BPM de los paneles válidos (cada punto = 1 panel)")

# 4) intervalos nuevos (histograma por prueba, 50 ms)
segs_i = [s for s in SEGMENTOS if resumen[s[0]]["intervalos"]]
c = ""; cw, ch = 300, 120
for k, (nombre, *_r) in enumerate(segs_i):
    x0, y0 = 10 + (k % 3) * cw, 30 + (k // 3) * (ch + 22)
    ints = resumen[nombre]["intervalos"]
    bins = [0] * 36                    # 200-2000 ms
    for i in ints:
        b = min(35, max(0, (i - 200) // 50)); bins[b] += 1
    m = max(bins) or 1; W, Hh = cw - 30, ch - 35
    c += f'<text x="{x0}" y="{y0 + 12}" font-weight="bold">{nombre} (n={len(ints)})</text>'
    for j, v in enumerate(bins):
        h = Hh * v / m
        c += f'<rect x="{x0 + 10 + j * W / 36:.1f}" y="{y0 + 18 + Hh - h:.1f}" width="{W / 36 - 1:.1f}" height="{h:.1f}" fill="#455a64"/>'
    for ms in (300, 1000, 1500):
        x = x0 + 10 + (ms - 200) / 50 * W / 36
        c += f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{y0 + 18}" y2="{y0 + 18 + Hh}" stroke="#d32f2f" stroke-dasharray="2,2"/><text x="{x - 10:.1f}" y="{y0 + 30 + Hh}" font-size="9">{ms}</text>'
filas_n = (len(segs_i) + 2) // 3
c += f'<text x="10" y="{40 + filas_n * (ch + 22)}" fill="#444">Intervalos NUEVOS entre latidos detectados (ms), 200-2000 ms en barras de 50 ms; líneas: 300 y 1500 (límites de P7) y 1000. Fuente: intervalos.csv</text>'
svg("intervalos_por_prueba.svg", 3 * cw + 20, 60 + filas_n * (ch + 22), c, "Intervalos entre latidos por prueba")

# 5) pausa máxima por panel, válidos vs inválidos
c = ""; x0, W = 190, 600
for k, (nombre, *_r) in enumerate(SEGMENTOS):
    y = 35 + k * 22 + 8
    c += f'<text x="10" y="{y + 4}">{nombre}</text>'
    for v, pa in zip(resumen[nombre]["valido"], resumen[nombre]["pa5"]):
        if isinstance(pa, int):
            x = x0 + W * min(pa, 100) / 100
            c += f'<circle cx="{x:.1f}" cy="{y + (0 if v else 5)}" r="3" fill="{"#2e7d32" if v else "#c62828"}" fill-opacity="0.7"/>'
for ms in range(0, 101, 20):
    c += f'<text x="{x0 + W * ms / 100 - 6:.1f}" y="{55 + len(SEGMENTOS) * 22}" fill="#666">{ms} ms</text>'
svg("pausas_validos_invalidos.svg", 860, 80 + len(SEGMENTOS) * 22, c, "Pausa máxima de muestreo por panel (verde: válido, rojo: inválido)")

# ---------------------------------------------------------------- latido partido en dos detecciones (descriptivo)
# Par de intervalos consecutivos (a, b) con min(a, b) < 0,6 x mediana del segmento y a + b dentro de ±15 % de la
# mediana: compatible con UN latido detectado dos veces (p. ej. una onda secundaria pasada la espera de 350 ms).
# NOTA: en los registros VIVO, cuando P7 declara INESTABLE vacía los intervalos (reiniciar_latidos), así que esos
# paneles no muestran el par; en los registros de texto la línea "Control" los muestra antes del reinicio.
pares = {}
for nombre, *_r, ps in SEGMENTOS:
    ints_seg = resumen[nombre]["intervalos"]
    if len(ints_seg) < 5:
        continue
    med = st.median(ints_seg)
    lista = []
    for i, p in enumerate(ps, 1):
        iv = p["iv"] or []
        for a, b in zip(iv, iv[1:]):
            if min(a, b) < 0.6 * med and abs((a + b) - med) <= 0.15 * med:
                lista.append({"panel": i, "a": a, "b": b, "suma": a + b, "mediana_seg": med, "bpm_panel": p["bpm"], "calidad": p["cal"]})
    uniq = {(x["panel"], x["a"], x["b"]): x for x in lista}
    pares[nombre] = list(uniq.values())
mitades = {}
for nombre, *_r, ps in SEGMENTOS:
    meds = [st.median(p["iv"]) for p in ps if p["bpm"] and p["iv"]]
    if not meds:
        continue
    m = st.median(meds)
    mitades[nombre] = [{"panel": i, "bpm": p["bpm"], "mediana_iv": st.median(p["iv"])} for i, p in enumerate(ps, 1)
                       if p["bpm"] and p["iv"] and st.median(p["iv"]) < 0.6 * m]
json.dump({"pares_partidos": pares, "paneles_validos_con_intervalos_a_la_mitad": mitades},
          open(os.path.join(AQUI, "latidos_partidos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---------------------------------------------------------------- salida
print(f"\n{'segmento':22s} {'val':>6s} {'%':>6s} {'BPM prom (min-max)':>20s} {'var min/med/max':>20s} {'<1500':>5s} {'1200-1499':>9s} {'1500-1799':>9s} {'inv var>=1500':>13s} {'racha':>5s} {'int n/med':>11s} {'cortos':>6s} {'largos':>6s} {'mu':>11s} {'pa max':>6s} {'T':>11s}")
for f in tabla:
    print(f"{f['segmento']:22s} {f['validos']:>2}/{f['paneles']:<3} {str(f['pct_validos']):>6s} "
          f"{(str(f['bpm_prom']) + ' (' + str(f['bpm_min']) + '-' + str(f['bpm_max']) + ')') if f['bpm_prom'] else '-':>20s} "
          f"{str(f['var_min']) + '/' + str(f['var_mediana']) + '/' + str(f['var_max']):>20s} {f['var_bajo_1500']:>5} {f['var_1200_1499']:>9} {f['var_1500_1799']:>9} "
          f"{f['invalidos_con_var_ok']:>13} {f['racha_invalida_max']:>5} {str(f['intervalos_nuevos']) + '/' + str(f['intervalo_mediana_ms']):>11s} "
          f"{f['intervalos_cortos_<0.6med']:>6} {f['intervalos_largos_>1.6med']:>6} {str(f['muestras_min']) + '-' + str(f['muestras_max']):>11s} {str(f['pausa_max_ms']):>6s} "
          f"{str(f['temp_min']) + '-' + str(f['temp_max']):>11s}")
print("\nCausas de invalidez:")
for f in tabla:
    if f["causas_invalidez"]:
        print(f"  {f['segmento']:22s} {f['causas_invalidez']} | BPM > 1,5x mediana: {f['bpm_>1.5x_mediana'] or '-'} | válidos en los 3 primeros: {f['validos_primeros3']}/3, resto {f['pct_validos_resto']} %")
print("\nTransversal:", json.dumps(trans, ensure_ascii=False))
print("\nLatido partido en dos detecciones (pares a+b ≈ mediana, con un intervalo < 0,6 x mediana):")
for nombre, lista in pares.items():
    if lista:
        print(f"  {nombre:22s} {len(lista)} pares: " + ", ".join(f"p{x['panel']} {x['a']}+{x['b']}={x['suma']} ({x['calidad']})" for x in lista))
print("Paneles VÁLIDOS con intervalos a la mitad (BPM duplicado aceptado):")
for nombre, lista in mitades.items():
    if lista:
        print(f"  {nombre:22s} " + ", ".join(f"p{x['panel']} {x['bpm']} BPM (mediana {x['mediana_iv']} ms)" for x in lista))
print("Archivos: paneles.csv, intervalos.csv, tabla_comparativa.csv, resumen.json, analisis_transversal.json, graficos/*.svg")
