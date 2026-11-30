# Pruebas y resultados

Registro consolidado de **todas las pruebas recuperables**, con sus éxitos y fracasos.

**Etiquetas:** **SIMULACIÓN** = sin el hardware real (Wokwi o el PC con datos simulados). **PRUEBA FÍSICA** = con el ESP32 y los sensores reales. **HIPÓTESIS** = explicación no comprobada.

**Fuentes:**
- [`historial-detallado-09-al-27-nov.md`](historial-detallado-09-al-27-nov.md): pruebas 1 a 31 y HW-103, con tablas completas (copia anonimizada del historial original).
- [`informe-pruebas-29-31.md`](informe-pruebas-29-31.md): comparación de la exactitud del BPM.
- [`../evidencias/`](../evidencias/): registros de salida guardados desde el 25-11 (anonimizados).

**Limitación:** las pruebas del 09 al 19-11 se reconstruyeron a partir de los registros de las sesiones de trabajo, porque su salida no se guardó como archivo. Desde el 25-11 cada prueba tiene un archivo de evidencia.

**Criterio de exactitud del BPM:** diferencia ≤ 5 BPM frente a un **conteo manual** de 30 s (×2). El conteo manual también tiene error.

---

## 1. Simulación (octubre 2026)

| Fecha | Tipo | Objetivo | Resultado |
|---|---|---|---|
| 08-10 | SIMULACIÓN (Wokwi) | 9 escenarios: calibración, reposo, alerta, histéresis, corte de red, autonomía, reconexión, recalibración | ✅ OK |
| No documentada | SIMULACIÓN (PC) | Umbrales exactos de la histéresis, filtro de movimiento, línea base | ✅ OK (75,0 no activa / 75,1 sí; 65,0 mantiene / 64,9 libera) |
| — | SIMULACIÓN | Node-RED en vivo desde HiveMQ | ⏳ Pendiente según el README original |

## 2. Pruebas físicas del 09 al 27-11

| # | Fecha | Objetivo | Resultado | Diagnóstico / corrección |
|---|---|---|---|---|
| 1 | 09-11 | Identificar placa y puerto | ✅ ESP32-D0WD-V3, COM3 | Fallo `0x13` → modo descarga manual |
| 2 | 16-11 | MicroPython v1.29.0 + `main.py` | ✅ | Mantener BOOT durante la grabación |
| 3 | 16-11 | Señal cruda del Pulse Sensor | ✅ Sin dedo 600–1000, con dedo 2250–2650 | Se fijó `RANGO_MINIMO = 1500` |
| 4 | 16-11 | BPM con `UMBRAL = 150` | ❌ 128 BPM falsos (onda dícrota) y BPM sin dedo | `UMBRAL = 400` |
| 5 | 16-11 | BPM frente a conteo | ✅ 89–98 frente a 88 | — |
| 6 | 16-11 | Pulse Sensor reconectado | ✅ 67–75 frente a 68 | Señal con dedo más baja: 1500 queda justo |
| 7 | 17-11 | DS18B20 en GPIO 27 | ✅ 20,1 °C estable | GPIO 27 y 2,2 kΩ en vez de GPIO 4 y 4,7 kΩ |
| 8 | 17-11 | Calentamiento del DS18B20 | ✅ 21,9 → 27,7 °C | — |
| 9 | 17-11 | Integración 60 s | ✅ 11/12 | Panel débil pasa de "FALLO" a "AVISO" |
| 10 | 17-11 | Integración con movimiento | ⚠️ BPM falsos (98, 110) | Filtro de regularidad |
| 11 | 17-11 | Integración, mano quieta | ✅ 12/12; 63,8 frente a 64 | Integración validada (sin filtro) |
| 12 | 17-11 | Filtro: dedo / sin dedo / dedo | ⚠️ 0 BPM falsos, pero 25 s sin BPM al volver | P4 |
| 13 | 17-11 | Integración con filtro | ❌ 129 BPM falsos aceptados | P3; HIPÓTESIS de interferencia del DS18B20 (no comprobada) |
| 14–15 | 17-11 | Integración con filtro | ❌ 0 BPM válidos | Latidos no detectados |
| 16 | 17-11 | Diagnóstico analógico | ❌ Oscilación de 22 405–36 553, período de 3,0–3,4 s | Causa no confirmada |
| 17 | 17-11 | Repetición | ✅ Señal normal sin cambios de código | Problema físico e intermitente |
| 18 | 19-11 | Sin dedo, sobre un cojín | ⚠️ Ruido 4529–11 010 | Superficie blanda |
| 19 | 19-11 | Sin dedo, mesa firme | ✅ Ruido 288–992 | HIPÓTESIS: 50 Hz vista como una ola lenta (no confirmada) |
| 20 | 19-11 | Con dedo, mesa firme | ✅ Ritmo de 0,70 s, sin la ola de 3 s | Montaje sobre mesa firme |
| 21 | 19-11 | BPM frente a conteo | ⚠️ +14,5 BPM (+19,6 %) | Causa no confirmada (conteo o programa) |
| 22 | 19-11 | Repetición con ventana visual | ✅ −2,8 BPM (−3,3 %) | Ventana visual + pitidos para el conteo |
| 23 | 19-11 | Integración 60 s con conteo | ⚠️ +7,8 BPM (+10,5 %, con el conteo corregido) | Causa no determinada |
| 24 | 19-11 | Repetición | ✅ 12/12; −1,2 BPM (−1,5 %) | — |
| 25 | 19-11 | Con dedo → sin dedo | ✅ 0 BPM falsos sin dedo; ⚠️ 1 BPM "atrasado" en la transición | Corrección P7 (`MIN_NUEVOS = 3`) |
| 26 | 25-11 | Dashboard con ESP32 | ⚠️ Enlace OK; 0 BPM (no había dedo) | Las órdenes deben verse en pantalla |
| 27 | 25-11 | Repetición por el chat | ⚠️ 9/10 con dedo; fase sin dedo no concluyente | Prueba guiada en el dashboard |
| 28 | 25-11 | Prueba guiada | ✅ 9 válidos con dedo; 0 falsos sin dedo; ⚠️ 1 BPM de transición | — |
| 29 | 25-11 | Exactitud con conteo sincronizado | ✅ −2,75 BPM (−4,4 %) | — |
| 30 | 25-11 | Repetibilidad 1 | ✅ −3,33 BPM (−5,7 %), 3/5 paneles | — |
| — | 25-11 | Desconexión del USB | ❌ El ESP32 se reinició y el puente no se recuperó | Reiniciar el puente a mano |
| 31 | 25-11 | Repetibilidad 2 | ✅ −2,75 BPM (−4,6 %) | — |
| HW-103 (1) | 26-11 | Con 100 kΩ | ❌ Saturado (65535) | — |
| HW-103 (2) | 26-11 | Con 10 kΩ | ❌ Saturado | — |
| Divisor | 27-11 | 10 kΩ/10 kΩ sin HW-103 | ❌ Saturado (se esperaban ~1,65 V) | El problema **no** es solo el HW-103 |

Resumen de exactitud 29–31: **diferencia media −2,94 BPM (−4,9 %)**, 3/3 dentro del criterio, 11 de 15 ventanas válidas (73 %).

## 3. Pruebas físicas del 28-11 (montaje reorganizado)

| Hora | Objetivo | Resultado | Evidencia |
|---|---|---|---|
| 15:48 | DS18B20 tras reorganizar | ✅ Misma ROM, 24,8–24,9 °C, 0 errores | `2026-11-28_1548_…` |
| 16:03 | BPM con dedo (`prueba_bpm.py`) | ✅ 10/12; +2,0 BPM (+3,0 %) | `2026-11-28_1603_…` |
| 16:05 | Repetición | ✅ 12/12; −1,0 BPM (−1,4 %) | `2026-11-28_1605_…` |
| 16:24 | LED verde GPIO 18 | ✅ 5 parpadeos | `2026-11-28_1624_…` |
| 16:55 | LED amarillo GPIO 19 | ✅ en la 3.ª ejecución (en la 2.ª se vieron 4 parpadeos) | `2026-11-28_1655_…` |
| 17:16 | LED rojo GPIO 21 | ✅ | `2026-11-28_1716_…` |
| 17:18 | Tres LED juntos | ✅ | `2026-11-28_1718_…` |
| 17:21 | Sensores + LED | ⚠️ 0/12 (variación 760–1288); LED apagados, sin rojo falso | `2026-11-28_1721_…` |
| 17:32 / 17:35 / 17:42 | Pulse Sensor en la **muñeca** (3 ajustes) | ❌ 0/12 en las tres | `2026-11-28_17{32,35,42}_…` |
| 19:20 | Control con dedo | ✅ 12/12; −0,3 BPM (−0,4 %). El sensor funciona; el problema es la muñeca | `2026-11-28_1920_…` |
| 19:29 | Sensores + LED (repetición) | ✅ 12/12, semáforo verde, `finally` sin reinicio; −3,3 BPM (−4,3 %) | `2026-11-28_1929_…` |
| 19:37 | Sensores simultáneos sin LED | ✅ 12/12; 31/31 temperaturas; −2,8 BPM (−3,5 %) | `2026-11-28_1937_…` |

## 4. Pruebas del 29-11 (dashboard en vivo y aplicación)

| Hora | Tipo | Objetivo | Resultado | Evidencia |
|---|---|---|---|---|
| 01:14 | PRUEBA FÍSICA | Dashboard en vivo, 60 s | ✅ 61/61 líneas, 12/12 BPM, 61/61 pantallas coinciden; −2,2 BPM (−3,0 %) | `2026-11-29_0113_…` |
| 12:55 | PRUEBA FÍSICA | Prueba inicial de la aplicación | ❌ 0/12 por señal débil (variación 676–1032) | `2026-11-29_0205_…` |
| — | SIMULACIÓN | Verificación de señal previa (2 paneles seguidos) | ✅ | `LEEME_APP_MONITOREO.md` |
| — | SIMULACIÓN | Sincronización con los paneles | ✅ | `LEEME_APP_MONITOREO.md` |
| 13:27 / 13:28 | PRUEBA FÍSICA | Prueba inicial con verificación y sincronización | ❌ Detenida antes de medir por 1 panel débil (1404 y 1460) | `2026-11-29_1321_…` |
| 13:45 | SIMULACIÓN | Tolerancia a movimientos leves (6 escenarios) | ✅ 6/6 | `2026-11-29_1345_…` |

## 5. Pruebas pendientes

- Prueba inicial con la tolerancia a movimientos y monitoreo continuo largo con el ESP32.
- Semáforo LED en amarillo y rojo con datos reales; LED blanco.
- Diagnóstico de GPIO 33 con multímetro.
- Causa de la oscilación de ~3 s del 17-11.
- Pulse Sensor en la muñeca con otro método de sujeción.

---
Anterior: [Etapa 10](../10-sistema-alertas/README.md) · Siguiente: [Errores y soluciones](../12-errores-y-soluciones/README.md)
