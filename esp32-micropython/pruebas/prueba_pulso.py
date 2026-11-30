# prueba_pulso.py - Etapa 3: lectura analógica cruda del Pulse Sensor (GPIO 34)
# Solo muestra valores. No calcula BPM y no modifica main.py.

from machine import ADC, Pin   # ADC: convertidor analógico-digital; Pin: controla los pines del ESP32
import time                    # Funciones de tiempo (pausas)

PIN_SENAL = 34                 # GPIO 34 (ADC1), conectado al cable morado (S)

sensor = ADC(Pin(PIN_SENAL))   # Crea el lector analógico en el GPIO 34
sensor.atten(ADC.ATTN_11DB)    # Amplía el rango de entrada hasta ~3,3 V (por defecto solo llega a ~1 V)

print("Prueba de sensor de pulso iniciada. Ctrl+C para detener.")
print("Lectura cruda (0 a 65535) y voltaje aproximado")

try:
    while True:                                # Repite indefinidamente hasta Ctrl+C
        valor = sensor.read_u16()              # Lee la señal: número entre 0 y 65535
        voltaje = valor * 3.3 / 65535          # Convierte la lectura a voltios (aproximado)
        print("Valor:", valor, " Voltaje:", round(voltaje, 3), "V")
        time.sleep_ms(100)                     # Espera 100 ms entre lecturas (~10 por segundo)
except KeyboardInterrupt:                      # Se activa al pulsar Ctrl+C en la terminal
    print("Prueba detenida por el usuario")
