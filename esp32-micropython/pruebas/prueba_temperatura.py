# prueba_temperatura.py - Etapa 2: leer la temperatura del DS18B20 (DATA en GPIO 4)
# Requiere una resistencia de 4,7 kΩ entre DATA y 3,3 V (pull-up).

from machine import Pin   # Pin: controla los pines físicos del ESP32
import onewire            # Protocolo 1-Wire: varios dispositivos comparten un solo cable de datos
import ds18x20            # Funciones específicas del sensor DS18B20
import time               # Pausas

PIN_DATOS = 4                                # GPIO 4, cable de datos del sensor

bus = onewire.OneWire(Pin(PIN_DATOS))        # Crea el bus 1-Wire en el GPIO 4
sensor = ds18x20.DS18X20(bus)                # Prepara el control del DS18B20 sobre ese bus

dispositivos = sensor.scan()                 # Busca sensores conectados; devuelve sus direcciones
print("Sensores DS18B20 encontrados:", len(dispositivos))

if len(dispositivos) == 0:
    # Sin sensor no hay lectura real: no se inventa una temperatura
    print("No se encontro ningun sensor. Revisa los cables y la resistencia de 4,7 kOhm.")
else:
    direccion = dispositivos[0]              # Dirección única del primer sensor encontrado
    print("Lectura cada 2 segundos. Ctrl+C para detener.")
    try:
        while True:
            sensor.convert_temp()            # Ordena al sensor medir la temperatura
            time.sleep_ms(750)               # El DS18B20 necesita hasta 750 ms para medir
            try:
                temperatura = sensor.read_temp(direccion)   # Lee el resultado en °C
                print("Temperatura:", round(temperatura, 1), "°C")
            except Exception as error:      # Falla de comunicación (cable flojo, sin pull-up...)
                print("Error de lectura:", error)
            time.sleep(1)                    # Pausa antes de la siguiente medición
    except KeyboardInterrupt:
        print("Prueba de temperatura detenida")
