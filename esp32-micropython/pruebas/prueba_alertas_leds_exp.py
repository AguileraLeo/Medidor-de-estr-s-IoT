# prueba_alertas_leds_exp.py - EXPERIMENTAL: estados de alerta con 4 LED físicos (29-11-2026)
# Copia de prueba_dashboard_vivo.py (NO se modifica). PENDIENTE de prueba física y de aprobación de criterios.
# SIN CAMBIOS respecto del original: algoritmo de BPM (P7), umbrales (UMBRAL=400, RANGO_MINIMO=1500,
# MIN_INTERVALOS=4, TOLERANCIA=0.25, MAX_IRREGULARES=1, MIN_NUEVOS=3), cálculo cada 5 s, lectura del
# DS18B20 (cada 2 s, sin bloquear), muestreo cada 20 ms y una línea VIVO por segundo.
# Agregado:
#   1) Evaluador de estado (NORMAL / AVISO / ALERTA / SIN_SEÑAL) respecto de un BPM de referencia
#      individual que envía el PC. Usa SOLO paneles de BPM válidos; nunca inventa ni repite valores.
#   2) Cuatro LED: verde GPIO 18, amarillo 19, rojo 21, blanco 22. Un solo LED encendido a la vez y
#      SOLO en modo MONITOREO. En modo ESPERA (preparación, prueba inicial, fin) los cuatro apagados.
#   3) Comandos del PC por el mismo USB, leídos sin esperar: "#M ESPERA" y "#M MONITOREO <ref>".
#   3 bis) Heartbeat "#H" del PC cada 2 s. En MONITOREO, si pasan más de 6 s sin señal de vida del PC,
#      el ESP32 pasa a un estado seguro: modo ESPERA (motivo SIN_PC) y los 4 LED apagados.
#   4) Campos nuevos en la línea VIVO (no se elimina ninguno): md, es, mo, dv, ref, ee, bv, tv, lb, mc, mx, hp, ht.
#   5) VIVO COMPACTO (29-11, tras F0): los campos que cambian por panel o por estado viajan solo en las líneas
#      completas (panel, cambio de estado/modo, antes del primer panel); el PC los completa (vivo_compacto_exp.py).
#   6) A2 (30-11, tras la 2.ª F0): antes del primer panel solo van completas la primera línea y los cambios de "est".
# El estado describe un CAMBIO observado del pulso respecto de la referencia. NO es un diagnóstico de estrés.
# Si el ESP32 pierde la alimentación, los LED se apagan y no pueden indicar nada.
# Pines: pulso GPIO 34, DS18B20 GPIO 27, LED 18/19/21/22. No usa GPIO 33 ni el HW-103. No modifica main.py.

from machine import ADC, Pin   # ADC: lee voltaje analógico; Pin: controla los pines
import onewire                 # Protocolo 1-Wire (un solo cable de datos)
import ds18x20                 # Funciones del sensor DS18B20
import time                    # Tiempo en milisegundos y pausas cortas
import json                    # Línea compacta en formato JSON para el puente
import sys                     # NUEVO: entrada de comandos del PC (mismo USB)
import select                  # NUEVO: revisar si llegó un comando sin esperar

# ---------------- Configuración (mismos valores ya validados) ----------------
PIN_PULSO = 34                 # Cable morado (S) del Pulse Sensor
PIN_TEMPERATURA = 27           # Cable amarillo (DATA) del DS18B20

MUESTRA_MS = 20                # Una lectura del pulso cada 20 ms (50 por segundo)
UMBRAL = 400                   # Subida mínima sobre la línea base para contar un latido
RANGO_MINIMO = 1500            # Variación mínima en 5 s para aceptar que hay un dedo
TIEMPO_MINIMO_MS = 350         # Mínimo entre dos latidos (evita contar el mismo dos veces)
INTERVALO_MIN_MS = 300         # Intervalo válido mínimo (~200 BPM)
INTERVALO_MAX_MS = 1500        # Intervalo válido máximo (~40 BPM)
INFORME_MS = 5000              # El BPM se calcula cada 5 segundos (igual que antes)
MIN_INTERVALOS = 4             # Intervalos válidos necesarios para dar BPM (5 latidos seguidos)
TOLERANCIA = 0.25              # Regularidad: un intervalo es "normal" si está a ±25 % de la mediana
MAX_IRREGULARES = 1            # Regularidad: se tolera como máximo 1 intervalo irregular
MIN_NUEVOS = 3                 # P7: intervalos nuevos necesarios en los últimos 5 s

PERIODO_TEMP_MS = 2000         # Una medición de temperatura cada 2 segundos
CONVERSION_MS = 750            # Tiempo que necesita el DS18B20 para medir
TEMP_VIEJA_MS = 6000           # Si la última temperatura buena tiene más de 6 s, se considera fallo

ENVIO_MS = 1000                # NUEVO: una línea VIVO por segundo

# ---------------- LED: indicadores de estado (EXPERIMENTAL) ----------------
# Todos empiezan como salida en 0. Solo se encienden en modo MONITOREO y de a uno (aplicar_leds).
led_verde = Pin(18, Pin.OUT, value=0)      # NORMAL
led_amarillo = Pin(19, Pin.OUT, value=0)   # AVISO
led_rojo = Pin(21, Pin.OUT, value=0)       # ALERTA
led_blanco = Pin(22, Pin.OUT, value=0)     # SIN_SEÑAL (cuarto LED, comprobado el 29-11)
LEDS = (led_verde, led_amarillo, led_rojo)                  # Campo "leds" (mismo formato que antes)
TODOS_LEDS = (led_verde, led_amarillo, led_rojo, led_blanco)


def apagar_leds():
    """Pone los CUATRO LED en 0 (apagados)."""
    for led in TODOS_LEDS:
        led.value(0)


def estado_leds():
    """GPIO 18/19/21 como texto, igual que antes ("000" = apagados). GPIO 22 se informa aparte ("lb")."""
    return "".join(str(led.value()) for led in LEDS)


# ===== INICIO EVALUADOR (sin hardware: se prueba también en el PC) =====
# Criterios EXPERIMENTALES (PROPUESTA pendiente de aprobación). No son límites clínicos ni de estrés.
REF_MIN = 40                   # Referencia aceptada (BPM) ...
REF_MAX = 150                  # ... para evitar valores absurdos
N_MEDIANA = 3                  # Se compara la mediana de los últimos 3 paneles válidos (15 s)
AVISO_ENTRA = 0.15             # AVISO si la mediana supera la referencia en >= 15 %
AVISO_SALE = 0.10              # ... y vuelve a NORMAL solo si baja de +10 % (histéresis)
ALERTA_ENTRA = 0.30            # ALERTA si supera la referencia en >= 30 %
ALERTA_SALE = 0.25             # ... y deja ALERTA solo si baja de +25 % (histéresis)
PERSISTENCIA = 3               # Un cambio de color exige 3 evaluaciones seguidas con el mismo objetivo (15 s)
INVALIDOS_SIN_SENAL = 2        # 2 paneles seguidos sin BPM válido (10 s) = SIN_SEÑAL
SOLO_AUMENTO = True            # Solo un aumento del pulso cambia el color (una baja se informa en "dv")
HB_TIMEOUT_MS = 6000           # Sin señal de vida del PC durante 6 s (3 heartbeats de 2 s perdidos) = PC ausente

NORMAL = "NORMAL"
AVISO = "AVISO"
ALERTA = "ALERTA"
SIN_SENAL = "SIN_SEÑAL"


class Evaluador:
    """Estado de alerta a partir de los paneles de BPM (uno cada 5 s). No lee sensores ni toca LED."""

    def __init__(self, dif=None):
        self.dif = dif or (lambda a, b: a - b)   # En el ESP32 se usa time.ticks_diff (reloj que da la vuelta)
        self.ultimo_pc = None          # Momento (ms) de la última señal de vida del PC
        self.cortes_pc = 0             # Veces que se pasó a estado seguro por falta del PC
        self.modo = "ESPERA"           # ESPERA (LED apagados) o MONITOREO (alertas habilitadas)
        self.ref = None                # BPM de referencia individual (lo envía el PC)
        self.estado = None             # NORMAL / AVISO / ALERTA / SIN_SEÑAL (None en ESPERA)
        self.motivo = "ESPERA"
        self.validos = []              # Últimos BPM válidos (máx. N_MEDIANA), sin huecos de señal
        self.invalidos = 0             # Paneles seguidos sin BPM válido
        self.pendiente = None          # Estado objetivo que aún no cumple la persistencia
        self.n_pendiente = 0
        self.desv_pct = None           # Desviación de la mediana respecto de la referencia (%)
        self.momento = None            # Momento (ms del ESP32) de la última evaluación

    def iniciar_monitoreo(self, ref, ahora=None):
        """Habilita las alertas con una referencia válida. Devuelve False si la referencia no sirve."""
        if ref is None or ref < REF_MIN or ref > REF_MAX:
            return False
        self.modo = "MONITOREO"
        self.ref = round(ref, 1)
        self.ultimo_pc = ahora         # El comando MONITOREO también cuenta como señal de vida
        self.pendiente = None
        self.n_pendiente = 0
        self.estado = None
        self._evaluar(ahora)           # Si ya hay 3 paneles válidos recientes, se clasifica de inmediato
        return True

    def detener(self):
        """Vuelve a ESPERA: sin estado y con los LED apagados."""
        self.modo = "ESPERA"
        self.ref = None
        self.estado = None
        self.motivo = "ESPERA"
        self.pendiente = None
        self.n_pendiente = 0
        self.desv_pct = None

    def latido_pc(self, ahora):
        """Heartbeat del PC ("#H"): el PC sigue presente."""
        self.ultimo_pc = ahora

    def revisar_pc(self, ahora):
        """En MONITOREO, si el PC no da señales de vida por más de HB_TIMEOUT_MS, pasa a un estado seguro:
        modo ESPERA (los 4 LED se apagan) con motivo SIN_PC. Devuelve True si acaba de ocurrir.
        No toca los paneles ni el cálculo de BPM: los BPM válidos recientes se conservan para la reconciliación."""
        if self.modo != "MONITOREO" or self.ultimo_pc is None or ahora is None:
            return False
        if self.dif(ahora, self.ultimo_pc) <= HB_TIMEOUT_MS:
            return False
        self.detener()
        self.motivo = "SIN_PC"
        self.cortes_pc += 1
        return True

    def nuevo_panel(self, bpm, ahora=None):
        """Registra un panel de 5 s (bpm = None si no fue válido) y, en MONITOREO, reevalúa el estado."""
        if bpm is not None:
            self.validos.append(bpm)
            if len(self.validos) > N_MEDIANA:
                self.validos.pop(0)
            self.invalidos = 0
        else:
            self.invalidos += 1
            if self.invalidos >= INVALIDOS_SIN_SENAL:
                self.validos = []      # Tras una pérdida de señal se exigen lecturas nuevas
        if self.modo == "MONITOREO":
            self._evaluar(ahora)

    def objetivo(self, estado, d):
        """Estado que corresponde a la desviación d, con histéresis según el estado actual."""
        if SOLO_AUMENTO is False:
            d = abs(d)
        if d >= ALERTA_ENTRA:
            return ALERTA
        if estado == ALERTA and d >= ALERTA_SALE:
            return ALERTA
        if d >= AVISO_ENTRA:
            return AVISO
        if estado in (AVISO, ALERTA) and d >= AVISO_SALE:
            return AVISO
        return NORMAL

    def _evaluar(self, ahora):
        self.momento = ahora
        if self.invalidos >= INVALIDOS_SIN_SENAL:
            self.estado = SIN_SENAL
            self.motivo = "SIN_PULSO"          # 2 o más paneles seguidos sin BPM válido
            self.desv_pct = None
            self.pendiente = None
            self.n_pendiente = 0
            return
        if self.invalidos == 1:
            if self.estado in (None, SIN_SENAL):
                self.estado = SIN_SENAL
                self.motivo = "PANELES"        # Aún no hay lecturas válidas suficientes
            else:
                self.motivo = "INVALIDO_1"     # 1 panel inválido: se mantiene el color 5 s; no se usa el BPM viejo
            self.desv_pct = None
            return
        if len(self.validos) < N_MEDIANA:
            self.estado = SIN_SENAL
            self.motivo = "PANELES"            # Esperando 3 paneles válidos seguidos
            self.desv_pct = None
            return
        mediana = sorted(self.validos)[len(self.validos) // 2]
        d = (mediana - self.ref) / self.ref
        self.desv_pct = int(round(d * 100))
        if self.estado in (None, SIN_SENAL):
            self.estado = self.objetivo(NORMAL, d)   # Inicio o recuperación: 3 paneles válidos nuevos
            self.motivo = "DESVIACION"
            self.pendiente = None
            self.n_pendiente = 0
            return
        meta = self.objetivo(self.estado, d)
        if meta == self.estado:
            self.pendiente = None
            self.n_pendiente = 0
            self.motivo = "DESVIACION"
            return
        if meta == self.pendiente:
            self.n_pendiente += 1
        else:
            self.pendiente = meta
            self.n_pendiente = 1
        if self.n_pendiente >= PERSISTENCIA:
            self.estado = meta
            self.pendiente = None
            self.n_pendiente = 0
            self.motivo = "DESVIACION"
        else:
            self.motivo = "PERSISTENCIA:" + meta + " " + str(self.n_pendiente) + "/" + str(PERSISTENCIA)
# ===== FIN EVALUADOR =====


evaluador = Evaluador(time.ticks_diff)
LED_DE_ESTADO = {NORMAL: led_verde, AVISO: led_amarillo, ALERTA: led_rojo, SIN_SENAL: led_blanco}


def aplicar_leds():
    """Solo en MONITOREO enciende el LED del estado actual. Primero apaga los demás y después enciende
    el que corresponde, así nunca quedan dos encendidos. En ESPERA, los cuatro apagados."""
    objetivo = LED_DE_ESTADO.get(evaluador.estado) if evaluador.modo == "MONITOREO" else None
    for led in TODOS_LEDS:
        if led is not objetivo:
            led.value(0)
    if objetivo is not None:
        objetivo.value(1)


# ---------------- Comandos del PC (EXPERIMENTAL) ----------------
# El PC escribe "#M ESPERA" o "#M MONITOREO <BPM de referencia>" + salto de línea por el mismo USB,
# y "#H" (heartbeat, 3 bytes) cada 2 s.
# Se leen sin esperar (poll con tiempo 0) y como máximo 32 caracteres por vuelta, para no atrasar el pulso.
entrada = select.poll()
entrada.register(sys.stdin, select.POLLIN)
buffer_cmd = ""
comandos_ok = 0
comandos_error = 0


def procesar_comando(texto):
    global comandos_ok, comandos_error
    partes = texto.split()
    if partes == ["#H"]:                     # Heartbeat: no cuenta como comando ni cambia el modo
        evaluador.latido_pc(time.ticks_ms())
        return
    ok = False
    if len(partes) == 2 and partes[0] == "#M" and partes[1] == "ESPERA":
        evaluador.detener()
        ok = True
    elif len(partes) == 3 and partes[0] == "#M" and partes[1] == "MONITOREO":
        try:
            ok = evaluador.iniciar_monitoreo(float(partes[2]), time.ticks_ms())
        except ValueError:
            ok = False
    if ok:
        comandos_ok += 1
    else:
        comandos_error += 1
    aplicar_leds()


def leer_comandos():
    global buffer_cmd
    for _ in range(32):
        if not entrada.poll(0):
            return
        c = sys.stdin.read(1)
        if c == "\n" or c == "\r":
            if buffer_cmd:
                procesar_comando(buffer_cmd.strip())
                buffer_cmd = ""
        elif len(buffer_cmd) < 48:
            buffer_cmd += c
        else:
            buffer_cmd = ""            # Línea demasiado larga: se descarta

# ---------------- Pulse Sensor: preparación ----------------
sensor_pulso = ADC(Pin(PIN_PULSO))       # Lector analógico en GPIO 34
sensor_pulso.atten(ADC.ATTN_11DB)        # Rango de entrada hasta ~3,3 V

primera = sensor_pulso.read_u16()
ventana = [primera, primera, primera, primera]  # Últimas 4 lecturas (para suavizar)
contador = 0                   # Posición dentro de la ventana circular
base = float(primera)          # Línea base lenta de la señal
en_latido = False              # True mientras la señal sigue sobre el umbral
ultimo_latido = None           # Momento (ms) del último latido aceptado
intervalos = []                # Últimos 6 intervalos entre latidos (ms)
nuevos = 0                     # P7: intervalos agregados desde el panel anterior
minimo = maximo = None         # Mínimo y máximo de la señal en la ventana de 5 s
ultimo_rango = None            # Solo para mostrar: variación de la última ventana (no cambia el cálculo)

# ---------------- DS18B20: preparación ----------------
bus = onewire.OneWire(Pin(PIN_TEMPERATURA))  # Bus 1-Wire en GPIO 27
sensor_temp = ds18x20.DS18X20(bus)           # Control del DS18B20
direccion = None               # Dirección ROM del sensor (None = aún no encontrado)
midiendo = False               # True mientras el DS18B20 está midiendo (esos 750 ms)
inicio_conversion = 0          # Momento en que se pidió la medición
temperatura = None             # Última temperatura válida (°C)
momento_temp = None            # Momento (ms) de la última temperatura válida
error_temp = "sin iniciar"     # Texto del último problema del DS18B20 (None = sin problema)
temp_ok = 0                    # Lecturas de temperatura correctas (total)
temp_errores = 0               # Lecturas de temperatura fallidas (total)

# ---------------- Control del programa ----------------
ahora = time.ticks_ms()
proxima_muestra = ahora        # Cuándo toca la siguiente lectura del pulso
proxima_temp = ahora           # Cuándo toca la siguiente medición de temperatura
ultimo_informe = ahora         # Cuándo se calculó el panel por última vez
muestras = 0                   # Lecturas del pulso hechas en los últimos 5 s
pausa_maxima = 0               # Mayor separación (ms) entre dos lecturas del pulso (5 s)
ultima_muestra = ahora
proximo_envio = time.ticks_add(ahora, ENVIO_MS)  # NUEVO: cuándo toca la siguiente línea VIVO
muestras_1s = 0                # NUEVO: lecturas del pulso en el último segundo
pausa_1s = 0                   # NUEVO: mayor separación entre lecturas en el último segundo
secuencia = 0                  # NUEVO: número de línea VIVO (permite detectar líneas perdidas)
paneles = 0                    # NUEVO: paneles de 5 s calculados
panel = None                   # NUEVO: último panel (diccionario)
momento_panel = None           # NUEVO: momento (ms) del último panel
latidos = 0                    # NUEVO: latidos detectados desde el inicio (solo informativo)
momento_ultimo_latido = None   # NUEVO: momento (ms) del último latido detectado (solo informativo)


def buscar_sensor_temperatura():
    """Busca el DS18B20 en el bus y guarda su dirección ROM."""
    global direccion, error_temp
    try:
        encontrados = sensor_temp.scan()
    except Exception as error:
        encontrados = []
        error_temp = "error al buscar: " + str(error)
    if len(encontrados) > 0:
        direccion = encontrados[0]
        error_temp = None
        print("DS18B20 encontrado. Direccion ROM:", direccion.hex())
    else:
        direccion = None
        error_temp = "no detectado en GPIO 27"


def leer_pulso(ahora):
    """Toma UNA lectura del Pulse Sensor y detecta latidos (algoritmo de prueba_bpm.py)."""
    global contador, base, en_latido, ultimo_latido, minimo, maximo, nuevos
    global latidos, momento_ultimo_latido

    # 1) Leer y suavizar: promedio de las últimas 4 lecturas
    ventana[contador % 4] = sensor_pulso.read_u16()
    contador += 1
    suave = sum(ventana) / 4

    # Guardar mínimo y máximo para saber cuánto varía la señal
    if minimo is None or suave < minimo:
        minimo = suave
    if maximo is None or suave > maximo:
        maximo = suave

    # 2) Línea base lenta y 3) diferencia con la señal actual
    base = base + (suave - base) * 0.01
    diferencia = suave - base

    # 4) Latido: la señal sube sobre el umbral y pasó el tiempo mínimo
    if not en_latido and diferencia > UMBRAL:
        if ultimo_latido is None or time.ticks_diff(ahora, ultimo_latido) > TIEMPO_MINIMO_MS:
            en_latido = True
            if ultimo_latido is not None:
                intervalos.append(time.ticks_diff(ahora, ultimo_latido))
                nuevos += 1                  # P7: cuenta los intervalos de esta ventana
                if len(intervalos) > 6:
                    intervalos.pop(0)
            ultimo_latido = ahora
            latidos += 1                     # NUEVO: solo informativo, no cambia el cálculo
            momento_ultimo_latido = ahora

    # 5) Esperar a que la señal baje antes de poder contar otro latido
    if en_latido and diferencia < UMBRAL / 2:
        en_latido = False


def reiniciar_latidos():
    """Olvida todos los latidos anteriores: el cálculo empieza de cero con latidos nuevos."""
    global intervalos, ultimo_latido, en_latido
    intervalos = []
    ultimo_latido = None       # Así el primer latido nuevo no se mide contra uno antiguo
    en_latido = False


def calcular_bpm():
    """Devuelve (texto, detalle, bpm): el texto del panel, los intervalos usados y el BPM
    como número (None si no hay BPM válido)."""
    global minimo, maximo, nuevos, ultimo_rango
    recientes = nuevos                       # P7: intervalos llegados en estos 5 s
    nuevos = 0                               # Reinicia la cuenta para la siguiente ventana
    if minimo is None:
        return "Sin lectura válida", "", None
    rango = maximo - minimo                  # Cuánto varió la señal en estos 5 s
    minimo = maximo = None                   # Reinicia para la siguiente ventana
    ultimo_rango = int(rango)                # Solo para mostrarlo

    # Control 1: ¿hay dedo? (RANGO_MINIMO = 1500)
    if rango < RANGO_MINIMO:
        reiniciar_latidos()                  # Señal perdida: se descartan los latidos anteriores
        return "Sin lectura válida (variación " + str(int(rango)) + ")", "", None

    detalle = "intervalos (ms): " + str(intervalos) + " nuevos: " + str(recientes)

    # Control 1 bis (P7): ¿llegaron latidos nuevos en esta ventana?
    if recientes < MIN_NUEVOS:
        return "Sin latidos recientes", detalle, None
    validos = [i for i in intervalos if INTERVALO_MIN_MS <= i <= INTERVALO_MAX_MS]
    descartados = len(intervalos) - len(validos)

    # Control 2: ¿hay suficientes latidos nuevos?
    if len(validos) < MIN_INTERVALOS:
        return "Calculando...", detalle, None

    ordenados = sorted(validos)
    mediana = ordenados[len(ordenados) // 2]  # Valor central: resiste lecturas raras

    # Control 3: ¿los latidos son regulares? (±25 % de la mediana; se tolera 1 irregular)
    irregulares = descartados
    for intervalo in validos:
        if abs(intervalo - mediana) > mediana * TOLERANCIA:
            irregulares += 1
    if irregulares > MAX_IRREGULARES:
        reiniciar_latidos()                  # Se esperan latidos nuevos y limpios
        return "Señal inestable", detalle + " irregulares: " + str(irregulares), None

    bpm = 60000 // mediana
    return str(bpm) + " BPM", detalle, bpm


def gestionar_temperatura(ahora):
    """Mide la temperatura en dos pasos, sin esperar: pedir medición -> 750 ms después leer."""
    global midiendo, inicio_conversion, proxima_temp, temperatura, momento_temp, error_temp, direccion
    global temp_ok, temp_errores

    # Paso A: si toca medir y no estamos midiendo, pedir una medición (tarda solo unos ms)
    if not midiendo and time.ticks_diff(ahora, proxima_temp) >= 0:
        proxima_temp = time.ticks_add(proxima_temp, PERIODO_TEMP_MS)
        if direccion is None:
            buscar_sensor_temperatura()      # Reintenta encontrarlo (por si se reconectó)
            if direccion is None:
                return
        try:
            sensor_temp.convert_temp()       # El sensor empieza a medir por su cuenta
            midiendo = True
            inicio_conversion = ahora
        except Exception as error:
            error_temp = "no responde: " + str(error)
            temp_errores += 1
            direccion = None                 # Se buscará de nuevo en el próximo ciclo

    # Paso B: si ya pasaron 750 ms desde que pidió la medición, leer el resultado
    elif midiendo and time.ticks_diff(ahora, inicio_conversion) >= CONVERSION_MS:
        midiendo = False
        try:
            valor = sensor_temp.read_temp(direccion)
            if valor is None or valor < -55 or valor > 125 or valor == 85.0:
                # Fuera del rango del sensor, o 85 °C = valor por defecto si no midió
                error_temp = "lectura inválida (" + str(valor) + ")"
                temp_errores += 1
            else:
                temperatura = valor
                momento_temp = ahora
                error_temp = None
                temp_ok += 1
        except Exception as error:           # Cable flojo, pull-up suelta, error CRC...
            error_temp = "error de lectura: " + str(error)
            temp_errores += 1


def temperatura_reciente(ahora):
    """Temperatura válida de menos de 6 s, o None (igual criterio que el panel validado)."""
    if momento_temp is not None and time.ticks_diff(ahora, momento_temp) <= TEMP_VIEJA_MS:
        return round(temperatura, 1)
    return None


def armar_panel(ahora, texto_bpm, detalle, bpm):
    """Mismo estado y calidad que el panel de la prueba validada, pero devuelve un diccionario."""
    temp_reciente = temperatura_reciente(ahora) is not None

    # Estado: los avisos son problemas de uso (dedo); los fallos, de un sensor que no responde
    avisos = []
    fallos = []
    if texto_bpm.startswith("Sin lectura"):
        avisos.append("Pulso: señal débil. Ajusta la posición del dedo")
    elif texto_bpm == "Señal inestable":
        avisos.append("Pulso: latidos irregulares. Mantén el dedo quieto")
    elif texto_bpm == "Sin latidos recientes":
        avisos.append("Pulso: no llegaron latidos nuevos. Revisa el dedo")
    if not temp_reciente:
        fallos.append("DS18B20: " + str(error_temp))

    if len(fallos) > 0:
        estado = "FALLO"                      # Algún sensor no responde
    elif len(avisos) > 0:
        estado = "AVISO"                      # Sensores bien, pero la señal de pulso es débil
    else:
        estado = "OK"

    # Calidad de la señal de pulso (solo informativa)
    if bpm is not None:
        calidad = "VÁLIDA"
    elif texto_bpm.startswith("Sin lectura"):
        calidad = "SEÑAL DÉBIL"
    elif texto_bpm == "Señal inestable":
        calidad = "INESTABLE"
    elif texto_bpm == "Sin latidos recientes":
        calidad = "SIN DATOS"
    else:
        calidad = "CALCULANDO"             # "Calculando...": aún faltan latidos

    return {"bpm": bpm, "txt": texto_bpm, "cal": calidad, "var": ultimo_rango, "est": estado,
            "prob": fallos + avisos, "mu5": muestras, "pa5": pausa_maxima, "iv": list(intervalos)}


ultima_firma = None             # NUEVO (VIVO compacto): último estado/modo enviado
cambios_estado = 0              # NUEVO (VIVO compacto): "k", cambios de estado/modo enviados


def firma_estado():
    """Todo lo que, si cambia, obliga a mandar una línea completa (modo, estado, motivo, referencia, contadores)."""
    return (evaluador.modo, evaluador.estado, evaluador.motivo, evaluador.ref, comandos_ok, comandos_error, evaluador.cortes_pc)


def enviar(ahora, panel_nuevo):
    """Imprime UNA línea VIVO por segundo. VIVO COMPACTO (experimental): los campos que solo cambian con cada panel
    o con un cambio de estado viajan solo en las líneas completas (panel nuevo, cambio de estado/modo; antes del
    primer panel: la primera línea y los cambios de "est", A2). El PC los completa con dashboard/vivo_compacto_exp.py usando np y k. Mismos valores que antes."""
    global secuencia, muestras_1s, pausa_1s, ultima_firma, cambios_estado
    secuencia += 1
    t = temperatura_reciente(ahora)
    # A2 (30-11): antes del primer panel ya NO van completas todas las líneas. Solo la primera (estado inicial,
    # k = 1) y las líneas en que cambia "est" previo al panel (depende de la temperatura): por eso entra en la firma.
    est_inicial = None if panel else ("OK" if t is not None else "FALLO")
    firma = firma_estado() + (est_inicial,)
    completa = panel_nuevo
    if firma != ultima_firma:
        ultima_firma = firma
        cambios_estado += 1
        completa = True
    d = {                                  # Cada segundo
        "n": secuencia,                    # Número de línea (para detectar pérdidas)
        "t": ahora,                        # Reloj del ESP32 (ms)
        "pn": 1 if panel_nuevo else 0,     # 1 = esta línea trae un panel recién calculado
        "np": paneles,                     # Número del último panel
        "pe": None if momento_panel is None else time.ticks_diff(ahora, momento_panel),  # edad del panel (ms)
        "tc": t,                           # Temperatura (°C) o None
        "te": None if momento_temp is None else time.ticks_diff(ahora, momento_temp),  # edad temp (ms)
        "tok": temp_ok,
        "terr": temp_errores,
        "mu": muestras_1s,                 # Lecturas del pulso en el último segundo (esperado ~49)
        "pa": pausa_1s,                    # Pausa máxima de muestreo en el último segundo (ms)
        "lat": latidos,
        "ul": None if momento_ultimo_latido is None else time.ticks_diff(ahora, momento_ultimo_latido),
        "leds": estado_leds(),             # GPIO 18/19/21 (formato de siempre)
        "lb": led_blanco.value(),          # GPIO 22 (LED blanco)
        "hp": None if evaluador.ultimo_pc is None else time.ticks_diff(ahora, evaluador.ultimo_pc),  # ms desde el último heartbeat
        "k": cambios_estado,               # Cambios de estado/modo (el PC lo usa para completar sin equivocarse)
    }
    if completa:                           # Solo en líneas completas
        d["bpm"] = panel["bpm"] if panel else None
        d["txt"] = panel["txt"] if panel else "Esperando el primer panel"
        d["cal"] = panel["cal"] if panel else "CALCULANDO"
        d["var"] = panel["var"] if panel else None
        d["est"] = panel["est"] if panel else ("OK" if t is not None else "FALLO")
        d["md"] = evaluador.modo           # ESPERA o MONITOREO
        d["es"] = evaluador.estado         # NORMAL/AVISO/ALERTA/SIN_SEÑAL (None en ESPERA)
        d["mo"] = evaluador.motivo         # Motivo del estado
        d["dv"] = evaluador.desv_pct       # Desviación de la mediana (%) o None
        d["ref"] = evaluador.ref           # BPM de referencia o None
        d["ee"] = None if evaluador.momento is None else time.ticks_diff(ahora, evaluador.momento)  # edad de la evaluación (ms)
        d["bv"] = 1 if (panel and panel["bpm"] is not None) else 0   # Último panel con BPM válido
        d["tv"] = 1 if t is not None else 0                           # Temperatura válida
        d["mc"] = comandos_ok              # Comandos aceptados
        d["mx"] = comandos_error           # Comandos rechazados
        d["ht"] = evaluador.cortes_pc      # Pasos a estado seguro por falta del PC
    if panel_nuevo:
        d["mu5"] = panel["mu5"]
        d["pa5"] = panel["pa5"]
        d["iv"] = panel["iv"]
        d["prob"] = panel["prob"]
    print("VIVO:" + json.dumps(d))
    muestras_1s = 0
    pausa_1s = 0


# ---------------- Programa principal ----------------
print("Alertas LED EXPERIMENTAL iniciado (pulso + temperatura, 1 dato/s). Modo ESPERA: LED apagados. Ctrl+C para detener.")
apagar_leds()
buscar_sensor_temperatura()

try:
    while True:
        ahora = time.ticks_ms()

        # Tarea 1: pulso, cada 20 ms (la más urgente)
        if time.ticks_diff(ahora, proxima_muestra) >= 0:
            proxima_muestra = time.ticks_add(ahora, MUESTRA_MS)
            pausa = time.ticks_diff(ahora, ultima_muestra)
            if pausa > pausa_maxima:
                pausa_maxima = pausa
            if pausa > pausa_1s:
                pausa_1s = pausa
            ultima_muestra = ahora
            muestras += 1
            muestras_1s += 1
            leer_pulso(ahora)

        # Tarea 1 bis (NUEVA): comandos del PC, sin esperar
        leer_comandos()
        if evaluador.revisar_pc(ahora):     # NUEVA: sin heartbeat del PC -> estado seguro (LED apagados)
            aplicar_leds()

        # Tarea 2: temperatura (pide o recoge la medición, sin esperar)
        gestionar_temperatura(ahora)

        # Tarea 3: cada 5 s, calcular BPM (igual que antes) y enviar la línea con el panel
        if time.ticks_diff(ahora, ultimo_informe) >= INFORME_MS:
            ultimo_informe = ahora
            texto_bpm, detalle, bpm = calcular_bpm()
            panel = armar_panel(ahora, texto_bpm, detalle, bpm)
            paneles += 1
            momento_panel = ahora
            evaluador.nuevo_panel(bpm, ahora)    # NUEVO: estado con el panel recién calculado
            aplicar_leds()                      # NUEVO: LED del estado (solo en MONITOREO)
            muestras = 0
            pausa_maxima = 0
            enviar(ahora, True)
            proximo_envio = time.ticks_add(ahora, ENVIO_MS)

        # Tarea 4 (NUEVA): una línea VIVO por segundo
        elif time.ticks_diff(ahora, proximo_envio) >= 0:
            enviar(ahora, False)
            proximo_envio = time.ticks_add(proximo_envio, ENVIO_MS)

        time.sleep_ms(1)               # Pausa mínima para no saturar el procesador
except KeyboardInterrupt:
    print("Alertas LED detenido por el usuario")
finally:                               # Pase lo que pase (Ctrl+C o error), los CUATRO LED en 0
    apagar_leds()
    print("FIN:" + json.dumps({"lineas": secuencia, "paneles": paneles, "tok": temp_ok,
                               "terr": temp_errores, "lat": latidos, "leds": estado_leds(), "lb": led_blanco.value()}))
    print("LED apagados. GPIO 18/19/21/22 =", estado_leds() + str(led_blanco.value()))
