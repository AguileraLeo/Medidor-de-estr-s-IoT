# Configuración del ESP32

## 1. Identificar la placa

```
python -m esptool --port COM3 chip-id
```

Debe mostrar un **ESP32-D0WD-V3** con 4 MB de flash. Cambia `COM3` por tu puerto.

## 2. Grabar MicroPython (una sola vez)

En el proyecto se grabó **MicroPython v1.29.0** (`ESP32_GENERIC-20260824`), descargado desde <https://micropython.org/download/ESP32_GENERIC/>. La orden exacta que se usó no quedó registrada; este es el procedimiento estándar de MicroPython:

```
python -m esptool --port COM3 erase-flash
python -m esptool --port COM3 --baud 460800 write-flash 0x1000 ESP32_GENERIC-20260824-v1.29.0.bin
```

(El nombre del archivo `.bin` debe ser el que descargaste.)

**Si falla:**
- `Wrong boot mode detected (0x13)` o se queda en `Connecting...`: mantén **BOOT**, pulsa y suelta **RST/EN**, suelta BOOT y reintenta.
- Si se corta durante la escritura: mantén **BOOT presionado durante toda la grabación** (en el proyecto tardó unos 110 s).

Comprobación:

```
mpremote connect COM3 exec "import sys; print(sys.platform)"
```

Debe responder `esp32`.

## 3. `main.py` de la placa

`esp32-micropython/main.py` es la prueba de arranque de la Etapa 1: solo imprime mensajes. **No es el medidor.** Si se quiere copiar a la placa:

```
mpremote connect COM3 fs cp esp32-micropython/main.py :main.py
```

No hace falta copiar los programas de medición: se ejecutan desde el PC.

## 4. Ejecutar un programa de prueba

```
mpremote connect COM3 exec "print('ok')"
mpremote connect COM3 run esp32-micropython/pruebas/prueba_temperatura_gpio27.py
```

La primera orden "calienta" la conexión: si una prueba anterior se cortó, la siguiente conexión puede fallar con `could not enter raw repl`.

Programas principales (`esp32-micropython/pruebas/`):

| Programa | Uso |
|---|---|
| `prueba_pulso.py` | Señal cruda del Pulse Sensor (diagnóstico) |
| `prueba_bpm.py` | BPM sin temperatura |
| `prueba_temperatura_gpio27.py` | DS18B20 en GPIO 27 |
| `prueba_led_verde_gpio18.py`, `_amarillo_gpio19.py`, `_rojo_gpio21.py`, `prueba_leds_gpio18_19_21.py` | LED |
| `prueba_sensores_simultaneos_sin_leds.py` | Pulso + temperatura, panel de texto cada 5 s |
| `prueba_dashboard_vivo.py` | **Vigente**: línea `VIVO:` cada 1 s para el dashboard y la aplicación |

## 5. Pruebas supervisadas con ventana

Para pruebas con cronómetro, pitidos y conteo manual:

```
python herramientas_pc/ventana_prueba.py --programa esp32-micropython/pruebas/prueba_bpm.py --salida documentacion/evidencias/AAAA-MM-DD_hhmm_prueba.txt --conteo
```

Muestra 5 s de preparación (que no cuentan como medición), el cronómetro 00/60 y los pitidos. Ejecuta el programa por raw REPL y lo detiene con Ctrl+C **sin reiniciar** el ESP32. Inicia la prueba solo cuando la persona confirme que está lista.

Siguiente: [Ejecución del dashboard](ejecucion-dashboard.md).
