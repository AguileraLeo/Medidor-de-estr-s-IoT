"""ventana_diagnostico.py - Ventana supervisada «Diagnóstico de rendimiento ESP32» (PC, tkinter).

Uso:
  python ventana_diagnostico.py --simulacion [--escenario normal|colores|sin_senal|corte|desconexion|falla_adc|falla_conexion]
                                [--rapidez 1] [--sin-sonido]
  python ventana_diagnostico.py --real [--puerto COM3]      # SOLO con autorización explícita de una prueba física

La ventana NUNCA se conecta al abrirse: la conexión empieza al pulsar INICIAR. DETENER está siempre disponible.
Toda la lógica está en controlador_diagnostico.py; aquí solo se muestra el estado.
"""
import argparse, os, sys, threading, time
import tkinter as tk
from tkinter import scrolledtext

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import controlador_diagnostico as cd          # noqa: E402

COLORES = [("Verde", "NORMAL", "#2e7d32"), ("Amarillo", "AVISO", "#f9a825"), ("Rojo", "ALERTA", "#c62828"), ("Blanco", "SIN_SEÑAL", "#fafafa")]
APAGADO, DESCONOCIDO = "#9e9e9e", "#d6d6d6"
COLOR_CAT = {"insuficiente": "#c62828", "poco_margen": "#e65100", "favorable": "#2e7d32"}   # solo indicador visual
NOMBRE_FASE = {"INACTIVO": "Listo para iniciar", "CONECTANDO": "Conectando con el ESP32",
               "VALIDANDO_PULSO": "VALIDANDO PULSO — dedo izquierdo en el sensor, mano apoyada",
               "PREPARACION": "PREPARACIÓN — mantén el dedo quieto",
               "FASE_A": "FASE A — ESPERA", "CAMBIO_MODO": "Cambiando a MONITOREO — esperando confirmación del ESP32",
               "FASE_B": "FASE B — MONITOREO", "FINALIZANDO": "Finalización segura",
               "TERMINADO": "Diagnóstico terminado"}


def pitar(freq, ms):
    try:
        import winsound
        threading.Thread(target=winsound.Beep, args=(freq, ms), daemon=True).start()
    except Exception:
        pass


class VentanaDiagnostico:
    def __init__(self, raiz, ctl, sonido=True):
        self.raiz, self.ctl, self.sonido = raiz, ctl, sonido
        self.sim = ctl.modo != "real"
        self._ultimo_seg = None; self._fase_previa = None; self._cerrando = False
        raiz.title("Diagnóstico de rendimiento ESP32" + (" — SIMULACIÓN" if self.sim else ""))
        alto = max(760, min(960, raiz.winfo_screenheight() - 90))      # que no quede debajo de la barra de tareas
        raiz.geometry(f"1000x{alto}+10+5"); raiz.minsize(900, 700)
        if self.sim:
            self.banner = tk.Label(raiz, text="SIMULACIÓN — SIN ESP32 CONECTADO", bg="#b71c1c", fg="white",
                                   font=("Segoe UI", 16, "bold"), pady=6)
        else:
            self.banner = tk.Label(raiz, text="MEDICIÓN REAL — ESP32 EN " + ctl.puerto, bg="#0d47a1", fg="white",
                                   font=("Segoe UI", 14, "bold"), pady=4)
        self.banner.pack(fill="x")
        tk.Label(raiz, text="Diagnóstico de rendimiento ESP32", font=("Segoe UI", 18, "bold")).pack(pady=(6, 0))
        tk.Label(raiz, text="Copia instrumentada · Fase A ESPERA 60 s · Fase B MONITOREO 60 s · los LED físicos NUNCA indican el tiempo",
                 font=("Segoe UI", 10), fg="#555").pack()

        info = tk.Frame(raiz); info.pack(fill="x", padx=16, pady=6)
        self.val = {}
        for i, (k, t) in enumerate([("modo", "Modo del firmware"), ("com", "Comunicación"), ("hb", "Heartbeat"), ("ref", "Referencia BPM")]):
            tk.Label(info, text=t + ":", font=("Segoe UI", 11, "bold")).grid(row=i, column=0, sticky="w")
            self.val[k] = tk.Label(info, text="—", font=("Segoe UI", 11), anchor="w", justify="left")
            self.val[k].grid(row=i, column=1, sticky="w", padx=8)

        tiempo = tk.Frame(raiz, bd=1, relief="groove"); tiempo.pack(fill="x", padx=16, pady=4)
        self.lbl_fase = tk.Label(tiempo, text="", font=("Segoe UI", 17, "bold"), wraplength=940); self.lbl_fase.pack(pady=(6, 0))
        self.lbl_crono = tk.Label(tiempo, text="--", font=("Consolas", 44, "bold")); self.lbl_crono.pack()
        self.lbl_total = tk.Label(tiempo, text="", font=("Segoe UI", 11)); self.lbl_total.pack(pady=(0, 6))
        self.barra = tk.Canvas(tiempo, height=14, bg="#e0e0e0", highlightthickness=0); self.barra.pack(fill="x", padx=20, pady=(0, 8))

        sens = tk.Frame(raiz); sens.pack(fill="x", padx=16, pady=4)
        for i, (k, t) in enumerate([("bpm", "Pulso"), ("senal", "Variación ADC · calidad"), ("temp", "Temperatura DS18B20"),
                                    ("mu5", "Muestras ADC (último panel)"), ("pa5", "Pausa máxima (último panel)")]):
            tk.Label(sens, text=t, font=("Segoe UI", 9), fg="#555").grid(row=0, column=i, sticky="w", padx=6)
            self.val[k] = tk.Label(sens, text="—", font=("Consolas", 12, "bold")); self.val[k].grid(row=1, column=i, sticky="w", padx=6)

        # ---- Calidad de señal (30-11-2026): indicador ORIENTATIVO; no reemplaza a P7 ni diagnostica estrés
        cs = tk.Frame(raiz, bd=1, relief="groove"); cs.pack(fill="x", padx=16, pady=4)
        fila_cs = tk.Frame(cs); fila_cs.pack(fill="x", padx=8, pady=(4, 0))
        tk.Label(fila_cs, text="Calidad de señal del pulso:", font=("Segoe UI", 11, "bold")).pack(side="left")
        self.lbl_cs_cat = tk.Label(fila_cs, text="SIN DATOS ACTUALES", font=("Segoe UI", 12, "bold"), fg="#616161")
        self.lbl_cs_cat.pack(side="left", padx=8)
        self.lbl_cs_p7 = tk.Label(fila_cs, text="", font=("Segoe UI", 11, "bold"))
        self.lbl_cs_p7.pack(side="right")
        self.cs_barra = tk.Canvas(cs, width=900, height=30, highlightthickness=0, bg="#fafafa"); self.cs_barra.pack(padx=8, pady=2)
        self.lbl_cs_det = tk.Label(cs, text="", font=("Consolas", 10), anchor="w"); self.lbl_cs_det.pack(fill="x", padx=8)
        self.lbl_cs_instr = tk.Label(cs, text="", font=("Segoe UI", 10), fg="#0d47a1", anchor="w"); self.lbl_cs_instr.pack(fill="x", padx=8)
        tk.Label(cs, text="Indicador orientativo: no reemplaza la evaluación de P7 ni diagnostica estrés. "
                          "Un panel puede ser INVÁLIDO aunque la amplitud sea suficiente.",
                 font=("Segoe UI", 8), fg="#666", anchor="w").pack(fill="x", padx=8, pady=(0, 4))
        tk.Label(raiz, text="Estado informado por el ESP32 (LED 18 / 19 / 21 / 22) — no es una confirmación visual",
                 font=("Segoe UI", 10, "bold")).pack()
        self.lienzo = tk.Canvas(raiz, width=520, height=78); self.lienzo.pack()
        self.circ = []
        for i, (nombre, estado, color) in enumerate(COLORES):
            x = 65 + i * 130
            c = self.lienzo.create_oval(x - 20, 6, x + 20, 46, fill=APAGADO, outline="black", width=2)
            q = self.lienzo.create_text(x, 26, text="", font=("Segoe UI", 12, "bold"))
            self.lienzo.create_text(x, 62, text=f"{nombre}: {estado}", font=("Segoe UI", 9))
            self.circ.append((c, q, color))

        ctrl = tk.Frame(raiz); ctrl.pack(pady=6)
        self.btn_iniciar = tk.Button(ctrl, text="INICIAR", font=("Segoe UI", 13, "bold"), width=14, bg="#1565c0", fg="white",
                                     command=self.iniciar, state="disabled")
        self.btn_iniciar.grid(row=0, column=0, padx=8)
        self.btn_detener = tk.Button(ctrl, text="DETENER", font=("Segoe UI", 13, "bold"), width=14, bg="#c62828", fg="white",
                                     command=self.detener)
        self.btn_detener.grid(row=0, column=1, padx=8)
        self.lbl_aviso = tk.Label(raiz, text="", font=("Segoe UI", 11, "bold"), fg="white", bg="#b71c1c", wraplength=940, justify="left")
        self.lbl_verif = tk.Label(raiz, text="", font=("Consolas", 9), justify="left", anchor="w"); self.lbl_verif.pack(fill="x", padx=16)
        self.lbl_eventos = tk.Label(raiz, text="", font=("Consolas", 9), justify="left", anchor="w", fg="#333"); self.lbl_eventos.pack(fill="x", padx=16)

        conf = tk.Frame(raiz); conf.pack(pady=2)
        self.lbl_conf = tk.Label(conf, text="", font=("Segoe UI", 10))
        self.lbl_conf.grid(row=0, column=0, columnspan=3)
        self.btn_si = tk.Button(conf, text="Sí, los 4 LED están apagados", command=lambda: self.confirmar("SÍ"), state="disabled")
        self.btn_no = tk.Button(conf, text="No", command=lambda: self.confirmar("NO"), state="disabled")
        self.btn_si.grid(row=1, column=0, padx=4); self.btn_no.grid(row=1, column=1, padx=4)

        self.txt = scrolledtext.ScrolledText(raiz, height=8, font=("Consolas", 9)); self.txt.pack(fill="both", expand=True, padx=16, pady=6)
        self.lbl_evid = tk.Label(raiz, text="", font=("Segoe UI", 9), fg="#333", anchor="w", justify="left", wraplength=960)
        self.lbl_evid.pack(fill="x", padx=16, pady=(0, 6))
        raiz.protocol("WM_DELETE_WINDOW", self.al_cerrar)
        self.refrescar()

    # ---- acciones
    def iniciar(self):
        if self.ctl.puede_iniciar():
            pitar(600, 1) if self.sonido else None
            if self.ctl.iniciar():
                self.btn_iniciar.config(state="disabled")     # sin esperar al próximo refresco:
                self.btn_detener.config(state="normal")       # DETENER disponible desde el primer instante

    def detener(self):
        self.ctl.detener()

    def confirmar(self, v):
        self.ctl.confirmar_leds(v)
        self.btn_si.config(state="disabled"); self.btn_no.config(state="disabled")

    def al_cerrar(self):
        if self.ctl.fase in ("INACTIVO", "TERMINADO"):
            self.raiz.destroy(); return
        if not self._cerrando:
            self._cerrando = time.time()             # la ventana se cierra cuando termine la finalización segura
            self.ctl.detener("ventana cerrada durante la prueba")

    def _pitar(self, f, ms):
        if self.sonido:
            pitar(f, ms)

    # ---- actualización periódica
    def refrescar(self):
        s = self.ctl.instantanea()
        self.ultimo = s                                  # lo que se está dibujando (para verificación)
        fase = s["fase"]
        self.val["modo"].config(text=str(s["modo_esp32"] or "desconocido (sin datos actuales)") +
                                ("" if s["estado_esp32"] is None else f" · estado {s['estado_esp32']}"))
        self.val["com"].config(text=s["com"], fg="#b71c1c" if "SIN COMUNICACIÓN" in s["com"] or "NO" in s["com"] else "black")
        self.val["hb"].config(text=s["heartbeat"])
        r = s["referencia"]
        self.val["ref"].config(text=(f"{r['bpm']:.1f} BPM · {r['origen']} · perfil {r['perfil']} · {r['fecha']}" if r else "NO DISPONIBLE")
                               + ("  [SIMULADA]" if self.sim and r else ""))
        self.val["bpm"].config(text=s["bpm"], fg="#1b5e20" if s["bpm"].endswith("BPM") else "#b71c1c")
        self.val["temp"].config(text=s["temp"])
        cs_ = s.get("calidad_senal") or {}
        self.val["senal"].config(text=("SIN DATOS ACTUALES" if cs_.get("estado") != "ACTUAL" else f"{cs_['var']} (margen {cs_['margen']:+d})"),
                                 fg="#616161" if cs_.get("estado") != "ACTUAL" else COLOR_CAT[cs_["categoria"]])
        self._dibujar_calidad(cs_, s)
        self.val["mu5"].config(text="—" if s["mu5"] is None else f"{s['mu5']} / 5 s")
        self.val["pa5"].config(text="—" if s["pa5"] is None else f"{s['pa5']} ms")
        self.lbl_fase.config(text=NOMBRE_FASE.get(fase, fase), fg={"FASE_A": "#1565c0", "FASE_B": "#6a1b9a", "PREPARACION": "#e65100"}.get(fase, "black"))
        if fase == "VALIDANDO_PULSO":
            self.lbl_crono.config(text=f"{s['validos_consec']}/{s['validos_requeridos']} válidos")
            frac = s["validos_consec"] / s["validos_requeridos"]
            if s["validos_consec"] != getattr(self, "_val_prev", None):
                if s["validos_consec"] > (getattr(self, "_val_prev", 0) or 0):
                    self._pitar(900, 150)
                self._val_prev = s["validos_consec"]
        elif fase == "PREPARACION" and s["dur_fase"]:
            resta = max(0, s["dur_fase"] - s["t_fase"])
            n = int(resta) + 1 if resta > 0 else 0
            self.lbl_crono.config(text=str(n))
            if n != self._ultimo_seg and n > 0:
                self._pitar(600, 120)
            self._ultimo_seg = n
            frac = 1 - resta / s["dur_fase"]
        elif fase == "CAMBIO_MODO":
            self.lbl_crono.config(text=f"espera {int(s['t_fase']):02d}/{int(s['dur_fase'])} s")
            frac = min(1, s["t_fase"] / s["dur_fase"])
        elif fase in ("FASE_A", "FASE_B"):
            tt = min(int(s["t_fase"]), s["dur_fase"])
            self.lbl_crono.config(text=f"{tt:02d}/{s['dur_fase']} s")
            frac = min(1, s["t_fase"] / s["dur_fase"])
        else:
            self.lbl_crono.config(text="--" if fase in ("INACTIVO", "CONECTANDO") else "FIN")
            frac = 1 if fase == "TERMINADO" else 0
        if fase != self._fase_previa:
            {"FASE_A": lambda: self._pitar(1200, 400), "FASE_B": lambda: self._pitar(1500, 500),
             "TERMINADO": lambda: self._pitar(1800, 1000)}.get(fase, lambda: None)()
            self._fase_previa = fase
        extra = (f" · validación {s['t_validacion']:.0f}/{cd.VALIDACION_MAX_S:.0f} s (3 paneles válidos SEGUIDOS de 5 s)"
                 if fase == "VALIDANDO_PULSO" and s.get("t_validacion") is not None else "")
        self.lbl_total.config(text=f"Tiempo total transcurrido: {s['total']:.0f} s" + extra)
        self.barra.delete("all")
        w = self.barra.winfo_width() or 900
        self.barra.create_rectangle(0, 0, w * frac, 14, fill="#1565c0", width=0)
        for i, (c, q, color) in enumerate(self.circ):
            if s["leds"] is None or len(s["leds"]) != 4 or s["leds"][i] not in "01":
                self.lienzo.itemconfig(c, fill=DESCONOCIDO); self.lienzo.itemconfig(q, text="?")
            else:
                self.lienzo.itemconfig(c, fill=color if s["leds"][i] == "1" else APAGADO); self.lienzo.itemconfig(q, text="")
        self.btn_iniciar.config(state="normal" if s["puede_iniciar"] else "disabled")
        self.btn_detener.config(state="normal" if fase not in ("INACTIVO", "TERMINADO") else "disabled",
                                text="DETENER (solicitado)" if s.get("pedido_detener") and fase != "TERMINADO" else "DETENER")
        lf = s.get("leds_final") or ""
        if fase == "TERMINADO" and (lf.startswith("NO CONFIRMADO") or "FIN no recibido" in lf):
            self.lbl_aviso.config(text="⚠ APAGADO DE LOS LED NO CONFIRMADO POR EL FIRMWARE. " + lf)
            if not self.lbl_aviso.winfo_ismapped():
                self.lbl_aviso.pack(fill="x", padx=16, pady=4, before=self.lbl_verif)
        if fase == "INACTIVO":
            self.lbl_verif.config(text="Verificaciones previas:\n" + "\n".join(f"  [{'OK' if ok else 'NO'}] {n}: {d}" for n, ok, d in s["verificaciones"]))
        elif "\n" in self.lbl_verif.cget("text"):          # tras INICIAR se resume (el detalle queda en la evidencia)
            self.lbl_verif.config(text="Verificaciones previas: " + ("todas OK" if all(o for _, o, _ in s["verificaciones"]) else "con fallos")
                                  + " (detalle en la evidencia)")
        self.lbl_eventos.config(text="Eventos: " + " | ".join(f"t={t:.0f}s {x}" for t, x in s["eventos"][-4:]))
        if s["evidencia"]:
            self.lbl_evid.config(text="Evidencia: " + s["evidencia"])
        if fase == "TERMINADO":
            self._mostrar_resultados(s)
            if self._cerrando:
                self.raiz.destroy(); return
        elif self._cerrando and time.time() - self._cerrando > cd.PLAZO_CIERRE_S + 10:
            self.raiz.destroy(); return              # tope: el controlador ya tiene su propio cierre de emergencia
        self.raiz.after(200, self.refrescar)

    def _dibujar_calidad(self, c, s):
        """Barra 0-3000 con zonas <1500 / 1500-1799 / ≥1800 y marca del valor ACTUAL (sin marca si no hay datos)."""
        b = self.cs_barra; b.delete("all")
        W, x0, maxv = 860, 20, 3000
        X = lambda v: x0 + W * min(v, maxv) / maxv
        um, fav = c.get("umbral") or 1500, c.get("favorable") or 1800
        actual = c.get("estado") == "ACTUAL"
        for a, z, col in ((0, um, "#ffcdd2"), (um, fav, "#ffe0b2"), (fav, maxv, "#c8e6c9")):
            b.create_rectangle(X(a), 6, X(z), 20, fill=col if actual else "#eeeeee", width=0)
        for v, t in ((um, f"{um} (P7)"), (fav, f"{fav}")):
            b.create_line(X(v), 2, X(v), 24, fill="#424242", dash=(3, 2)); b.create_text(X(v), 28, text=t, font=("Segoe UI", 7))
        b.create_text(x0 + W, 28, text=f"≥{maxv}", font=("Segoe UI", 7), anchor="e")
        if actual:
            x = X(c["var"])
            b.create_polygon(x - 6, 0, x + 6, 0, x, 9, fill="#212121")
            b.create_line(x, 0, x, 24, fill="#212121", width=2)
            self.lbl_cs_cat.config(text=c["texto_categoria"], fg=COLOR_CAT[c["categoria"]])
            self.lbl_cs_p7.config(text=f"Panel según P7: {c['p7']}" + (f" · {c['bpm']} BPM" if c["bpm"] else f" · {c['motivo_p7']}"),
                                  fg="#1b5e20" if c["p7"] == "VÁLIDO" else "#b71c1c")
            det = (f"Variación ADC {c['var']} · umbral P7 {um} · margen {c['margen']:+d} · panel #{c['np']} "
                   f"(hace {c['edad_panel_ms'] / 1000:.1f} s)")
        else:
            self.lbl_cs_cat.config(text="SIN DATOS ACTUALES", fg="#616161")
            self.lbl_cs_p7.config(text="", fg="black")
            det = f"Sin datos actuales: {c.get('motivo') or '—'}"
        if s["fase"] == "VALIDANDO_PULSO":
            det += f" · validación {s['validos_consec']}/{s['validos_requeridos']} paneles VÁLIDOS seguidos"
        self.lbl_cs_det.config(text=det)
        self.lbl_cs_instr.config(text=c.get("instruccion") or "")

    def _mostrar_resultados(self, s):
        if getattr(self, "_resultados_mostrados", False):
            return
        self._resultados_mostrados = True
        r = s["resumen"]; a = r["fase_a_espera"]; b = r["fase_b_monitoreo"]
        lineas = [("SIMULACIÓN — SIN ESP32 CONECTADO: datos simulados, no físicos" if self.sim else "MEDICIÓN REAL"),
                  f"Resultado: {r['resultado']} ({r['motivo']}) · duración {r['duracion_s']} s · reporte INSTR: {r['reporte_instr']}",
                  f"LED al final: {r['leds_final']}",
                  f"Advertencias: {r.get('advertencias') or 'ninguna'}",
                  f"Clasificación D1-R2: {r.get('clasificacion_d1r2', '—')}",
                  ("Validación previa: 3/3 a los " + str((r.get('validacion_pulso') or {}).get('t_3de3_s')) + " s, regresos "
                   + str((r.get('validacion_pulso') or {}).get('regresos')) if (r.get('validacion_pulso') or {}).get('t_3de3_s') is not None
                   else "Validación previa: NO se alcanzó 3/3"),
                  ("Transporte simulado: " + ("cerrado" if r['puerto_cerrado'] else "cierre NO confirmado") if self.sim else
                   "Puerto: " + ("liberado" if r['puerto_cerrado'] else "cierre NO confirmado")) + f" · heartbeats enviados {r['heartbeats_enviados']} · hp máx {r['hp_max_ms']} ms · ht {r['ht_final']}",
                  "", f"{'':22s}{'FASE A ESPERA':>18s}{'FASE B MONITOREO':>20s}"]
        for k, t in (("paneles", "paneles"), ("muestras_media", "muestras/5 s (media)"), ("muestras_min", "muestras mín"),
                     ("muestras_max", "muestras máx"), ("pausa_max", "pausa máx (ms)"), ("bpm_invalidos", "paneles sin BPM"),
                     ("temp_validas", "temperaturas válidas"), ("incompletas", "líneas incompletas")):
            lineas.append(f"{t:22s}{str(a[k]):>18s}{str(b[k]):>20s}")
        lineas.append(f"{'BPM válidos':22s}{len(a['bpm_validos']):>18d}{len(b['bpm_validos']):>20d}")
        lineas.append(f"Diferencia de muestras (B − A): {r['comparacion_muestras_b_menos_a']} · panel de transición excluido de B: {b['panel_transicion_excluido']}")
        lineas.append(f"Estados en B: {b['estados']} · LED en B: {b['leds']} · LED en A: {a['leds']}")
        if s["analisis"]:
            lineas += ["", "--- Instrumentación (analizar_reporte.py) ---", s["analisis"]]
        self.txt.insert("end", "\n".join(lineas))
        self.lbl_conf.config(text=("¿Los 4 LED físicos están apagados? (SIMULACIÓN: no hay LED físicos que mirar)" if self.sim
                                   else "Mira la protoboard: ¿los 4 LED (verde, amarillo, rojo, blanco) están apagados?"))
        self.btn_si.config(state="normal"); self.btn_no.config(state="normal")


def principal():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--simulacion", action="store_true")
    g.add_argument("--real", action="store_true", help="prueba física: requiere autorización explícita")
    ap.add_argument("--escenario", default="normal")
    ap.add_argument("--rapidez", type=float, default=1.0)
    ap.add_argument("--puerto", default="COM3")
    ap.add_argument("--sin-sonido", action="store_true")
    a = ap.parse_args()
    if a.real:
        ctl = cd.Controlador("real", lambda ev: cd.TransporteReal(a.puerto, ev.ruta_crudo), puerto=a.puerto)
    else:
        import simulador_diagnostico as sd
        sd.crear_perfil_simulado(os.path.join(cd.EVIDENCIA_SIM, "perfil_simulado.json"))
        ctl = cd.Controlador("simulacion", lambda ev: sd.TransporteSimulado(a.escenario, a.rapidez), rapidez=a.rapidez)
    raiz = tk.Tk()
    VentanaDiagnostico(raiz, ctl, sonido=not a.sin_sonido)
    raiz.mainloop()


if __name__ == "__main__":
    principal()
