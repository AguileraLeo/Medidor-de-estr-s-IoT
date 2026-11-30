# prueba_bpm.py - Etapa 3: calcular pulsaciones (BPM) a partir del Pulse Sensor (GPIO 34)
# Detecta latidos como subidas de la señal sobre una línea base, y calcula BPM con la mediana
# de los últimos intervalos válidos. No modifica main.py.

from machine import ADC, Pin   # ADC: lee voltaje analógico; Pin: controla los pines
import time                    # Tiempo en milisegundos y pausas

PIN_SENAL = 34                 # GPIO 34 (ADC1), cable morado (S)
MUESTRA_MS = 20                # Una lectura cada 20 ms (50 por segundo)
UMBRAL = 400                   # Cuánto debe subir la señal sobre la línea base para contar un latido
                               # (con 150 se contaba también la segunda onda de cada latido y el ruido sin dedo)
RANGO_MINIMO = 1500            # Variación mínima de la señal en 5 s para aceptar que hay un dedo
                               # (medido: sin dedo 600-970, con dedo 2250-2650)
TIEMPO_MINIMO_MS = 350         # Mínimo entre dos latidos (evita contar el mismo dos veces; ~170 lpm máximo)
INTERVALO_MIN_MS = 300         # Intervalo válido mínimo entre latidos (~200 lpm)
INTERVALO_MAX_MS = 1500        # Intervalo válido máximo entre latidos (~40 lpm)
INFORME_MS = 5000              # Muestra un resultado cada 5 segundos

sensor = ADC(Pin(PIN_SENAL))   # Crea el lector analógico en el GPIO 34
sensor.atten(ADC.ATTN_11DB)    # Rango de entrada hasta ~3,3 V

# Lectura inicial: llena la ventana y la línea base con el primer valor
primera = sensor.read_u16()
ventana = [primera, primera, primera, primera]  # Últimas 4 lecturas, para suavizar el ruido
base = float(primera)                           # Línea base: nivel medio lento de la señal

en_latido = False          # True mientras la señal sigue por encima del umbral
ultimo_latido = None       # Momento (ms) del último latido aceptado
intervalos = []            # Tiempos entre latidos consecutivos (ms)
ultimo_informe = time.ticks_ms()
contador = 0               # Índice para la ventana circular
minimo = maximo = None  # Mínimo y máximo de la señal suavizada en la ventana de 5 s

print("Prueba de BPM iniciada. Coloca el dedo en el sensor. Ctrl+C para detener.")

try:
    while True:
        # 1) Leer y suavizar: promedio de las últimas 4 lecturas
        ventana[contador % 4] = sensor.read_u16()
        contador += 1
        suave = sum(ventana) / 4

        # Guardar el mínimo y el máximo para medir cuánto varía la señal
        if minimo is None or suave < minimo:
            minimo = suave
        if maximo is None or suave > maximo:
            maximo = suave

        # 2) Línea base lenta: sigue la tendencia general, no los latidos
        base = base + (suave - base) * 0.01

        # 3) Diferencia entre la señal actual y la línea base
        diferencia = suave - base

        ahora = time.ticks_ms()

        # 4) Detectar latido: la señal sube por encima del umbral y pasó el tiempo mínimo
        if not en_latido and diferencia > UMBRAL:
            if ultimo_latido is None or time.ticks_diff(ahora, ultimo_latido) > TIEMPO_MINIMO_MS:
                en_latido = True
                if ultimo_latido is not None:
                    intervalos.append(time.ticks_diff(ahora, ultimo_latido))
                    if len(intervalos) > 6:       # Guarda solo los últimos 6 intervalos
                        intervalos.pop(0)
                ultimo_latido = ahora

        # 5) Esperar a que la señal baje antes de poder contar otro latido
        if en_latido and diferencia < UMBRAL / 2:
            en_latido = False

        # 6) Cada 5 segundos, calcular y mostrar BPM
        if time.ticks_diff(ahora, ultimo_informe) >= INFORME_MS:
            ultimo_informe = ahora
            rango = maximo - minimo          # Cuánto varió la señal en estos 5 s
            minimo = maximo = None           # Reinicia para la siguiente ventana
            # Solo se usan intervalos dentro del rango fisiológico posible
            validos = [i for i in intervalos if INTERVALO_MIN_MS <= i <= INTERVALO_MAX_MS]
            if rango < RANGO_MINIMO:
                intervalos = []                 # Descarta latidos de una señal sin dedo
                print("Sin dedo o señal debil (variacion:", int(rango), "). Lectura NO valida.")
            elif len(validos) >= 3:
                ordenados = sorted(validos)
                mediana = ordenados[len(ordenados) // 2]   # Valor central: resiste lecturas raras
                bpm = 60000 // mediana                      # 60 000 ms = 1 minuto
                print("BPM:", bpm, " (intervalos usados:", len(validos), ")")
            else:
                print("Lectura NO valida: pocos latidos detectados. Revisa el dedo o el sensor.")

        time.sleep_ms(MUESTRA_MS)
except KeyboardInterrupt:
    print("Prueba de BPM detenida por el usuario")
