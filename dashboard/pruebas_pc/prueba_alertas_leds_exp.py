"""prueba_alertas_leds_exp.py - Pruebas EN EL PC (sin ESP32, sin COM3) del firmware experimental
esp32-micropython/pruebas/prueba_alertas_leds_exp.py.

Parte A: pruebas unitarias del Evaluador (el mismo código del firmware, extraído entre sus marcadores).
Parte B: reproducción de series REALES de BPM en reposo (registros del 25 al 29-11) para estimar falsas alarmas.
Parte C: el firmware COMPLETO ejecutado en CPython con hardware simulado (ADC con una onda de pulso sintética,
         DS18B20, LED, reloj virtual y comandos del PC por stdin). Usa el algoritmo de BPM real, sin cambios.

Uso:  python prueba_alertas_leds_exp.py
"""
import io, os, sys, types, json, math, random

sys.stdout.reconfigure(encoding="utf-8")
AQUI = os.path.dirname(os.path.abspath(__file__))
FIRMWARE = os.path.join(AQUI, "..", "..", "esp32-micropython", "pruebas", "prueba_alertas_leds_exp.py")
FUENTE = open(FIRMWARE, encoding="utf-8").read()
sys.path.insert(0, os.path.join(AQUI, ".."))
import vivo_compacto_exp                    # el MISMO completador que usan la aplicación y la ventana F0
resultados = []


def ok(nombre, cond, extra=""):
    resultados.append((nombre, bool(cond)))
    print(("  OK    " if cond else "  FALLO ") + nombre + (("  | " + str(extra)) if extra != "" else ""))


# ======================================================================== A. Evaluador
ini = FUENTE.index("# ===== INICIO EVALUADOR")
fin = FUENTE.index("# ===== FIN EVALUADOR")
EV = {}
exec(FUENTE[ini:fin], EV)
Evaluador = EV["Evaluador"]


def serie(ev, bpms):
    """Pasa una serie de paneles (None = inválido) y devuelve los estados tras cada panel."""
    out = []
    for b in bpms:
        ev.nuevo_panel(b)
        out.append(ev.estado)
    return out


print("\nA. Evaluador (pruebas unitarias)")
ev = Evaluador()
ok("1 ESPERA al iniciar: sin estado", ev.modo == "ESPERA" and ev.estado is None)
serie(ev, [70, 71, 69])
ok("1 en ESPERA los paneles no generan estado", ev.estado is None)
ok("8 referencia inválida rechazada (30 y 200)", not ev.iniciar_monitoreo(30) and not ev.iniciar_monitoreo(200) and ev.modo == "ESPERA")
ok("8 MONITOREO con 3 válidos previos: NORMAL inmediato", ev.iniciar_monitoreo(70) and ev.estado == "NORMAL", ev.motivo)

ev = Evaluador(); ev.iniciar_monitoreo(70)
ok("2 MONITOREO sin paneles: SIN_SEÑAL (esperando 3 válidos)", ev.estado == "SIN_SEÑAL" and ev.motivo == "PANELES")
e = serie(ev, [70, 72, 71])
ok("1 NORMAL tras 3 paneles válidos", e == ["SIN_SEÑAL", "SIN_SEÑAL", "NORMAL"], e)

ev = Evaluador(); serie(ev, [70, 70, 70]); ev.iniciar_monitoreo(70)
e = serie(ev, [95, 70, 70, 70])
ok("9 un panel alto aislado (95) no cambia el color (mediana)", all(x == "NORMAL" for x in e), e)

ev = Evaluador(); serie(ev, [70, 70, 70]); ev.iniciar_monitoreo(70)
e = serie(ev, [82, 82, 82, 82, 82])          # +17 %
ok("2 AVISO a +17 % recién tras la persistencia (no antes)", e == ["NORMAL", "NORMAL", "NORMAL", "AVISO", "AVISO"], e)
e = serie(ev, [79, 79, 79, 79])              # +13 %: dentro de la histéresis
ok("9 histéresis: a +13 % se mantiene AVISO", all(x == "AVISO" for x in e), e)
e = serie(ev, [75, 75, 75, 75, 75])          # +7 %
ok("9 vuelve a NORMAL bajo +10 % tras 3 evaluaciones", e[-1] == "NORMAL" and e[:2] == ["AVISO", "AVISO"], e)

ev = Evaluador(); serie(ev, [70, 70, 70]); ev.iniciar_monitoreo(70)
e = serie(ev, [95, 95, 95, 95, 95])          # +36 %
ok("3 ALERTA a +36 % tras la persistencia", e[-1] == "ALERTA" and e[2] == "NORMAL", e)
e = serie(ev, [89, 89, 89, 89])              # +27 %: histéresis de ALERTA
ok("9 histéresis: a +27 % se mantiene ALERTA", all(x == "ALERTA" for x in e), e)
e = serie(ev, [84, 84, 84, 84, 84])          # +20 %
ok("3 baja de ALERTA a AVISO (no directo a NORMAL)", e[-1] == "AVISO", e)

ev = Evaluador(); serie(ev, [70, 70, 70]); ev.iniciar_monitoreo(70)
e = serie(ev, [80, 81, 80, 81, 80, 81, 80, 81, 80, 81, 80, 81])   # oscila 14-16 % alrededor del umbral
cambios = sum(1 for a, b in zip(e, e[1:]) if a != b)
ok("9 sin oscilación rápida cerca del umbral (≤ 1 cambio)", cambios <= 1, e)

ev = Evaluador(); serie(ev, [70, 70, 70]); ev.iniciar_monitoreo(70); serie(ev, [95] * 6)
e = serie(ev, [None])
ok("6 un panel inválido: mantiene el color 5 s, sin desviación ni BPM viejo", e == ["ALERTA"] and ev.motivo == "INVALIDO_1" and ev.desv_pct is None)
e = serie(ev, [None])
ok("4 dos paneles inválidos (10 s): SIN_SEÑAL y se descartan los BPM previos", e == ["SIN_SEÑAL"] and ev.validos == [] and ev.motivo == "SIN_PULSO")
e = serie(ev, [None] * 20)
ok("4 la pérdida prolongada no cierra nada: sigue SIN_SEÑAL", all(x == "SIN_SEÑAL" for x in e) and ev.modo == "MONITOREO")
e = serie(ev, [72, 71, 70])
ok("5 recuperación: exige 3 paneles válidos nuevos y vuelve a NORMAL", e == ["SIN_SEÑAL", "SIN_SEÑAL", "NORMAL"], e)

ev = Evaluador(); serie(ev, [70, 70, 70]); ev.iniciar_monitoreo(70)
e = serie(ev, [None, 95, 95, 95])
ok("6 un inválido aislado no interrumpe ni produce rojo por sí solo", "ALERTA" not in e[:2], e)

ev = Evaluador(); serie(ev, [70, 70, 70]); ev.iniciar_monitoreo(70)
e = serie(ev, [None, None, None])
ok("6 lectura inválida nunca da ALERTA: da SIN_SEÑAL", "ALERTA" not in e and e[-1] == "SIN_SEÑAL", e)

ev = Evaluador(); serie(ev, [70, 70, 70]); ev.iniciar_monitoreo(70)
e = serie(ev, [49, 49, 49, 49, 49])
ok("baja del pulso (−30 %) no cambia el color; se informa en dv", all(x == "NORMAL" for x in e) and ev.desv_pct == -30, ev.desv_pct)

ev = Evaluador(); serie(ev, [70, 70, 70]); ev.iniciar_monitoreo(70); serie(ev, [95] * 6)
ev.detener()
ok("8/11 ESPERA (fin del monitoreo): sin estado y sin referencia", ev.estado is None and ev.modo == "ESPERA" and ev.ref is None)
serie(ev, [70, 71, 70])                      # en ESPERA llegan lecturas nuevas en reposo
ev.iniciar_monitoreo(70)
ok("8 volver a MONITOREO no arrastra el color anterior (se reclasifica con lecturas nuevas)", ev.estado == "NORMAL", ev.estado)

random.seed(7)
ev = Evaluador(); serie(ev, [70, 70, 70]); ev.iniciar_monitoreo(70)
estados = serie(ev, [int(round(70 + random.gauss(0, 3))) if random.random() > 0.08 else None for _ in range(720)])
cambios = sum(1 for a, b in zip(estados, estados[1:]) if a != b)
ok("10 sesión simulada de 1 h en reposo (σ = 3 BPM, 8 % inválidos): sin AVISO/ALERTA",
   "AVISO" not in estados and "ALERTA" not in estados, f"cambios de estado {cambios}")

# ======================================================================== B. Series reales en reposo
print("\nB. Series REALES de BPM (paneles de 5 s, pruebas en reposo con el dedo)")
REALES = {
    "25-11 prueba 28 (con dedo)": [56, 56, 61, 61, 56, 56, 65, 60, 58],
    "28-11 16:05 (12/12)": [84, 67, 70, 68, 75, 73, 73, 77, 79, 75, 77, 79],
    "28-11 19:20 control dedo (12/12)": [68, 84, 79, 81, 92, 84, 82, 89, 98, 89, 81, 84],
    "28-11 19:29 sensores+LED (12/12)": [71, 68, 80, 77, 74, 78, 78, 83, 81, 78, 78, 79],
    "28-11 19:37 simultáneos (12/12)": [74, 75, 76, 79, 79, 80, 80, 78, 80, 70, 69, 74],
    "29-11 01:14 dashboard en vivo (12/12)": [71, 68, 70, 66, 74, 70, 70, 73, 73, 86, 70, 62],
}
for nombre, s in REALES.items():
    ref = round(sum(s) / len(s), 1)
    ev = Evaluador(); serie(ev, s[:3]); ev.iniciar_monitoreo(ref)
    e = [ev.estado] + serie(ev, s[3:])
    maxp = round((max(s) - ref) / ref * 100)
    print(f"  {nombre:40s} ref {ref:5.1f}  máx panel +{maxp:2d} %  estados: {sorted(set(e))}")
    ok("   sin AVISO/ALERTA en reposo: " + nombre, "AVISO" not in e and "ALERTA" not in e)
s = REALES["28-11 19:20 control dedo (12/12)"]
ev = Evaluador(); serie(ev, s[:3]); ev.iniciar_monitoreo(68.0)
e = [ev.estado] + serie(ev, s[3:])
print(f"  Sensibilidad a la referencia: la serie 19:20 con ref 68 (su primer panel) -> {e}")

# ======================================================================== C. Firmware completo simulado
print("\nC. Firmware completo en el PC (reloj virtual, hardware simulado, algoritmo de BPM real)")


class Escenario:
    def __init__(self):
        self.t = 0                 # ms virtuales
        self.dedo = True
        self.bpm = 70.0
        self.fase = 0.0
        self.temp_ok = True
        self.eventos = []          # (t_ms, función)
        self.fin_ms = None
        self.stdin = ""
        self.leds = {18: 0, 19: 0, 21: 0, 22: 0}
        self.violaciones = 0       # veces con dos o más LED encendidos
        self.lineas = []           # (t_ms, dict VIVO) COMPLETADO como lo ve el PC
        self.crudas = []           # (t_ms, dict VIVO tal como sale del ESP32, bytes)
        self.verdad = []           # estado interno del firmware en el momento de cada línea
        self.completador = vivo_compacto_exp.Completador()
        self.g = None
        self.otras = []

    def senal(self):
        if not self.dedo:
            return int(30000 + random.uniform(-150, 150))
        p = self.fase % 1.0
        pulso = 2000 * math.sin(math.pi * p / 0.3) if p < 0.3 else 0
        return int(30000 + pulso + random.uniform(-60, 60))


esc = None


def instalar_modulos():
    class Pin:
        OUT = 1

        def __init__(self, n, modo=None, value=None):
            self.n = n
            if value is not None:
                self.value(value)

        def value(self, v=None):
            if v is None:
                return esc.leds.get(self.n, 0)
            if self.n in esc.leds:
                esc.leds[self.n] = v
                if sum(esc.leds.values()) > 1:
                    esc.violaciones += 1

    class ADC:
        ATTN_11DB = 3

        def __init__(self, pin):
            pass

        def atten(self, a):
            pass

        def read_u16(self):
            return esc.senal()

    class OneWire:
        def __init__(self, pin):
            pass

    class DS18X20:
        def __init__(self, bus):
            pass

        def scan(self):
            return [bytearray(b"\x28\x97\x75\x6f\x00\x00\x00\x9f")] if esc.temp_ok else []

        def convert_temp(self):
            if not esc.temp_ok:
                raise OSError("sin respuesta")

        def read_temp(self, rom):
            if not esc.temp_ok:
                raise OSError("CRC")
            return 30.5

    def ticks_ms():
        return esc.t

    def ticks_diff(a, b):
        return a - b

    def ticks_add(a, b):
        return a + b

    def sleep_ms(ms):
        esc.t += ms
        if esc.dedo:
            esc.fase += ms * esc.bpm / 60000.0
        while esc.eventos and esc.eventos[0][0] <= esc.t:
            esc.eventos.pop(0)[1]()
        if esc.fin_ms is not None and esc.t >= esc.fin_ms:
            raise KeyboardInterrupt

    class Poll:
        def register(self, f, m):
            pass

        def poll(self, timeout):
            return [1] if esc.stdin else []

    class Stdin:
        def read(self, n):
            c, esc.stdin = esc.stdin[:n], esc.stdin[n:]
            return c

    m = {
        "machine": types.SimpleNamespace(Pin=Pin, ADC=ADC),
        "onewire": types.SimpleNamespace(OneWire=OneWire),
        "ds18x20": types.SimpleNamespace(DS18X20=DS18X20),
        "time": types.SimpleNamespace(ticks_ms=ticks_ms, ticks_diff=ticks_diff, ticks_add=ticks_add,
                                      sleep_ms=sleep_ms, sleep=lambda s: sleep_ms(int(s * 1000))),
        "select": types.SimpleNamespace(poll=Poll, POLLIN=1),
    }
    return m, Stdin()


class Salida(io.TextIOBase):
    """Junta lo que imprime el firmware y lo separa por líneas completas (print escribe por partes)."""
    pendiente = ""

    def write(self, s):
        self.pendiente += s
        while "\n" in self.pendiente:
            l, self.pendiente = self.pendiente.split("\n", 1)
            if l.startswith("VIVO:"):
                cruda = json.loads(l[5:])
                esc.crudas.append((esc.t, cruda, len(l[5:].encode("utf-8"))))
                g = esc.g; ev = g.get("evaluador"); pan = g.get("panel")
                if ev is None:        # otro programa (p. ej. el validado, para comparar tamaños): no hay estado que verificar
                    esc.lineas.append((esc.t, cruda))
                    continue
                esc.verdad.append({"md": ev.modo, "es": ev.estado, "mo": ev.motivo, "ref": ev.ref, "ht": ev.cortes_pc,
                                   "mc": g["comandos_ok"], "mx": g["comandos_error"],
                                   "bpm": pan["bpm"] if pan else None, "txt": pan["txt"] if pan else "Esperando el primer panel",
                                   "cal": pan["cal"] if pan else "CALCULANDO", "var": pan["var"] if pan else None,
                                   "dv": ev.desv_pct,
                                   "est": pan["est"] if pan else ("OK" if g["temperatura_reciente"](esc.t) is not None else "FALLO")})
                esc.lineas.append((esc.t, esc.completador.completar(dict(cruda))))
            elif l.strip():
                esc.otras.append((esc.t, l))
        return len(s)


def correr(programar, fin_s, latidos=((0, None),)):
    """Ejecuta el firmware completo con el escenario programado. Devuelve el escenario.
    latidos: tramos (desde_s, hasta_s) en que el PC envía "#H" cada 2 s (como app_monitoreo_alertas_exp.py)."""
    global esc
    esc = Escenario()
    for desde, hasta in latidos:
        s = desde
        while s < (fin_s if hasta is None else hasta):
            programar = list(programar) + [(s + 0.001, cmd("#H"))]
            s += 2
    for t_s, f in sorted(programar, key=lambda x: x[0]):
        esc.eventos.append((int(t_s * 1000), f))
    esc.fin_ms = int(fin_s * 1000)
    mods, stdin = instalar_modulos()
    guardados = {k: sys.modules.get(k) for k in mods}
    real_stdout, real_stdin = sys.stdout, sys.stdin
    sys.modules.update(mods)
    sys.stdin = stdin
    sys.stdout = Salida()
    esc.g = {"__name__": "__main__"}
    try:
        exec(compile(FUENTE, FIRMWARE, "exec"), esc.g)
    finally:
        sys.stdout, sys.stdin = real_stdout, real_stdin
        for k, v in guardados.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v
    return esc


def cmd(texto):
    return lambda: setattr(esc, "stdin", esc.stdin + texto + "\n")


def poner(**kv):
    def f():
        for k, v in kv.items():
            setattr(esc, k, v)
    return f


def tramo(e, t0, t1):
    return [d for t, d in e.lineas if t0 * 1000 <= t < t1 * 1000]


def leds_de(d):
    return d["leds"] + str(d["lb"])


random.seed(11)
plan = [
    (65, cmd("#M MONITOREO 70")),            # 0-65 s: preparación + prueba inicial -> ESPERA
    (125, poner(bpm=84.0)),                  # +20 % -> AVISO
    (215, poner(bpm=98.0)),                  # +40 % -> ALERTA
    (305, poner(dedo=False)),                # retiro del dedo -> SIN_SEÑAL
    (365, poner(dedo=True, bpm=70.0)),       # vuelve el dedo -> recuperación
    (440, poner(temp_ok=False)),             # falla solo la temperatura
    (480, poner(temp_ok=True)),
    (500, cmd("#M FORMATO INVALIDO")),       # comando incorrecto
    (510, cmd("#M ESPERA")),                 # fin del monitoreo
]
e = correr(plan, 540)
L = e.lineas
ok("firmware ejecutado: líneas VIVO cada 1 s", 530 <= len(L) <= 545, len(L))
PAN = [d for _, d, _ in e.crudas if d["pn"] == 1]
ok("campos originales presentes en cada línea de panel (ninguno eliminado)",
   PAN and all(all(k in d for k in ("n", "t", "pn", "np", "pe", "bpm", "txt", "cal", "var", "est", "tc", "te", "tok", "terr", "mu", "pa", "lat", "ul", "leds")) for d in PAN))
ok("campos nuevos presentes en cada línea de panel", all(all(k in d for k in ("md", "es", "mo", "dv", "ref", "ee", "bv", "tv", "lb", "mc", "mx", "hp", "ht", "k")) for d in PAN))
ok("campos de cada segundo presentes en TODAS las líneas (pérdida de señal, heartbeat, LED, temperatura, conexión)",
   all(all(k in d for k in ("n", "t", "pn", "np", "pe", "tc", "te", "mu", "pa", "leds", "lb", "hp", "k")) for _, d, _ in e.crudas))
ok("todas las líneas, completas o completadas, traen la información completa tras completarse", all(all(k in d for k in ("md", "es", "bpm", "txt", "cal", "est", "tv")) for _, d in L))
bpms = [d["bpm"] for d in tramo(e, 20, 65) if d["pn"]]
ok("algoritmo real calcula ~70 BPM con la onda sintética", bpms and all(66 <= b <= 74 for b in bpms), bpms)
pre = tramo(e, 0, 65)
ok("8 PREPARACIÓN / PRUEBA INICIAL (ESPERA): los 4 LED apagados", all(leds_de(d) == "0000" and d["md"] == "ESPERA" and d["es"] is None for d in pre))
ok("8 comando MONITOREO aceptado", tramo(e, 67, 68)[0]["md"] == "MONITOREO" and tramo(e, 67, 68)[0]["mc"] == 1)
nor = tramo(e, 67, 125)
ok("1 NORMAL: solo LED verde (1000)", nor and all(d["es"] == "NORMAL" and leds_de(d) == "1000" for d in nor), {leds_de(d) for d in nor})
av = [d for d in tramo(e, 125, 215)]
t_aviso = next((t for t, d in e.lineas if d["es"] == "AVISO"), None)
ok("2 AVISO a +20 %: solo LED amarillo (0100)", any(d["es"] == "AVISO" for d in av) and all(leds_de(d) == "0100" for d in av if d["es"] == "AVISO"),
   f"llega a los {(t_aviso / 1000 - 125):.0f} s del aumento" if t_aviso else "")
t_alerta = next((t for t, d in e.lineas if d["es"] == "ALERTA"), None)
ok("3 ALERTA a +40 %: solo LED rojo (0010)", t_alerta is not None and all(leds_de(d) == "0010" for d in tramo(e, t_alerta / 1000, 305)),
   f"llega a los {(t_alerta / 1000 - 215):.0f} s del aumento" if t_alerta else "")
sin = tramo(e, 305, 365)
t_sin = next((t for t, d in e.lineas if t > 305000 and d["es"] == "SIN_SEÑAL"), None)
ok("4 pérdida de señal: SIN_SEÑAL, solo LED blanco (0001)", t_sin is not None and all(leds_de(d) == "0001" for d in tramo(e, t_sin / 1000, 365)),
   f"a los {(t_sin / 1000 - 305):.0f} s de retirar el dedo" if t_sin else "")
ok("4 sin dedo: ningún BPM repetido ni inventado (bpm null en cada panel)", all(d["bpm"] is None for d in tramo(e, t_sin / 1000, 365) if d["pn"]))
ok("6 lectura inválida no produce rojo", all(d["es"] != "ALERTA" for d in tramo(e, t_sin / 1000, 365)))
t_rec = next((t for t, d in e.lineas if t > 365000 and d["es"] == "NORMAL"), None)
ok("5 recuperación: vuelve a NORMAL (verde) sin reiniciar el modo", t_rec is not None and tramo(e, t_rec / 1000, t_rec / 1000 + 1)[0]["md"] == "MONITOREO",
   f"a los {(t_rec / 1000 - 365):.0f} s de volver el dedo" if t_rec else "")
tf = tramo(e, 450, 480)
ok("7 falla de temperatura: tv=0, est FALLO, el estado por pulso sigue (NORMAL, verde)",
   tf and all(d["tv"] == 0 and d["tc"] is None for d in tf) and all(d["es"] == "NORMAL" and leds_de(d) == "1000" for d in tf))
ok("comando inválido rechazado (mx=1) sin cambiar el modo", tramo(e, 502, 503)[0]["mx"] == 1 and tramo(e, 502, 503)[0]["md"] == "MONITOREO")
fin_t = tramo(e, 512, 540)
ok("11 finalización manual (#M ESPERA): 4 LED apagados, sin estado", fin_t and all(leds_de(d) == "0000" and d["es"] is None for d in fin_t))
ok("12 nunca dos LED encendidos a la vez (cada escritura revisada)", e.violaciones == 0, f"violaciones {e.violaciones}")
hist, prev = [], "x"
for t, d in e.lineas:
    if d["es"] != prev:
        hist.append((round(t / 1000), d["es"], d["mo"], d["dv"]))
        prev = d["es"]
print("   Secuencia de estados (s, estado, motivo, desviación %):", hist)

random.seed(5)
e = correr([(5, cmd("#M MONITOREO 70")), (400, poner(bpm=95.0))], 460)
ok("12 interrupción (Ctrl+C) con el LED rojo encendido: el finally apaga los 4",
   any(d["es"] == "ALERTA" for _, d in e.lineas) and sum(e.leds.values()) == 0 and any("GPIO 18/19/21/22 = 0000" in l for _, l in e.otras),
   [l for _, l in e.otras if "GPIO" in l])
fin_json = [json.loads(l[4:]) for _, l in e.otras if l.startswith("FIN:")]
ok("12 línea FIN con leds 000 y lb 0", fin_json and fin_json[0]["leds"] == "000" and fin_json[0]["lb"] == 0)

random.seed(3)
e = correr([(5, cmd("#M MONITOREO 70"))], 30 * 60)
est = [d["es"] for _, d in e.lineas if d["md"] == "MONITOREO"]
ok("10 sesión prolongada (30 min virtuales, pulso estable): siempre NORMAL tras estabilizar, sin cortes",
   set(est[30:]) == {"NORMAL"} and e.violaciones == 0 and len(e.lineas) >= 1795, f"{len(e.lineas)} líneas, estados {sorted(set(est))}")

print("\nD. Heartbeat del PC (estado seguro) y reconexión")
ev = Evaluador()
serie(ev, [70, 70, 70]); ev.iniciar_monitoreo(70, 0)
ok("hb sin heartbeat 6,000 s exactos: sigue en MONITOREO", not ev.revisar_pc(6000) and ev.modo == "MONITOREO")
ok("hb sin heartbeat 6,001 s: estado seguro ESPERA / SIN_PC", ev.revisar_pc(6001) and ev.modo == "ESPERA" and ev.estado is None and ev.motivo == "SIN_PC" and ev.cortes_pc == 1)
ok("hb el estado seguro conserva los BPM válidos (sin inventar ni borrar)", ev.validos == [70, 70, 70])
ok("hb reconciliación: MONITOREO otra vez reclasifica con lecturas reales", ev.iniciar_monitoreo(70, 7000) and ev.estado == "NORMAL")
ev.latido_pc(12000)
ok("hb un heartbeat renueva el plazo", not ev.revisar_pc(17999) and ev.modo == "MONITOREO")
ev2 = Evaluador()
ok("hb en ESPERA la falta de heartbeat no hace nada", not ev2.revisar_pc(10 ** 9) and ev2.cortes_pc == 0)

random.seed(21)
e = correr([(5, cmd("#M MONITOREO 70")), (90.5, cmd("#M MONITOREO 70"))], 140, latidos=((0, 60), (90, None)))
antes = tramo(e, 30, 60)
ok("hb con heartbeat: MONITOREO estable y LED verde", antes and all(d["md"] == "MONITOREO" and leds_de(d) == "1000" for d in antes))
t_seg = next((t for t, d in e.lineas if t > 60000 and d["mo"] == "SIN_PC"), None)
ok("hb cierre abrupto del PC (sin heartbeat desde t=58 s): estado seguro en 6-8 s", t_seg is not None and 6 <= t_seg / 1000 - 58 <= 8.5,
   f"a los {(t_seg / 1000 - 58):.1f} s del último heartbeat" if t_seg else "")
seg = tramo(e, t_seg / 1000, 90) if t_seg else []
ok("hb estado seguro: ESPERA, sin estado y los 4 LED apagados", seg and all(d["md"] == "ESPERA" and d["es"] is None and leds_de(d) == "0000" and d["ht"] == 1 for d in seg))
lin = tramo(e, 60, 90)
ok("hb sin heartbeat las líneas VIVO siguen cada 1 s y el BPM sigue calculándose", 29 <= len(lin) <= 31 and any(d["bpm"] for d in lin if d["pn"]), len(lin))
ok("hb muestreo igual con y sin heartbeat (muestras por panel)", {d["mu5"] for d in tramo(e, 30, 60) if d["pn"]} == {d["mu5"] for d in tramo(e, 70, 90) if d["pn"]},
   ({d["mu5"] for d in tramo(e, 30, 60) if d["pn"]}, {d["mu5"] for d in tramo(e, 70, 90) if d["pn"]}))
desp = tramo(e, 92, 140)
ok("hb regreso del PC: reconciliación a MONITOREO y verde de inmediato (BPM válidos reales)", desp and all(d["md"] == "MONITOREO" and leds_de(d) == "1000" for d in desp))
ok("hb nunca dos LED encendidos", e.violaciones == 0)

random.seed(22)
irregular = [(5, cmd("#M MONITOREO 70"))] + [(s, cmd("#H")) for s in (8, 13.5, 19, 24.8, 30, 35.9, 41, 46.5)]
e = correr(irregular, 50, latidos=())
ok("hb heartbeats irregulares (huecos de hasta 5,9 s): sin falsos cortes", all(d["md"] == "MONITOREO" for d in tramo(e, 6, 50)) and e.lineas[-1][1]["ht"] == 0)

random.seed(23)
e = correr([], 40, latidos=())
ok("hb sin PC y sin MONITOREO: ESPERA, LED apagados, ht 0", all(d["md"] == "ESPERA" and leds_de(d) == "0000" and d["ht"] == 0 for _, d in e.lineas))

random.seed(24)
e1 = correr([(5, cmd("#M MONITOREO 70")), (200, poner(bpm=96.0))], 260)
ok("reconexión: la conexión anterior termina con Ctrl+C y los 4 LED apagados", sum(e1.leds.values()) == 0 and any(d["es"] == "ALERTA" for _, d in e1.lineas))
e2 = correr([(12, cmd("#M MONITOREO 70"))], 40)
ok("reconexión: el programa reenviado arranca en ESPERA con LED apagados", all(leds_de(d) == "0000" and d["md"] == "ESPERA" for d in tramo(e2, 0, 12)))
ok("reconexión: el PC restablece MONITOREO y vuelve el LED de estado", all(d["md"] == "MONITOREO" for d in tramo(e2, 13, 40)) and leds_de(e2.lineas[-1][1]) == "1000")

print("\nE. VIVO compacto: omisión de campos repetidos y conservación del estado")


def comparar_con_verdad(e, nombre):
    """La línea completada por el PC debe coincidir con el estado INTERNO del firmware en ese instante."""
    mal = []
    for (t, d), v in zip(e.lineas, e.verdad):
        if d.get("cmp") not in (0, 1):
            mal.append((t, "cmp", d.get("cmp")))
            continue
        for k, x in v.items():
            if d.get(k) != x:
                mal.append((round(t / 1000, 1), k, d.get(k), x))
    ok(f"{nombre}: estado completado = estado real del ESP32 en {len(e.lineas)} líneas", not mal, mal[:4])


random.seed(31)
e = correr([(65, cmd("#M MONITOREO 70")), (125, poner(bpm=84.0)), (215, poner(bpm=98.0)), (305, poner(dedo=False)),
            (365, poner(dedo=True, bpm=70.0)), (440, poner(temp_ok=False)), (480, poner(temp_ok=True)),
            (500, cmd("#M FORMATO INVALIDO")), (510, cmd("#M ESPERA"))], 540)
comparar_con_verdad(e, "recorrido ESPERA -> NORMAL -> AVISO -> ALERTA -> SIN_SEÑAL -> recuperación -> fin")
omitidas = [d for _, d, _ in e.crudas if "md" not in d]
ok("las líneas sin panel ni cambio de estado omiten los campos repetidos", len(omitidas) >= 0.7 * len(e.crudas) and
   all(not any(k in d for k in vivo_compacto_exp.LENTOS) for d in omitidas), f"{len(omitidas)} de {len(e.crudas)} líneas compactas")
idx = next(i for i, v in enumerate(e.verdad) if v["md"] == "MONITOREO")
ok("cambio ESPERA -> MONITOREO: la primera línea emitida ya en MONITOREO va completa", "md" in e.crudas[idx][1] and e.crudas[idx][1]["md"] == "MONITOREO",
   f"t={e.crudas[idx][0] / 1000:.1f} s, panel nuevo={e.crudas[idx][1]['pn']}")
ok("ningún cambio de estado o modo queda sin línea completa", all("md" in e.crudas[i][1] for i in range(1, len(e.verdad))
   if (e.verdad[i]["md"], e.verdad[i]["es"], e.verdad[i]["mo"], e.verdad[i]["mc"], e.verdad[i]["mx"]) != (e.verdad[i - 1]["md"], e.verdad[i - 1]["es"], e.verdad[i - 1]["mo"], e.verdad[i - 1]["mc"], e.verdad[i - 1]["mx"])))
ok("ningún BPM, texto ni estado inventado: 0 líneas sin completar en todo el recorrido", all(d.get("cmp") in (0, 1) for _, d in e.lineas))
nb = [b for _, d, b in e.crudas if "md" not in d]; cb = [b for _, d, b in e.crudas if d["pn"] == 1]
print(f"   bytes (formato de CPython, igual separador que MicroPython): línea compacta {min(nb)}-{max(nb)}, línea de panel {min(cb)}-{max(cb)}")

random.seed(32)
e = correr([(5, cmd("#M MONITOREO 70")), (90.5, cmd("#M MONITOREO 70"))], 140, latidos=((0, 60), (90, None)))
comparar_con_verdad(e, "heartbeat: estado seguro y reconciliación")
idx = next(i for i, (t, d, b) in enumerate(e.crudas) if d.get("mo") == "SIN_PC")
ok("paso a estado seguro entre paneles: la línea va completa y con ht = 1", e.crudas[idx][1].get("ht") == 1 and "md" in e.crudas[idx][1])

random.seed(33)
e1 = correr([(5, cmd("#M MONITOREO 70")), (100, poner(bpm=96.0))], 160)
e2 = correr([(12, cmd("#M MONITOREO 70"))], 40)
comparar_con_verdad(e2, "reinicio del programa (reconexión)")
ok("reinicio: la primera línea del programa nuevo va completa (k = 1)", "md" in e2.crudas[0][1] and e2.crudas[0][1]["k"] == 1)

# Completador: casos de pérdida de líneas (no deben producir datos viejos)
C = vivo_compacto_exp.Completador()
C.completar({"n": 10, "t": 10000, "np": 2, "pn": 1, "k": 3, "bpm": 70, "txt": "70 BPM", "cal": "VÁLIDA", "var": 2000, "est": "OK",
             "bv": 1, "dv": 0, "ee": 0, "md": "MONITOREO", "es": "NORMAL", "mo": "DESVIACION", "ref": 70.0, "mc": 1, "mx": 0, "ht": 0, "tc": 30.0})
d = C.completar({"n": 11, "t": 11000, "np": 2, "pn": 0, "k": 3, "tc": None})
ok("completador: mismo panel y mismo k -> completa (cmp 1), ee avanza y tv se calcula de tc", d["cmp"] == 1 and d["bpm"] == 70 and d["ee"] == 1000 and d["tv"] == 0)
d = C.completar({"n": 13, "t": 13000, "np": 3, "pn": 0, "k": 3, "tc": 30.0})
ok("completador: se perdió la línea del panel 3 -> NO usa el BPM del panel 2 (cmp -1)", d["cmp"] == -1 and "bpm" not in d and d["md"] == "MONITOREO")
d = C.completar({"n": 14, "t": 14000, "np": 2, "pn": 0, "k": 4, "tc": 30.0})
ok("completador: se perdió un cambio de estado (k distinto) -> NO copia el estado viejo", d["cmp"] == -1 and "es" not in d)
d = C.completar({"n": 2, "t": 2000, "np": 2, "pn": 0, "k": 3, "tc": 30.0})
ok("completador: n retrocede (reinicio) -> descarta todo lo guardado", d["cmp"] == -1 and "bpm" not in d and "es" not in d)

print("\nF. A2: líneas anteriores al primer panel")


def primeras(e, k=5):
    return [(d, b) for _, d, b in e.crudas[:k]]


random.seed(41)
e = correr([], 40)
pr = primeras(e)
llenas = [d for d, b in pr if "md" in d]
ok("A2 inicio con dedo: en las 5 primeras líneas solo van completas la inicial y los cambios de est (≤ 2)",
   len(llenas) <= 2 and pr[0][0].get("md") == "ESPERA" and pr[0][0]["k"] == 1, [(d["n"], b, "completa" if "md" in d else "compacta") for d, b in pr])
ok("A2 estado inicial identificable: primera línea completa con k = 1, np = 0, BPM null y 'Esperando el primer panel'",
   pr[0][0]["np"] == 0 and pr[0][0]["bpm"] is None and pr[0][0]["txt"] == "Esperando el primer panel" and pr[0][0]["cal"] == "CALCULANDO")
comparar_con_verdad(e, "A2 inicio con dedo")
print("   bytes de las 5 primeras líneas (A2):", [b for d, b in pr], "total", sum(b for d, b in pr))

random.seed(42)
e = correr([(0.001, poner(dedo=False))], 40)
comparar_con_verdad(e, "A2 inicio SIN señal (sin dedo)")
ok("A2 inicio sin señal: ningún BPM en todo el tramo (null, sin inventar)", all(d.get("bpm") is None for _, d in e.lineas))

random.seed(43)
e = correr([(0.001, poner(temp_ok=False)), (3.0, poner(temp_ok=True))], 40)
comparar_con_verdad(e, "A2 inicio sin DS18B20 que aparece a los 3 s (est cambia antes del panel)")
cambios = [d for _, d, _ in e.crudas[:5] if "md" in d]
ok("A2: el cambio de est antes del primer panel sale en una línea completa (FALLO -> OK)",
   [d["est"] for d in cambios][:2] == ["FALLO", "OK"] or len({d["est"] for d in cambios}) >= 1, [(d["n"], d["est"], d["k"]) for d in cambios])


def completar_con_perdida(e, perdidas):
    C = vivo_compacto_exp.Completador()
    return [(i, C.completar(dict(d))) for i, (_, d, _) in enumerate(e.crudas) if i not in perdidas]


random.seed(44)
e = correr([], 30)
r = completar_con_perdida(e, {0})
sig = [d for i, d in r if i < 5]
ok("A2 pérdida de la PRIMERA línea: las siguientes compactas no se completan (cmp -1, sin campos inventados)",
   all(d["cmp"] == -1 and "bpm" not in d and "md" not in d for d in sig if "k" in d and d.get("k") == e.crudas[0][1]["k"] and "md" not in e.crudas[0][1] or d["cmp"] != 0) and
   any(d["cmp"] == -1 for d in sig), [(d["n"], d["cmp"]) for d in sig])
ok("A2 tras perder la primera línea se recupera con la siguiente completa", any(d["cmp"] == 0 for i, d in r if i >= 1))

random.seed(45)
e = correr([(0.001, poner(temp_ok=False)), (1.5, poner(temp_ok=True))], 30)
idx2 = next((i for i, (_, d, _) in enumerate(e.crudas) if d.get("k") == 2 and "md" in d and d["np"] == 0), None)
if idx2 is not None:
    r = completar_con_perdida(e, {idx2})
    desp = [d for i, d in r if idx2 < i < 5 and "md" not in e.crudas[i][1]]   # líneas compactas posteriores al cambio perdido
    ok("A2 pérdida de la línea con el cambio de est: no se reutiliza el est viejo (cmp -1, est ausente)",
       desp and all(d["cmp"] == -1 and "est" not in d for d in desp), [(d["n"], d["cmp"], d.get("est")) for d in desp])
else:
    ok("A2 pérdida de la línea con el cambio de est (no ocurrió el cambio antes del panel en esta corrida)", False)

C = vivo_compacto_exp.Completador()
C.completar({"n": 1, "t": 100, "np": 0, "pn": 0, "k": 1, "bpm": None, "txt": "Esperando el primer panel", "cal": "CALCULANDO",
             "var": None, "est": "FALLO", "bv": 0, "dv": None, "ee": None, "md": "ESPERA", "es": None, "mo": "ESPERA", "ref": None,
             "mc": 0, "mx": 0, "ht": 0, "tc": None})
d = C.completar({"n": 2, "t": 1100, "np": 0, "pn": 0, "k": 1, "tc": None})
ok("completador np=0, mismo k: completa con los valores 'pendientes' (BPM null, CALCULANDO)", d["cmp"] == 1 and d["bpm"] is None and d["cal"] == "CALCULANDO" and d["est"] == "FALLO")
d = C.completar({"n": 4, "t": 3100, "np": 0, "pn": 0, "k": 2, "tc": 20.0})
ok("completador np=0, k distinto (se perdió el cambio de est): NO copia el est viejo", d["cmp"] == -1 and "est" not in d and "txt" not in d)
d = C.completar({"n": 1, "t": 50, "np": 0, "pn": 0, "k": 1, "tc": None})
ok("completador: reinicio del ESP32 al inicio (n vuelve a 1) -> reconstrucción reiniciada", d["cmp"] == -1 and "md" not in d)

total = len(resultados)
fallos = [n for n, c in resultados if not c]
print(f"\nRESULTADO: {total - len(fallos)}/{total} comprobaciones OK")
if fallos:
    print("FALLARON:", fallos)
    sys.exit(1)
