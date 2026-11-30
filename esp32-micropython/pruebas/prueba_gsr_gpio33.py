# prueba_gsr_gpio33.py - Etapa GSR casero: lectura analógica del módulo de lluvia en GPIO 33
# Objetivo: ver si el módulo distingue resistencias de prueba (100K, 470K, 1M y entrada abierta).
# Solo mide voltaje/ADC. NO interpreta las lecturas como estrés ni como sudoración.
# No usa GPIO 34 (Pulse Sensor) ni GPIO 27 (DS18B20). No modifica main.py ni otros programas.
# Uso: cambiar CONDICION antes de cada medición y ejecutar una vez por condición.

from machine import ADC, Pin   # ADC: convertidor analógico-digital; Pin: controla los pines del ESP32
import time                    # Funciones de tiempo (pausas)

# ---------------- Configuración ----------------
CONDICION = "SIN_ETIQUETA"     # Escribir aquí la condición: "100K", "470K", "1M" o "ABIERTA"
PIN_GSR = 33                   # GPIO 33 (ADC1), salida analógica AO del módulo
NUM_LECTURAS = 100             # Cantidad de lecturas por medición
INTERVALO_MS = 100             # Pausa entre lecturas: 100 lecturas x 100 ms = 10 s
ESPERA_INICIAL_S = 3           # Segundos para que la señal se estabilice antes de medir
LIMITE_SATURACION = 62000      # Por encima de este valor el ADC está cerca de su tope (~3,1-3,3 V)

# ---------------- Preparación del ADC ----------------
sensor = ADC(Pin(PIN_GSR))     # Crea el lector analógico en el GPIO 33
sensor.atten(ADC.ATTN_11DB)    # Rango de entrada hasta ~3,3 V (igual que en prueba_pulso.py)

print("=== Prueba GSR casero (GPIO 33) ===")
print("Condicion:", CONDICION)
print("Lecturas:", NUM_LECTURAS, " Intervalo:", INTERVALO_MS, "ms")
print("Esperando", ESPERA_INICIAL_S, "s para estabilizar... (Ctrl+C para detener)")
time.sleep(ESPERA_INICIAL_S)

# Variables para las estadísticas
suma = 0                       # Suma de todas las lecturas (para el promedio)
suma_cuadrados = 0             # Suma de los cuadrados (para la desviación estándar)
suma_uv = 0                    # Suma de los voltajes calibrados en microvoltios
minimo = 65535                 # Empieza en el máximo posible para que la primera lectura lo reemplace
maximo = 0                     # Empieza en el mínimo posible
n = 0                          # Lecturas realizadas

try:
    for i in range(NUM_LECTURAS):
        valor = sensor.read_u16()              # Lectura cruda: 0 a 65535
        uv = sensor.read_uv()                  # Voltaje calibrado por el ESP32, en microvoltios
        n += 1
        suma += valor
        suma_cuadrados += valor * valor
        suma_uv += uv
        if valor < minimo:
            minimo = valor
        if valor > maximo:
            maximo = valor
        print("Lectura", n, " ADC:", valor, " Voltaje:", round(uv / 1000000, 3), "V")
        time.sleep_ms(INTERVALO_MS)
except KeyboardInterrupt:                      # Ctrl+C: se muestra el resumen con lo medido hasta ahí
    print("Medicion detenida por el usuario")

# ---------------- Resumen ----------------
if n > 0:
    promedio = suma / n
    varianza = suma_cuadrados / n - promedio * promedio
    desviacion = varianza ** 0.5 if varianza > 0 else 0
    variacion = maximo - minimo                # Diferencia entre la lectura más alta y la más baja
    voltaje_prom = suma_uv / n / 1000000       # Voltaje promedio en V

    print()
    print("===== RESUMEN:", CONDICION, "=====")
    print("Lecturas validas :", n)
    print("Promedio ADC     :", round(promedio))
    print("Minimo ADC       :", minimo)
    print("Maximo ADC       :", maximo)
    print("Variacion (max-min):", variacion, "(", round(variacion * 100 / promedio, 1) if promedio > 0 else 0, "% del promedio )")
    print("Desviacion est.  :", round(desviacion, 1))
    print("Voltaje promedio :", round(voltaje_prom, 3), "V")
    if promedio > LIMITE_SATURACION:
        print("AVISO: promedio cerca del tope del ADC; las diferencias entre condiciones pueden no verse.")
    if promedio < 500:
        print("AVISO: lectura casi 0 V; revisar alimentacion y cable AO.")
    # Línea compacta para copiar al registro de pruebas
    print("REGISTRO;{};{};{};{};{};{};{}".format(
        CONDICION, n, round(promedio), minimo, maximo, variacion, round(voltaje_prom, 3)))
    print("(formato: REGISTRO;condicion;n;promedio;min;max;variacion;voltaje_V)")
else:
    print("No se tomaron lecturas.")
