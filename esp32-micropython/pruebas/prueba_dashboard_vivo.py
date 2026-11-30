# prueba_dashboard_vivo.py - Dashboard EN VIVO: Pulse Sensor + DS18B20, un dato por segundo (28-11-2026)
# Copia de prueba_sensores_simultaneos_sin_leds.py (validada 19:37, 12/12; NO se modifica).
# El algoritmo de BPM y sus umbrales NO cambian (UMBRAL=400, RANGO_MINIMO=1500, MIN_INTERVALOS=4,
# TOLERANCIA=0.25, MAX_IRREGULARES=1, MIN_NUEVOS=3): el BPM se sigue calculando cada 5 s.
# La lectura del DS18B20 es la misma (no bloqueante, cada 2 s).
# Diferencias con la copia de origen:
#   1) En vez del panel de texto (~550 bytes cada 5 s, que alargaba la pausa de muestreo hasta
#      ~57 ms) imprime UNA línea compacta "VIVO:{json}" por segundo para puente_serial_vivo.py.
#      Lleva el último resultado de BPM (con su edad), la temperatura reciente y el estado de la
#      adquisición del último segundo. Cada 5 s la línea marca "pn": 1 (panel nuevo) y agrega
#      los datos del panel (muestras y pausa de 5 s, intervalos, problemas).
#   2) Cuenta latidos detectados (solo informativo; no cambia el cálculo).
#   3) Al terminar (Ctrl+C) imprime "FIN:{json}" con los totales.
# Los LED de GPIO 18/19/21 se fijan en 0 y NUNCA se encienden (se informan como "leds": "000").
# null = no hay valor válido: nunca se envía un valor inventado. No es una evaluación médica.
# Pines: pulso GPIO 34, DS18B20 GPIO 27. No usa GPIO 33 ni el HW-103. No modifica main.py.

from machine import ADC, Pin   # ADC: lee voltaje analógico; Pin: controla los pines
import onewire                 # Protocolo 1-Wire (un solo cable de datos)
import ds18x20                 # Funciones del sensor DS18B20
import time                    # Tiempo en milisegundos y pausas cortas
import json                    # Línea compacta en formato JSON para el puente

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

# ---------------- LED: siempre apagados en esta prueba ----------------
# Se configuran como salida en 0 para que no queden flotando; el programa nunca escribe un 1.
led_verde = Pin(18, Pin.OUT, value=0)
led_amarillo = Pin(19, Pin.OUT, value=0)
led_rojo = Pin(21, Pin.OUT, value=0)
LEDS = (led_verde, led_amarillo, led_rojo)


def apagar_leds():
    """Pone los tres LED en 0 (apagados)."""
    for led in LEDS:
        led.value(0)


def estado_leds():
    """Texto con el valor actual de GPIO 18/19/21 (debe ser "000")."""
    return "".join(str(led.value()) for led in LEDS)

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

    apagar_leds()                          # Refuerzo: los LED siguen en 0 en cada panel
    return {"bpm": bpm, "txt": texto_bpm, "cal": calidad, "var": ultimo_rango, "est": estado,
            "prob": fallos + avisos, "mu5": muestras, "pa5": pausa_maxima, "iv": list(intervalos)}


def enviar(ahora, panel_nuevo):
    """Imprime UNA línea VIVO compacta. Claves cortas para que la línea dure poco en el USB."""
    global secuencia, muestras_1s, pausa_1s
    secuencia += 1
    t = temperatura_reciente(ahora)
    d = {
        "n": secuencia,                    # Número de línea (para detectar pérdidas)
        "t": ahora,                        # Reloj del ESP32 (ms)
        "pn": 1 if panel_nuevo else 0,     # 1 = esta línea trae un panel recién calculado
        "np": paneles,                     # Número del último panel
        "pe": None if momento_panel is None else time.ticks_diff(ahora, momento_panel),  # edad del panel (ms)
        "bpm": panel["bpm"] if panel else None,
        "txt": panel["txt"] if panel else "Esperando el primer panel",
        "cal": panel["cal"] if panel else "CALCULANDO",
        "var": panel["var"] if panel else None,
        "est": panel["est"] if panel else ("OK" if t is not None else "FALLO"),
        "tc": t,                           # Temperatura (°C) o None
        "te": None if momento_temp is None else time.ticks_diff(ahora, momento_temp),  # edad temp (ms)
        "tok": temp_ok,
        "terr": temp_errores,
        "mu": muestras_1s,                 # Lecturas del pulso en el último segundo (esperado ~49)
        "pa": pausa_1s,                    # Pausa máxima de muestreo en el último segundo (ms)
        "lat": latidos,
        "ul": None if momento_ultimo_latido is None else time.ticks_diff(ahora, momento_ultimo_latido),
        "leds": estado_leds(),             # Debe ser "000"
    }
    if panel_nuevo:
        d["mu5"] = panel["mu5"]
        d["pa5"] = panel["pa5"]
        d["iv"] = panel["iv"]
        d["prob"] = panel["prob"]
    print("VIVO:" + json.dumps(d))
    muestras_1s = 0
    pausa_1s = 0


# ---------------- Programa principal ----------------
print("Dashboard en vivo iniciado (pulso + temperatura, 1 dato/s). LED apagados. Ctrl+C para detener.")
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

        # Tarea 2: temperatura (pide o recoge la medición, sin esperar)
        gestionar_temperatura(ahora)

        # Tarea 3: cada 5 s, calcular BPM (igual que antes) y enviar la línea con el panel
        if time.ticks_diff(ahora, ultimo_informe) >= INFORME_MS:
            ultimo_informe = ahora
            texto_bpm, detalle, bpm = calcular_bpm()
            panel = armar_panel(ahora, texto_bpm, detalle, bpm)
            paneles += 1
            momento_panel = ahora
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
    print("Dashboard en vivo detenido por el usuario")
finally:                               # Pase lo que pase (Ctrl+C o error), los tres LED en 0
    apagar_leds()
    print("FIN:" + json.dumps({"lineas": secuencia, "paneles": paneles, "tok": temp_ok,
                               "terr": temp_errores, "lat": latidos, "leds": estado_leds()}))
    print("LED apagados. GPIO 18/19/21 =", estado_leds())
