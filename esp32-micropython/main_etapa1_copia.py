# main.py - Etapa 1: prueba de que el ESP32 ejecuta MicroPython
# El ESP32 ejecuta este archivo automáticamente cada vez que se enciende o reinicia.

import sys        # Información del sistema (versión de MicroPython, plataforma)
import time       # Funciones de tiempo (pausas)

print("ESP32 iniciado correctamente")
print("Plataforma:", sys.platform)                 # Debe decir: esp32
print("MicroPython:", sys.implementation.version)  # Versión del firmware

contador = 0      # Variable que guarda cuántos mensajes llevamos

while contador < 5:                  # Repite mientras el contador sea menor que 5
    contador = contador + 1          # Suma 1 al contador
    print("Mensaje número", contador)
    time.sleep(1)                    # Espera 1 segundo

print("Prueba terminada")
