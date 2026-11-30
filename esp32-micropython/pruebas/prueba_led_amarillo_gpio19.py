# prueba_led_amarillo_gpio19.py - Primera prueba física del LED amarillo (solo GPIO 19)
# Montaje: GPIO 19 -> resistencia 330 Ω -> ánodo LED amarillo; cátodo -> GND.
# Parpadeo: 1 s encendido / 1 s apagado, 5 ciclos. Termina siempre con GPIO 19 en bajo.
# Solo usa GPIO 19: no activa GPIO 18 (LED verde) ni GPIO 21 (LED rojo),
# y no toca GPIO 27 (DS18B20), 34 (Pulse Sensor) ni 33.
# Misma estructura que prueba_led_verde_gpio18.py. No modifica main.py ni otros programas.

from machine import Pin   # Pin: controla los pines físicos del ESP32
import time               # Pausas en segundos

CICLOS = 5                # Cantidad de parpadeos
led_amarillo = Pin(19, Pin.OUT, value=0)   # GPIO 19 como salida, empezando en 0 (apagado)

try:
    print("Prueba LED amarillo iniciada (GPIO 19), 5 ciclos de 1 s encendido / 1 s apagado")
    for ciclo in range(1, CICLOS + 1):
        led_amarillo.value(1)             # 1 = 3,3 V en el pin: el LED se enciende
        print("Ciclo", ciclo, "de", CICLOS, ": ENCENDIDO")
        time.sleep(1)
        led_amarillo.value(0)             # 0 = 0 V: el LED se apaga
        print("Ciclo", ciclo, "de", CICLOS, ": apagado")
        time.sleep(1)

except KeyboardInterrupt:                 # Si se pulsa Ctrl+C a mitad de la prueba
    print("Prueba detenida por el usuario")

finally:                                  # Pase lo que pase, terminar con el LED apagado
    led_amarillo.value(0)
    print("Prueba terminada. GPIO 19 en estado:", led_amarillo.value(), "(0 = apagado)")
