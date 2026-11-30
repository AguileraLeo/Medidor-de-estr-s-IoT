# prueba_led_rojo_gpio21.py - Primera prueba física del LED rojo (solo GPIO 21)
# Montaje: GPIO 21 (H53) -> resistencia 330 Ω (G53-G55) -> ánodo LED rojo (F55);
#          cátodo (F56) -> G56 -> C20 (GND).
# Parpadeo: 1 s encendido / 1 s apagado, 5 ciclos. Termina siempre con GPIO 21 en bajo.
# Solo usa GPIO 21: no activa GPIO 18 (LED verde) ni GPIO 19 (LED amarillo),
# y no toca GPIO 27 (DS18B20), 34 (Pulse Sensor) ni 33.
# Misma estructura que prueba_led_amarillo_gpio19.py. No modifica main.py ni otros programas.

from machine import Pin   # Pin: controla los pines físicos del ESP32
import time               # Pausas en segundos

CICLOS = 5                # Cantidad de parpadeos
led_rojo = Pin(21, Pin.OUT, value=0)   # GPIO 21 como salida, empezando en 0 (apagado)

try:
    print("Prueba LED rojo iniciada (GPIO 21), 5 ciclos de 1 s encendido / 1 s apagado")
    for ciclo in range(1, CICLOS + 1):
        led_rojo.value(1)                 # 1 = 3,3 V en el pin: el LED se enciende
        print("Ciclo", ciclo, "de", CICLOS, ": ENCENDIDO")
        time.sleep(1)
        led_rojo.value(0)                 # 0 = 0 V: el LED se apaga
        print("Ciclo", ciclo, "de", CICLOS, ": apagado")
        time.sleep(1)

except KeyboardInterrupt:                 # Si se pulsa Ctrl+C a mitad de la prueba
    print("Prueba detenida por el usuario")

finally:                                  # Pase lo que pase, terminar con el LED apagado
    led_rojo.value(0)
    print("Prueba terminada. GPIO 21 en estado:", led_rojo.value(), "(0 = apagado)")
