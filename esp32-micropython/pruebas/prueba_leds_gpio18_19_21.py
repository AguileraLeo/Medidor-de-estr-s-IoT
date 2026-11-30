# prueba_leds_gpio18_19_21.py - Fase 5: prueba de los tres LED con los pines aprobados
# Pines aprobados por el equipo (19-11-2026):
#   GPIO 18 -> resistencia 330 Ω (el plan inicial indicaba 220 Ω) -> LED verde    -> GND
#   GPIO 19 -> resistencia 330 Ω (el plan inicial indicaba 220 Ω) -> LED amarillo -> GND
#   GPIO 21 -> resistencia 330 Ω (el plan inicial indicaba 220 Ω) -> LED rojo     -> GND
# Secuencia: verde 2 s, amarillo 2 s, rojo 2 s, los tres juntos 2 s. Termina con todo apagado.
# No usa los sensores (GPIO 34 y GPIO 27 no se tocan). No modifica main.py ni prueba_leds.py.

from machine import Pin   # Pin: controla los pines físicos del ESP32
import time               # Pausas en segundos

# Cada LED se controla con un GPIO configurado como salida (Pin.OUT)
led_verde = Pin(18, Pin.OUT)
led_amarillo = Pin(19, Pin.OUT)
led_rojo = Pin(21, Pin.OUT)

# Lista de pares (nombre, LED) para recorrerlos en orden
leds = [("VERDE", led_verde), ("AMARILLO", led_amarillo), ("ROJO", led_rojo)]


def apagar_todos():
    """Apaga los tres LED (0 = 0 V en el pin)."""
    for nombre, led in leds:
        led.value(0)


try:
    apagar_todos()                         # Empezar siempre con todo apagado
    print("Prueba de LED iniciada (GPIO 18, 19 y 21)")
    time.sleep(1)

    # 1) Cada LED por separado, 2 segundos
    for nombre, led in leds:
        print("Encendido:", nombre)
        led.value(1)                       # 1 = 3,3 V en el pin: el LED se enciende
        time.sleep(2)
        led.value(0)                       # Apaga el LED
        print("Apagado:", nombre)
        time.sleep(1)                      # 1 s con todo apagado antes del siguiente

    # 2) Los tres juntos, 2 segundos
    print("Encendidos: LOS TRES")
    for nombre, led in leds:
        led.value(1)
    time.sleep(2)
    apagar_todos()
    print("Apagados: LOS TRES")

except KeyboardInterrupt:                  # Si se pulsa Ctrl+C a mitad de la prueba
    print("Prueba detenida por el usuario")

finally:                                   # Pase lo que pase, terminar con todo apagado
    apagar_todos()
    print("Prueba de LED terminada. Todos los LED apagados.")
