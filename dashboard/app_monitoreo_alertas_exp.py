"""app_monitoreo_alertas_exp.py - EXPERIMENTAL (29-11-2026): app_monitoreo.py + estados de alerta con 4 LED.
Copia de app_monitoreo.py (NO se modifica). Cambios:
  - Ejecuta en el ESP32 esp32-micropython/pruebas/prueba_alertas_leds_exp.py (algoritmo de BPM sin cambios).
  - Envía el modo al ESP32 por el mismo USB: "#M ESPERA" (preparación, prueba inicial, fin) y
    "#M MONITOREO <ref>" al iniciar el monitoreo (ref = BPM promedio de la prueba inicial apta).
  - Reconcilia el modo si el ESP32 informa otro (por ejemplo, tras reconectar el USB).
  - Guarda en la sesión los cambios de estado que informa el ESP32 (campo "estados"); el PC no recalcula el estado.
  - Simulación: el mismo Evaluador del firmware (se lee del archivo) y escenarios "aviso" y "alerta".
Original: Medidor de Estrés IoT: participantes, prueba inicial, monitoreo continuo e historial.
FASE 2 (29-11-2026). Se ejecuta en el PC. Archivo NUEVO: no modifica nada validado.

Reutiliza (importa, sin modificarlos):
  - dashboard/puente_serial_vivo.py  -> conexión raw REPL con el ESP32, parada con Ctrl+C sin reinicio,
                                         lectura de las líneas VIVO (validado 29-11 01:14, 61/61).
  - esp32-micropython/pruebas/prueba_dashboard_vivo.py -> se ejecuta tal cual en el ESP32
                                         (algoritmo de pulso y DS18B20 validados; LED 18/19/21 siempre en 0).

Almacenamiento LOCAL (archivos JSON administrados por Python, sin servicios externos):
  registros_participantes/participantes.json            perfiles {id, nombre, creado, verificacion}
  registros_participantes/sesiones/<id>/<sesion>.json   series reales de BPM y temperatura
  (una sesión de 1 h ocupa ~70 KB; el almacenamiento del navegador tiene ~5 MB y depende del navegador)
  La prueba inicial NO se guarda como sesión: solo su confirmación en el perfil.

Uso (Python 3.13 del proyecto, tiene pyserial):
  python app_monitoreo.py                       # ESP32 real en COM3 (se conecta solo al pulsar "Conectar ESP32")
  python app_monitoreo.py --simulacion --datos CARPETA [--duracion-prueba 12]
        # PRUEBAS EN EL PC: datos SIMULADOS, guardados en otra carpeta y marcados como "simulacion"
Abrir http://127.0.0.1:8765/
"""

import argparse
import datetime
import json
import math
import os
import queue
import random
import re
import secrets
import sys
import threading
import time
import unicodedata
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CARPETA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, CARPETA)
import puente_serial_vivo as base          # noqa: E402  (reutiliza la comunicación validada)
import vivo_compacto_exp                   # noqa: E402  EXPERIMENTAL: completa las líneas VIVO compactas

PROYECTO = base.PROYECTO
DATOS_REALES = os.path.join(PROYECTO, "registros_participantes")
HTML = os.path.join(CARPETA, "app_monitoreo_alertas_exp.html")
FIRMWARE_EXP = os.path.join(PROYECTO, "esp32-micropython", "pruebas", "prueba_alertas_leds_exp.py")
REENVIO_MODO_S = 3.0           # Si el ESP32 informa otro modo, se reenvía como máximo cada 3 s
LATIDO_S = 2.0                 # Heartbeat "#H" al ESP32 cada 2 s (el ESP32 pasa a estado seguro tras 6 s sin él)


def cargar_evaluador():
    """El MISMO Evaluador del firmware experimental (texto entre sus marcadores), para la simulación
    y para registrar en la sesión los criterios exactos con que trabaja el ESP32."""
    fuente = open(FIRMWARE_EXP, encoding="utf-8").read()
    a, b = fuente.index("# ===== INICIO EVALUADOR"), fuente.index("# ===== FIN EVALUADOR")
    g = {}
    exec(fuente[a:b], g)
    criterios = {k: g[k] for k in ("N_MEDIANA", "AVISO_ENTRA", "AVISO_SALE", "ALERTA_ENTRA", "ALERTA_SALE",
                                   "PERSISTENCIA", "INVALIDOS_SIN_SENAL", "SOLO_AUMENTO")}
    return g["Evaluador"], criterios


EVALUADOR, CRITERIOS_ALERTA = cargar_evaluador()
CSS = os.path.join(CARPETA, "app_monitoreo.css")

# ---------------- Criterios (PROPUESTA, a confirmar por el equipo) ----------------
PRUEBA_S = 60                  # Duración de la prueba inicial
CONTEO_S = 30                  # Conteo manual en los primeros 30 s
MIN_FRACCION_PANELES = 0.75    # Apto si >= 75 % de los paneles de 5 s tienen BPM válido (9 de 12)
MIN_FRACCION_TEMP = 0.90       # ... y >= 90 % de las líneas traen temperatura válida
MIN_FRACCION_LINEAS = 0.90     # ... y llegaron >= 90 % de las líneas esperadas (sin cortes)
BPM_VIGENTE_MS = 6500          # Un BPM solo es "actual" si su panel tiene <= 6,5 s
HUECO_S = 3.0                  # Sin línea en 3 s = pérdida de conexión
GUARDADO_PARCIAL_S = 30        # La sesión en curso se respalda cada 30 s
CONFIRMACION_BORRADO = "BORRAR TODO"
APAGAR = threading.Event()     # /api/apagar o Ctrl+C: cierre seguro

# ---------------- Verificación de señal ANTES de la prueba (29-11, autorizado por el equipo) ----------------
# Solo LEE lo que ya envía el ESP32 (bpm, cal, var de cada panel de 5 s). No cambia UMBRAL ni RANGO_MINIMO.
PANELES_VALIDOS_PARA_INICIAR = 2   # "Iniciar prueba" se habilita con 2 paneles válidos consecutivos y recientes
PANEL_RECIENTE_S = BPM_VIGENTE_MS / 1000   # el último panel debe tener <= 6,5 s
SEPARACION_MAX_PANELES_S = 7.5     # dos paneles consecutivos llegan cada 5 s; más separación = hubo un corte
# ---------------- Sincronización de la prueba con los paneles del ESP32 (29-11, autorizado por el equipo) ----------------
# Cada panel resume los 5 s ANTERIORES a su llegada. La prueba se alinea así:
#   panel A llega  -> empieza la preparación de 5 s (la cuenta regresiva)
#   panel B llega  -> resume justo la preparación (NO se cuenta); inicia la medición (t = 0)
#   paneles B+1 ... B+12 -> los 12 paneles de los 60 s (cada uno con datos posteriores al inicio)
PANEL_S = 5                        # el ESP32 envía un panel de BPM cada 5 s
TOLERANCIA_SINC_S = 1.5            # un panel que llega más de 1,5 s fuera de su tiempo = sincronización perdida


def leer_rango_minimo_esp32():
    """RANGO_MINIMO del programa del ESP32, SOLO para mostrarlo como referencia (no se usa para decidir)."""
    try:
        with open(base.SCRIPT_ESP32, encoding="utf-8") as f:
            m = re.search(r"^RANGO_MINIMO\s*=\s*(\d+)", f.read(), re.M)
        return int(m.group(1)) if m else None
    except OSError:
        return None


RANGO_MINIMO_ESP32 = leer_rango_minimo_esp32()


def ahora_iso():
    return datetime.datetime.now().isoformat(timespec="seconds")


def escribir_json(ruta, datos):
    """Escritura atómica: archivo temporal + reemplazo (no deja archivos a medias)."""
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    tmp = ruta + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, ruta)


def leer_json(ruta, defecto):
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return defecto


ID_VALIDO = re.compile(r"^[ps]_[0-9a-zA-Z_]{6,40}$")


# ---------------------------------------------------------------- almacenamiento
class Almacen:
    def __init__(self, carpeta, origen):
        self.carpeta = carpeta
        self.origen = origen
        self.lock = threading.RLock()
        self.ruta_perfiles = os.path.join(carpeta, "participantes.json")
        os.makedirs(os.path.join(carpeta, "sesiones"), exist_ok=True)
        if not os.path.exists(self.ruta_perfiles):
            escribir_json(self.ruta_perfiles, {"version": 1, "origen": origen, "participantes": []})
        datos = leer_json(self.ruta_perfiles, {})
        if datos.get("origen") not in (None, origen):
            raise SystemExit(f"La carpeta {carpeta} tiene datos de origen '{datos.get('origen')}', "
                             f"no '{origen}'. No se mezclan datos reales y simulados.")
        self.recuperar_parciales()

    # --- perfiles
    def perfiles(self):
        with self.lock:
            return leer_json(self.ruta_perfiles, {"participantes": []}).get("participantes", [])

    def guardar_perfiles(self, lista):
        with self.lock:
            escribir_json(self.ruta_perfiles, {"version": 1, "origen": self.origen, "participantes": lista})

    def perfil(self, pid):
        return next((p for p in self.perfiles() if p["id"] == pid), None)

    def crear(self, nombre):
        nombre = unicodedata.normalize("NFC", " ".join(str(nombre).split()))
        if not nombre or len(nombre) > 40 or any(unicodedata.category(c).startswith("C") for c in nombre):
            raise ValueError("Escribe un nombre o apodo de 1 a 40 caracteres.")
        with self.lock:
            lista = self.perfiles()
            if any(p["nombre"].casefold() == nombre.casefold() for p in lista):
                raise ValueError("Ya existe un participante con ese nombre o apodo. Selecciónalo en la lista.")
            p = {"id": "p_" + secrets.token_hex(6), "nombre": nombre, "creado": ahora_iso(), "verificacion": None}
            lista.append(p)
            self.guardar_perfiles(lista)
            return p

    def verificar(self, pid, verificacion):
        with self.lock:
            lista = self.perfiles()
            for p in lista:
                if p["id"] == pid:
                    p["verificacion"] = verificacion
            self.guardar_perfiles(lista)

    # --- sesiones
    def carpeta_sesiones(self, pid):
        if not ID_VALIDO.match(pid or ""):
            raise ValueError("ID inválido")
        return os.path.join(self.carpeta, "sesiones", pid)

    def guardar_sesion(self, s, parcial=False):
        ruta = os.path.join(self.carpeta_sesiones(s["participante_id"]), s["id"] + (".parcial.json" if parcial else ".json"))
        with self.lock:
            escribir_json(ruta, s)
            if not parcial:
                try:
                    os.remove(ruta.replace(".json", ".parcial.json"))
                except FileNotFoundError:
                    pass

    def sesiones(self, pid):
        car = self.carpeta_sesiones(pid)
        if not os.path.isdir(car):
            return []
        res = []
        for n in sorted(os.listdir(car)):
            if n.endswith(".json") and not n.endswith(".parcial.json"):
                s = leer_json(os.path.join(car, n), None)
                if s and s.get("participante_id") == pid:
                    res.append({k: s.get(k) for k in ("id", "inicio", "fin", "duracion_s", "origen", "interrumpida", "resumen")})
        return res

    def sesion(self, pid, sid):
        if not ID_VALIDO.match(sid or ""):
            raise ValueError("ID inválido")
        s = leer_json(os.path.join(self.carpeta_sesiones(pid), sid + ".json"), None)
        return s if s and s.get("participante_id") == pid else None

    def recuperar_parciales(self):
        """Si la app se cerró de golpe, la sesión respaldada se conserva marcada como interrumpida."""
        raiz = os.path.join(self.carpeta, "sesiones")
        for pid in os.listdir(raiz):
            car = os.path.join(raiz, pid)
            for n in os.listdir(car) if os.path.isdir(car) else []:
                if n.endswith(".parcial.json"):
                    s = leer_json(os.path.join(car, n), None)
                    if s:
                        s["interrumpida"] = True
                        s["fin"] = s.get("fin") or s.get("ultimo_respaldo")
                        t = s["temp"][-1][0] if s.get("temp") else 0
                        cerrar_datos(s, t, "Sesión interrumpida (la aplicación se cerró); recuperada del respaldo")
                        self.guardar_sesion(s)

    def borrar_todo(self):
        """Borra SOLO perfiles y sesiones de esta carpeta (no evidencias, código ni configuración)."""
        import shutil
        with self.lock:
            shutil.rmtree(os.path.join(self.carpeta, "sesiones"), ignore_errors=True)
            os.makedirs(os.path.join(self.carpeta, "sesiones"), exist_ok=True)
            self.guardar_perfiles([])


# ---------------------------------------------------------------- estado de la aplicación
class EstadoApp(base.Estado):
    """Estado del puente validado + prueba inicial y sesión de monitoreo."""

    def __init__(self, origen, puerto, registro, almacen, duracion_prueba):
        super().__init__(origen, puerto, registro)
        self.almacen = almacen
        self.duracion_prueba = duracion_prueba
        self.prueba = None          # {pid, t0, lineas:[(t,d)], fin, eventos, _ultima, _perdida, _pulso_ok}
        self.sesion = None          # dict de la sesión en curso
        self.lock_app = threading.RLock()
        self.conectando = False
        self.paneles = []           # últimos paneles de BPM recibidos: {pc, np, bpm, cal, var}
        self.ultimo_aborto = None   # motivo de la última prueba detenida sin resultados
        self.modo_deseado = ("ESPERA", None)   # EXPERIMENTAL: modo que el PC quiere en el ESP32
        self.ultimo_envio_modo = 0.0
        self.sim_ev = EVALUADOR()               # Solo en simulación: el mismo evaluador del firmware
        self.sim_cmd = [0, 0]                   # Simulación: comandos aceptados / rechazados
        self.latidos_pausados_hasta = 0.0       # Solo pruebas en simulación: el PC deja de enviar heartbeat
        self.completador = vivo_compacto_exp.Completador()   # EXPERIMENTAL: VIVO compacto -> línea completa
        self.sim_firma = None; self.sim_k = 0   # Simulación: mismo formato compacto que el firmware

    # ---- EXPERIMENTAL: modo del ESP32 (ESPERA / MONITOREO)
    def enviar_modo(self, modo, ref=None, motivo=""):
        """Envía "#M ESPERA" o "#M MONITOREO <ref>" al ESP32 (en simulación, al evaluador simulado)."""
        self.modo_deseado = (modo, ref)
        self.ultimo_envio_modo = time.time()
        texto = "#M ESPERA" if modo == "ESPERA" else "#M MONITOREO %.1f" % ref
        if self.origen == "simulacion":
            ok = self.sim_ev.iniciar_monitoreo(ref, int((time.time() - (self.t0 or time.time())) * 1000)) if modo == "MONITOREO" else (self.sim_ev.detener() or True)
            self.sim_cmd[0 if ok else 1] += 1
        else:
            ser = self.ser
            if ser is None or not self.activo or self.detenido:
                self.anotar(f"[APP] Modo {texto} pendiente: el ESP32 no está conectado ({motivo})")
                return False
            try:
                ser.write((texto + "\n").encode("ascii"))
            except Exception as e:
                self.anotar(f"[APP] No se pudo enviar {texto}: {e}")
                return False
        self.anotar(f"[APP] Modo enviado al ESP32: {texto} ({motivo})")
        return True

    def hilo_latido(self):
        """EXPERIMENTAL: heartbeat PC -> ESP32 cada LATIDO_S. Hilo propio: no toca la lectura de las líneas VIVO."""
        while True:
            time.sleep(LATIDO_S)
            if time.time() < self.latidos_pausados_hasta:
                continue
            if self.origen == "simulacion":
                self.sim_ev.latido_pc(int((time.time() - (self.t0 or time.time())) * 1000))
                continue
            ser = self.ser
            if ser is not None and self.activo and not self.detenido:
                try:
                    ser.write(b"#H\n")
                except Exception as e:
                    self.anotar(f"[APP] No se pudo enviar el heartbeat: {e}")

    def reconciliar_modo(self, d):
        """Si el ESP32 informa un modo distinto del deseado (reinicio, reconexión, comando perdido), se reenvía."""
        modo, ref = self.modo_deseado
        md = d.get("md")
        if md is None:
            return
        distinto = md != modo or (modo == "MONITOREO" and d.get("ref") != round(ref, 1))
        if distinto and time.time() - self.ultimo_envio_modo >= REENVIO_MODO_S:
            self.anotar(f"[APP] El ESP32 informa modo {md} (ref {d.get('ref')}); se esperaba {modo} (ref {ref}): se reenvía")
            s = self.sesion
            if s:
                t = round(time.time() - s["_t0"], 1)
                s["eventos"].append([t, f"Modo del ESP32 reconciliado ({md} -> {modo})"])
            self.enviar_modo(modo, ref, "reconciliación")

    # Se intercepta cada línea VIVO que el puente validado reparte a los navegadores
    def emitir(self, evento, datos):
        if evento == "datos":
            self.completador.completar(datos)   # EXPERIMENTAL: antes de mostrar o guardar (mismo diccionario)
        super().emitir(evento, datos)
        if evento == "datos":
            self.nueva_linea(datos)

    # ---- verificación de señal (solo lectura de los paneles del ESP32)
    def senal(self):
        """Estado de la señal de pulso para la pantalla de preparación.
        SIN SEÑAL: no llegan datos, no hay panel reciente o el ESP32 no detecta latidos.
        SEÑAL DÉBIL: llegan paneles, pero el ESP32 no entrega un BPM válido (variación baja, inestable...).
        SEÑAL VÁLIDA: el último panel (<= 6,5 s) trae un BPM válido del ESP32.
        listo_prueba: los 2 últimos paneles son válidos, consecutivos (np seguido, sin corte) y recientes."""
        with self.lock_app:
            paneles = list(self.paneles)
        ahora = time.time()
        conexion = self.resumen()["conexion"]
        r = {"estado": "SIN SEÑAL", "var": None, "var_min": RANGO_MINIMO_ESP32, "cal": None, "bpm": None,
             "edad_panel_s": None, "consecutivos": 0, "requeridos": PANELES_VALIDOS_PARA_INICIAR,
             "listo_prueba": False, "motivo": "", "consejo": ""}
        if conexion != "conectado":
            r.update(motivo="El ESP32 no está enviando datos.", consejo="Conecta el ESP32 y espera a que lleguen datos.")
            return r
        if not paneles:
            r.update(motivo="Esperando el primer panel de pulso (llega cada 5 s).",
                     consejo="Coloca la yema del dedo sobre el sensor, con presión suave, y espera.")
            return r
        u = paneles[-1]
        edad = ahora - u["pc"]
        r.update(var=u["var"], cal=u["cal"], edad_panel_s=round(edad, 1))
        if edad > PANEL_RECIENTE_S:
            r.update(motivo=f"No llega un panel de pulso desde hace {edad:.0f} s.", consejo="Espera unos segundos.")
            return r
        if isinstance(u["bpm"], int):
            r.update(estado="SEÑAL VÁLIDA", bpm=u["bpm"])
        elif u["cal"] == "SIN DATOS":
            r.update(estado="SIN SEÑAL", motivo="El ESP32 no detecta latidos nuevos.",
                     consejo="Coloca la yema del dedo cubriendo todo el sensor, con presión suave, y no la muevas.")
        else:
            r["estado"] = "SEÑAL DÉBIL"
            if u["cal"] == "INESTABLE":
                r.update(motivo="Señal inestable (probable movimiento).",
                         consejo="Apoya la mano sobre la mesa y mantén el dedo quieto unos segundos.")
            else:
                r.update(motivo="Señal débil: la onda del pulso es pequeña" +
                         (f" (variación {u['var']}; el ESP32 exige al menos {RANGO_MINIMO_ESP32})." if u["var"] is not None and RANGO_MINIMO_ESP32 else "."),
                         consejo="Ajusta suavemente la posición del dedo: cubre todo el sensor con la yema, "
                                 "sin apretar fuerte ni dejarlo flojo. Si el dedo está frío, caliéntalo un momento.")
        # paneles válidos consecutivos desde el más reciente hacia atrás
        n = 0
        for i in range(len(paneles) - 1, -1, -1):
            p = paneles[i]
            if not isinstance(p["bpm"], int):
                break
            if n > 0:
                sig = paneles[i + 1]
                if not (isinstance(p["np"], int) and isinstance(sig["np"], int) and sig["np"] == p["np"] + 1
                        and sig["pc"] - p["pc"] <= SEPARACION_MAX_PANELES_S):
                    break
            n += 1
        r["consecutivos"] = n
        r["listo_prueba"] = r["estado"] == "SEÑAL VÁLIDA" and n >= PANELES_VALIDOS_PARA_INICIAR
        if r["estado"] == "SEÑAL VÁLIDA":
            r["motivo"] = (f"Señal válida: {u['bpm']} BPM. Puedes iniciar la prueba." if r["listo_prueba"] else
                           f"Señal válida ({n} de {PANELES_VALIDOS_PARA_INICIAR} paneles seguidos). Mantén el dedo quieto.")
            r["consejo"] = "Mantén el dedo quieto y la presión suave."
        return r

    def evento_prueba(self, p, t, texto):
        """Registra un evento de la prueba (pérdida o recuperación). No inventa valores ni reinicia el tiempo."""
        t = round(t, 1)
        p["eventos"].append([t, texto])
        self.anotar(f"[APP] Prueba inicial t={t:.1f}s: {texto}")
        super().emitir("prueba_evento", {"t": t, "texto": texto})

    # ---- prueba inicial sincronizada: sincronizando -> preparacion -> midiendo
    def paneles_prueba(self):
        return max(1, int(self.duracion_prueba // PANEL_S))

    def linea_prueba(self, p, d, ahora):
        """Fases: sincronizando -> preparacion -> midiendo (tolerancia a movimientos leves, 29-11).
        Un panel de BPM inválido (señal débil/inestable) NUNCA detiene la prueba: se avisa "ESTABILIZA EL DEDO" y,
        durante la medición, queda como dato ausente (bpm null). Antes de medir solo detienen la prueba los errores
        reales de comunicación serial, de secuencia de paneles o de sincronización temporal."""
        es_panel = d.get("pn") == 1
        npn = d.get("np")
        n = d.get("n")
        perdidas = n - p["_n"] - 1 if isinstance(n, int) and isinstance(p.get("_n"), int) else 0   # líneas serie perdidas
        if isinstance(n, int):
            p["_n"] = n
        if p["fase"] in ("sincronizando", "preparacion"):
            if perdidas > 0:      # líneas serie perdidas antes de medir (para clasificar un plazo vencido)
                p["_perdidas_previas"] = p.get("_perdidas_previas", 0) + perdidas
                if p["fase"] == "preparacion":
                    p["_corte_prep"] = p.get("_corte_prep", 0) + perdidas
            if not es_panel:
                return
            ok = isinstance(d.get("bpm"), int)
            if p["fase"] == "sincronizando":
                p.update(fase="preparacion", t_fase=ahora, np_sinc=npn, _corte_prep=0)
                self.anotar(f"[APP] Prueba inicial: sincronizada con el panel {npn} ({'válido' if ok else d.get('cal')}); "
                            f"preparación de {PANEL_S} s")
                super().emitir("prueba_fase", {"fase": "preparacion", "s": PANEL_S, "np": npn})
                if not ok:
                    self.aviso_prueba(f"Preparación: panel {npn} inválido ({d.get('cal')}, variación {d.get('var')}). "
                                      "ESTABILIZA EL DEDO. No se cuenta y la prueba continúa.")
                return
            # preparacion: el panel siguiente debe ser exactamente np_sinc + 1 y llegar a los 5 s (± 1,5 s)
            esperado = p["np_sinc"] + 1
            dt = ahora - p["t_fase"]
            if p["_corte_prep"]:
                return self.abortar_prueba(p, f"Pérdida de comunicación serial durante la preparación: se perdieron "
                                              f"{p['_corte_prep']} línea(s) del ESP32. Revisa el cable USB y vuelve a intentarlo.")
            if npn != esperado:
                return self.abortar_prueba(p, f"Error de secuencia de paneles durante la preparación: llegó el panel {npn}, "
                                              f"se esperaba el {esperado}. Repite la prueba.")
            if abs(dt - PANEL_S) > TOLERANCIA_SINC_S:
                return self.abortar_prueba(p, f"Pérdida de sincronización temporal: el panel {npn} llegó a los {dt:.1f} s "
                                              f"(se esperaban {PANEL_S} s). Repite la prueba.")
            p.update(fase="midiendo", t0=ahora, np0=npn, _ultima=ahora, _np_ult=npn, _t_np_ult=0.0, _pulso_ok=True)
            self.anotar(f"[APP] Prueba inicial: MEDICIÓN iniciada (t=0) con el panel {npn} ({'válido' if ok else d.get('cal')}; "
                        f"resume la preparación, no se cuenta); se cuentan los paneles {npn + 1}–{npn + self.paneles_prueba()}")
            super().emitir("prueba_fase", {"fase": "midiendo", "duracion": self.duracion_prueba, "np0": npn})
            if not ok:
                self.aviso_prueba(f"Preparación: panel {npn} inválido ({d.get('cal')}, variación {d.get('var')}). "
                                  "ESTABILIZA EL DEDO. No se cuenta y la medición comienza igual.")
            return
        # midiendo: nunca se detiene por señal débil; se registra todo tal como llega
        t = ahora - p["t0"]
        if t > self.duracion_prueba + TOLERANCIA_SINC_S:
            return
        p["lineas"].append((round(t, 2), d))
        super().emitir("prueba_linea", {"t": round(t, 2), "d": d})
        p["_ultima"] = ahora
        if p["_perdida"]:
            p["_perdida"] = False
            self.evento_prueba(p, t, "Comunicación serial recuperada")
        elif perdidas > 0:
            self.evento_prueba(p, t, f"Comunicación serial: se perdieron {perdidas} línea(s) del ESP32")
        if perdidas < 0:
            self.evento_prueba(p, t, f"Error de secuencia: el contador de líneas del ESP32 retrocedió (n={n})")
        if es_panel:
            ok = isinstance(d.get("bpm"), int)
            if not isinstance(npn, int) or npn <= p["_np_ult"]:
                self.evento_prueba(p, t, f"Error de secuencia de paneles: panel {npn} repetido o fuera de orden")
            elif npn > p["_np_ult"] + 1 and perdidas <= 0 and t - p["_t_np_ult"] < 2 * PANEL_S - TOLERANCIA_SINC_S:
                self.evento_prueba(p, t, f"Error de secuencia de paneles: salto del panel {p['_np_ult']} al {npn} sin corte de comunicación")
            if isinstance(npn, int):
                p["_np_ult"] = max(p["_np_ult"], npn)
            p["_t_np_ult"] = t
            if p["_pulso_ok"] and not ok:
                self.evento_prueba(p, t, f"Señal fisiológica débil: panel {npn} inválido ({d.get('cal')}, variación "
                                         f"{d.get('var')}). Dato ausente; la prueba continúa")
            elif p["_pulso_ok"] is False and ok:
                self.evento_prueba(p, t, f"Señal de pulso recuperada (panel {npn}: {d.get('bpm')} BPM)")
            p["_pulso_ok"] = ok
            super().emitir("prueba_progreso", progreso_prueba(p, self.duracion_prueba, t))
            if isinstance(npn, int) and npn >= p["np0"] + self.paneles_prueba():
                self.cerrar_prueba(p)

    def aviso_prueba(self, texto):
        """Aviso antes de la medición (no detiene la prueba)."""
        self.anotar("[APP] Prueba inicial: " + texto)
        super().emitir("prueba_aviso", {"texto": texto})

    def abortar_prueba(self, p, motivo):
        """La prueba no llega a medirse (señal o sincronización perdida antes de empezar): se informa, sin resultados."""
        p["fin"] = time.time()
        self.prueba = None
        self.ultimo_aborto = motivo
        self.anotar(f"[APP] Prueba inicial DETENIDA sin resultados: {motivo}")
        super().emitir("prueba_abortada", {"motivo": motivo})

    def cerrar_prueba(self, p):
        """Cierra la prueba al llegar su último panel (o al vencer el plazo); guarda SOLO la confirmación si fue apta."""
        if p["fin"] is not None:
            return
        p["fin"] = time.time()
        res = resultado_prueba(p["lineas"], self.duracion_prueba, p["eventos"], p["np0"])
        if res["apto"]:
            self.almacen.verificar(p["pid"], {"apto": True, "fecha": ahora_iso(), "bpm_validos": res["bpm_validos"],
                                              "paneles": res["paneles_esperados"], "bpm_prom": res["bpm_prom"],
                                              "temp_min": res["temp_min"], "temp_max": res["temp_max"],
                                              "duracion_s": self.duracion_prueba, "origen": self.origen})
        self.anotar(f"[APP] Prueba inicial TERMINADA participante {p['pid']}: apto={res['apto']} "
                    f"BPM válidos {res['bpm_validos']}/{res['paneles_esperados']} prom {res['bpm_prom']} "
                    f"temp {res['temp_min']}–{res['temp_max']} líneas {res['lineas']} motivos {res['motivos']} "
                    f"eventos {res['eventos']} sincronización {res['sincronizacion']}")
        super().emitir("prueba_fin", {"resultado": res})

    def nueva_linea(self, d):
        ahora = time.time()
        with self.lock_app:
            self.reconciliar_modo(d)        # EXPERIMENTAL
            if d.get("pn") == 1:
                self.paneles.append({"pc": ahora, "np": d.get("np"), "bpm": d.get("bpm") if isinstance(d.get("bpm"), int) else None,
                                     "cal": d.get("cal"), "var": d.get("var")})
                del self.paneles[:-6]
            p = self.prueba
            if p and p["fin"] is None:
                self.linea_prueba(p, d, ahora)
            super().emitir("senal", self.senal())
            s = self.sesion
            if s:
                t = round(ahora - s["_t0"], 1)
                tc = d.get("tc") if isinstance(d.get("tc"), (int, float)) else None
                s["temp"].append([t, tc])
                punto = {"t": t, "tc": tc}
                if d.get("pn") == 1:
                    bpm = d.get("bpm") if isinstance(d.get("bpm"), int) else None
                    s["bpm"].append([t, bpm, d.get("cal")])
                    punto.update(bpm=bpm, cal=d.get("cal"), panel=True)
                es = d.get("es") if d.get("md") == "MONITOREO" else None
                if es != s.get("_es_prev", "?"):           # EXPERIMENTAL: cambios de estado informados por el ESP32
                    s["_es_prev"] = es
                    s["estados"].append([t, es, d.get("mo"), d.get("dv")])
                    texto = "Estado del ESP32: " + (es or "sin estado (modo " + str(d.get("md")) + ")") + " · " + str(d.get("mo"))
                    s["eventos"].append([t, texto])
                    super().emitir("sesion_evento", {"t": t, "texto": texto})
                s["_ultima"] = ahora
                if s["_perdida"]:
                    s["_perdida"] = False
                    s["eventos"].append([t, "Conexión recuperada"])
                    super().emitir("sesion_evento", {"t": t, "texto": "Conexión recuperada"})
                super().emitir("sesion_punto", punto)

    def vigilar(self):
        """Cada segundo: pérdidas de conexión durante la sesión y respaldo parcial."""
        while True:
            time.sleep(1)
            with self.lock_app:
                ahora = time.time()
                p = self.prueba
                if p and p["fin"] is None:
                    limite = SEPARACION_MAX_PANELES_S if p["fase"] == "sincronizando" else PANEL_S + TOLERANCIA_SINC_S + 0.5
                    if p["fase"] in ("sincronizando", "preparacion") and ahora - p["t_fase"] > limite:
                        sin_datos = ahora - (self.ultimo_dato or 0)
                        if sin_datos > HUECO_S or p.get("_perdidas_previas"):
                            self.abortar_prueba(p, f"Pérdida de comunicación serial antes de medir: "
                                                   f"{'no llegan datos del ESP32 desde hace %.0f s' % sin_datos if sin_datos > HUECO_S else 'se perdieron %d línea(s) del ESP32' % p['_perdidas_previas']}"
                                                   f". Revisa el cable USB y vuelve a intentarlo.")
                        else:
                            self.abortar_prueba(p, "Pérdida de sincronización temporal: llegan datos, pero no llegó a tiempo "
                                                   "el panel de pulso esperado. Repite la prueba.")
                    elif p["fase"] == "midiendo":
                        if not p["_perdida"] and ahora - p["_ultima"] > HUECO_S and ahora - p["t0"] <= self.duracion_prueba:
                            p["_perdida"] = True
                            self.evento_prueba(p, ahora - p["t0"], "Pérdida de comunicación serial con el ESP32 (sin datos > 3 s). "
                                                                   "La prueba continúa; los datos perdidos no se inventan")
                        if ahora - p["t0"] > self.duracion_prueba + 3:
                            self.cerrar_prueba(p)    # faltó el último panel: el resultado informa la sincronización perdida
                if ahora - (self.ultimo_dato or 0) > 1.5:
                    super().emitir("senal", self.senal())   # sin líneas nuevas: la pantalla igual se actualiza
                s = self.sesion
                if not s:
                    continue
                if not s["_perdida"] and ahora - s["_ultima"] > HUECO_S:
                    s["_perdida"] = True
                    t = round(ahora - s["_t0"], 1)
                    s["eventos"].append([t, "Pérdida de conexión con el ESP32 (sin datos > 3 s)"])
                    super().emitir("sesion_evento", {"t": t, "texto": "Pérdida de conexión con el ESP32"})
                if ahora - s["_respaldo"] >= GUARDADO_PARCIAL_S:
                    s["_respaldo"] = ahora
                    self.almacen.guardar_sesion(publica(s, ultimo_respaldo=ahora_iso()), parcial=True)

    def lectura_actual_valida(self):
        """¿Hay lecturas ACTUALES y válidas? (requisito para iniciar un monitoreo)"""
        r = self.resumen()
        d = self.ultimo_datos
        if r["conexion"] != "conectado" or not d:
            return False, "El ESP32 no está enviando datos."
        if not isinstance(d.get("tc"), (int, float)):
            return False, "El DS18B20 no tiene una lectura válida reciente."
        if not (isinstance(d.get("bpm"), int) and isinstance(d.get("pe"), int) and d["pe"] <= BPM_VIGENTE_MS):
            return False, "Aún no hay un BPM válido y reciente. Coloca el dedo y espera unos segundos."
        return True, "Lecturas actuales válidas"


def publica(s, **extra):
    d = {k: v for k, v in s.items() if not k.startswith("_")}
    d.update(extra)
    return d


def progreso_prueba(p, duracion, t):
    """Conteo en vivo durante la medición (para la pantalla)."""
    n_tot = max(1, int(duracion // PANEL_S))
    vistos = {}
    for _, d in p["lineas"]:
        k = d.get("np")
        if d.get("pn") == 1 and isinstance(k, int) and p["np0"] < k <= p["np0"] + n_tot and k not in vistos:
            vistos[k] = isinstance(d.get("bpm"), int)
    hasta = min(n_tot, int((t + TOLERANCIA_SINC_S) // PANEL_S))
    validos = sum(vistos.values())
    return {"validos": validos, "invalidos": len(vistos) - validos, "ausentes": max(0, hasta - len(vistos)),
            "esperados": n_tot, "necesarios": math.ceil(MIN_FRACCION_PANELES * n_tot), "transcurridos": hasta}


def resultado_prueba(lineas, duracion, eventos=None, np0=None):
    """Resultados de la prueba inicial (no se guardan como sesión).
    np0 = panel con que empezó la medición: se cuentan SOLO los paneles np0+1 ... np0+N (N = duración / 5).
    Se distinguen 4 problemas: señal fisiológica (panel inválido = dato ausente, cuenta para 9/12),
    comunicación serial (líneas perdidas según el contador n del ESP32), secuencia de paneles y sincronización
    temporal (estos dos invalidan los resultados)."""
    N = max(1, int(duracion // PANEL_S))
    necesarios = math.ceil(MIN_FRACCION_PANELES * N)
    todos = [(t, d) for t, d in lineas if d.get("pn") == 1]
    secuencia, tiempo, cortes = [], [], []
    # 1) comunicación serial: huecos en el contador de líneas n del ESP32
    for (ta, da), (tb, db) in zip(lineas, lineas[1:]):
        na, nb = da.get("n"), db.get("n")
        if isinstance(na, int) and isinstance(nb, int):
            if nb - na > 1:
                cortes.append([ta, tb, nb - na - 1])
            elif nb <= na:
                secuencia.append(f"el contador de líneas del ESP32 retrocedió en t={tb:.1f} s (¿reinicio?)")
    t_ultima = lineas[-1][0] if lineas else 0.0
    t_primera = lineas[0][0] if lineas else duracion
    if t_primera > 1 + TOLERANCIA_SINC_S:
        cortes.insert(0, [0.0, t_primera, int(t_primera) - 1])
    if t_ultima < duracion - TOLERANCIA_SINC_S:
        cortes.append([t_ultima, duracion, int(duracion - t_ultima)])
    lineas_perdidas = sum(c[2] for c in cortes)

    def por_corte(ta, tb):      # ¿se perdieron líneas entre ta y tb?
        return any(c[0] >= ta - 0.01 and c[1] <= tb + 0.01 for c in cortes)

    def slot_en_corte(T):       # ¿el panel esperado en T cayó dentro de un corte?
        return any(c[0] - 0.5 <= T <= c[1] + 0.5 for c in cortes)

    contados, prev, t_prev = {}, np0, 0.0
    if np0 is None:
        secuencia.append("la prueba no tiene panel de inicio")
        prev = -10 ** 9
    for t, d in todos:
        k = d.get("np")
        if not isinstance(k, int):
            secuencia.append(f"panel sin número en t={t:.1f} s")
            continue
        if k <= prev:
            secuencia.append(f"panel {k} repetido o fuera de orden (t={t:.1f} s)")
        elif k > prev + 1 and not por_corte(t_prev, t):
            secuencia.append(f"salto del panel {prev} al {k} sin corte de comunicación (t={t:.1f} s)")
        if np0 is not None and np0 < k <= np0 + N and k not in contados and k > prev:
            contados[k] = (t, d)
            desvio = abs(t - PANEL_S * (k - np0))
            if desvio > TOLERANCIA_SINC_S:
                tiempo.append(f"el panel {k} llegó a los {t:.1f} s (se esperaba a los {PANEL_S * (k - np0)} s)")
        prev, t_prev = max(prev, k), t
    perdidos_corte, faltan_sin_corte = [], []
    if np0 is not None:
        for k in range(np0 + 1, np0 + N + 1):
            if k not in contados:
                (perdidos_corte if slot_en_corte(PANEL_S * (k - np0)) else faltan_sin_corte).append(k)
    if faltan_sin_corte:   # con errores de secuencia, el faltante es parte de ese error; si no, es temporal
        (secuencia if secuencia else tiempo).append("no llegaron a tiempo los paneles " + ", ".join(map(str, faltan_sin_corte)) + " (sin corte de comunicación)")
    paneles = sorted(contados.values(), key=lambda x: x[0])
    desvios = [abs(t - PANEL_S * (d["np"] - np0)) for t, d in paneles] if np0 is not None else []
    validos = [(t, d["bpm"]) for t, d in paneles if isinstance(d.get("bpm"), int)]
    invalidos = len(paneles) - len(validos)
    sinc = {"ok": not secuencia and not tiempo, "np_inicio": np0, "paneles_contados": [d.get("np") for _, d in paneles],
            "excluidos": len(todos) - len(paneles), "desvio_max_s": round(max(desvios), 2) if desvios else None,
            "secuencia": secuencia, "tiempo": tiempo, "problemas": secuencia + tiempo,
            "cortes": [[round(a, 1), round(b, 1), c] for a, b, c in cortes], "lineas_perdidas": lineas_perdidas,
            "paneles_perdidos_corte": perdidos_corte}
    temps = [d["tc"] for _, d in lineas if isinstance(d.get("tc"), (int, float))]
    esperadas_l = max(1, int(duracion))
    calidades = {}
    for _, d in paneles:
        calidades[d.get("cal")] = calidades.get(d.get("cal"), 0) + 1
    pa = [d.get("pa") for _, d in lineas if isinstance(d.get("pa"), int)]
    mu = [d.get("mu") for _, d in lineas[1:] if isinstance(d.get("mu"), int)]
    motivos = []
    if secuencia:
        motivos.append("Error de secuencia de paneles: " + "; ".join(secuencia) + ". Estos resultados NO son válidos; repite la prueba")
    if tiempo:
        motivos.append("Pérdida de sincronización temporal: " + "; ".join(tiempo) + ". Estos resultados NO son válidos; repite la prueba")
    # Desfase (informativo): con la sincronización el primer panel contado llega a ~5 s y no trae datos previos.
    previo_s = round(max(0.0, 5.0 - paneles[0][0]), 1) if paneles else None
    if len(validos) < necesarios:
        motivos.append(f"BPM válidos {len(validos)}/{N} (se necesitan {necesarios}; {invalidos} inválidos por señal, "
                       f"{len(perdidos_corte)} perdidos por corte de comunicación)")
    if len(temps) < MIN_FRACCION_TEMP * esperadas_l:
        motivos.append(f"temperatura válida en {len(temps)} de {esperadas_l} s")
    if len(lineas) < MIN_FRACCION_LINEAS * esperadas_l:
        motivos.append(f"llegaron {len(lineas)} de {esperadas_l} datos (corte de comunicación serial: {lineas_perdidas} línea(s) perdidas)")
    filas = [{"t": t, "np": d.get("np"), "bpm": d.get("bpm") if isinstance(d.get("bpm"), int) else None,
              "txt": d.get("txt"), "cal": d.get("cal"), "var": d.get("var"), "tc": d.get("tc")} for t, d in paneles]
    filas += [{"t": float(PANEL_S * (k - np0)), "np": k, "bpm": None, "txt": "perdido por corte de comunicación",
               "cal": "SIN DATO (comunicación)", "var": None, "tc": None} for k in perdidos_corte]
    filas.sort(key=lambda x: x["t"])
    return {
        "paneles": filas,
        "bpm_validos": len(validos), "paneles_esperados": N, "lineas": len(lineas),
        "conteo": {"validos": len(validos), "invalidos_senal": invalidos, "perdidos_corte": len(perdidos_corte),
                   "esperados": N, "necesarios": necesarios},
        "bpm_prom": round(sum(b for _, b in validos) / len(validos), 1) if validos else None,
        "bpm_conteo": round(sum(b for t, b in validos if t <= CONTEO_S + 0.5) / max(1, len([1 for t, _ in validos if t <= CONTEO_S + 0.5])), 1)
                      if any(t <= CONTEO_S + 0.5 for t, _ in validos) else None,
        "temp_min": min(temps) if temps else None, "temp_max": max(temps) if temps else None,
        "temp_validas": len(temps), "calidades": calidades,
        "muestras_min": min(mu) if mu else None, "pausa_max": max(pa) if pa else None,
        "leds": sorted({d.get("leds") for _, d in lineas if d.get("leds")}),
        "apto": not motivos, "motivos": motivos,
        "eventos": list(eventos or []), "primer_panel_previo_s": previo_s, "sincronizacion": sinc,
    }


# ---------------------------------------------------------------- simulación (SOLO pruebas en el PC)
def hilo_simulacion(estado):
    """Genera líneas con el MISMO formato que el ESP32. Origen 'simulacion': nunca se guarda en la carpeta real.
    Escenario controlable por /api/simulacion: dedo | sin_dedo | sin_latidos | inestable | sin_temp | corte.
    Plan por panel (pruebas): {np: debil | inestable | corte | repetido | salto}. En "corte" el ESP32 simulado
    sigue contando (como el real): solo se pierden las líneas en el PC."""
    estado.cambiar("SIMULACIÓN en el PC (sin ESP32): datos ficticios para pruebas lógicas", activo=True)
    estado.t0 = time.time()
    n = 0; np_ = 0; t_panel = None; bpm_base = 72.0; panel = None; tok = 0
    t_ini = time.time()
    while True:
        time.sleep(1)
        esc = estado.escenario
        if esc == "sin_heartbeat":             # EXPERIMENTAL: el PC deja de enviar heartbeat 12 s (PC colgado)
            estado.latidos_pausados_hasta = time.time() + 12; estado.escenario = esc = "dedo"
            estado.anotar("[SIMULACIÓN] heartbeat del PC pausado 12 s")
        if esc == "reinicio":                  # EXPERIMENTAL: el ESP32 simulado se reinicia (vuelve a ESPERA)
            estado.sim_ev = EVALUADOR(); estado.sim_cmd = [0, 0]; estado.escenario = esc = "dedo"
            estado.sim_firma = None; estado.sim_k = 0; n = 0; np_ = 0; t_panel = None; panel = None; t_ini = time.time()   # el programa vuelve a empezar
            estado.anotar("[SIMULACIÓN] reinicio del ESP32 simulado: modo ESPERA")
        n += 1
        accion = estado.plan.get(-(-n // 5))      # acción planificada para el panel de esta ventana de 5 s
        t_ms = int((time.time() - t_ini) * 1000)
        tc = None if esc == "sin_temp" else round(26.0 + 0.5 * math.sin(n / 40) + n * 0.005, 1)
        if tc is not None:
            tok += 1
        pn = 0
        if n % 5 == 0:
            np_ += 1; pn = 1; t_panel = t_ms
            if esc == "sin_dedo" or accion == "debil":
                v = 1404 if accion == "debil" else 640
                panel = {"bpm": None, "txt": f"Sin lectura válida (variación {v})", "cal": "SEÑAL DÉBIL", "var": v, "est": "AVISO",
                         "prob": ["Pulso: señal débil. Ajusta la posición del dedo"]}
            elif esc == "sin_latidos":
                panel = {"bpm": None, "txt": "Sin latidos recientes", "cal": "SIN DATOS", "var": 300, "est": "AVISO",
                         "prob": ["Pulso: no llegaron latidos nuevos. Revisa el dedo"]}
            elif esc == "inestable" or accion == "inestable":
                panel = {"bpm": None, "txt": "Sin lectura válida (variación 60000)", "cal": "INESTABLE", "var": 60000, "est": "AVISO",
                         "prob": ["Pulso: señal inestable. No muevas la mano"]}
            else:
                meta = {"aviso": 72 * 1.22, "alerta": 72 * 1.42}.get(esc, 72.0)   # EXPERIMENTAL: vuelve a su nivel
                bpm_base += 0.35 * (meta - bpm_base) + random.uniform(-1.5, 1.5)
                b = int(round(bpm_base + 2 * math.sin(n / 30)))
                panel = {"bpm": b, "txt": f"{b} BPM", "cal": "VÁLIDA", "var": 2500, "est": "OK", "prob": []}
        np_envio = np_ - 1 if pn and accion == "repetido" else np_ + 1 if pn and accion == "salto" else np_
        d = {"n": n, "t": t_ms, "pn": pn, "np": np_envio, "pe": None if t_panel is None else t_ms - t_panel,
             "bpm": panel["bpm"] if panel else None, "txt": panel["txt"] if panel else "Esperando el primer panel",
             "cal": panel["cal"] if panel else "CALCULANDO", "var": panel["var"] if panel else None,
             "est": "FALLO" if tc is None else (panel["est"] if panel else "OK"), "tc": tc, "te": 300 if tc else None,
             "tok": tok, "terr": 0, "mu": 49, "pa": 30, "lat": n, "ul": 200, "leds": "000"}
        ev = estado.sim_ev                         # EXPERIMENTAL: mismo evaluador del firmware
        if ev.revisar_pc(int((time.time() - (estado.t0 or time.time())) * 1000)):
            estado.anotar("[SIMULACIÓN] ESP32 simulado: sin heartbeat > 6 s -> ESPERA (SIN_PC), LED apagados")
        if pn:
            ev.nuevo_panel(panel["bpm"], t_ms)
        luz = {"NORMAL": "1000", "AVISO": "0100", "ALERTA": "0010", "SIN_SEÑAL": "0001"}.get(ev.estado, "0000") if ev.modo == "MONITOREO" else "0000"
        d.update(leds=luz[:3], lb=int(luz[3]), md=ev.modo, es=ev.estado, mo=ev.motivo, dv=ev.desv_pct, ref=ev.ref,
                 ee=None if ev.momento is None else t_ms - ev.momento, bv=1 if d["bpm"] is not None else 0,
                 tv=1 if tc is not None else 0, mc=estado.sim_cmd[0], mx=estado.sim_cmd[1],
                 hp=None if ev.ultimo_pc is None else int((time.time() - (estado.t0 or time.time())) * 1000) - ev.ultimo_pc, ht=ev.cortes_pc)
        est_inicial = None if panel else ("OK" if tc is not None else "FALLO")   # A2: igual que el firmware
        firma = (ev.modo, ev.estado, ev.motivo, ev.ref, estado.sim_cmd[0], estado.sim_cmd[1], ev.cortes_pc, est_inicial)   # VIVO compacto
        completa = bool(pn)
        if firma != estado.sim_firma:
            estado.sim_firma = firma; estado.sim_k += 1; completa = True
        d["k"] = estado.sim_k
        if not completa:
            for clave in vivo_compacto_exp.LENTOS:
                d.pop(clave, None)
        if pn:
            d.update(mu5=245, pa5=35, iv=[830] * 6, prob=panel["prob"])
        if esc == "corte" or accion == "corte":
            continue                               # la línea se pierde en el camino al PC
        base.procesar_linea(estado, "VIVO:" + json.dumps(d))


# ---------------------------------------------------------------- servidor web
def crear_manejador(estado, almacen, args):
    class Manejador(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        # ---- utilidades
        def responder(self, codigo, tipo, cuerpo):
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(cuerpo)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(cuerpo)

        def json(self, codigo, obj):
            self.responder(codigo, "application/json; charset=utf-8", json.dumps(obj, ensure_ascii=False).encode("utf-8"))

        def archivo(self, ruta, tipo):
            try:
                with open(ruta, "rb") as f:
                    self.responder(200, tipo, f.read())
            except OSError:
                self.responder(404, "text/plain; charset=utf-8", b"No encontrado")

        def estado_app(self):
            with estado.lock_app:
                s = estado.sesion
                p = estado.prueba
                ok, motivo = estado.lectura_actual_valida()
                return {"puente": estado.resumen(), "ultimo": estado.ultimo_datos,
                        "sesion": None if not s else {"id": s["id"], "participante_id": s["participante_id"],
                                                      "t": round(time.time() - s["_t0"], 1), "perdida": s["_perdida"]},
                        "prueba": None if not p else {"participante_id": p["pid"], "fase": p["fase"],
                                                      "t": round(time.time() - p["t0"], 1) if p["t0"] else 0,
                                                      "terminada": p["fin"] is not None},
                        "listo_monitoreo": ok, "motivo_listo": motivo,
                        "simulacion": estado.origen == "simulacion", "escenario": getattr(estado, "escenario", None),
                        "duracion_prueba": estado.duracion_prueba, "conteo_s": CONTEO_S,
                        "esp32_iniciado": estado.conectando, "senal": estado.senal()}

        # ---- GET
        def do_GET(self):
            ruta = self.path.split("?")[0]
            q = dict(x.split("=", 1) for x in self.path.split("?", 1)[1].split("&") if "=" in x) if "?" in self.path else {}
            if ruta in ("/", "/app_monitoreo.html"):
                return self.archivo(HTML, "text/html; charset=utf-8")
            if ruta == "/app_monitoreo.css":
                return self.archivo(CSS, "text/css; charset=utf-8")
            if ruta == "/eventos":
                return self.flujo_eventos()
            if ruta == "/api/estado":
                return self.json(200, self.estado_app())
            if ruta == "/api/participantes":
                lista = [dict(p, n_sesiones=len(almacen.sesiones(p["id"]))) for p in almacen.perfiles()]
                return self.json(200, {"participantes": lista, "origen": almacen.origen})
            if ruta == "/api/prueba":
                with estado.lock_app:
                    p = estado.prueba
                    if not p:
                        return self.json(200, {"prueba": None, "ultimo_aborto": estado.ultimo_aborto})
                    res = resultado_prueba(p["lineas"], estado.duracion_prueba, p.get("eventos"), p.get("np0")) if p["fin"] else None
                    return self.json(200, {"prueba": {"participante_id": p["pid"], "fase": p["fase"], "np0": p.get("np0"),
                                                      "t": round(time.time() - p["t0"], 1) if p["t0"] else 0,
                                                      "terminada": p["fin"] is not None, "resultado": res,
                                                      "manual": p.get("manual")}})
            if ruta == "/api/sesion":
                with estado.lock_app:
                    s = estado.sesion
                    return self.json(200, {"sesion": publica(s, t=round(time.time() - s["_t0"], 1)) if s else None})
            if ruta == "/api/sesiones":
                try:
                    if not almacen.perfil(q.get("pid", "")):
                        return self.json(404, {"error": "Participante no encontrado"})
                    return self.json(200, {"sesiones": almacen.sesiones(q["pid"])})
                except ValueError as e:
                    return self.json(400, {"error": str(e)})
            m = re.match(r"^/api/sesiones/([^/]+)/([^/]+)$", ruta)
            if m:
                try:
                    s = almacen.sesion(m.group(1), m.group(2))
                except ValueError as e:
                    return self.json(400, {"error": str(e)})
                return self.json(200, {"sesion": s}) if s else self.json(404, {"error": "Sesión no encontrada"})
            self.responder(404, "text/plain; charset=utf-8", b"No encontrado")

        # ---- POST
        def do_POST(self):
            origen = self.headers.get("Origin")
            if origen and origen != "http://" + self.headers.get("Host", ""):
                return self.json(403, {"error": "Origen no permitido"})
            if "application/json" not in (self.headers.get("Content-Type") or ""):
                return self.json(415, {"error": "Se espera JSON"})
            largo = int(self.headers.get("Content-Length") or 0)
            if largo > 4096:
                return self.json(413, {"error": "Demasiado grande"})
            try:
                cuerpo = json.loads(self.rfile.read(largo).decode("utf-8") or "{}")
                if not isinstance(cuerpo, dict):
                    raise ValueError
            except ValueError:
                return self.json(400, {"error": "JSON inválido"})
            ruta = self.path.split("?")[0]
            try:
                return self.json(*self.accion(ruta, cuerpo))
            except ValueError as e:
                return self.json(400, {"error": str(e)})

        def accion(self, ruta, c):
            if ruta == "/api/participantes":
                with estado.lock_app:
                    if estado.sesion or (estado.prueba and estado.prueba["fin"] is None):
                        return 409, {"error": "Termina primero la prueba o el monitoreo en curso."}
                p = almacen.crear(c.get("nombre", ""))
                estado.anotar(f"[APP] Participante creado {p['id']}")
                return 200, {"participante": p}

            if ruta == "/api/esp32/conectar":
                if estado.origen != "esp32":
                    return 409, {"error": "Modo simulación: no se usa COM3."}
                with estado.lock_app:
                    if estado.conectando and not estado.terminado:
                        return 200, {"ok": True, "mensaje": "Ya conectado o conectando"}
                    estado.conectando = True
                    estado.terminado = False
                    estado.detenido = False
                    estado.t0 = None
                estado.anotar("[APP] Conexión con el ESP32 solicitada desde el botón 'Conectar ESP32'")
                threading.Thread(target=base.hilo_esp32, args=(estado, args.puerto, FIRMWARE_EXP), daemon=True).start()
                return 200, {"ok": True}

            if ruta == "/api/simulacion":
                if estado.origen != "simulacion":
                    return 409, {"error": "Solo en modo simulación."}
                if "plan" in c:
                    plan = c.get("plan")
                    if not isinstance(plan, dict) or not all(str(k).isdigit() and v in ("debil", "inestable", "corte", "repetido", "salto")
                                                             for k, v in plan.items()):
                        return 400, {"error": "Plan inválido"}
                    estado.plan.update({int(k): v for k, v in plan.items()})
                    estado.anotar("[SIMULACIÓN] plan por panel = " + json.dumps(plan))
                    return 200, {"ok": True}
                esc = c.get("escenario")
                if esc not in ("dedo", "sin_dedo", "sin_latidos", "inestable", "sin_temp", "corte", "aviso", "alerta", "reinicio", "sin_heartbeat"):
                    return 400, {"error": "Escenario inválido"}
                estado.escenario = esc
                estado.anotar("[SIMULACIÓN] escenario = " + esc)
                return 200, {"ok": True}

            pid = c.get("participante_id", "")
            if ruta == "/api/prueba/iniciar":
                if not almacen.perfil(pid):
                    return 404, {"error": "Participante no encontrado"}
                with estado.lock_app:
                    if estado.sesion:
                        return 409, {"error": "Hay un monitoreo en curso."}
                    if estado.prueba and estado.prueba["fin"] is None:
                        return 409, {"error": "Ya hay una prueba en curso."}
                    if estado.resumen()["conexion"] != "conectado":
                        return 409, {"error": "El ESP32 no está enviando datos."}
                    sn = estado.senal()
                    if not sn["listo_prueba"]:
                        estado.anotar(f"[APP] Prueba inicial NO iniciada: {sn['estado']}, {sn['consecutivos']}/{sn['requeridos']} paneles válidos seguidos, variación {sn['var']}")
                        return 409, {"error": "La señal no es suficiente para iniciar (" + sn["estado"] + "). " + sn["motivo"] + " " + sn["consejo"],
                                     "senal": sn}
                    ahora = time.time()
                    estado.prueba = {"pid": pid, "fase": "sincronizando", "t_fase": ahora, "t0": None, "np0": None,
                                     "lineas": [], "fin": None, "manual": None, "eventos": [],
                                     "_ultima": ahora, "_perdida": False, "_pulso_ok": True}
                    estado.ultimo_aborto = None
                estado.enviar_modo("ESPERA", None, "prueba inicial: LED apagados")   # EXPERIMENTAL
                estado.anotar(f"[APP] Prueba inicial AUTORIZADA ({estado.duracion_prueba:.0f} s) participante {pid}: sincronizando con el "
                              f"próximo panel | señal previa: {sn['consecutivos']} paneles válidos seguidos, último {sn['bpm']} BPM, "
                              f"variación {sn['var']}")
                return 200, {"ok": True, "fase": "sincronizando", "duracion": estado.duracion_prueba}

            if ruta == "/api/prueba/cancelar":
                with estado.lock_app:
                    if estado.prueba and estado.prueba["fin"] is None:
                        estado.prueba = None
                        estado.anotar("[APP] Prueba inicial CANCELADA")
                return 200, {"ok": True}

            if ruta == "/api/prueba/manual":
                with estado.lock_app:
                    p = estado.prueba
                    if not p or p["fin"] is None or p["pid"] != pid or p.get("np0") is None:
                        return 409, {"error": "No hay una prueba terminada de este participante."}
                    n = c.get("latidos")
                    if not isinstance(n, int) or not 5 <= n <= 150:
                        return 400, {"error": "Escribe los latidos contados en 30 s (número entero)."}
                    res = resultado_prueba(p["lineas"], estado.duracion_prueba, p.get("eventos"), p.get("np0"))
                    manual = n * 2
                    prog = res["bpm_conteo"]
                    p["manual"] = {"latidos": n, "bpm_manual": manual, "bpm_programa": prog,
                                   "diferencia_pct": round((prog - manual) / manual * 100, 1) if prog else None}
                    if res["apto"]:
                        v = dict(almacen.perfil(pid)["verificacion"] or {})
                        v.update(manual=p["manual"])
                        almacen.verificar(pid, v)
                estado.anotar(f"[APP] Conteo manual {pid}: {p['manual']}")
                return 200, {"manual": p["manual"]}

            if ruta == "/api/sesion/iniciar":
                perfil = almacen.perfil(pid)
                if not perfil:
                    return 404, {"error": "Participante no encontrado"}
                if not (perfil.get("verificacion") or {}).get("apto"):
                    return 409, {"error": "Este participante aún no completó la prueba inicial."}
                with estado.lock_app:
                    if estado.sesion:
                        return 409, {"error": "Ya hay un monitoreo en curso."}
                    if estado.prueba and estado.prueba["fin"] is None:
                        return 409, {"error": "Hay una prueba inicial en curso."}
                    ok, motivo = estado.lectura_actual_valida()
                    if not ok:
                        return 409, {"error": motivo}
                    ref = (perfil.get("verificacion") or {}).get("bpm_prom")
                    if not isinstance(ref, (int, float)) or not 40 <= ref <= 150:
                        return 409, {"error": "La prueba inicial no dejó un BPM de referencia válido. Repite la prueba inicial."}
                    ahora = time.time()
                    estado.sesion = {"version": 1, "id": "s_" + datetime.datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + secrets.token_hex(3),
                                     "participante_id": pid, "origen": estado.origen, "inicio": ahora_iso(), "fin": None,
                                     "bpm": [], "temp": [], "eventos": [[0, "Inicio del monitoreo"]],
                                     "_t0": ahora, "_ultima": ahora, "_perdida": False, "_respaldo": ahora,
                                     "alertas": {"ref_bpm": round(ref, 1), "fuente_ref": "prueba inicial " + str((perfil.get("verificacion") or {}).get("fecha")),
                                                 "criterios": CRITERIOS_ALERTA, "firmware": os.path.basename(FIRMWARE_EXP)},
                                     "estados": []}
                    estado.prueba = None     # la prueba inicial no pasa al historial
                    sid = estado.sesion["id"]
                estado.anotar(f"[APP] Monitoreo INICIADO {sid} participante {pid}")
                estado.enviar_modo("MONITOREO", ref, "inicio del monitoreo")   # EXPERIMENTAL: alertas habilitadas
                return 200, {"ok": True, "sesion_id": sid}

            if ruta == "/api/sesion/finalizar":
                s = finalizar_sesion(estado, almacen, "Finalizado por el usuario")
                return (200, {"ok": True, "sesion": s}) if s else (409, {"error": "No hay monitoreo en curso."})

            if ruta == "/api/apagar":
                # Cierre seguro (igual que Ctrl+C): guarda la sesión en curso y detiene el ESP32 sin reiniciarlo
                estado.anotar("[APP] Cierre seguro solicitado por /api/apagar")
                APAGAR.set()
                return 200, {"ok": True}

            if ruta == "/api/borrar_todo":
                if c.get("confirmacion") != CONFIRMACION_BORRADO:
                    return 400, {"error": f"Para confirmar escribe exactamente: {CONFIRMACION_BORRADO}"}
                with estado.lock_app:
                    if estado.sesion:
                        return 409, {"error": "Hay un monitoreo en curso. Finalízalo antes de borrar."}
                    if estado.prueba and estado.prueba["fin"] is None:
                        return 409, {"error": "Hay una prueba inicial en curso."}
                    estado.prueba = None
                    almacen.borrar_todo()
                estado.anotar("[APP] Borrar todos los registros: perfiles y sesiones eliminados (carpeta " + almacen.carpeta + ")")
                return 200, {"ok": True}

            return 404, {"error": "No encontrado"}

        def flujo_eventos(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            cola = queue.Queue(maxsize=500)
            with estado.lock:
                estado.clientes.append(cola)
            try:
                self.wfile.write(("event: estado\ndata: " + json.dumps(estado.resumen(), ensure_ascii=False) + "\n\n").encode("utf-8"))
                self.wfile.flush()
                while True:
                    try:
                        texto = cola.get(timeout=1)
                    except queue.Empty:
                        texto = "event: estado\ndata: " + json.dumps(estado.resumen(), ensure_ascii=False) + "\n\n"
                    self.wfile.write(texto.encode("utf-8"))
                    self.wfile.flush()
            except OSError:
                pass
            finally:
                with estado.lock:
                    if cola in estado.clientes:
                        estado.clientes.remove(cola)
    return Manejador


def cerrar_datos(s, t, motivo):
    """Duración, evento final y resumen de una sesión (fin normal o recuperada tras un cierre brusco)."""
    s["duracion_s"] = t
    s["eventos"].append([t, motivo])
    b = [x[1] for x in s["bpm"] if isinstance(x[1], int)]
    tc = [x[1] for x in s["temp"] if isinstance(x[1], (int, float))]
    seg = {}
    est = s.get("estados") or []
    for i, (ti, ei, _mo, _dv) in enumerate(est):     # EXPERIMENTAL: segundos en cada estado informado
        tf = est[i + 1][0] if i + 1 < len(est) else t
        seg[str(ei)] = round(seg.get(str(ei), 0) + max(0, tf - ti), 1)
    s["resumen_estados"] = {"cambios": max(0, len(est) - 1), "segundos_por_estado": seg}
    s["resumen"] = {"paneles": len(s["bpm"]), "bpm_validos": len(b),
                    "bpm_prom": round(sum(b) / len(b), 1) if b else None, "bpm_min": min(b) if b else None,
                    "bpm_max": max(b) if b else None, "temp_lecturas": len(s["temp"]), "temp_validas": len(tc),
                    "temp_min": min(tc) if tc else None, "temp_max": max(tc) if tc else None,
                    "perdidas_conexion": sum(1 for e in s["eventos"] if e[1].startswith("Pérdida"))}


def finalizar_sesion(estado, almacen, motivo):
    with estado.lock_app:
        s = estado.sesion
        if not s:
            return None
        estado.sesion = None
        s["fin"] = ahora_iso()
        cerrar_datos(s, round(time.time() - s["_t0"], 1), motivo)
        final = publica(s)
        almacen.guardar_sesion(final)
    estado.anotar(f"[APP] Monitoreo FINALIZADO {final['id']} ({motivo}): {final['resumen']}")
    base.Estado.emitir(estado, "sesion_fin", {"sesion_id": final["id"]})
    estado.enviar_modo("ESPERA", None, "monitoreo finalizado")   # EXPERIMENTAL: los 4 LED apagados
    return final


# ---------------------------------------------------------------- principal
def main():
    ap = argparse.ArgumentParser(description="Medidor de Estrés IoT: participantes y monitoreo continuo")
    ap.add_argument("--puerto", default="COM3")
    ap.add_argument("--http", type=int, default=8765)
    ap.add_argument("--datos", help="carpeta de perfiles y sesiones (por defecto registros_participantes/)")
    ap.add_argument("--simulacion", action="store_true", help="PRUEBAS EN EL PC: datos simulados, sin ESP32")
    ap.add_argument("--duracion-prueba", type=float, default=PRUEBA_S, help="solo para pruebas en el PC")
    ap.add_argument("--no-navegador", action="store_true")
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:
        pass

    origen = "simulacion" if args.simulacion else "esp32"
    carpeta = os.path.abspath(args.datos or DATOS_REALES)
    if origen == "simulacion" and os.path.normcase(carpeta) == os.path.normcase(os.path.abspath(DATOS_REALES)):
        raise SystemExit("En modo simulación usa otra carpeta (--datos): los datos simulados no van a los registros reales.")
    if origen == "esp32" and args.duracion_prueba != PRUEBA_S:
        raise SystemExit("Con el ESP32 real la prueba inicial dura 60 s.")
    if args.duracion_prueba % PANEL_S:
        raise SystemExit("La duración de la prueba debe ser múltiplo de 5 s (un panel cada 5 s).")
    almacen = Almacen(carpeta, origen)

    nombre = datetime.datetime.now().strftime("%Y-%m-%d_%H%M") + ("_app_monitoreo.txt" if origen == "esp32" else "_app_monitoreo_SIMULACION.txt")
    ruta_log = os.path.join(base.EVIDENCIAS if origen == "esp32" else carpeta, nombre)
    os.makedirs(os.path.dirname(ruta_log), exist_ok=True)
    registro = open(ruta_log, "a", encoding="utf-8")
    estado = EstadoApp(origen, args.puerto if origen == "esp32" else None, registro, almacen, args.duracion_prueba)
    estado.escenario = "dedo"
    estado.plan = {}
    estado.anotar(f"[APP] app_monitoreo.py | origen={origen} | datos={carpeta} | prueba inicial {args.duracion_prueba:.0f} s "
                  f"| programa ESP32={os.path.relpath(FIRMWARE_EXP, PROYECTO)} EXPERIMENTAL alertas LED | criterios {CRITERIOS_ALERTA} "
                  f"(sin nombres de participantes en este registro)")
    print("[app] Registro técnico:", ruta_log)
    print("[app] Datos de participantes:", carpeta)

    servidor = ThreadingHTTPServer(("127.0.0.1", args.http), crear_manejador(estado, almacen, args))
    servidor.daemon_threads = True
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    threading.Thread(target=estado.vigilar, daemon=True).start()
    threading.Thread(target=estado.hilo_latido, daemon=True).start()   # EXPERIMENTAL: heartbeat al ESP32
    if origen == "simulacion":
        threading.Thread(target=hilo_simulacion, args=(estado,), daemon=True).start()
    url = f"http://127.0.0.1:{args.http}/"
    print("[app] Abrir", url, "· Ctrl+C para cerrar (detiene el ESP32 sin reiniciarlo y guarda la sesión en curso)")
    if not args.no_navegador:
        webbrowser.open(url)
    try:
        while not APAGAR.wait(0.5):
            pass
    except KeyboardInterrupt:
        print("\n[app] Cerrando...")
    finally:
        finalizar_sesion(estado, almacen, "Aplicación cerrada (sesión guardada automáticamente)")
        base.detener_programa(estado)
        fin = time.time() + 4
        while estado.ser is not None and not estado.terminado and time.time() < fin:
            time.sleep(0.1)
        servidor.shutdown()
        registro.close()


if __name__ == "__main__":
    sys.exit(main())
