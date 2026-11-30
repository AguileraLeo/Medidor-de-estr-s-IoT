# prueba_led_blanco_gpio22.py - Primera prueba física del cuarto LED (transparente/blanco, GPIO 22)
# Montaje informado: GPIO 22 -> resistencia 330 Ω -> ánodo del LED; cátodo -> GND.
# Parpadeo: 2 s encendido / 2 s apagado, 3 ciclos.
# GPIO 18 (verde), 19 (amarillo) y 21 (rojo) se fijan en 0 y permanecen apagados toda la prueba.
# No toca GPIO 27 (DS18B20), 34 (Pulse Sensor) ni 33.
# Al terminar (normal, Ctrl+C o error) los cuatro GPIO quedan en 0.
# Uso exclusivo para comprobar el componente. No modifica main.py ni otros programas.

from machine import Pin   # Pin: controla los pines físicos del ESP32
import time               # Pausas en segundos

CICLOS = 3                # Cantidad de parpadeos
ENCENDIDO_S = 2           # Segundos encendido en cada ciclo
APAGADO_S = 2             # Segundos apagado en cada ciclo

# Todos los pines como salida, empezando en 0 (apagados)
led_verde = Pin(18, Pin.OUT, value=0)
led_amarillo = Pin(19, Pin.OUT, value=0)
led_rojo = Pin(21, Pin.OUT, value=0)
led_blanco = Pin(22, Pin.OUT, value=0)
TODOS = (led_verde, led_amarillo, led_rojo, led_blanco)


def apagar_todos():
    """Pone GPIO 18, 19, 21 y 22 en 0."""
    for led in TODOS:
        led.value(0)


def estado_todos():
    """Texto con el estado de GPIO 18/19/21/22 (debe terminar en "0000")."""
    return "".join(str(led.value()) for led in TODOS)


try:
    apagar_todos()
    print("Prueba LED blanco iniciada (GPIO 22),", CICLOS, "ciclos de", ENCENDIDO_S, "s encendido /", APAGADO_S, "s apagado")
    print("GPIO 18/19/21/22 al inicio =", estado_todos())
    for ciclo in range(1, CICLOS + 1):
        led_blanco.value(1)               # 1 = 3,3 V en el pin: el LED se enciende
        print("Ciclo", ciclo, "de", CICLOS, ": ENCENDIDO  | GPIO 18/19/21/22 =", estado_todos())
        time.sleep(ENCENDIDO_S)
        led_blanco.value(0)               # 0 = 0 V: el LED se apaga
        print("Ciclo", ciclo, "de", CICLOS, ": apagado    | GPIO 18/19/21/22 =", estado_todos())
        time.sleep(APAGADO_S)

except KeyboardInterrupt:                 # Si se pulsa Ctrl+C a mitad de la prueba
    print("Prueba detenida por el usuario")

finally:                                  # Pase lo que pase, terminar con los cuatro LED apagados
    apagar_todos()
    print("Prueba terminada. LED apagados. GPIO 18/19/21/22 =", estado_todos(), "(0000 = todos apagados)")
