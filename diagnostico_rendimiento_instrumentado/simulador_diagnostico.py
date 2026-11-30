"""simulador_diagnostico.py - Transporte SIMULADO para la ventana de diagnóstico (sin ESP32, sin COM3).

Ejecuta la COPIA INSTRUMENTADA real (firmware_instrumentado_exp.py) con el hardware simulado del banco de pruebas
existente (dashboard/pruebas_pc/prueba_alertas_leds_exp.py: onda de pulso sintética, DS18B20, LED, reloj virtual).
El banco se carga en memoria sin modificar su archivo; cada simulación tiene su propio banco. El firmware recibe su
propio __import__, print y sys.stdin: NO se reemplazan sys.modules, sys.stdout ni sys.stdin del proceso.
TODO lo que produce es SIMULADO: el pulso es una onda sintética, no una persona.

Escenarios: lista de (cuándo, acción, valor). "cuándo" es un tiempo del firmware simulado (s) o "cmd:<prefijo>"
(se dispara cuando el PC envía un comando con ese prefijo). Además de los escenarios básicos, la auditoría
(30-11-2026) agrega inyección de fallas de comunicación y bloqueos (ver FALLAS).
"""
import builtins, json, os, queue, random, sys, threading, time, types

AQUI = os.path.dirname(os.path.abspath(__file__))
PROYECTO = os.path.abspath(os.path.join(AQUI, ".."))
SUITE = os.path.join(PROYECTO, "dashboard", "pruebas_pc", "prueba_alertas_leds_exp.py")
sys.path.insert(0, os.path.join(PROYECTO, "dashboard"))
import vivo_compacto_exp                                   # noqa: E402
from controlador_diagnostico import FIRMWARE               # noqa: E402

# Con rapidez 1: preparación ~1-6 s, fase A ~6-66 s, fase B ~66-126 s del firmware simulado.
ESCENARIOS = {
    "normal": [],
    "colores": [(75, "bpm", 84.0), (100, "bpm", 98.0)],                 # NORMAL -> AVISO -> ALERTA (solo simulación)
    "sin_senal": [(30, "dedo", False), (45, "dedo", True), (85, "dedo", False), (100, "dedo", True)],
    "corte": [(40, "corte", 8.0)],                                       # 8 s (< 12 s de corte de seguridad): visible a x12
    "desconexion": [(50, "desconexion", None)],
    "falla_adc": [(90, "falla_adc", None)],
    "falla_conexion": [],
    # ---- auditoría: fallas de comunicación y bloqueos
    "carga_bloqueada": [],                                               # la carga nunca termina ni envía VIVO
    "escritura_bloqueada": [(30, "bloquear_escritura", None)],           # write() del PC no vuelve nunca
    "ctrl_c_falla": [(0, "ctrl_c_falla", None)],                         # escribir Ctrl+C lanza una excepción
    "no_confirma_espera": [(0, "ignorar", "#M ESPERA")],                 # el ESP32 no recibe "#M ESPERA"
    "congelado": [(30, "congelar", None)],                               # el firmware deja de enviar y de leer
    "mon_sin_respuesta": [("cmd:#M MONITOREO", "congelar", None)],       # tras el comando, silencio total
    "mon_responde_espera": [(0, "ignorar", "#M MONITOREO")],             # sigue informando ESPERA
    "mon_confirmacion_antigua": [(0, "ignorar", "#M MONITOREO"), ("cmd:#M MONITOREO", "linea_antigua", None)],
    "mon_linea_incompleta": [("cmd:#M MONITOREO", "perder_completa", 1)],  # se pierde la línea completa del cambio
    "mon_ref_distinta": [(0, "cambiar_ref", "75.0")],                    # el ESP32 recibe otra referencia
    "desconexion_cambio_modo": [("cmd:#M MONITOREO", "desconexion", None)],
    "perder_hb": [(80, "ignorar", "#H")],                                # en MONITOREO -> estado seguro SIN_PC
    "reinicio": [(85, "reiniciar", None)],                               # el programa del ESP32 vuelve a empezar
    # ---- D1-R2: validación previa del pulso (tiempos SIN desplazamiento: la validación empieza en ~1 s)
    "sin_pulso": [(0.001, "dedo", False)],                               # nunca hay pulso -> NO_INICIADA a los 120 s
    "pulso_tardio": [(0.001, "dedo", False), (25, "dedo", True)],        # el dedo llega tarde
    "pierde_en_prep": [(16, "dedo", False), (24, "dedo", True)],         # se pierde en la cuenta regresiva
    # ---- indicador de calidad de señal (30-11): amplitud del pulso SIMULADO (factor sobre la onda sintética)
    "amp_baja": [(0.001, "amplitud", 0.62)],                             # variación < 1500 (P7: SEÑAL DÉBIL)
    "amp_justa": [(0.001, "amplitud", 0.84)],                            # variación 1500-1799
    "amp_alta": [],                                                      # variación ≥ 1800 (onda normal del banco)
    # amplitud alta pero latidos irregulares: el ritmo simulado alterna 70 <-> 115 BPM cada 0,7 s
    "amp_irregular": [(round(2 + 0.7 * i, 1), "bpm", 115.0 if i % 2 == 0 else 70.0) for i in range(60)],
    "amp_reinicio": [(9.8, "amplitud", 0.55), (15.2, "amplitud", 1.0)],  # válido, válido, débil (panel 10-15 s), válido ...
}
# D1-R2 agregó VALIDANDO_PULSO (≈ 15-16 s del firmware antes de la preparación). Los escenarios anteriores se
# diseñaron con la fase A empezando a ~6 s: sus eventos temporales (t > 0) se desplazan para caer en las mismas fases.
DESPLAZAMIENTO_VALIDACION = 16
SIN_DESPLAZAMIENTO = {"sin_pulso", "pulso_tardio", "pierde_en_prep", "amp_baja", "amp_justa", "amp_alta", "amp_irregular", "amp_reinicio"}
_CODIGO_BANCO = None


def cargar_banco():
    """Espacio de nombres NUEVO con las piezas del banco (Escenario, instalar_modulos); cabecera + sección C."""
    global _CODIGO_BANCO
    if _CODIGO_BANCO is None:
        s = open(SUITE, encoding="utf-8").read()
        cab = s.split("# ======================================================================== A. Evaluador")[0]
        sec_c = s.split("# ======================================================================== C. Firmware completo simulado")[1].split("random.seed(11)")[0]
        cab = cab.replace('sys.stdout.reconfigure(encoding="utf-8")', "")
        sec_c = sec_c.replace('print("\\nC. Firmware completo en el PC (reloj virtual, hardware simulado, algoritmo de BPM real)")', "")
        assert "print(" not in sec_c.split("class Escenario")[0], "la sección C cambió: revisar"
        _CODIGO_BANCO = compile(cab + "\n" + sec_c, SUITE, "exec")
    H = {"__name__": "banco_diagnostico", "__file__": SUITE}
    exec(_CODIGO_BANCO, H)
    return H


class _Fin(BaseException):
    """Termina el hilo simulado (cierre del PC o desconexión). No lo captura 'except Exception' del firmware."""


class _Reinicio(BaseException):
    """El programa del ESP32 simulado vuelve a empezar (como tras un reinicio de la placa)."""


class TransporteSimulado:
    simulado = True

    def __init__(self, escenario="normal", rapidez=1.0, semilla=1, retardo_conexion=1.5):
        if escenario not in ESCENARIOS:
            raise ValueError("escenario desconocido: " + escenario)
        self.escenario, self.rapidez, self.semilla, self.retardo = escenario, float(rapidez), semilla, retardo_conexion
        self.cola = queue.Queue(); self.cmds = queue.Queue()
        self.completador = vivo_compacto_exp.Completador()
        self.activo = False; self.terminado = False; self.error = None; self.puerto_cerrado = False
        self._ctrl_c = False; self._matar = threading.Event(); self._corte_hasta = None; self._desconectado = False
        self._ignorar = set(); self._cambiar_ref = None; self._bloquear_escritura = False; self._ctrl_c_falla = False
        self._congelado = False; self._perder_completa = 0; self._reiniciar = False
        self._ultima_completa = None                # para fabricar una "línea antigua"
        self._amplitud = 1.0                        # factor de la onda simulada (solo escenarios amp_*)
        self.recibidos_por_firmware = []; self.descartados = []; self.intentos_ctrl_c = 0; self.cancelado_en_carga = False
        desp = 0 if escenario in SIN_DESPLAZAMIENTO else DESPLAZAMIENTO_VALIDACION
        self._t_plan = sorted([((x[0] + desp) if x[0] > 0 else x[0],) + tuple(x[1:]) for x in ESCENARIOS[escenario]
                               if not isinstance(x[0], str)], key=lambda x: x[0])
        self._t_cmd = [x for x in ESCENARIOS[escenario] if isinstance(x[0], str)]
        for t, accion, valor in [x for x in self._t_plan if x[0] == 0]:
            self._aplicar(accion, valor)
        self._t_plan = [x for x in self._t_plan if x[0] != 0]
        self.hilo = None

    # ---- interfaz común con TransporteReal
    def iniciar(self):
        self.hilo = threading.Thread(target=self._ejecutar, daemon=True)
        self.hilo.start()

    def enviar(self, texto):
        if self._bloquear_escritura:
            self._matar.wait()                       # como un write() de puerto que no vuelve
            raise OSError("escritura cancelada al cerrar el puerto (SIMULADO)")
        if not self.activo or self.terminado:
            return False
        for cuando, accion, valor in list(self._t_cmd):
            if texto.startswith(cuando[4:]):
                self._t_cmd.remove((cuando, accion, valor))
                self._aplicar(accion, valor)
        if self._desconectado or self._corte_hasta is not None or self._congelado or \
                any(texto.startswith(p) for p in self._ignorar):
            self.descartados.append(texto)
            return True                              # el PC no sabe que se perdió (como un cable real)
        if self._cambiar_ref and texto.startswith("#M MONITOREO"):
            texto = "#M MONITOREO " + self._cambiar_ref
        self.cmds.put(texto + "\n")
        return True

    def ctrl_c(self):
        self.intentos_ctrl_c += 1
        if self._bloquear_escritura:
            self._matar.wait()
            raise OSError("Ctrl+C cancelado al cerrar el puerto (SIMULADO)")
        if self._ctrl_c_falla:
            raise OSError("fallo al escribir Ctrl+C en el puerto (SIMULADO)")
        if not self._desconectado and not self._congelado:
            self._ctrl_c = True

    def cancelar_carga(self):
        """Cancelación durante la carga: no espera ninguna respuesta del ESP32."""
        self.cancelado_en_carga = True
        self._matar.set()

    def leer(self):
        out = []
        while True:
            try:
                out.append(self.cola.get_nowait())
            except queue.Empty:
                return out

    def cerrar(self):
        self._matar.set()
        if self.hilo:
            self.hilo.join(timeout=3)
        self.puerto_cerrado = not (self.hilo and self.hilo.is_alive())

    # ---- fallas
    def _aplicar(self, accion, valor):
        if accion == "ignorar":
            self._ignorar.add(valor)
        elif accion == "cambiar_ref":
            self._cambiar_ref = valor
        elif accion == "bloquear_escritura":
            self._bloquear_escritura = True
        elif accion == "ctrl_c_falla":
            self._ctrl_c_falla = True
        elif accion == "congelar":
            self._congelado = True
        elif accion == "desconexion":
            self._desconectado = True
        elif accion == "perder_completa":
            self._perder_completa = valor
        elif accion == "reiniciar":
            self._reiniciar = True
        elif accion == "linea_antigua" and self._ultima_completa:
            # Una línea VIVO "antigua" que dice MONITOREO (de una sesión anterior): número de línea viejo
            d = dict(self._ultima_completa)
            d.update(n=max(1, d["n"] - 40), md="MONITOREO", es="NORMAL", ref=70.0, mc=1, k=d.get("k", 1))
            self.cola.put(("vivo", self.completador.completar(d)))

    # ---- ejecución del firmware simulado
    def _ejecutar(self):
        try:
            if self.escenario == "carga_bloqueada":
                self._matar.wait()                   # la "carga" no termina hasta que el PC cierra el puerto
                raise _Fin()
            if self._matar.wait(self.retardo / self.rapidez):
                raise _Fin()
            if self.escenario == "falla_conexion":
                raise OSError("no se pudo abrir el puerto (SIMULADO)")
            while True:
                try:
                    self._una_ejecucion()
                    break
                except _Reinicio:
                    continue                         # el programa empieza de nuevo (contador n vuelve a 1)
        except _Fin:
            if self._desconectado:
                self.error = "desconexión simulada"
            elif self.cancelado_en_carga:
                self.error = "carga cancelada por el PC (SIMULADO)"
            else:
                self.error = "simulación cerrada por el PC"
        except Exception as e:
            self.error = f"{type(e).__name__}: {e}"
            if self.activo and not self._desconectado:
                self.cola.put(("texto", "[ESP32 ERROR] " + self.error + " (SIMULADO)"))
        finally:
            self.activo = False
            self.terminado = True

    def _una_ejecucion(self):
        H = cargar_banco()
        random.seed(self.semilla)
        esc = H["Escenario"](); H["esc"] = esc
        senal_original = esc.senal
        esc.senal = lambda: int(30000 + (senal_original() - 30000) * tr._amplitud)   # (solo simulación)
        mods, stdin = H["instalar_modulos"]()
        t_mod = mods["time"]
        dormir_original = t_mod.sleep_ms
        plan = self._t_plan
        g = {}
        tr = self

        def sleep_ms(ms):
            while True:
                try:
                    esc.stdin += tr.cmds.get_nowait()
                except queue.Empty:
                    break
            while plan and plan[0][0] * 1000 <= esc.t:
                _, accion, valor = plan.pop(0)
                if accion == "bpm":
                    esc.bpm = valor
                elif accion == "dedo":
                    esc.dedo = valor
                elif accion == "corte":
                    tr._corte_hasta = esc.t + valor * 1000
                elif accion == "amplitud":
                    tr._amplitud = valor
                elif accion == "falla_adc":
                    def falla():
                        raise RuntimeError("falla simulada del ADC")
                    g["sensor_pulso"].read_u16 = falla
                else:
                    tr._aplicar(accion, valor)
            if tr._corte_hasta is not None and esc.t >= tr._corte_hasta:
                tr._corte_hasta = None
            while tr._congelado and not tr._matar.is_set():
                tr._matar.wait(0.05)                 # firmware colgado: ni escribe ni lee
            if tr._matar.is_set():
                raise _Fin()
            if tr._reiniciar:
                tr._reiniciar = False
                raise _Reinicio()
            if tr._ctrl_c:
                tr._ctrl_c = False
                raise KeyboardInterrupt
            dormir_original(ms)

        t_mod.sleep_ms = sleep_ms
        t_mod.sleep = lambda s: sleep_ms(int(s * 1000))
        t_mod.ticks_us = lambda: time.perf_counter_ns() // 1000
        mods["sys"] = types.SimpleNamespace(stdin=stdin)
        mods["gc"] = types.SimpleNamespace(mem_free=lambda: None)
        real_import = builtins.__import__

        def importar(nombre, globals=None, locals=None, fromlist=(), level=0):
            return mods[nombre] if nombre in mods else real_import(nombre, globals, locals, fromlist, level)

        buf = [""]
        w0 = time.monotonic()

        def imprimir(*args, sep=" ", end="\n"):
            buf[0] += sep.join(str(a) for a in args) + end
            while "\n" in buf[0]:
                linea, buf[0] = buf[0].split("\n", 1)
                espera = w0 + esc.t / 1000 / tr.rapidez - time.monotonic()
                if espera > 0 and tr._matar.wait(espera):
                    raise _Fin()
                tr._entregar(linea)

        b = dict(builtins.__dict__); b["__import__"] = importar; b["print"] = imprimir
        g.update({"__name__": "__main__", "__builtins__": b})
        self.activo = True
        exec(compile(open(FIRMWARE, encoding="utf-8").read(), FIRMWARE, "exec"), g)

    def _entregar(self, linea):
        if not linea.strip() or self._desconectado or self._corte_hasta is not None or self._congelado:
            return
        if linea.startswith("VIVO:"):
            d = json.loads(linea[5:])
            d["origen"] = "simulacion"
            if "md" in d:
                if self._perder_completa > 0 and d.get("md") == "MONITOREO":
                    self._perder_completa -= 1     # se pierde la línea completa del cambio de modo
                    return
                self._ultima_completa = dict(d)
            self.cola.put(("vivo", self.completador.completar(d)))
        else:
            self.cola.put(("texto", linea))


def crear_perfil_simulado(ruta):
    """Perfil SIMULADO (origen 'simulacion') para la referencia de la simulación. No toca datos reales."""
    if os.path.exists(ruta):
        return
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    datos = {"version": 1, "origen": "simulacion", "participantes": [
        {"id": "p_simulado_000", "nombre": "PERFIL SIMULADO", "creado": "2026-11-30T00:00:00",
         "verificacion": {"apto": True, "fecha": "2026-11-30T00:00:00", "bpm_validos": 12, "paneles": 12,
                          "bpm_prom": 70.0, "origen": "simulacion"}}]}
    with open(ruta, "x", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)
