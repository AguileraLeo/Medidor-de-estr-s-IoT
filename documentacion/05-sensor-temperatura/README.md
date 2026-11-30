# Etapa 5 · Sensor de temperatura (DS18B20)

**Tipo de trabajo:** PRUEBAS FÍSICAS.

## 1. El DS18B20

Sensor digital de temperatura, en formato **sonda metálica con cable** ([foto](../../hardware/fotos-montaje/2026-11-16_ds18b20_sonda.jpg)). Cada sensor tiene una dirección ROM única de 64 bits.

| Dato | Valor | Fuente |
|---|---|---|
| Cables | Rojo = VDD, negro = GND, amarillo = DATA | Foto y pruebas |
| Dirección ROM | `2897756f0000009f` (familia `28` = DS18B20), CRC correcto | Prueba física 17-11, repetida el 28-11 |
| Conversión | 750 ms a 12 bits | Hoja de datos y código |
| Exactitud | ±0,5 °C entre −10 y +85 °C | Hoja de datos (no medida por el equipo) |
| Valor especial | 85,0 °C = valor de encendido, cuando aún no ha medido | Hoja de datos; el programa lo rechaza |

## 2. Conexión a GPIO 27 y resistencia pull-up

```
              3V3 ──┬───────────── Rojo (VDD)
                    │
                 [2,2 kΩ]  pull-up
                    │
 GPIO 27 ───────────┴───────────── Amarillo (DATA)
 GND ───────────────────────────── Negro (GND)
```

- La resistencia va **entre DATA y 3V3**, no en serie.
- El plan del 12-11 proponía GPIO 4 con 4,7 kΩ. En el montaje (17-11) se usó **GPIO 27 con 2,2 kΩ**. El programa antiguo `prueba_temperatura.py` (GPIO 4) se conserva sin cambios como antecedente; el vigente es `prueba_temperatura_gpio27.py`.
- Con 2,2 kΩ, cuando la línea está en 0 V circulan ≈ 3,3 V / 2 200 Ω ≈ **1,5 mA**, una corriente aceptable. Funcionó en todas las pruebas.

## 3. Comunicación 1-Wire

Un solo cable de datos (DATA) por el que el ESP32 pide la medición y luego lee el resultado. MicroPython incluye los módulos `onewire` y `ds18x20`.

## 4. Lectura de temperatura sin bloquear el pulso

En los programas integrados (`prueba_integracion*.py`, `prueba_dashboard_vivo.py`):

| Constante | Valor | Función |
|---|---|---|
| `PIN_TEMPERATURA` | 27 | Bus 1-Wire |
| `PERIODO_TEMP_MS` | 2000 | Una medición cada 2 s |
| `CONVERSION_MS` | 750 | Espera antes de leer el resultado |
| `TEMP_VIEJA_MS` | 6000 | Si la última lectura buena tiene más de 6 s, se informa un fallo |

La medición se hace en **dos pasos sin esperar**: se pide la conversión y, 750 ms después, se lee. Mientras tanto el programa sigue leyendo el pulso cada 20 ms. Se rechazan valores fuera de −55…125 °C y el 85,0 °C de encendido. Si el sensor deja de responder, se vuelve a buscar en el bus.

Resultado: **245–248 muestras de pulso cada 5 s** (lo ideal son 250) con la temperatura activa.

## 5. Pruebas realizadas

| Fecha | Prueba | Resultado |
|---|---|---|
| 17-11 | Detección y lectura en GPIO 27 | ✅ 1 dispositivo, 20,1 °C estable en 12 lecturas |
| 17-11 | Calentamiento con la mano | ✅ 21,9 → máx 27,7 °C → 27,1 °C a los 46 s. La bajada fue lenta, lo esperable para una sonda metálica |
| 17–19-11 | Integración con el pulso (pruebas 9–25) | ✅ Lecturas estables (19,9–21,8 °C según el día), 0 fallos |
| 25-11 | Prueba guiada 28 | Subió de 19,8 a 28,2 °C. Probablemente la sonda estuvo en contacto con la mano (no confirmado) |
| 28-11 15:48 | Nueva verificación tras reorganizar el montaje | ✅ Misma ROM, 18 lecturas, 24,8–24,9 °C, 0 errores |
| 28-11 19:37 | Sensores simultáneos | ✅ 31 lecturas correctas, 0 errores, 30,6–32,6 °C |
| 29-11 01:14 | Dashboard en vivo | ✅ 31 correctas, 0 errores, 25,2–27,4 °C |

## 6. Resultados comprobados

- El sensor se detecta siempre con la misma ROM y **responde a cambios reales** de temperatura.
- La lectura **no interfiere** con el muestreo del pulso.
- Cuando no hay lectura reciente, el sistema muestra "—" y **no inventa** un valor.

## 7. Limitaciones

- Mide la **temperatura de contacto de la sonda**: piel, aire o lo que toque. **No es la temperatura corporal central** ni una medición clínica.
- La sonda metálica tarda en calentarse y enfriarse, así que su respuesta es lenta.
- Los valores dependen de cómo esté apoyada la sonda; en varias pruebas subió porque quedó en la mano.
- La temperatura **no entra** en ningún criterio de alerta implementado.

---
Anterior: [Etapa 4](../04-sensor-pulso/README.md) · Siguiente: [Etapa 6 · Conductancia](../06-conductancia/README.md)
