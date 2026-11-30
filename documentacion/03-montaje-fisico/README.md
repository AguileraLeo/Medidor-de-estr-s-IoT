# Etapa 3 · Primer montaje físico

**Tipo de trabajo:** PRUEBAS FÍSICAS con la placa real.

## 1. ESP32 utilizado

| Característica | Dato | Cómo se comprobó |
|---|---|---|
| Chip | ESP32-D0WD-V3 rev 3.1, doble núcleo, 240 MHz | esptool (09-11-2026) |
| Flash | 4 MB | esptool |
| Placa | 38 pines (19 por lado), micro-USB, botones BOOT y RST/EN | Fotos |
| Conversor USB-serie | Silicon Labs CP2102 (`VID_10C4&PID_EA60`) | Administrador de dispositivos |
| Lógica | 3,3 V. **Los GPIO no toleran 5 V** | Hoja de datos del fabricante |

Pines que el proyecto evita: GPIO 6–11 (flash interna), GPIO 0, 2, 5, 12 y 15 (arranque), GPIO 1 y 3 (USB serie). GPIO 34, 35, 36 y 39 son **solo de entrada**.

## 2. Conexión USB y puerto serie

- En el PC usado en las pruebas la placa aparece como **COM3**; el puerto desaparece al desconectar el USB. En otro PC el número puede cambiar.
- **esptool 5.4** graba el firmware; **mpremote 1.29** ejecuta programas y copia archivos. Desde el 28-11-2026 las herramientas propias del PC usan **pyserial** con el *raw REPL* de MicroPython.
- Problema registrado el 09-11: el reinicio automático falló con `Wrong boot mode detected (0x13)`. **Solución:** entrar a mano en modo descarga (mantener BOOT, pulsar y soltar RST, soltar BOOT).

## 3. Configuración de MicroPython (16-11-2026)

1. Se borró la flash y se grabó **MicroPython v1.29.0** (`ESP32_GENERIC-20260824`); la escritura se verificó por hash.
2. Hubo que **mantener BOOT presionado durante toda la escritura** (unos 110 s).
3. `mpremote` devolvió `sys.platform = esp32`.
4. Se copió [`esp32-micropython/main.py`](../../esp32-micropython/main.py) (Etapa 1: imprime "ESP32 iniciado correctamente" y 5 mensajes). Al reiniciar se ejecutó correctamente.

`main.py` **no contiene el medidor**: los programas de medición se ejecutan desde el PC sin copiarlos a la placa. El procedimiento está en [`guias/configuracion-esp32.md`](../../guias/configuracion-esp32.md).

## 4. Protoboard, alimentación y tierra

- **09-11:** el plan anterior registró una protoboard GL No. 12 (filas A–J, columnas 1–60) con la ESP32 en B20–B38 / J20–J38.
- **16-11:** las fotos muestran una protoboard blanca de tiras unidas, con la ESP32 al centro y el Pulse Sensor conectado ([`hardware/fotos-montaje/`](../../hardware/fotos-montaje/)).
- **28-11:** el montaje se **reorganizó**, con la ESP32 entre **dos protoboards**. Después de reorganizarlo se volvieron a verificar el DS18B20, el Pulse Sensor y los LED.

| Punto | Detalle |
|---|---|
| Alimentación | USB del PC → regulador de la placa → 3,3 V |
| 3V3 | Alimenta el Pulse Sensor, el DS18B20 y la resistencia pull-up |
| GND | Tierra común para los sensores y los LED |
| V5/VIN | **No se usa**: ningún sensor va a 5 V |

**Pendiente:** no hay un registro completo, fila por fila, de la distribución actual en la protoboard. Solo está documentada la ubicación del LED rojo (ver [etapa 7](../07-leds/README.md)).

## 5. Configuración de pines del prototipo

| Pin | Conectado a | Estado |
|---|---|---|
| GPIO 34 | Pulse Sensor, S (cable morado) | Comprobado |
| GPIO 27 | DS18B20, DATA (cable amarillo) + pull-up de 2,2 kΩ a 3V3 | Comprobado |
| GPIO 18 / 19 / 21 | LED verde / amarillo / rojo con 330 Ω | Comprobado (28-11) |
| GPIO 33 | Evaluación de conductancia (HW-103 o divisor) | Lectura saturada; ver [etapa 6](../06-conductancia/README.md) |
| 3V3 / GND | Alimentación de sensores y retorno de LED | Comprobado |

Detalle eléctrico en [`guias/montaje.md`](../../guias/montaje.md).

## 6. Primeras pruebas físicas

| Fecha | Prueba | Resultado |
|---|---|---|
| 09-11 | Identificación de la placa y del puerto con esptool | ✅ ESP32-D0WD-V3, COM3 |
| 16-11 | Grabación de MicroPython y ejecución de `main.py` | ✅ |
| 16-11 | Primeras lecturas del Pulse Sensor | ✅ Ver [etapa 4](../04-sensor-pulso/README.md) |
| 17-11 | DS18B20 en GPIO 27 | ✅ Ver [etapa 5](../05-sensor-temperatura/README.md) |

## 7. Errores de conexión y su corrección

| Problema | Diagnóstico | Corrección |
|---|---|---|
| `Wrong boot mode detected (0x13)` al grabar | Fallo del reinicio automático a modo descarga | Modo descarga manual con BOOT/RST |
| La grabación se cortaba | El modo descarga no se mantenía | Mantener BOOT durante toda la escritura |
| `could not enter raw repl` en la primera conexión tras cortar una prueba | La placa se reinicia y ejecuta `main.py` | Enviar antes `mpremote exec "print('ok')"`; desde el 28-11, ejecución por raw REPL con detención por Ctrl+C **sin reiniciar** la placa |
| `prueba_leds.py` usaba GPIO 27 para el LED rojo | **Conflicto** con el DS18B20 | No se ejecuta; se crearon programas nuevos con GPIO 18/19/21 |
| `prueba_temperatura.py` usaba GPIO 4 y 4,7 kΩ | Correspondía al plan anterior | Se creó `prueba_temperatura_gpio27.py` sin modificar el original |
| Ruido 10 veces mayor sin dedo (prueba 18) | El sensor estaba apoyado sobre un cojín | Montaje siempre sobre una **mesa firme** (prueba 19) |
| El ESP32 se reinició varias veces (25-11, 01:25 y 01:33) | Se desconectó y reconectó el cable USB | El puente no se recupera solo: hay que reiniciarlo a mano (ver [etapa 12](../12-errores-y-soluciones/README.md)) |

---
Anterior: [Etapa 2](../02-diseno-y-simulacion/README.md) · Siguiente: [Etapa 4 · Sensor de pulso](../04-sensor-pulso/README.md)
