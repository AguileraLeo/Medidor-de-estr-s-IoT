# Dashboard EN VIVO (experimental) — 29-11-2026

**Estado:** programado y probado **en el PC, sin ESP32**. Prueba física supervisada **PENDIENTE** de autorización del participante.
Los archivos validados **no se modifican**: `index_esp32.html`, `puente_serial.py`, `main.py` y los programas de `pruebas/`.

## Archivos nuevos

| Archivo | Qué es |
|---|---|
| `../esp32-micropython/pruebas/prueba_dashboard_vivo.py` | Copia de `prueba_sensores_simultaneos_sin_leds.py` (19:37, 12/12). Algoritmo y umbrales **idénticos** (comprobado por AST). Imprime una línea `VIVO:{json}` por segundo en vez del panel de texto. LED 18/19/21 siempre en 0. |
| `puente_serial_vivo.py` | Copia ampliada de `puente_serial.py`. Ejecuta el programa por raw REPL (pyserial) y lo detiene con Ctrl+C **sin reiniciar** el ESP32. Sirve `index_esp32_vivo.html`. Ventana de prueba supervisada con `--prueba`. |
| `index_esp32_vivo.html` | Copia de `index_esp32.html`, mismo diseño. Lee la línea VIVO, muestra calidad, edad de los datos, muestreo y un mini gráfico de temperatura. Informa al puente lo que muestra (`/visto`). La sudoración SIMULADA queda igual y separada. |

## Flujo

```
ESP32  prueba_dashboard_vivo.py ── VIVO:{json} 1/s ──► USB COM3 (raw REPL, pyserial)
PC     puente_serial_vivo.py ──► http://127.0.0.1:8765/  (SSE /eventos)
                              ◄── POST /visto (lo que muestra la pantalla) → comparación en la evidencia
                              └─► documentacion/evidencias/AAAA-MM-DD_hhmm_dashboard_vivo.txt
```

## Línea VIVO (claves cortas: menos bytes = menos pausa de muestreo)

`n` número de línea · `t` reloj ESP32 ms · `pn` 1 = panel nuevo (cada 5 s) · `np` n.º de panel · `pe` edad del panel ms ·
`bpm` (null si no válido) · `txt` texto del panel · `cal` VÁLIDA / SEÑAL DÉBIL / INESTABLE / SIN DATOS / CALCULANDO · `var` variación ·
`est` OK / AVISO / FALLO · `tc` °C (null si > 6 s) · `te` edad temp ms · `tok`/`terr` lecturas DS18B20 correctas/erróneas ·
`mu` muestras del último segundo · `pa` pausa máx. del último segundo ms · `lat` latidos detectados · `ul` ms desde el último latido · `leds` "000".
Con `pn`=1 se agregan `mu5`, `pa5`, `iv` (intervalos) y `prob` (problemas).

## Válido / inválido / desconexión

| Situación | Dashboard |
|---|---|
| BPM válido (panel de ≤ 6,5 s) | número + "Válido · Calidad …" |
| Lectura inválida | "—" + motivo (`txt`) + calidad |
| DS18B20 sin lectura reciente | temperatura "—", sensores FALLO |
| Sin línea en 3 s / puente caído | "Sin datos" / "Sin conexión": se ocultan **todos** los valores |

El BPM se sigue calculando cada 5 s (no se cambió el algoritmo); cada segundo se actualizan temperatura, conexión y muestreo.
Los gráficos guardan historia (BPM por panel, temperatura por segundo) y el de temperatura dice "histórico" sin conexión.

## Uso

```
cd medidor-estres-iot/medidor-estres-iot/dashboard
python puente_serial_vivo.py --prueba --conteo   # prueba supervisada 60 s
python puente_serial_vivo.py                     # uso normal, Ctrl+C
... puente_serial_vivo.py --reproducir archivo.txt                                                            # sin ESP32
```
Cerrar antes cualquier programa que use COM3.

## Pruebas en el PC (29-11-2026, sin ESP32)

| Prueba | Resultado |
|---|---|
| Algoritmo vs. `prueba_integracion_sensores_leds.py` | `calcular_bpm`, `reiniciar_latidos`, `buscar_sensor_temperatura` idénticas (AST); constantes iguales; `leer_pulso`/`gestionar_temperatura` solo con contadores añadidos |
| Programa ESP32 con módulos simulados | dedo: 61 líneas a 1 s, 12 paneles 75 BPM, LED 000; sin dedo: SEÑAL DÉBIL, BPM null; sin DS18B20: tc null, FALLO. Línea ~200 bytes (~360 con panel) |
| Puente `--reproducir` + Chrome headless (CDP) | 49/49 informes de pantalla coinciden con lo enviado; BPM a los 5 s; SEÑAL DÉBIL; FALLO de temperatura; al terminar, "Sin conexión" y valores ocultos; sudoración simulada intacta (20 %, VERDE); sin desborde horizontal |
| Resumen automático | detecta una diferencia inyectada a propósito |

**No probado aún:** con el ESP32 real (pausa de muestreo con 1 línea/s, visualización con la placa).
