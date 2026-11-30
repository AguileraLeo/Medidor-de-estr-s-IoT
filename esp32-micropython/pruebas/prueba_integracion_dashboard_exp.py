# prueba_integracion_dashboard_exp.py - VERSIÓN EXPERIMENTAL (etapa de estabilización, 25-11-2026)
# Copia de prueba_integracion_dashboard.py (validada en las pruebas 29-31, que NO se modifica).
# Cambios de esta copia:
#   FASE A (P8): el BPM usa la mediana correcta (impar = elemento central; par = promedio de
#                los dos centrales) y se redondea al entero más cercano en vez de truncar.
#                El filtro de regularidad NO cambia: sigue usando la misma referencia de antes.
#   FASE B: la línea DATOS agrega diagnóstico: variación ADC exacta, intervalos válidos,
#           intervalos irregulares, antigüedad del último latido y validez del BPM.
# SIN PROBAR EN EL ESP32. No cambia GPIO, muestreo, RANGO_MINIMO ni umbrales.
#
# Historia heredada de prueba_integracion_dashboard.py:
# Copia de prueba_integracion.py (que NO se modifica) con dos cambios:
#   1) Después de cada panel imprime UNA línea "DATOS:{...}" en formato JSON, para que
#      dashboard/puente_serial.py la lea por el puerto USB (COM3) y la envíe al dashboard.
#   2) Corrección del pendiente P7 (BPM atrasado al retirar el dedo, prueba 25): el BPM solo
#      se muestra si en esos 5 s llegaron al menos MIN_NUEVOS intervalos nuevos.
# Mismos pines (GPIO 34 y GPIO 27) y mismas constantes validadas. No usa LED. No clasifica estrés.
# No modifica main.py.

from machine import ADC, Pin   # ADC: lee voltaje analógico; Pin: controla los pines
import onewire                 # Protocolo 1-Wire (un solo cable de datos)
import ds18x20                 # Funciones del sensor DS18B20
import time                    # Tiempo en milisegundos y pausas cortas
import json                    # Convierte los datos a texto JSON para el dashboard

# ---------------- Configuración (mismos valores ya validados) ----------------
PIN_PULSO = 34                 # Cable morado (S) del Pulse Sensor
PIN_TEMPERATURA = 27           # Cable amarillo (DATA) del DS18B20

MUESTRA_MS = 20                # Una lectura del pulso cada 20 ms (50 por segundo)
UMBRAL = 400                   # Subida mínima sobre la línea base para contar un latido
RANGO_MINIMO = 1500            # Variación mínima en 5 s para aceptar que hay un dedo
TIEMPO_MINIMO_MS = 350         # Mínimo entre dos latidos (evita contar el mismo dos veces)
INTERVALO_MIN_MS = 300         # Intervalo válido mínimo (~200 BPM)
INTERVALO_MAX_MS = 1500        # Intervalo válido máximo (~40 BPM)
INFORME_MS = 5000              # Se muestra el panel cada 5 segundos
MIN_INTERVALOS = 4             # Intervalos válidos necesarios para dar BPM (5 latidos seguidos)
TOLERANCIA = 0.25              # Regularidad: un intervalo es "normal" si está a ±25 % de la mediana
MAX_IRREGULARES = 1            # Regularidad: se tolera como máximo 1 intervalo irregular
MIN_NUEVOS = 3                 # NUEVO (P7): intervalos nuevos necesarios en los últimos 5 s.
                               # A 40 BPM (el mínimo aceptado) caben ~3 intervalos en 5 s.
                               # Valor propuesto, PENDIENTE de validar en una prueba física.

PERIODO_TEMP_MS = 2000         # Una medición de temperatura cada 2 segundos
CONVERSION_MS = 750            # Tiempo que necesita el DS18B20 para medir
TEMP_VIEJA_MS = 6000           # Si la última temperatura buena tiene más de 6 s, se considera fallo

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
nuevos = 0                     # NUEVO (P7): intervalos agregados desde el panel anterior
momento_ultimo_latido = None   # EXP (Fase B): momento del último latido detectado (diagnóstico)
minimo = maximo = None         # Mínimo y máximo de la señal en la ventana de 5 s

# ---------------- DS18B20: preparación ----------------
bus = onewire.OneWire(Pin(PIN_TEMPERATURA))  # Bus 1-Wire en GPIO 27
sensor_temp = ds18x20.DS18X20(bus)           # Control del DS18B20
direccion = None               # Dirección ROM del sensor (None = aún no encontrado)
midiendo = False               # True mientras el DS18B20 está midiendo (esos 750 ms)
inicio_conversion = 0          # Momento en que se pidió la medición
temperatura = None             # Última temperatura válida (°C)
momento_temp = None            # Momento (ms) de la última temperatura válida
error_temp = "sin iniciar"     # Texto del último problema del DS18B20 (None = sin problema)

# ---------------- Control del programa ----------------
ahora = time.ticks_ms()
proxima_muestra = ahora        # Cuándo toca la siguiente lectura del pulso
proxima_temp = ahora           # Cuándo toca la siguiente medición de temperatura
ultimo_informe = ahora         # Cuándo se mostró el panel por última vez
muestras = 0                   # Lecturas del pulso hechas en los últimos 5 s
pausa_maxima = 0               # Mayor separación (ms) entre dos lecturas del pulso
ultima_muestra = ahora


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
    global contador, base, en_latido, ultimo_latido, minimo, maximo, nuevos, momento_ultimo_latido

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
                nuevos += 1                  # NUEVO (P7): cuenta los intervalos de esta ventana
                if len(intervalos) > 6:
                    intervalos.pop(0)
            ultimo_latido = ahora
            momento_ultimo_latido = ahora    # EXP (Fase B): solo para diagnóstico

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
    """Devuelve (texto, detalle, bpm, diag): el texto del panel, los intervalos usados, el BPM
    como número (None si no hay BPM válido) y un diccionario de diagnóstico (EXP, Fase B)."""
    global minimo, maximo, nuevos
    recientes = nuevos                       # NUEVO (P7): intervalos llegados en estos 5 s
    nuevos = 0                               # Reinicia la cuenta para la siguiente ventana
    diag = {"variacion": None, "n_validos": None, "n_irregulares": None}   # EXP (Fase B)
    if minimo is None:
        return "Sin lectura válida", "", None, diag
    rango = maximo - minimo                  # Cuánto varió la señal en estos 5 s
    minimo = maximo = None                   # Reinicia para la siguiente ventana
    diag["variacion"] = int(rango)           # EXP (Fase B): variación exacta, también si es válida

    # Control 1: ¿hay dedo? (igual que antes: RANGO_MINIMO = 1500)
    if rango < RANGO_MINIMO:
        reiniciar_latidos()                  # Señal perdida: se descartan los latidos anteriores
        return "Sin lectura válida (variación " + str(int(rango)) + ")", "", None, diag

    detalle = "intervalos (ms): " + str(intervalos) + " nuevos: " + str(recientes)

    # Control 1 bis (NUEVO, P7): ¿llegaron latidos nuevos en esta ventana?
    # En la prueba 25, al retirar el dedo, el panel mostró 79 BPM con 5 de 6 intervalos
    # antiguos y solo 1 nuevo. Sin latidos recientes, el BPM anterior ya no describe el pulso.
    validos = [i for i in intervalos if INTERVALO_MIN_MS <= i <= INTERVALO_MAX_MS]
    descartados = len(intervalos) - len(validos)
    diag["n_validos"] = len(validos)         # EXP (Fase B)
    if recientes < MIN_NUEVOS:
        return "Sin latidos recientes", detalle, None, diag

    # Control 2: ¿hay suficientes latidos nuevos?
    if len(validos) < MIN_INTERVALOS:
        return "Calculando...", detalle, None, diag

    ordenados = sorted(validos)
    mediana = ordenados[len(ordenados) // 2]  # Valor central: resiste lecturas raras

    # Control 3: ¿los latidos son regulares?
    # Cuenta los intervalos que se alejan más de ±25 % de la mediana, más los que quedaron
    # fuera de 300-1500 ms. Un latido raro aislado se tolera; dos o más = señal inestable.
    irregulares = descartados
    for intervalo in validos:
        if abs(intervalo - mediana) > mediana * TOLERANCIA:
            irregulares += 1
    diag["n_irregulares"] = irregulares      # EXP (Fase B)
    if irregulares > MAX_IRREGULARES:
        reiniciar_latidos()                  # Se esperan latidos nuevos y limpios
        return "Señal inestable", detalle + " irregulares: " + str(irregulares), None, diag

    # EXP (Fase A, P8): mediana correcta SOLO para calcular el BPM.
    # El filtro de regularidad de arriba sigue usando "mediana" igual que la versión validada.
    n = len(ordenados)
    if n % 2 == 1:
        mediana_bpm = ordenados[n // 2]                              # impar: el central
    else:
        mediana_bpm = (ordenados[n // 2 - 1] + ordenados[n // 2]) / 2  # par: promedio de los dos centrales
    bpm = int(60000 / mediana_bpm + 0.5)    # redondeo al entero más cercano (antes: 60000 // mediana)
    return str(bpm) + " BPM", detalle, bpm, diag


def gestionar_temperatura(ahora):
    """Mide la temperatura en dos pasos, sin esperar: pedir medición -> 750 ms después leer."""
    global midiendo, inicio_conversion, proxima_temp, temperatura, momento_temp, error_temp, direccion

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
            direccion = None                 # Se buscará de nuevo en el próximo ciclo

    # Paso B: si ya pasaron 750 ms desde que pidió la medición, leer el resultado
    elif midiendo and time.ticks_diff(ahora, inicio_conversion) >= CONVERSION_MS:
        midiendo = False
        try:
            valor = sensor_temp.read_temp(direccion)
            if valor is None or valor < -55 or valor > 125 or valor == 85.0:
                # Fuera del rango del sensor, o 85 °C = valor por defecto si no midió
                error_temp = "lectura inválida (" + str(valor) + ")"
            else:
                temperatura = valor
                momento_temp = ahora
                error_temp = None
        except Exception as error:           # Cable flojo, pull-up suelta, error CRC...
            error_temp = "error de lectura: " + str(error)


def mostrar_panel(ahora, texto_bpm, detalle, bpm, diag):
    """Imprime el panel con los dos sensores y su estado, y después la línea DATOS para el dashboard."""
    # Temperatura: solo se muestra si es reciente (menos de 6 s)
    temp_reciente = momento_temp is not None and time.ticks_diff(ahora, momento_temp) <= TEMP_VIEJA_MS
    if temp_reciente:
        texto_temp = str(round(temperatura, 1)) + " °C"
    else:
        texto_temp = "Sin lectura válida"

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

    print("=================================")
    print("       MEDIDOR DE ESTRÉS IoT")
    print("=================================")
    print("Frecuencia cardíaca:", texto_bpm)
    print("Temperatura:        ", texto_temp)
    print("Estado de sensores:  ", estado)
    for problema in fallos + avisos:
        print("  -", problema)
    # Datos de control: muestreo sin interrupciones e intervalos usados para el BPM
    print("Muestras de pulso:", muestras, "en 5 s | pausa máxima:", pausa_maxima, "ms")
    if detalle:
        print("Control:", detalle)
    print("=================================")

    # NUEVO: una sola línea con los mismos datos, en JSON, para el dashboard.
    # None se convierte en null: el dashboard nunca recibe un valor inventado.
    datos = {
        "t_ms": ahora,                                   # Reloj interno del ESP32 (ms)
        "bpm": bpm,                                      # Número, o null si no es válido
        "bpm_texto": texto_bpm,                          # Lo mismo que dice el panel
        "temp_c": round(temperatura, 1) if temp_reciente else None,
        "estado_sensores": estado,                       # OK / AVISO / FALLO
        "problemas": fallos + avisos,
        "muestras": muestras,
        "pausa_max_ms": pausa_maxima,
        "intervalos": intervalos,
        # EXP (Fase B): diagnóstico. Solo cálculos simples, sin esperas ni lecturas extra.
        "variacion": diag["variacion"],                  # Variación ADC exacta de la ventana
        "n_validos": diag["n_validos"],                  # Intervalos dentro de 300-1500 ms
        "n_irregulares": diag["n_irregulares"],          # Irregulares + descartados (si se evaluó)
        "ms_ultimo_latido": (time.ticks_diff(ahora, momento_ultimo_latido)
                             if momento_ultimo_latido is not None else None),
        "bpm_valido": bpm is not None,
        "version": "exp1",
    }
    print("DATOS:" + json.dumps(datos))


# ---------------- Programa principal ----------------
print("Prueba de integracion (dashboard, EXPERIMENTAL exp1) iniciada. Coloca el dedo en el sensor. Ctrl+C para detener.")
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
            ultima_muestra = ahora
            muestras += 1
            leer_pulso(ahora)

        # Tarea 2: temperatura (pide o recoge la medición, sin esperar)
        gestionar_temperatura(ahora)

        # Tarea 3: cada 5 s, calcular BPM y mostrar el panel
        if time.ticks_diff(ahora, ultimo_informe) >= INFORME_MS:
            ultimo_informe = ahora
            texto_bpm, detalle, bpm, diag = calcular_bpm()
            mostrar_panel(ahora, texto_bpm, detalle, bpm, diag)
            muestras = 0
            pausa_maxima = 0

        time.sleep_ms(1)               # Pausa mínima para no saturar el procesador
except KeyboardInterrupt:
    print("Prueba de integracion detenida por el usuario")
