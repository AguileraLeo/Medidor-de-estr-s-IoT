# prueba_hw103_adc_10k.py - Copia de prueba_hw103_adc.py para la prueba 2 (resistencia de 10K)
# Montaje: VCC->3V3, GND->GND, AO->GPIO33, DO sin conectar, resistencia de prueba entre
# los dos terminales de entrada del módulo. Sin electrodos sobre el cuerpo.
# Solo mide voltaje/ADC. NO interpreta las lecturas como estrés ni como sudoración.
# No usa GPIO 34 (Pulse Sensor) ni GPIO 27 (DS18B20). No modifica otros programas.

from machine import ADC, Pin   # ADC: convertidor analógico-digital; Pin: controla los pines
import time                    # Funciones de tiempo

# ---------------- Configuración ----------------
CONDICION = "10K"              # Resistencia de prueba conectada (debe coincidir con la resistencia montada)
PIN_AO = 33                    # GPIO 33 (ADC1) <- salida AO del HW-103
DURACION_S = 15                # Duración de la medición
INTERVALO_MS = 100             # 100 ms entre lecturas = ~10 lecturas por segundo
LIMITE_SATURACION = 62000      # Cerca del tope del ADC (~3,1-3,3 V): las diferencias se aplastan

# ---------------- Preparación ----------------
sensor = ADC(Pin(PIN_AO))      # GPIO 33 como entrada analógica
sensor.atten(ADC.ATTN_11DB)    # Rango de entrada hasta ~3,3 V

print("=== Prueba HW-103 AO en GPIO 33 ===")
print("Condicion:", CONDICION, "| Duracion:", DURACION_S, "s | Intervalo:", INTERVALO_MS, "ms")
print("Ctrl+C para detener")

valores = []                   # Lista con todas las lecturas crudas (para estadísticas al final)
suma_uv = 0                    # Suma de voltajes calibrados (microvoltios)
inicio = time.ticks_ms()       # Momento de inicio
proxima = inicio               # Momento programado de la siguiente lectura

try:
    while time.ticks_diff(time.ticks_ms(), inicio) < DURACION_S * 1000:
        valor = sensor.read_u16()                       # Lectura cruda 0-65535
        uv = sensor.read_uv()                           # Voltaje calibrado en microvoltios
        valores.append(valor)
        suma_uv += uv
        t = time.ticks_diff(time.ticks_ms(), inicio) / 1000
        print("t={:5.1f}s  n={:3d}  ADC={:5d}  V={:.3f}".format(t, len(valores), valor, uv / 1000000))
        proxima = time.ticks_add(proxima, INTERVALO_MS)  # Mantiene el ritmo de ~10 Hz
        espera = time.ticks_diff(proxima, time.ticks_ms())
        if espera > 0:
            time.sleep_ms(espera)
except KeyboardInterrupt:
    print("Medicion detenida por el usuario")

# ---------------- Resumen ----------------
n = len(valores)
if n > 0:
    promedio = sum(valores) / n
    minimo = min(valores)
    maximo = max(valores)
    variacion = maximo - minimo
    desviacion = (sum((v - promedio) ** 2 for v in valores) / n) ** 0.5
    voltaje_prom = suma_uv / n / 1000000
    tercio = max(1, n // 3)
    prom_inicio = sum(valores[:tercio]) / tercio       # Promedio del primer tercio
    prom_final = sum(valores[-tercio:]) / tercio       # Promedio del último tercio
    deriva = prom_final - prom_inicio                  # Cambio lento de la señal durante la prueba

    print()
    print("===== RESUMEN:", CONDICION, "=====")
    print("Lecturas          :", n, "en", DURACION_S, "s")
    print("Promedio ADC      :", round(promedio))
    print("Minimo ADC        :", minimo)
    print("Maximo ADC        :", maximo)
    print("Variacion max-min :", variacion, "({:.2f} % de la escala)".format(variacion * 100 / 65535))
    print("Desviacion est.   :", round(desviacion, 1))
    print("Deriva (final-ini):", round(deriva))
    print("Voltaje promedio  :", round(voltaje_prom, 3), "V")
    if promedio > LIMITE_SATURACION:
        print("AVISO: promedio cerca del tope del ADC.")
    if promedio < 500:
        print("AVISO: lectura casi 0 V; revisar VCC y cable AO.")
    print("REGISTRO;{};{};{};{};{};{};{:.1f};{};{:.3f}".format(
        CONDICION, n, round(promedio), minimo, maximo, variacion, desviacion, round(deriva), voltaje_prom))
    print("(formato: REGISTRO;condicion;n;promedio;min;max;variacion;desv;deriva;voltaje_V)")
else:
    print("No se tomaron lecturas.")
