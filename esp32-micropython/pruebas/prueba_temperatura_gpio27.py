# prueba_temperatura_gpio27.py - Fase 3: leer la temperatura del DS18B20 (DATA en GPIO 27)
# Copia de prueba_temperatura.py adaptada al montaje actual.
# Requiere una resistencia pull-up entre DATA y 3,3 V (en este montaje: 2,2 kOhm).

from machine import Pin   # Pin: controla los pines físicos del ESP32
import onewire            # Protocolo 1-Wire: varios dispositivos comparten un solo cable de datos
import ds18x20            # Funciones específicas del sensor DS18B20
import time               # Pausas

PIN_DATOS = 27                               # GPIO 27, cable amarillo (DATA) del sensor

bus = onewire.OneWire(Pin(PIN_DATOS))        # Crea el bus 1-Wire en el GPIO 27
sensor = ds18x20.DS18X20(bus)                # Prepara el control del DS18B20 sobre ese bus

dispositivos = sensor.scan()                 # Busca sensores conectados; devuelve sus direcciones
print("Sensores DS18B20 encontrados:", len(dispositivos))

if len(dispositivos) == 0:
    # Sin sensor no hay lectura real: no se inventa una temperatura
    print("No se encontro ningun sensor. Revisa los cables y la resistencia pull-up.")
else:
    direccion = dispositivos[0]              # Dirección única del primer sensor encontrado
    print("Direccion ROM:", direccion.hex()) # La muestra en hexadecimal (debe empezar por 28)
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
            time.sleep_ms(1250)              # 750 + 1250 = una lectura cada 2 segundos
    except KeyboardInterrupt:
        print("Prueba de temperatura detenida")
