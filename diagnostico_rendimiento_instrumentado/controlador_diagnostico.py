"""controlador_diagnostico.py - Lógica del protocolo de diagnóstico de rendimiento (sin interfaz gráfica).

Flujo: INACTIVO -> (INICIAR) CONECTANDO -> PREPARACION (5 s) -> FASE_A ESPERA (60 s) -> CAMBIO_MODO (espera la
       confirmación de MONITOREO, máx. 10 s) -> FASE_B MONITOREO (60 s desde la confirmación)
       -> FINALIZANDO (#M ESPERA, Ctrl+C, reporte INSTR, cierre del puerto) -> TERMINADO.
DETENER en cualquier fase pasa a FINALIZANDO (durante la carga: CANCELADA, sin esperar al ESP32). Nada se conecta al
crearse el controlador. Auditoría 30-11-2026: escrituras en un hilo emisor con plazo, DETENER y la consulta de estado
nunca esperan al controlador, confirmación de modo correlacionada (n, mc, ref), plazo total de cierre con cierre de
emergencia. Ningún plazo del ESP32 (watchdog 6 s, umbrales) se modificó.

Transportes (misma interfaz: iniciar, enviar, ctrl_c, leer, cerrar, activo, terminado, error, puerto_cerrado):
  - TransporteReal: reutiliza SIN CAMBIOS dashboard/puente_serial_vivo.py (raw REPL, Ctrl+C sin reinicio) y
    dashboard/vivo_compacto_exp.py (completa las líneas VIVO). Solo se crea en modo real, al pulsar INICIAR.
  - TransporteSimulado (simulador_diagnostico.py): ejecuta la copia instrumentada en el banco de pruebas del PC.
"""
import datetime, hashlib, json, os, socket, subprocess, sys, threading, time

AQUI = os.path.dirname(os.path.abspath(__file__))
PROYECTO = os.path.abspath(os.path.join(AQUI, ".."))
sys.path.insert(0, os.path.join(PROYECTO, "dashboard"))
import vivo_compacto_exp                                  # noqa: E402  (mismo completador que la app)

FIRMWARE = os.path.join(AQUI, "firmware_instrumentado_exp.py")
HASH_FIRMWARE = "5d0c716a199b0a75c2e1bbfae79a2d6206bf31477d9f38954c1503ccfd91825a"
ANALIZADOR = os.path.join(AQUI, "analizar_reporte.py")
PERFILES_REALES = os.path.join(PROYECTO, "registros_pruebas_exp", "F1_2026-11-30", "participantes.json")
EVIDENCIA_REAL = os.path.join(PROYECTO, "documentacion", "evidencias")          # privada (local, fuera de GitHub)
EVIDENCIA_SIM = os.path.join(AQUI, "evidencias_simulacion")
PUERTO_APP = 8765

PREP_S, FASE_A_S, FASE_B_S = 5, 60, 60
LATIDO_S = 2.0              # heartbeat (igual que la app)
SIN_DATOS_S = 3.0           # sin líneas 3 s -> "SIN COMUNICACIÓN"
ABORTO_SIN_DATOS_S = 12.0   # sin líneas 12 s durante la prueba -> finalización segura
BPM_VIGENTE_MS = 6500       # mismo criterio de la app: un BPM solo es actual si su panel tiene <= 6,5 s
REENVIO_MODO_S = 3.0
ESPERA_CONFIRMACION_S = 3.0  # tras "#M ESPERA" se espera la línea que lo confirme
ESPERA_CONFIRMACION_DETENER_S = 2.5
ESPERA_REPORTE_S = 8.0       # tras Ctrl+C se espera FIN e INSTR_FIN
# Plazo de carga, derivado de puente_serial_vivo.hilo_esp32: apertura y Ctrl+C 0,5 s + raw REPL 3 s (+ reintento
# 2,5 + 0,3 + 4 s) + envío del programa (trozos de 256 B con 0,03 s de pausa: ~4 s para 33 KB, más ~3 s de transmisión
# a 115200 baudios) + "OK" 3 s + primera línea VIVO ≤ 1 s  =>  ~21 s en el peor caso; 25 s deja ~20 % de margen.
ESPERA_CONEXION_S = 25.0
CONFIRMACION_MODO_S = 10.0   # 1 línea VIVO por segundo; reenvío a los 3 y 6 s (como la app, REENVIO_MODO_S) + margen
PLAZO_ESCRITURA_S = 1.0      # un comando de ≤ 20 bytes tarda ~2 ms a 115200 baudios: 1 s indica un puerto trabado
PLAZO_ANALISIS_S = 20.0      # analizar_reporte.py lee un archivo local (< 1 s normalmente)
PLAZO_CIERRE_TRANSPORTE_S = 3.0
# Cierre total (tiempo real): ESPERA 3 + reporte 8 + cierre del puerto 2-3 + análisis ≤ 20 s => 35 s; 40 s de tope.
PLAZO_CIERRE_S = 40.0
CTRL_C = "\x03"
# ---- D1-R2 (30-11-2026): validación previa del pulso. Criterios fijados ANTES de la prueba física.
VALIDOS_REQUERIDOS = 3       # paneles válidos CONSECUTIVOS antes de la preparación
VALIDACION_MAX_S = 120.0     # tiempo total para conseguirlos (incluye regresos desde la preparación)
MIN_INTERVALOS_P7 = 4        # mismo MIN_INTERVALOS de P7 (solo se verifica que el panel traiga sus intervalos)


def _rango_minimo_firmware():
    """RANGO_MINIMO leído del firmware instrumentado (no se copia el valor: así no puede divergir de P7)."""
    import re
    m = re.search(r"^RANGO_MINIMO\s*=\s*(\d+)", open(FIRMWARE, encoding="utf-8").read(), re.M)
    return int(m.group(1)) if m else None


RANGO_MINIMO_P7 = _rango_minimo_firmware()
# ---- Indicador de calidad de señal (30-11-2026): SOLO VISUAL Y ORIENTATIVO. No cambia P7, ni RANGO_MINIMO, ni el
# criterio de validación 3/3. Un panel con amplitud suficiente puede ser INVÁLIDO para P7 (p. ej. latidos irregulares).
MARGEN_FAVORABLE_UI = 1800
MOTIVO_P7 = {"SEÑAL DÉBIL": "amplitud insuficiente (P7)", "INESTABLE": "latidos irregulares (P7)",
             "SIN DATOS": "no llegaron latidos nuevos (P7)", "CALCULANDO": "aún faltan latidos para calcular (P7)"}


def calidad_senal(u, fresca):
    """Indicador de calidad a partir de la línea VIVO ACTUAL. Nunca reutiliza una variación de un panel viejo:
    exige línea reciente (≤ 3 s), línea completa (cmp ≠ -1) y panel de ≤ 6,5 s (pe), como el BPM."""
    base = {"umbral": RANGO_MINIMO_P7, "favorable": MARGEN_FAVORABLE_UI, "var": None, "margen": None, "categoria": None,
            "texto_categoria": None, "p7": None, "motivo_p7": None, "bpm": None, "np": None, "edad_panel_ms": None}
    if u is None or not fresca:
        return dict(base, estado="SIN DATOS ACTUALES", motivo="no llegan líneas actuales del ESP32",
                    instruccion="Revisa la conexión; no se muestran valores anteriores.")
    if u.get("cmp") == -1:
        return dict(base, estado="SIN DATOS ACTUALES", motivo="línea incompleta: se espera la próxima línea completa",
                    instruccion="Espera unos segundos.")
    pe, var = u.get("pe"), u.get("var")
    if not isinstance(pe, int) or pe > BPM_VIGENTE_MS:
        return dict(base, estado="SIN DATOS ACTUALES", motivo="no hay un panel de 5 s reciente (≤ 6,5 s)",
                    instruccion="Espera el próximo panel.")
    if not isinstance(var, int) or RANGO_MINIMO_P7 is None:
        return dict(base, estado="SIN DATOS ACTUALES", motivo="el panel no trae variación ADC",
                    instruccion="Espera el próximo panel.")
    margen = var - RANGO_MINIMO_P7
    if var < RANGO_MINIMO_P7:
        cat, texto = "insuficiente", "Amplitud insuficiente"
    elif var < MARGEN_FAVORABLE_UI:
        cat, texto = "poco_margen", "Amplitud con poco margen"
    else:
        cat, texto = "favorable", "Amplitud con margen favorable"
    valido = isinstance(u.get("bpm"), int) and u.get("cal") == "VÁLIDA"
    motivo = None if valido else MOTIVO_P7.get(u.get("cal"), f"sin BPM ({u.get('cal')})")
    if cat == "insuficiente":
        instr = "Ajusta suavemente el dedo: yema centrada cubriendo el sensor, sin apretar; mano apoyada."
    elif not valido:
        instr = "La amplitud alcanza, pero P7 no acepta el panel: mantén el dedo y la mano quietos."
    elif cat == "poco_margen":
        instr = "Señal justa: no muevas el dedo; si se repite, recoloca la yema suavemente."
    else:
        instr = "Mantén el dedo quieto y la mano apoyada."
    return dict(base, estado="ACTUAL", motivo=None, var=var, margen=margen, categoria=cat, texto_categoria=texto,
                p7="VÁLIDO" if valido else "INVÁLIDO", motivo_p7=motivo, bpm=u.get("bpm") if valido else None,
                np=u.get("np"), edad_panel_ms=pe, instruccion=instr)              # marcador interno para el emisor


def sha256(ruta):
    return hashlib.sha256(open(ruta, "rb").read()).hexdigest()


# ------------------------------------------------------------------------------------------------ verificaciones
def buscar_referencia(ruta, solo_reales):
    """Referencia BPM de una prueba inicial APTA guardada en un perfil (solo lectura). Nunca se escribe a mano."""
    try:
        datos = json.load(open(ruta, encoding="utf-8"))
    except (OSError, ValueError) as e:
        return None, f"no se pudo leer {os.path.basename(ruta)}: {e}"
    mejores = []
    for p in datos.get("participantes", []):
        v = p.get("verificacion") or {}
        ref = v.get("bpm_prom")
        if v.get("apto") is True and isinstance(ref, (int, float)) and 40 <= ref <= 150 and \
                v.get("bpm_validos", 0) >= 9 and (v.get("origen") == "esp32" or not solo_reales):
            mejores.append((v.get("fecha", ""), p["id"], float(ref), v.get("origen")))
    if not mejores:
        return None, "no hay una prueba inicial apta" + (" con origen esp32" if solo_reales else "")
    fecha, pid, ref, origen = sorted(mejores)[-1]
    return {"bpm": ref, "perfil": pid, "fecha": fecha, "origen": origen, "archivo": os.path.relpath(ruta, PROYECTO)}, \
        f"{ref:.1f} BPM · perfil {pid} · prueba inicial {fecha} · origen {origen}"


def app_abierta():
    s = socket.socket(); s.settimeout(0.3)
    try:
        return s.connect_ex(("127.0.0.1", PUERTO_APP)) == 0
    finally:
        s.close()


def verificar_previas(modo, puerto="COM3", perfiles=None, listar_puertos=None):
    """Lista de (nombre, ok, detalle). NO abre el puerto: en modo real solo consulta la lista de puertos del sistema."""
    real = modo == "real"
    v = []
    h = sha256(FIRMWARE) if os.path.exists(FIRMWARE) else None
    v.append(("Copia instrumentada (identidad)", h == HASH_FIRMWARE, f"sha256 {h[:12] if h else 'falta'}… (esperado {HASH_FIRMWARE[:12]}…)"))
    ref, det = buscar_referencia(perfiles or (PERFILES_REALES if real else os.path.join(EVIDENCIA_SIM, "perfil_simulado.json")), solo_reales=real)
    v.append(("Referencia BPM de una prueba inicial real" if real else "Referencia BPM (SIMULADA)", ref is not None, det))
    if real:
        try:
            lista = listar_puertos() if listar_puertos else [p.device for p in __import__("serial.tools.list_ports", fromlist=["x"]).comports()]
            v.append((f"Puerto {puerto} presente (no se abre)", puerto in lista, ", ".join(lista) or "ningún puerto"))
        except Exception as e:
            v.append((f"Puerto {puerto} presente", False, str(e)))
        v.append(("Aplicación de monitoreo cerrada (no usa el puerto)", not app_abierta(), f"127.0.0.1:{PUERTO_APP}"))
    else:
        v.append(("Puerto serie", True, "no aplica: SIMULACIÓN, sin ESP32"))
    carpeta = EVIDENCIA_REAL if real else EVIDENCIA_SIM
    v.append(("Carpeta privada de evidencia", os.path.isdir(carpeta) or not real, os.path.relpath(carpeta, PROYECTO)))
    return v, ref


# ------------------------------------------------------------------------------------------------ evidencia
class Evidencia:
    """Archivo NUEVO por ejecución (nunca sobrescribe: modo 'x'); REAL y SIMULACIÓN en carpetas y nombres distintos."""

    def __init__(self, modo):
        self.modo = modo
        carpeta = EVIDENCIA_REAL if modo == "real" else EVIDENCIA_SIM
        os.makedirs(carpeta, exist_ok=True)
        base = datetime.datetime.now().strftime("%Y-%m-%d_%H%M%S") + "_diag_rendimiento_" + ("REAL" if modo == "real" else "SIMULACION")
        n = 1
        while True:
            nombre = base + ("" if n == 1 else f"_{n}")
            try:
                self.f = open(os.path.join(carpeta, nombre + ".txt"), "x", encoding="utf-8")
                break
            except FileExistsError:
                n += 1
        self.ruta = self.f.name
        self.ruta_json = os.path.join(carpeta, nombre + ".json")
        self.ruta_crudo = os.path.join(carpeta, nombre + "_crudo_puente.txt")
        self.lock = threading.Lock()
        if modo != "real":
            self.escribir("### SIMULACIÓN — SIN ESP32 CONECTADO. Ningún dato de este archivo es una medición física. ###")

    def escribir(self, texto):
        with self.lock:
            if not self.f.closed:
                self.f.write(datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3] + "  " + texto + "\n")
                self.f.flush()

    def cerrar(self, resumen):
        with self.lock:
            if not self.f.closed:
                self.f.close()
        with open(self.ruta_json, "x", encoding="utf-8") as g:
            json.dump(resumen, g, ensure_ascii=False, indent=1)


# ------------------------------------------------------------------------------------------------ transporte real
class TransporteReal:
    """Conexión real al ESP32 con el puente validado (importado, sin cambios). Solo se usa en modo real.
    Auditoría 30-11: las escrituras tienen plazo (write_timeout) y LANZAN la excepción (el emisor la registra);
    cerrar() cierra el puerto aunque el hilo del puente siga trabado (eso cancela la E/S pendiente)."""

    def __init__(self, puerto, ruta_crudo):
        import puente_serial_vivo as base
        self.base = base
        self.puerto = puerto
        self.cola = []
        self.lock = threading.Lock()
        self.completador = vivo_compacto_exp.Completador()
        self.registro = open(ruta_crudo, "x", encoding="utf-8")
        self.cancelado_en_carga = False
        transporte = self

        class EstadoDiag(base.Estado):
            def emitir(self, evento, datos):
                if evento == "datos":
                    transporte.completador.completar(datos)
                    with transporte.lock:
                        transporte.cola.append(("vivo", datos))
                super().emitir(evento, datos)

        self.estado = EstadoDiag("esp32", puerto, self.registro)
        self._otras = 0
        self.hilo = None

    def iniciar(self):
        self.hilo = threading.Thread(target=self.base.hilo_esp32, args=(self.estado, self.puerto, FIRMWARE), daemon=True)
        self.hilo.start()

    def _escribir(self, datos):
        ser = self.estado.ser
        if ser is None or not getattr(ser, "is_open", False):
            raise OSError("puerto no abierto")
        # (D1, 30-11) NO se asigna ser.write_timeout: en pyserial/Windows eso reconfigura el puerto abierto
        # (SetupComm/SetCommState) mientras el hilo del puente lee. Una escritura trabada la detecta el Emisor
        # (> PLAZO_ESCRITURA_S) y el cierre del puerto la cancela (camino auditado en simulación).
        ser.write(datos)

    def enviar(self, texto):
        if not self.estado.activo or self.estado.detenido:
            return False
        self._escribir((texto + "\n").encode("ascii"))
        return True

    def ctrl_c(self):
        self.estado.detenido = True                 # mismo efecto que puente.detener_programa, pero sin ocultar el error
        self._escribir(b"\x03")

    def cancelar_carga(self):
        """DETENER o plazo vencido durante la carga: Ctrl+C de cortesía (sin esperar respuesta) y cierre del puerto."""
        self.cancelado_en_carga = True
        try:
            self._escribir(b"\r\x03\x03")
        except Exception:
            pass
        self.cerrar()

    def leer(self):
        with self.lock:
            salida, self.cola = self.cola, []
        nuevas = self.estado.otras[self._otras:]
        self._otras += len(nuevas)
        return salida + [("texto", l) for _, l in nuevas]

    def cerrar(self):
        ser = self.estado.ser
        try:
            if ser is not None and getattr(ser, "is_open", False):
                ser.close()                          # cancela una lectura o escritura trabada del hilo del puente
        except Exception:
            pass
        if self.hilo:
            self.hilo.join(timeout=2.0)
        try:
            self.registro.close()
        except Exception:
            pass

    @property
    def activo(self):
        return self.estado.activo

    @property
    def terminado(self):
        return self.estado.terminado

    @property
    def error(self):
        return self.estado.error

    @property
    def puerto_cerrado(self):
        ser = self.estado.ser
        return ser is None or not getattr(ser, "is_open", False)


# ------------------------------------------------------------------------------------------------ emisor
class Emisor:
    """Hilo que hace TODAS las escrituras al transporte. El controlador nunca queda trabado escribiendo:
    si una escritura no vuelve en PLAZO_ESCRITURA_S, el controlador lo detecta y cierra el puerto."""

    def __init__(self, transporte, al_terminar):
        self.tr, self.al_terminar = transporte, al_terminar
        self.cola = []; self.cv = threading.Condition()
        self.en_curso = None          # (texto, inicio real)
        self.parar = False
        threading.Thread(target=self._bucle, daemon=True).start()

    def poner(self, texto):
        with self.cv:
            self.cola.append(texto); self.cv.notify()

    def _bucle(self):
        while True:
            with self.cv:
                while not self.cola and not self.parar:
                    self.cv.wait(0.2)
                if self.parar and not self.cola:
                    return
                texto = self.cola.pop(0)
                self.en_curso = (texto, time.time())
            try:
                ok = self.tr.ctrl_c() if texto == CTRL_C else self.tr.enviar(texto)
                err = None
                ok = True if texto == CTRL_C else bool(ok)
            except Exception as e:
                ok, err = False, f"{type(e).__name__}: {e}"
            self.en_curso = None
            self.al_terminar(texto, ok, err)

    def bloqueado(self):
        x = self.en_curso
        return x is not None and time.time() - x[1] > PLAZO_ESCRITURA_S

    def detener(self):
        with self.cv:
            self.parar = True; self.cola.clear(); self.cv.notify()


# ------------------------------------------------------------------------------------------------ controlador
class Controlador:
    def __init__(self, modo, transporte_factoria, rapidez=1.0, puerto="COM3", perfiles=None, listar_puertos=None,
                 duraciones=(PREP_S, FASE_A_S, FASE_B_S)):
        if modo not in ("real", "simulacion"):
            raise ValueError("modo inválido")
        if modo == "real" and (rapidez != 1.0 or tuple(duraciones) != (PREP_S, FASE_A_S, FASE_B_S)):
            raise ValueError("En modo real la rapidez es 1 y las fases duran 5 / 60 / 60 s")
        self.modo, self.rapidez, self.puerto = modo, float(rapidez), puerto
        self.dur_prep, self.dur_a, self.dur_b = duraciones
        self.factoria = transporte_factoria
        self.verificaciones, self.referencia = verificar_previas(modo, puerto, perfiles, listar_puertos)
        self.lock = threading.RLock()
        self.fase = "INACTIVO"
        self.t_fase = None; self.t_inicio = None; self.t_fin = None
        self.transporte = None; self.evidencia = None; self.emisor = None
        self.lineas = []            # (fase, t_protocolo, dict) VIVO completadas
        self.textos = []            # (fase, t_protocolo, texto)
        self.ultima_linea_t = None
        self.latidos = 0; self.ultimo_latido = None
        self.comandos = []          # (t, texto, enviado)
        self.eventos = []           # (t, texto)
        self.advertencias = []
        self.paso_fin = None; self.t_paso = None; self.t_fin_real = None
        self.motivo_fin = None; self.resultado = None
        self.confirmacion_espera = None; self.leds_espera = None; self.fin_linea = None
        self.reporte_ok = False; self.reporte_incompleto = False
        self.analisis = None; self.resumen = None
        self.confirmacion_visual = None
        self.pedido_detener = None
        self.ctrl_c_enviado = False; self.ctrl_c_fallo = None; self.canal_bloqueado = False
        self.reenvios = 0; self.t_envio_monitoreo = None; self.ref_mon = None; self.base_mon = None; self.rechazos = []
        self.ultimo_n = None
        self.validos_consec = 0; self.t_validacion = None; self.np_valido_prev = None; self.validacion = []
        self.regresos_validacion = 0; self.t_3de3 = None
        self.sin_com_avisado = False
        self._marcas = []           # (fase, t) de cada cambio de fase
        self._errores_cierre = 0
        self._inst = None           # última instantánea (la ventana nunca espera al controlador)
        self._hilo = None

    # ---- tiempo del protocolo (en simulación puede ir más rápido; en real siempre 1)
    def ahora(self):
        return time.monotonic() * self.rapidez

    def puede_iniciar(self):
        return self.fase == "INACTIVO" and all(ok for _, ok, _ in self.verificaciones)

    def evento(self, texto):
        t = round(self.ahora() - self.t_inicio, 1) if self.t_inicio else 0.0
        self.eventos.append((t, texto))
        if self.evidencia:
            self.evidencia.escribir(f"[{self.fase}] EVENTO t={t:.1f}s {texto}")

    def advertir(self, texto):
        self.advertencias.append(texto)
        self.evento("ADVERTENCIA: " + texto)

    # ---- acciones del usuario
    def iniciar(self):
        with self.lock:
            if not self.puede_iniciar():
                return False
            self.evidencia = Evidencia(self.modo)
            e = self.evidencia
            e.escribir(f"Diagnóstico de rendimiento ESP32 | modo {'REAL' if self.modo == 'real' else 'SIMULACIÓN'} | "
                       f"firmware {os.path.relpath(FIRMWARE, PROYECTO)} sha256 {HASH_FIRMWARE} | rapidez {self.rapidez}")
            e.escribir(f"Referencia: {json.dumps(self.referencia, ensure_ascii=False)}")
            e.escribir(f"Fases: preparación {self.dur_prep} s, A ESPERA {self.dur_a} s, B MONITOREO {self.dur_b} s "
                       f"(B empieza cuando el ESP32 confirma MONITOREO)")
            e.escribir(f"Plazos: carga {ESPERA_CONEXION_S} s, confirmación de MONITOREO {CONFIRMACION_MODO_S} s, ESPERA {ESPERA_CONFIRMACION_S} s, "
                       f"reporte {ESPERA_REPORTE_S} s, escritura {PLAZO_ESCRITURA_S} s, cierre total {PLAZO_CIERRE_S} s")
            for n, ok, d in self.verificaciones:
                e.escribir(f"Verificación previa: {n}: {'OK' if ok else 'NO'} ({d})")
            self.t_inicio = self.ahora()
            self._cambiar("CONECTANDO")
            self.evento("INICIAR pulsado por el usuario")
            self.transporte = self.factoria(self.evidencia)
            self.emisor = Emisor(self.transporte, self._resultado_envio)
            self.transporte.iniciar()
            self._hilo = threading.Thread(target=self._bucle, daemon=True)
            self._hilo.start()
            return True

    def detener(self, motivo="DETENER pulsado por el usuario"):
        """NO espera al controlador ni al puerto: deja el pedido y vuelve de inmediato. Un 2.º pedido se ignora."""
        if self.fase in ("INACTIVO", "FINALIZANDO", "TERMINADO") or self.pedido_detener is not None:
            return False
        self.pedido_detener = motivo
        return True

    def confirmar_leds(self, valor):
        self.confirmacion_visual = valor
        texto = f"Confirmación visual de los 4 LED (usuario): {valor}"
        if self.modo != "real":
            texto += " [SIMULACIÓN: no hay LED físicos]"
        self._anotar_post(texto)

    # ---- bucle interno
    def _bucle(self):
        while True:
            with self.lock:
                if self.fase == "TERMINADO":
                    return
                try:
                    self.paso()
                except Exception as ex:
                    if self.fase in ("FINALIZANDO",):
                        self._cierre_emergencia(f"excepción durante el cierre: {ex!r}")
                    else:
                        self.evento(f"ERROR interno de la ventana: {ex!r}")
                        self._finalizar(f"error interno: {ex!r}", "ERROR")
                if self.fase == "FINALIZANDO" and self.t_fin_real and time.time() - self.t_fin_real > PLAZO_CIERRE_S:
                    self._cierre_emergencia(f"el cierre superó {PLAZO_CIERRE_S} s")
            time.sleep(0.02)

    def _cambiar(self, fase):
        self.fase = fase
        self.t_fase = self.ahora()
        self._marcas.append((fase, self.t_fase))
        if self.evidencia:
            self.evidencia.escribir(f"=== FASE {fase} (t={self.t_fase - self.t_inicio:.1f}s) ===")

    def _enviar(self, texto):
        """Deja el comando al emisor (nunca bloquea). El resultado llega por _resultado_envio."""
        self.emisor.poner(texto)

    def _resultado_envio(self, texto, ok, err):
        t = round(self.ahora() - self.t_inicio, 2)
        self.comandos.append((t, "Ctrl+C" if texto == CTRL_C else texto, ok))
        if texto == "#H":
            if ok:
                self.latidos += 1
            elif err:
                self.evidencia.escribir(f"[{self.fase}] PC -> ESP32: #H NO enviado ({err})")
            return
        if texto == CTRL_C:
            if err:
                self.ctrl_c_fallo = err
                self.evidencia.escribir(f"[{self.fase}] PC -> ESP32: Ctrl+C FALLÓ ({err})")
            else:
                self.evidencia.escribir(f"[{self.fase}] PC -> ESP32: Ctrl+C enviado")
            return
        self.evidencia.escribir(f"[{self.fase}] PC -> ESP32: {texto} ({'enviado' if ok else 'NO enviado'}{': ' + err if err else ''})")

    def _recibir(self):
        for tipo, x in self.transporte.leer():
            t = self.ahora()
            if tipo == "vivo":
                self.lineas.append((self.fase, t, x))
                self.ultima_linea_t = t
                self.evidencia.escribir(f"[{self.fase}] VIVO:{json.dumps(x, ensure_ascii=False)}")
                self._vigilar_linea(x)
            else:
                self.textos.append((self.fase, t, x))
                self.evidencia.escribir(f"[{self.fase}] {x}")
                if x.startswith("FIN:"):
                    try:
                        self.fin_linea = json.loads(x[4:])
                    except ValueError:
                        pass
                elif x.startswith("INSTR_FIN"):
                    self.reporte_ok = True
                elif x.startswith("INSTR_INCOMPLETO"):
                    self.reporte_incompleto = True

    def _vigilar_linea(self, d):
        """Coherencia de cada línea completa durante la prueba: reinicio del ESP32 y modo esperado."""
        n = d.get("n")
        reinicio = isinstance(n, int) and self.ultimo_n is not None and n <= self.ultimo_n
        if isinstance(n, int) and not (self.fase == "CAMBIO_MODO" and reinicio):
            self.ultimo_n = n if not reinicio else n
        if self.fase not in ("FASE_A", "FASE_B") or self.pedido_detener:
            return
        if reinicio:
            self._finalizar(f"reinicio del ESP32 detectado (el contador de líneas retrocedió a n={n})", "INCOMPLETA")
        elif d.get("cmp") != -1 and "md" in d:
            if self.fase == "FASE_A" and d.get("md") != "ESPERA":
                self._finalizar(f"el ESP32 informó {d.get('md')} durante la fase A (se esperaba ESPERA)", "INCOMPLETA")
            elif self.fase == "FASE_B" and (d.get("md") != "MONITOREO" or d.get("ref") != self.ref_mon):
                self._finalizar(f"el ESP32 salió de MONITOREO: md={d.get('md')} motivo={d.get('mo')} ref={d.get('ref')}", "INCOMPLETA")

    def _base_correlacion(self):
        """Último n y mc conocidos (líneas completas) antes de enviar un comando de modo."""
        for _, _, d in reversed(self.lineas):
            if d.get("cmp") != -1 and isinstance(d.get("mc"), int) and isinstance(d.get("n"), int):
                return {"n": d["n"], "mc": d["mc"]}
        return {"n": self.ultimo_n or 0, "mc": 0}

    def _confirma(self, d, base, md, ref):
        """¿La línea d confirma el comando actual? Devuelve (sí/no, motivo de rechazo).
        Correlación disponible en el protocolo: la línea es posterior (n mayor), está completa, informa el modo y la
        referencia pedidos y el contador de comandos aceptados (mc) aumentó. No hay un identificador por comando."""
        if d.get("cmp") == -1 or "md" not in d:
            return False, "línea incompleta (no se pudo completar sin inventar datos)"
        if d.get("cmp") != 0:
            # Solo una línea COMPLETA tal como la envió el ESP32 confirma un comando (A2: todo cambio de modo o de mc
            # produce una línea completa). Una línea COMPLETADA por el PC podría arrastrar el estado de una línea
            # antigua aceptada por vivo_compacto_exp.py (demostrado en la auditoría, escenario B3).
            return False, "línea completada por el PC (no enviada completa por el ESP32)"
        if not isinstance(d.get("n"), int) or d["n"] <= base["n"]:
            return False, f"línea antigua (n={d.get('n')} ≤ {base['n']})"
        if d.get("md") != md:
            return False, f"informa {d.get('md')}"
        if ref is not None and d.get("ref") != ref:
            return False, f"referencia distinta ({d.get('ref')} ≠ {ref})"
        if not isinstance(d.get("mc"), int) or d["mc"] <= base["mc"]:
            return False, f"mc sin aumento ({d.get('mc')} ≤ {base['mc']})"
        return True, ""

    def _panel_valido(self, d):
        """¿El panel cumple los criterios de VALIDANDO_PULSO? (sin cambiar P7: solo se lee lo que el ESP32 decidió)"""
        if d.get("cmp") == -1:
            return False, "línea incompleta"
        if not isinstance(d.get("bpm"), int):
            return False, f"sin BPM ({d.get('cal')}, variación {d.get('var')})"
        if d.get("cal") != "VÁLIDA":
            return False, f"calidad {d.get('cal')}"
        if not isinstance(d.get("var"), int) or RANGO_MINIMO_P7 is None or d["var"] < RANGO_MINIMO_P7:
            return False, f"variación {d.get('var')} < {RANGO_MINIMO_P7}"
        if not isinstance(d.get("iv"), list) or len(d["iv"]) < MIN_INTERVALOS_P7:
            return False, f"intervalos insuficientes ({d.get('iv')})"
        if d.get("md") != "ESPERA" or (str(d.get("leds")) + str(d.get("lb"))) != "0000":
            return False, f"modo {d.get('md')} / LED {d.get('leds')}{d.get('lb')}"
        return True, f"{d['bpm']} BPM, variación {d['var']}"

    def _panel_nuevo_en_fase(self, fase):
        """Último panel (pn=1) recibido en la fase y aún no revisado; marca la revisión en el propio dict."""
        for f, _, d in reversed(self.lineas):
            if f != fase:
                break
            if d.get("pn") == 1:
                if d.get("_rev_pulso"):
                    return None
                d["_rev_pulso"] = True
                return d
        return None

    def _paso_validacion(self, ahora, sin_datos):
        if sin_datos is not None and sin_datos > SIN_DATOS_S and self.validos_consec:
            self.evento(f"Validación: comunicación interrumpida ({sin_datos:.1f} s) -> 0/{VALIDOS_REQUERIDOS}")
            self.validos_consec = 0; self.np_valido_prev = None
        d = self._panel_nuevo_en_fase("VALIDANDO_PULSO")
        if d is not None:
            ok, det = self._panel_valido(d)
            seguido = self.np_valido_prev is None or d.get("np") == self.np_valido_prev + 1
            if ok and seguido:
                self.validos_consec += 1
            elif ok:
                self.validos_consec = 1
                det += " (no consecutivo: se reinicia en 1)"
            else:
                self.validos_consec = 0
            self.np_valido_prev = d.get("np") if ok else None
            t = round(ahora - self.t_validacion, 1)
            self.validacion.append({"t": t, "np": d.get("np"), "bpm": d.get("bpm"), "var": d.get("var"), "cal": d.get("cal"),
                                    "valido": ok, "consecutivos": self.validos_consec, "detalle": det})
            self.evento(f"Validación panel {d.get('np')}: {'VÁLIDO' if ok else 'inválido'} ({det}) -> {self.validos_consec}/{VALIDOS_REQUERIDOS}")
        if self.validos_consec >= VALIDOS_REQUERIDOS:
            if self.t_3de3 is None:
                self.t_3de3 = round(ahora - self.t_validacion, 1)
            self._cambiar("PREPARACION")
            self.evento(f"Pulso validado {VALIDOS_REQUERIDOS}/{VALIDOS_REQUERIDOS} a los {ahora - self.t_validacion:.1f} s: "
                        "cuenta regresiva de preparación (mantén el dedo quieto)")
        elif ahora - self.t_validacion >= VALIDACION_MAX_S:
            self._finalizar(f"SEÑAL INSUFICIENTE: no se lograron {VALIDOS_REQUERIDOS} paneles válidos consecutivos en "
                            f"{VALIDACION_MAX_S:.0f} s (máximo logrado {max([v['consecutivos'] for v in self.validacion] or [0])})", "NO_INICIADA")

    def paso(self):
        self._recibir()
        ahora = self.ahora()
        tr = self.transporte
        if self.emisor.bloqueado() and not self.canal_bloqueado:
            self.canal_bloqueado = True
            texto = self.emisor.en_curso[0] if self.emisor.en_curso else "?"
            self.advertir(f"escritura al puerto bloqueada más de {PLAZO_ESCRITURA_S} s ({texto!r})")
            if self.fase == "FINALIZANDO":
                self.paso_fin = "CIERRE"
            else:
                self._finalizar(f"escritura al puerto bloqueada ({texto!r})", "ERROR")
        if self.pedido_detener and self.fase not in ("FINALIZANDO", "TERMINADO"):
            if self.fase == "CONECTANDO" and not tr.activo:
                self._finalizar(self.pedido_detener + " (durante la carga del programa)", "CANCELADA")
            else:
                self._finalizar(self.pedido_detener, "DETENIDA")
        # heartbeat (cadencia fija de 2 s) mientras el programa corre y no se pidió Ctrl+C
        if tr.activo and not tr.terminado and not self.ctrl_c_enviado and not self.canal_bloqueado and \
                (self.ultimo_latido is None or ahora - self.ultimo_latido >= LATIDO_S):
            self.ultimo_latido = ahora if self.ultimo_latido is None or ahora - self.ultimo_latido >= 2 * LATIDO_S \
                else self.ultimo_latido + LATIDO_S
            self._enviar("#H")
        sin_datos = None if self.ultima_linea_t is None else ahora - self.ultima_linea_t
        activas = ("VALIDANDO_PULSO", "PREPARACION", "FASE_A", "CAMBIO_MODO", "FASE_B")
        if sin_datos is not None and sin_datos > SIN_DATOS_S and not self.sin_com_avisado and self.fase in activas:
            self.sin_com_avisado = True
            self.evento(f"SIN COMUNICACIÓN: no llegan líneas desde hace {sin_datos:.1f} s")
        if sin_datos is not None and sin_datos <= SIN_DATOS_S and self.sin_com_avisado and self.fase != "TERMINADO":
            self.sin_com_avisado = False
            self.evento("Comunicación recuperada")
        f = self.fase
        if f == "CONECTANDO":
            if self.lineas:
                self._cambiar("VALIDANDO_PULSO")
                self.t_validacion = ahora
                self.evento(f"Programa en ejecución; ESP32 en ESPERA. VALIDANDO_PULSO: se esperan {VALIDOS_REQUERIDOS} paneles válidos "
                            f"consecutivos (máx. {VALIDACION_MAX_S:.0f} s)")
            elif tr.terminado or tr.error:
                self._finalizar("no se pudo iniciar el programa en el ESP32: " + str(tr.error or "sin detalle"), "ERROR")
            elif ahora - self.t_fase > ESPERA_CONEXION_S:
                self._finalizar(f"no se pudo iniciar el programa en el ESP32: tiempo agotado ({ESPERA_CONEXION_S:.0f} s)", "ERROR")
        elif f == "VALIDANDO_PULSO":
            self._paso_validacion(ahora, sin_datos)
        elif f == "PREPARACION":
            nuevo = self._panel_nuevo_en_fase("PREPARACION")
            if nuevo is not None and not self._panel_valido(nuevo)[0]:
                self.regresos_validacion += 1
                self.evento(f"Pérdida de calidad durante la preparación (panel {nuevo.get('np')}: {self._panel_valido(nuevo)[1]}): "
                            "se vuelve a VALIDANDO_PULSO sin iniciar la fase A")
                self.validos_consec = 0; self.np_valido_prev = None
                self._cambiar("VALIDANDO_PULSO")
            elif sin_datos is not None and sin_datos > SIN_DATOS_S:
                self.regresos_validacion += 1
                self.evento("Comunicación interrumpida durante la preparación: se vuelve a VALIDANDO_PULSO")
                self.validos_consec = 0; self.np_valido_prev = None
                self._cambiar("VALIDANDO_PULSO")
            elif ahora - self.t_fase >= self.dur_prep:
                self._cambiar("FASE_A")
                self.evento("Inicio FASE A (ESPERA)")
        elif f == "FASE_A":
            if ahora - self.t_fase >= self.dur_a:
                self.base_mon = self._base_correlacion()
                self.ref_mon = round(self.referencia["bpm"], 1)
                self._cambiar("CAMBIO_MODO")
                self.t_envio_monitoreo = ahora
                self._enviar("#M MONITOREO %.1f" % self.ref_mon)
                self.evento(f"Fin de A: se pide MONITOREO (ref {self.ref_mon}); la fase B empieza cuando el ESP32 lo confirme "
                            f"(base n={self.base_mon['n']}, mc={self.base_mon['mc']})")
        elif f == "CAMBIO_MODO":
            for fase, t, d in self.lineas:
                if fase != "CAMBIO_MODO" or t < self.t_envio_monitoreo or d.get("_revisada"):
                    continue
                d["_revisada"] = True
                si, porque = self._confirma(d, self.base_mon, "MONITOREO", self.ref_mon)
                if si:
                    self.evento(f"El ESP32 confirma MONITOREO (ref {d.get('ref')}, n={d.get('n')}, mc={d.get('mc')}) a los "
                                f"{ahora - self.t_envio_monitoreo:.2f} s del pedido")
                    self._cambiar("FASE_B")
                    self.evento("Inicio FASE B (MONITOREO): el cronómetro de 60 s empieza ahora")
                    break
                if porque.startswith("línea completada"):
                    continue                 # no informa la causa: el motivo se toma de las líneas que el ESP32 envió completas
                if d.get("md") == "MONITOREO" or porque.startswith(("línea antigua", "línea incompleta", "referencia")):
                    self.rechazos.append(porque)
                    if len(self.rechazos) <= 6:
                        self.evento(f"Línea rechazada como confirmación: {porque}")
            if self.fase == "CAMBIO_MODO":
                if ahora - self.t_envio_monitoreo >= CONFIRMACION_MODO_S:
                    ult = self.rechazos[-1] if self.rechazos else "sin respuesta válida del ESP32"
                    self._finalizar(f"MONITOREO no confirmado en {CONFIRMACION_MODO_S:.0f} s ({self.reenvios} reenvíos; último: {ult})", "ERROR_MODO")
                elif ahora - self.t_envio_monitoreo >= REENVIO_MODO_S * (self.reenvios + 1) and self.reenvios < 2:
                    self.reenvios += 1
                    self.evento("MONITOREO aún sin confirmar: se reenvía")
                    self._enviar("#M MONITOREO %.1f" % self.ref_mon)
        elif f == "FASE_B":
            if ahora - self.t_fase >= self.dur_b:
                self._finalizar("fin normal del protocolo", "COMPLETA")
        if f in activas and self.fase == f:
            if sin_datos is not None and sin_datos > ABORTO_SIN_DATOS_S:
                self._finalizar(f"sin comunicación durante {sin_datos:.0f} s", "SIN_COMUNICACION")
            elif tr.terminado:
                self._finalizar("el programa del ESP32 terminó inesperadamente: " + str(tr.error or "sin detalle"), "ERROR")
        if self.fase == "FINALIZANDO":
            self._paso_final(ahora)

    # ---- finalización segura
    def _finalizar(self, motivo, resultado):
        previa = self.fase
        self.motivo_fin, self.resultado = motivo, resultado
        self._cambiar("FINALIZANDO")
        self.t_fin_real = time.time()
        self.evento(f"Finalización ({resultado}) desde {previa}: {motivo}")
        tr = self.transporte
        self.t_paso = self.ahora()
        if resultado == "CANCELADA" or (previa == "CONECTANDO" and not tr.activo):
            self.paso_fin = "CANCELAR"
        elif self.canal_bloqueado:
            self.paso_fin = "CIERRE"                  # no se puede escribir: no se insiste
        elif tr.activo and not tr.terminado:
            self.base_esp = self._base_correlacion()
            self._enviar("#M ESPERA")
            self.paso_fin = "CONFIRMAR"
        else:
            self.paso_fin = "CIERRE"

    def _paso_final(self, ahora):
        tr = self.transporte
        if self.paso_fin == "CANCELAR":
            self.evento("Carga cancelada sin esperar respuesta del ESP32 (Ctrl+C de cortesía y cierre del puerto)")
            if hasattr(tr, "cancelar_carga"):
                tr.cancelar_carga()
            self.paso_fin = "CIERRE"
            return
        if self.paso_fin == "CONFIRMAR":
            limite = ESPERA_CONFIRMACION_DETENER_S if self.resultado == "DETENIDA" else ESPERA_CONFIRMACION_S
            for fase, t, d in self.lineas:
                if fase != "FINALIZANDO" or t < self.t_paso or d.get("cmp") == -1 or "md" not in d:
                    continue
                if d.get("md") == "ESPERA" and d.get("leds") == "000" and d.get("lb") == 0:
                    self.leds_espera = {"t": round(t - self.t_paso, 2), "leds": "0000", "n": d.get("n")}
                    si, _ = self._confirma(d, self.base_esp, "ESPERA", None)
                    if si:
                        self.confirmacion_espera = self.leds_espera
                        break
            if self.confirmacion_espera or ahora - self.t_paso > limite or tr.terminado:
                if self.confirmacion_espera:
                    self.evento("ESPERA confirmado por el ESP32: comando recibido (mc aumentó) y LED 0000")
                elif self.leds_espera:
                    self.evento("ESPERA sin confirmación de recepción del ESP32 (mc sin aumento); su última línea informa LED 0000")
                else:
                    self.evento("ESPERA sin confirmación del ESP32 (ninguna línea en ESPERA con LED 0000)")
                self._enviar(CTRL_C); self.ctrl_c_enviado = True
                self.evento("Ctrl+C pedido (detención temporal del firmware, sin reiniciar)")
                self.paso_fin = "REPORTE"; self.t_paso = ahora
            return
        if self.paso_fin == "REPORTE":
            if self.ctrl_c_fallo:
                self.advertir("no se pudo enviar Ctrl+C: " + self.ctrl_c_fallo + ". El programa podría seguir corriendo en el ESP32")
                if self.resultado not in ("ERROR",):
                    self.motivo_fin = f"{self.motivo_fin}; además falló el Ctrl+C"
                    self.resultado = "ERROR"
                self.paso_fin = "CIERRE"
            elif tr.terminado or ahora - self.t_paso > ESPERA_REPORTE_S:
                self.paso_fin = "CIERRE"
            return
        if self.paso_fin == "CIERRE":
            self._recibir()
            self.emisor.detener()
            if tr is not None:
                tr.cerrar()
            self._cerrar_todo()

    def _ultima(self):
        return self.lineas[-1][2] if self.lineas else None

    def _leds_final(self):
        aviso = (" Mira la placa: si algún LED sigue encendido, desconecta el USB (alimentación) del ESP32 cuando sea seguro.")
        if self.fin_linea and self.fin_linea.get("leds") == "000" and self.fin_linea.get("lb") == 0:
            return "0000 según el firmware (línea FIN, después de su apagado en finally)"
        if self.leds_espera:
            return ("0000 según la última línea VIVO en ESPERA; FIN no recibido: el programa podría seguir corriendo en ESPERA."
                    + aviso)
        return ("NO CONFIRMADO: no hay confirmación del ESP32. Sin heartbeat, el firmware pasa solo a ESPERA (LED apagados) "
                "en ≤ 6-8 s si estaba en MONITOREO y sigue funcionando." + aviso)

    # ---- resultados
    def _estadisticas_fase(self, fase, excluir_primero):
        pan = [d for f, _, d in self.lineas if f == fase and d.get("pn") == 1]
        transicion = pan[:1] if excluir_primero else []
        if excluir_primero:
            pan = pan[1:]
        mu = [d["mu5"] for d in pan if isinstance(d.get("mu5"), int)]
        pa = [d["pa5"] for d in pan if isinstance(d.get("pa5"), int)]
        bpm = [d.get("bpm") for d in pan]
        lin = [d for f, _, d in self.lineas if f == fase]
        tc = [d.get("tc") for d in lin if isinstance(d.get("tc"), (int, float))]
        return {"paneles": len(pan), "muestras": mu, "muestras_media": round(sum(mu) / len(mu), 2) if mu else None,
                "muestras_min": min(mu) if mu else None, "muestras_max": max(mu) if mu else None,
                "pausa_max": max(pa) if pa else None, "bpm_validos": [b for b in bpm if isinstance(b, int)],
                "bpm_invalidos": sum(1 for b in bpm if not isinstance(b, int)),
                "temp_min": min(tc) if tc else None, "temp_max": max(tc) if tc else None,
                "temp_validas": len(tc), "lineas": len(lin), "incompletas": sum(1 for d in lin if d.get("cmp") == -1),
                "modos": sorted({str(d.get("md")) for d in lin}), "estados": sorted({str(d.get("es")) for d in lin}),
                "leds": sorted({str(d.get("leds")) + str(d.get("lb")) for d in lin}),
                "panel_transicion_excluido": [d.get("mu5") for d in transicion]}

    def _cerrar_todo(self):
        tr = self.transporte
        puerto_cerrado = bool(tr is not None and tr.puerto_cerrado)
        self.evento(("Puerto liberado" if self.modo == "real" else "Transporte simulado cerrado") if puerto_cerrado
                    else "NO se pudo confirmar el cierre del puerto")
        a = self._estadisticas_fase("FASE_A", excluir_primero=False)
        b = self._estadisticas_fase("FASE_B", excluir_primero=True)
        leds_fin = self._leds_final()
        self.analisis = None
        reporte = "completo" if self.reporte_ok else ("incompleto" if self.reporte_incompleto else "no recibido")
        self.evidencia.escribir(f"Resultado: {self.resultado} | motivo: {self.motivo_fin} | reporte INSTR: {reporte} | LED final: {leds_fin}")
        if self.reporte_ok or self.reporte_incompleto:
            try:
                r = subprocess.run([sys.executable, "-I", ANALIZADOR, self.evidencia.ruta], capture_output=True, text=True,
                                   encoding="utf-8", timeout=PLAZO_ANALISIS_S)
                self.analisis = (r.stdout or "") + (r.stderr or "")
            except Exception as ex:
                self.analisis = f"No se pudo ejecutar analizar_reporte.py: {ex!r}"
            self.evidencia.escribir("--- analizar_reporte.py ---\n" + self.analisis)
        hp = [d.get("hp") for _, _, d in self.lineas if isinstance(d.get("hp"), int)]
        self.resumen = {
            "modo": "REAL" if self.modo == "real" else "SIMULACION", "firmware_sha256": HASH_FIRMWARE,
            "referencia": self.referencia, "resultado": self.resultado, "motivo": self.motivo_fin,
            "duracion_s": round(self.ahora() - self.t_inicio, 1),
            "fases": [{"fase": f, "t": round(t - self.t_inicio, 1)} for f, t in self._marcas],
            "fase_a_espera": a, "fase_b_monitoreo": b,
            "comparacion_muestras_b_menos_a": round(b["muestras_media"] - a["muestras_media"], 2) if a["muestras_media"] and b["muestras_media"] else None,
            "heartbeats_enviados": self.latidos, "hp_max_ms": max(hp) if hp else None,
            "ht_final": (self._ultima() or {}).get("ht"),
            "comandos": [c for c in self.comandos if c[1] != "#H"], "monitoreo_confirmado": "FASE_B" in [f for f, _ in self._marcas],
            "rechazos_confirmacion": self.rechazos[:20],
            "confirmacion_espera": self.confirmacion_espera, "leds_espera": self.leds_espera, "fin": self.fin_linea, "leds_final": leds_fin,
            "reporte_instr": reporte, "puerto_cerrado": puerto_cerrado, "advertencias": self.advertencias,
            "validacion_pulso": {"paneles": self.validacion, "t_3de3_s": self.t_3de3, "regresos": self.regresos_validacion,
                                 "requeridos": VALIDOS_REQUERIDOS, "max_s": VALIDACION_MAX_S, "rango_minimo": RANGO_MINIMO_P7},
            "clasificacion_d1r2": self._clasificar(reporte),
            "eventos": self.eventos, "evidencia": self.evidencia.ruta,
        }
        self.leds_final = leds_fin
        self.t_fin = self.ahora()
        self.fase = "TERMINADO"
        self.evidencia.escribir("=== TERMINADO ===")
        self.evidencia.cerrar(self.resumen)

    def _clasificar(self, reporte):
        """Criterios D1-R2 del equipo, fijados antes de la prueba (no se cambian después de ver los resultados)."""
        if self.resultado == "NO_INICIADA" or self.t_3de3 is None:
            return "NO INICIADA"
        marcas = dict(self._marcas)
        dur_a = (marcas["CAMBIO_MODO"] - marcas["FASE_A"]) if "CAMBIO_MODO" in marcas and "FASE_A" in marcas else 0
        dur_b = (marcas["FINALIZANDO"] - marcas["FASE_B"]) if "FINALIZANDO" in marcas and "FASE_B" in marcas else 0
        if self.resultado != "COMPLETA" or reporte != "completo" or dur_a < 59.5 or dur_b < 59.5:
            return "INCOMPLETA"
        pa = [d for f, _, d in self.lineas if f == "FASE_A" and d.get("pn") == 1][:12]
        pb = [d for f, _, d in self.lineas if f == "FASE_B" and d.get("pn") == 1][:12]
        va = sum(1 for d in pa if isinstance(d.get("bpm"), int)); vb = sum(1 for d in pb if isinstance(d.get("bpm"), int))
        normal_verde = any(d.get("es") == "NORMAL" and (str(d.get("leds")) + str(d.get("lb"))) == "1000"
                           for f, _, d in self.lineas if f == "FASE_B" and d.get("cmp") != -1)
        cierre = bool(self.fin_linea and self.fin_linea.get("leds") == "000" and self.fin_linea.get("lb") == 0)
        if va >= 9 and vb >= 9 and normal_verde and cierre:
            return f"COMPLETA Y COMPARABLE (BPM válidos A {va}/12, B {vb}/12, NORMAL con verde)"
        return (f"COMPLETA PERO NO COMPARABLE (BPM válidos A {va}/12, B {vb}/12, NORMAL con verde: "
                f"{'sí' if normal_verde else 'no'}, cierre FIN 0000: {'sí' if cierre else 'no'})")

    def _cierre_emergencia(self, motivo):
        """Último recurso si el cierre normal falla o supera su plazo: libera recursos y termina, sin inventar datos."""
        self._errores_cierre += 1
        try:
            self.evidencia.escribir(f"CIERRE DE EMERGENCIA: {motivo}")
        except Exception:
            pass
        try:
            self.emisor.detener()
        except Exception:
            pass
        tr = self.transporte
        th = threading.Thread(target=lambda: tr.cerrar(), daemon=True) if tr is not None else None
        if th:
            th.start(); th.join(PLAZO_CIERRE_TRANSPORTE_S)
        self.resultado = "ERROR"
        self.motivo_fin = f"{self.motivo_fin}; cierre de emergencia: {motivo}"
        self.advertencias.append("cierre de emergencia: " + motivo)
        self.leds_final = self._leds_final()
        self.resumen = {"modo": "REAL" if self.modo == "real" else "SIMULACION", "resultado": self.resultado, "motivo": self.motivo_fin,
                        "leds_final": self.leds_final, "fin": self.fin_linea,
                        "reporte_instr": "completo" if self.reporte_ok else ("incompleto" if self.reporte_incompleto else "no recibido"),
                        "puerto_cerrado": bool(tr is not None and tr.puerto_cerrado), "advertencias": self.advertencias,
                        "eventos": self.eventos, "evidencia": self.evidencia.ruta if self.evidencia else None,
                        "fase_a_espera": self._estadisticas_fase("FASE_A", False), "fase_b_monitoreo": self._estadisticas_fase("FASE_B", True),
                        "comparacion_muestras_b_menos_a": None, "heartbeats_enviados": self.latidos, "hp_max_ms": None, "ht_final": None,
                        "duracion_s": round(self.ahora() - self.t_inicio, 1) if self.t_inicio else 0, "comandos": [c for c in self.comandos if c[1] != "#H"]}
        self.t_fin = self.ahora()
        self.fase = "TERMINADO"
        try:
            self.evidencia.escribir("=== TERMINADO (emergencia) ===")
            self.evidencia.cerrar(self.resumen)
        except Exception:
            pass

    def _anotar_post(self, texto):
        """Anotación después del cierre (confirmación visual): archivo aparte en la misma carpeta, nunca sobrescribe."""
        if self.evidencia is None:
            return
        ruta = os.path.splitext(self.evidencia.ruta)[0] + "_confirmacion.txt"
        with open(ruta, "a", encoding="utf-8") as g:
            g.write(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S") + "  " + texto + "\n")
        self.ruta_confirmacion = ruta

    # ---- lo que muestra la ventana (nunca espera al controlador más de 50 ms)
    def instantanea(self):
        if not self.lock.acquire(timeout=0.05):
            if self._inst is not None:
                return dict(self._inst, ocupado=True)
            self.lock.acquire()
        try:
            self._inst = self._instantanea()
            return self._inst
        finally:
            self.lock.release()

    def _instantanea(self):
        ahora = self.ahora()
        u = self._ultima()
        edad = None if self.ultima_linea_t is None else ahora - self.ultima_linea_t
        fresca = edad is not None and edad <= SIN_DATOS_S
        tr = self.transporte
        if tr is None:
            com = "Sin conectar (se conecta solo al pulsar INICIAR)"
        elif self.fase == "TERMINADO":
            com = ("Puerto liberado" if self.modo == "real" else "Simulación cerrada") if self.resumen and self.resumen["puerto_cerrado"] else "Cierre NO confirmado"
        elif self.canal_bloqueado:
            com = "ESCRITURA BLOQUEADA: cerrando el puerto"
        elif not tr.activo and not tr.terminado:
            com = "Conectando… (cargando el programa por raw REPL)" if self.modo == "real" else "Conectando… (simulación)"
        elif edad is None:
            com = "Programa iniciado; esperando la primera línea"
        elif fresca:
            com = f"Recibiendo datos (última línea hace {edad:.1f} s)"
        else:
            com = f"SIN COMUNICACIÓN ({edad:.0f} s sin datos)"
        panel = next((d for _, _, d in reversed(self.lineas) if d.get("pn") == 1), None)
        if u is None or not fresca:
            bpm = "Sin datos actuales"
        elif u.get("cmp") == -1:
            bpm = "Dato incompleto (se esperan líneas completas)"
        elif isinstance(u.get("bpm"), int) and isinstance(u.get("pe"), int) and u["pe"] <= BPM_VIGENTE_MS:
            bpm = f"{u['bpm']} BPM"
        else:
            bpm = "Lectura inválida: " + str(u.get("cal") or u.get("txt") or "sin BPM")
        temp = (f"{u['tc']:.1f} °C" if fresca and u and isinstance(u.get("tc"), (int, float)) else "Sin lectura válida")
        leds = (u.get("leds", "???") + str(u.get("lb", "?"))) if (u and fresca) else None
        hp = u.get("hp") if (u and fresca) else None
        if tr is None or not tr.activo:
            hb = f"enviados {self.latidos}" if self.latidos else "—"
        elif hp is None:
            hb = f"enviados {self.latidos} · sin confirmar por el ESP32"
        else:
            hb = f"enviados {self.latidos} · último recibido hace {hp / 1000:.1f} s" + (" (ATRASADO)" if hp > 2500 else "")
        dur = {"VALIDANDO_PULSO": VALIDACION_MAX_S, "PREPARACION": self.dur_prep, "FASE_A": self.dur_a, "FASE_B": self.dur_b, "CAMBIO_MODO": CONFIRMACION_MODO_S}.get(self.fase)
        t_fase = (ahora - self.t_fase) if self.t_fase is not None else 0
        total = ((self.t_fin or ahora) - self.t_inicio) if self.t_inicio else 0
        return {
            "modo_app": self.modo, "fase": self.fase, "t_fase": t_fase, "dur_fase": dur, "total": total,
            "modo_esp32": (u.get("md") if u and u.get("cmp") != -1 else None) if fresca else None,
            "estado_esp32": (u.get("es") if u and u.get("cmp") != -1 else None) if fresca else None,
            "com": com, "heartbeat": hb, "referencia": self.referencia, "bpm": bpm, "temp": temp,
            "mu5": panel.get("mu5") if panel else None, "pa5": panel.get("pa5") if panel else None,
            "leds": leds, "puede_iniciar": self.puede_iniciar(), "verificaciones": self.verificaciones,
            "resultado": self.resultado, "resumen": self.resumen, "analisis": self.analisis,
            "evidencia": self.evidencia.ruta if self.evidencia else None, "eventos": list(self.eventos[-6:]),
            "leds_final": getattr(self, "leds_final", None), "confirmacion_visual": self.confirmacion_visual,
            "pedido_detener": self.pedido_detener, "ocupado": False,
            "linea": None if u is None else {k: u.get(k) for k in ("n", "bpm", "pe", "es", "md", "leds", "lb", "cmp", "tc")},
            "fresca": fresca,
            "calidad_senal": calidad_senal(u, fresca),
            "validos_consec": self.validos_consec, "validos_requeridos": VALIDOS_REQUERIDOS,
            "t_validacion": (ahora - self.t_validacion) if self.t_validacion is not None and self.fase == "VALIDANDO_PULSO" else None,
            "var": (u.get("var") if u and fresca and u.get("cmp") != -1 else None),
            "cal": (u.get("cal") if u and fresca and u.get("cmp") != -1 else None),
        }
