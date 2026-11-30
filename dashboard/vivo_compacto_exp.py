"""vivo_compacto_exp.py - EXPERIMENTAL (29-11-2026): completa en el PC las líneas VIVO compactas del firmware
prueba_alertas_leds_exp.py, para que la aplicación vea siempre la línea completa SIN inventar nada.

Formato compacto que envía el ESP32:
  - Cada segundo (campos que cambian cada segundo): n, t, pn, np, pe, tc, te, tok, terr, mu, pa, lat, ul, leds, lb, hp, k.
  - Además, SOLO en las líneas "completas": la primera línea, cada panel nuevo (pn = 1, cada 5 s) y cualquier línea
    en que cambie el estado o el modo (comando del PC o paso a estado seguro). Antes del primer panel (np = 0, A2)
    solo van completas la primera línea (estado inicial, k = 1) y las líneas en que cambia "est" (depende de la
    temperatura); entre ellas los campos del panel valen lo mismo (bpm null, "Esperando el primer panel", CALCULANDO):
      del panel:  bpm, txt, cal, var, est, bv, dv, ee (y en el panel: mu5, pa5, iv, prob)
      del estado: md, es, mo, ref, mc, mx, ht, tv
  - k = contador de cambios de estado/modo (vuelve a 0 si el programa se reinicia).

Reglas para completar (nunca se rellena con un dato que podría no ser el actual):
  - Campos del panel: se copian de la última línea completa SOLO si su np coincide (mismo panel). El BPM sigue
    siendo el del panel vigente; su antigüedad la indica pe, igual que en el firmware validado.
  - Campos de estado: se copian SOLO si k coincide (no hubo un cambio que el PC no haya visto).
  - Antes del primer panel (np = 0) los campos del panel exigen además que k coincida, porque "est" cambia con k (A2).
  - Si n retrocede (programa reiniciado), se descarta todo lo guardado.
  - Si no se puede completar, los campos quedan AUSENTES (no null) y la línea se marca cmp = -1; la siguiente línea
    completa llega como máximo en 5 s. La conexión no se considera perdida: eso depende solo de que lleguen líneas.
  - tv (temperatura válida) se calcula siempre a partir de tc, que viaja cada segundo.
  - ee (edad de la evaluación) se ajusta con el reloj del ESP32 (t).
Marca agregada por el PC: cmp = 0 (línea completa recibida), 1 (completada) o -1 (no se pudo completar).
"""

CAMPOS_PANEL = ("bpm", "txt", "cal", "var", "est", "bv", "dv", "ee")
CAMPOS_ESTADO = ("md", "es", "mo", "ref", "mc", "mx", "ht")
LENTOS = CAMPOS_PANEL + CAMPOS_ESTADO + ("tv",)


class Completador:
    def __init__(self):
        self.reiniciar()

    def reiniciar(self):
        self.panel = None      # {np, t, campos}
        self.estado = None     # {k, campos}
        self.n = None

    def completar(self, d):
        """Completa la línea d EN EL MISMO diccionario y la devuelve."""
        n = d.get("n")
        if isinstance(n, int) and self.n is not None and n <= self.n:
            self.reiniciar()                       # el programa del ESP32 se reinició
        if isinstance(n, int):
            self.n = n
        if "md" in d:                              # línea completa
            self.panel = {"np": d.get("np"), "t": d.get("t"), "campos": {k: d.get(k) for k in CAMPOS_PANEL}}
            self.estado = {"k": d.get("k"), "campos": {k: d.get(k) for k in CAMPOS_ESTADO}}
            d["cmp"] = 0
        else:
            ok_estado = self.estado is not None and d.get("k") == self.estado["k"]
            ok_panel = self.panel is not None and d.get("np") == self.panel["np"]
            if d.get("np") == 0:
                ok_panel = ok_panel and ok_estado     # A2: antes del primer panel "est" cambia junto con k
            if ok_panel:
                for k, v in self.panel["campos"].items():
                    d.setdefault(k, v)
                ee, t0, t = self.panel["campos"].get("ee"), self.panel["t"], d.get("t")
                if isinstance(ee, int) and isinstance(t0, int) and isinstance(t, int):
                    d["ee"] = ee + (t - t0)
            if ok_estado:
                for k, v in self.estado["campos"].items():
                    d.setdefault(k, v)
            d["cmp"] = 1 if (ok_panel and ok_estado) else -1
        if "tc" in d:
            d["tv"] = 1 if d.get("tc") is not None else 0
        return d
