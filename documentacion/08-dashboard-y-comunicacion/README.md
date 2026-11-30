# Etapa 8 · Dashboard y comunicación

## 1. Cadena de comunicación

El prototipo físico **no usa Wi-Fi**. Los datos viajan por el cable USB:

```
ESP32 (MicroPython)            PC (Python 3.13)                    Navegador
programa de medición ──USB──►  puente / aplicación  ──HTTP + SSE──►  dashboard
imprime una línea de texto     lee la línea, la valida,              muestra BPM, temperatura,
(DATOS: o VIVO:)               la guarda en un registro              calidad y conexión
                               y la publica en 127.0.0.1:8765
```

- **Servidor local**: solo escucha en `127.0.0.1` (el mismo PC). No envía datos a Internet.
- **SSE** (*Server-Sent Events*): el navegador mantiene abierta una conexión `/eventos` y recibe cada dato apenas llega.
- Cada sesión deja un **registro técnico** en `documentacion/evidencias/AAAA-MM-DD_hhmm_*.txt`.

## 2. Versiones del dashboard

| Versión | Archivos | Fecha | Qué hace | Estado |
|---|---|---|---|---|
| Original | [`dashboard/original/index.html`](../../dashboard/original/index.html) | No documentada (copiado al proyecto el 16-11) | Diseño retro estilo Windows con **datos de demostración** (`Math.random`) y la etiqueta "MQTT conectado" fija | Conservado sin cambios como referencia |
| Dashboard con datos reales | `index_esp32.html` + `puente_serial.py` + `prueba_integracion_dashboard.py` | 25-11 | El puente ejecuta el programa con `mpremote run`, lee la línea `DATOS:{json}` (una cada 5 s) y la publica. Incluye prueba guiada, prueba de conteo y marcas `/marca` en el registro | ✅ PRUEBA FÍSICA (pruebas 26–31) |
| Dashboard EN VIVO | `index_esp32_vivo.html` + `puente_serial_vivo.py` + `prueba_dashboard_vivo.py` | 28/29-11 | Conexión por **raw REPL con pyserial**; parada con Ctrl+C **sin reiniciar** el ESP32. Línea `VIVO:{json}` **cada 1 s**; el BPM se sigue calculando cada 5 s. El navegador informa lo que muestra (`/visto`) y el puente lo compara con lo recibido | ✅ PRUEBA FÍSICA 29-11 01:14 |
| Aplicación de monitoreo | `app_monitoreo.py/.html/.css` | 29-11 | Participantes, prueba inicial, monitoreo continuo e historial | Ver [etapa 9](../09-aplicacion-monitoreo/README.md) |

Las copias de seguridad previas a cada cambio están en [`dashboard/respaldo/`](../../dashboard/respaldo/). Detalles técnicos en [`dashboard/LEEME_DASHBOARD.md`](../../dashboard/LEEME_DASHBOARD.md) y [`dashboard/LEEME_DASHBOARD_VIVO.md`](../../dashboard/LEEME_DASHBOARD_VIVO.md).

## 3. Formato de la línea VIVO

Claves cortas para que la línea ocupe menos y no afecte al muestreo:

| Clave | Significado |
|---|---|
| `n` | Número de línea (permite detectar líneas perdidas) |
| `t` | Reloj del ESP32 (ms) |
| `pn`, `np`, `pe` | Panel nuevo (cada 5 s), número de panel y su antigüedad |
| `bpm` | BPM del panel, o `null` si no es válido |
| `txt`, `cal`, `var` | Texto del panel, calidad (VÁLIDA / SEÑAL DÉBIL / INESTABLE / SIN DATOS / CALCULANDO) y variación de la señal |
| `est` | OK / AVISO / FALLO |
| `tc`, `te`, `tok`, `terr` | Temperatura (`null` si tiene más de 6 s), su antigüedad, lecturas correctas y erróneas |
| `mu`, `pa` | Muestras y pausa máxima del último segundo |
| `lat`, `ul` | Latidos detectados y tiempo desde el último |
| `leds` | Estado de GPIO 18/19/21 (en esta versión siempre `"000"`) |

## 4. Actualización de BPM y temperatura

- **BPM**: se calcula cada 5 s en el ESP32 (no se cambió el algoritmo). Solo se muestra si el panel tiene ≤ 6,5 s de antigüedad.
- **Temperatura**: se actualiza cada segundo; "—" si no hay lectura reciente.
- Los gráficos guardan la historia (BPM por panel y temperatura por segundo).

## 5. Validación de la calidad de la señal

| Situación | Qué muestra el dashboard |
|---|---|
| BPM válido | Número + "Válido · Calidad …" |
| Lectura inválida | "—" + motivo + calidad (por ejemplo, SEÑAL DÉBIL con su variación) |
| DS18B20 sin lectura reciente | Temperatura "—" y sensores en FALLO |
| Sin línea durante 3 s / puente caído | "Sin datos" / "Sin conexión": **se ocultan todos los valores** |

## 6. Integración de datos reales: resultados

| Prueba | Fecha | Tipo | Resultado |
|---|---|---|---|
| 26 | 25-11 00:18 | PRUEBA FÍSICA | Enlace correcto (19/19 líneas DATOS válidas); 0 BPM porque no había dedo |
| 28 | 25-11 00:35 | PRUEBA FÍSICA, guiada | 9 BPM válidos con dedo (56–65); 5/5 sin lectura sin dedo; **0 BPM falsos** |
| 29–31 | 25-11 | PRUEBA FÍSICA, conteo manual | −4,4 %, −5,7 % y −4,6 % frente al conteo manual; diferencia media −2,94 BPM |
| Dashboard en vivo | 29-11 01:14 | PRUEBA FÍSICA | 61/61 líneas recibidas, 0 perdidas, mayor hueco 1,01 s; 12/12 BPM válidos (62–86); 61/61 informes de pantalla coinciden con lo enviado; 242–245 muestras / 5 s; LED `000`; −2,2 BPM (−3,0 %) |
| Puente en modo reproducción + Chrome sin interfaz | 28/29-11 | SIMULACIÓN en el PC | 49/49 informes de pantalla coinciden; estados débil, FALLO y "Sin conexión" correctos |

## 7. Manejo de errores

| Error | Comportamiento |
|---|---|
| Línea dañada o JSON inválido | Se descarta; no se muestra |
| Línea perdida | Se detecta por el salto en `n` |
| Sin datos durante 3 s | "Sin datos" y valores ocultos |
| ESP32 reiniciado (desconexión del USB) | Con `puente_serial.py` el programa deja de correr y el puente **no se recupera solo** (25-11). La versión en vivo detiene el programa sin reiniciar la placa |
| Cierre | Ctrl+C en el ESP32; el bloque `finally` deja los LED en `000` |

## 8. Diferencias entre versiones

| Aspecto | `puente_serial.py` (25-11) | `puente_serial_vivo.py` (28/29-11) |
|---|---|---|
| Conexión | `mpremote run` (subproceso) | raw REPL con pyserial |
| Frecuencia de datos | 1 línea cada 5 s | 1 línea por segundo |
| Detención | Cortar mpremote (podía reiniciar la placa) | Ctrl+C **sin reinicio**; se ve si el `finally` se ejecutó |
| Pausa máxima del muestreo | 57–74 ms (con `DATOS:` de ~250 caracteres) | 39 ms (29-11) |
| Verificación de la pantalla | No | Sí (`/visto`) |

---
Anterior: [Etapa 7](../07-leds/README.md) · Siguiente: [Etapa 9 · Aplicación de monitoreo](../09-aplicacion-monitoreo/README.md)
