# prueba_leds.py - Etapa 4: prueba de los tres LED (verde, amarillo y rojo)
# Parte 1: enciende cada LED por separado. Parte 2: secuencia verde -> amarillo -> rojo.

from machine import Pin   # Pin: controla los pines físicos del ESP32
import time               # Pausas en segundos

# Cada LED se conecta a un GPIO configurado como salida (Pin.OUT)
led_verde = Pin(25, Pin.OUT)      # GPIO 25 -> resistencia 220 Ω -> LED verde
led_amarillo = Pin(26, Pin.OUT)   # GPIO 26 -> resistencia 220 Ω -> LED amarillo
led_rojo = Pin(27, Pin.OUT)       # GPIO 27 -> resistencia 220 Ω -> LED rojo

# Lista de pares (nombre, LED) para recorrerlos en orden
leds = [("VERDE", led_verde), ("AMARILLO", led_amarillo), ("ROJO", led_rojo)]

# Al empezar, todos apagados (0 = 0 V = apagado)
for nombre, led in leds:
    led.value(0)

# ---- Parte 1: cada LED por separado ----
print("Parte 1: prueba individual de cada LED")
for nombre, led in leds:
    print("Encendido:", nombre)
    led.value(1)          # 1 = 3,3 V en el pin: el LED se enciende
    time.sleep(2)         # Queda encendido 2 segundos
    led.value(0)          # Apaga el LED
    print("Apagado:", nombre)
    time.sleep(1)         # 1 segundo con todo apagado antes del siguiente

# ---- Parte 2: secuencia que se repite ----
print("Parte 2: secuencia verde -> amarillo -> rojo. Ctrl+C para detener.")
try:
    while True:                      # Repite la secuencia indefinidamente
        for nombre, led in leds:     # Recorre los LED en orden
            led.value(1)             # Enciende el LED actual
            print(nombre)
            time.sleep(1)            # Lo mantiene 1 segundo
            led.value(0)             # Lo apaga antes de pasar al siguiente
except KeyboardInterrupt:            # Al pulsar Ctrl+C
    for nombre, led in leds:
        led.value(0)                 # Deja todos los LED apagados
    print("Secuencia detenida. LED apagados.")
