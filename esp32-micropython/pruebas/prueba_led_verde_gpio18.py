# prueba_led_verde_gpio18.py - Primera prueba física del LED verde (solo GPIO 18)
# Montaje: GPIO 18 -> resistencia 330 Ω -> ánodo LED verde; cátodo -> GND.
# Parpadeo: 1 s encendido / 1 s apagado, 5 ciclos. Termina siempre con GPIO 18 en bajo.
# Solo usa GPIO 18: no toca GPIO 27 (DS18B20), 34 (Pulse Sensor) ni 33.
# No modifica main.py ni prueba_leds_gpio18_19_21.py (ese usa también 19 y 21, aún sin LED).

from machine import Pin   # Pin: controla los pines físicos del ESP32
import time               # Pausas en segundos

CICLOS = 5                # Cantidad de parpadeos
led_verde = Pin(18, Pin.OUT, value=0)   # GPIO 18 como salida, empezando en 0 (apagado)

try:
    print("Prueba LED verde iniciada (GPIO 18), 5 ciclos de 1 s encendido / 1 s apagado")
    for ciclo in range(1, CICLOS + 1):
        led_verde.value(1)                # 1 = 3,3 V en el pin: el LED se enciende
        print("Ciclo", ciclo, "de", CICLOS, ": ENCENDIDO")
        time.sleep(1)
        led_verde.value(0)                # 0 = 0 V: el LED se apaga
        print("Ciclo", ciclo, "de", CICLOS, ": apagado")
        time.sleep(1)

except KeyboardInterrupt:                 # Si se pulsa Ctrl+C a mitad de la prueba
    print("Prueba detenida por el usuario")

finally:                                  # Pase lo que pase, terminar con el LED apagado
    led_verde.value(0)
    print("Prueba terminada. GPIO 18 en estado:", led_verde.value(), "(0 = apagado)")
