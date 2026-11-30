> **Copia anonimizada** del historial de pruebas original (redactado entre el 19 y el 27-11-2026). Se cambiaron solo los nombres de personas por "el participante" o "el equipo"; los valores medidos no se modificaron. Las referencias a `evidencias/` apuntan a [`../evidencias/`](../evidencias/). El resumen consolidado está en [README.md](README.md).

# Historial de pruebas del prototipo físico

**Fecha de esta versión:** 19-11-2026.
**Fuente:** registros de las sesiones de trabajo con la placa (salida del puerto serie revisada durante cada prueba) y la bitácora `hardware/AVANCE_PROTOTIPO.md`.

**Limitación importante:** los textos de salida de las pruebas **no se guardaron como archivos** dentro del proyecto. Los resultados siguientes provienen de los registros de sesión. Los últimos registros disponibles son del **19-11-2026 a las ~13:40** (pruebas 18 y 19). Si hubo pruebas posteriores, no están documentadas aquí.

Resultados posibles: **✅ EXITOSA**, **⚠️ PARCIAL**, **❌ FALLIDA**, **⏳ PENDIENTE**.

---

## Resumen

| # | Fecha y hora | Prueba | Programa | Resultado |
|---|---|---|---|---|
| 1 | 09-11 | Identificación de la placa y del puerto | esptool | ✅ |
| 2 | 16-11 | Grabar MicroPython v1.29.0 y ejecutar `main.py` | esptool, mpremote, `main.py` | ✅ |
| 3 | 16-11 | Primeras lecturas analógicas del Pulse Sensor | `prueba_pulso.py` | ✅ |
| 4 | 16-11 | BPM, primer ajuste (UMBRAL = 150) | `prueba_bpm.py` | ❌ (contaba doble) |
| 5 | 16-11 | BPM con UMBRAL = 400 frente a conteo manual | `prueba_bpm.py` | ✅ |
| 6 | 16-11 noche | Nueva conexión del Pulse Sensor y nueva prueba (Fase 2) | `prueba_pulso.py`, `prueba_bpm.py` | ✅ |
| 7 | 17-11 | Detección y lectura del DS18B20 en GPIO 27 (Fase 3) | `prueba_temperatura_gpio27.py` | ✅ |
| 8 | 17-11 | Calentamiento del DS18B20 | `prueba_temperatura_gpio27.py` | ✅ |
| 9 | 17-11 | Integración 1 (60 s) | `prueba_integracion.py` | ✅ (1 ventana inválida) |
| 10 | 17-11 | Integración 2, con movimiento | `prueba_integracion.py` | ⚠️ (BPM falsos) |
| 11 | 17-11 | Integración 3, mano quieta | `prueba_integracion.py` | ✅ **integración validada** |
| 12 | 17-11 | Filtro de regularidad: dedo / sin dedo / dedo | `prueba_integracion.py` (con filtro) | ⚠️ |
| 13 | 17-11 01:35 | Integración con filtro | `prueba_integracion.py` | ❌ (BPM falso de 129) |
| 14 | 17-11 01:38 | Integración con filtro | `prueba_integracion.py` | ❌ (0 BPM válidos) |
| 15 | 17-11 01:43 | Integración con filtro, autorizada por el equipo | `prueba_integracion.py` | ❌ (0 válidos, 0 falsos) |
| 16 | 17-11 01:48 | Diagnóstico analógico con dedo | `prueba_pulso.py` | ❌ **oscilación anormal** |
| 17 | 17-11 01:51 | Repetición del diagnóstico analógico | `prueba_pulso.py` | ✅ (señal normal otra vez) |
| 18 | 19-11 ~13:35 | Sin dedo, sensor sobre cojín, LED cubierto (15 s) | `prueba_pulso.py` | ⚠️ ruido alto (4 529–11 010) |
| 19 | 19-11 ~13:40 | Sin dedo, mesa firme, LED cubierto (30 s) | `prueba_pulso.py` | ✅ ruido normal (288–992) |
| 20 | 19-11 13:44 | Con dedo, mesa firme, mano y protoboard apoyadas (30 s) | `prueba_pulso.py` | ✅ señal normal, ritmo de 0,70 s |
| 21 | 19-11 13:50 | BPM individual frente a conteo manual (sincronizado con pitidos) | `prueba_bpm.py` | ⚠️ +14,5 BPM (+19,6 %), causa no confirmada |
| 22 | 19-11 13:52 | Repetición del BPM (ventana visual + pitidos) | `prueba_bpm.py` | ✅ −2,8 BPM (−3,3 %) |
| 23 | 19-11 13:57 | Integración 60 s con conteo manual (ventana visual + pitidos) | `prueba_integracion.py` | ⚠️ +7,8 BPM (+10,5 %) con el conteo corregido |
| 24 | 19-11 14:03 | Repetición de la integración 60 s | `prueba_integracion.py` | ✅ −1,2 BPM (−1,5 %) |
| 25 | 19-11 14:08 | Integración 45 s: con dedo (0–15 s) → sin dedo (15–45 s) | `prueba_integracion.py` | ✅ con observación (BPM atrasado en la transición) |
| 26 | 25-11 00:18 | Dashboard con ESP32 real (85 s), autorizada por el equipo | `prueba_integracion_dashboard.py` + `puente_serial.py` | ⚠️ El enlace funciona; **0 paneles con dedo detectado** |
| 27 | 25-11 00:24 | Repetición con instrucciones por chat (60 s con dedo + 35 s "sin dedo") | ídem | ⚠️ Con dedo 9/10 paneles válidos (62–67); fase sin dedo **no concluyente** |
| 28 | 25-11 00:35 | **Prueba guiada desde el dashboard** (10 s preparación + 60 s con dedo + 30 s sin dedo) | ídem + letrero guiado | ✅ con observación: 9 BPM válidos con dedo (56–65), 0 BPM falsos sin dedo |
| 29 | 25-11 00:44 | **Exactitud del BPM con conteo manual sincronizado** (15 s + 30 s de conteo + 10 s) | ídem + protocolo "Prueba de conteo (29)" | ✅ **−2,75 BPM (−4,4 %)** frente a 62 manual; 4/5 paneles válidos |
| 30 | 25-11 01:16 | Repetibilidad 1: mismo protocolo que la 29 | ídem | ✅ **−3,33 BPM (−5,7 %)** frente a 58 manual; **3/5** paneles válidos |
| 31 | 25-11 01:39 | Repetibilidad 2: mismo protocolo que la 29 | ídem | ✅ **−2,75 BPM (−4,6 %)** frente a 60 manual; 4/5 paneles válidos |
| — | — | LEDs | `prueba_leds.py` | ⏳ nunca ejecutada |
| — | — | Módulo HW-103 | — | ⏳ |

---

## 1. Comunicación con el ESP32

### Prueba 1: identificación de la placa (09-11), ✅
- esptool leyó el chip **ESP32-D0WD-V3 rev 3.1**, con 4 MB de flash.
- Conversor CP2102 en **COM3**. El puerto desaparece al desconectar el USB.
- Problema registrado: una vez falló el reinicio automático con `Wrong boot mode detected (0x13)`. Se resolvió entrando a mano en modo descarga con BOOT y RST.

### Prueba 2: MicroPython y `main.py` (16-11), ✅
- Se borró la flash y se grabó **MicroPython v1.29.0** (`ESP32_GENERIC-20260824`). La escritura se verificó por hash.
- Hubo que **mantener BOOT durante toda la escritura** (~110 s).
- `mpremote`: `sys.platform` devolvió `esp32`.
- `main.py` copiado a la placa. Al reiniciar imprimió "ESP32 iniciado correctamente" y los 5 mensajes.

## 2. Pulse Sensor

### Prueba 3: primeras lecturas analógicas (16-11), ✅
- Programa: `prueba_pulso.py`, GPIO 34.
- Medido: **sin dedo, variación de 600 a 1 000 unidades**; **con dedo, de 2 250 a 2 650**.
- Con estos valores se fijó `RANGO_MINIMO = 1500` para distinguir si hay dedo.

### Prueba 4: BPM con UMBRAL = 150 (16-11), ❌
- Contaba también la **onda dícrota** (el segundo "rebote" de cada latido): intervalos de ~365 ms y un resultado de **128 BPM**, que era falso.
- Además mostraba BPM **sin dedo**, por el ruido.
- Corrección: `UMBRAL = 400` y `RANGO_MINIMO = 1500`.

### Prueba 5: BPM frente a conteo manual (16-11), ✅
| Condición | Resultado del programa | Conteo manual |
|---|---|---|
| Sin dedo | "NO valida" en todas las ventanas | — |
| Con dedo | 89, 95, 89, 92, 98 BPM | **88 BPM** |

Diferencia de +1 a +10 BPM. La mediana de las lecturas (92) quedó **4 BPM sobre** el conteo manual.

### Prueba 6: Fase 2, Pulse Sensor reconectado (16-11, noche, con el equipo guiando las conexiones), ✅
- Analógico: **sin dedo, 270–670**; **con dedo, 1 330–2 320**. La señal con dedo salió más baja que en la prueba 3, así que `RANGO_MINIMO = 1500` queda **justo**.
- BPM: 68, 67, 72, 73, 75, 75, 75 frente a un conteo manual de **68** (34 latidos en 30 s). Diferencia de −1 a +7 BPM.

## 3. DS18B20

### Prueba 7: detección y lectura en GPIO 27 (17-11, Fase 3), ✅
- Montaje: DATA en **GPIO 27** (el plan inicial decía GPIO 4) con pull-up de **2,2 kΩ**.
- `scan`: **1 dispositivo**, ROM `2897756f0000009f`, CRC correcto.
- Lecturas: **20,1 °C estable** en 12 lecturas seguidas.

### Prueba 8: calentamiento (17-11), ✅
- Se calentó la sonda con la mano.
- **21,9 °C → máximo 27,7 °C** (entre los 24 y 30 s) → **27,1 °C** a los 46 s.
- La subida empezó desde t = 0, antes de lo previsto en el plan de la prueba. La bajada fue lenta, lo esperable para una sonda metálica.
- **DS18B20 validado:** responde a cambios reales de temperatura.

## 4. Integración de pulso y temperatura (Fase 4)

### Prueba 9: integración 1, 60 s (17-11), ✅
- BPM: 61, 64, 63, **[inválida: variación 1 480]**, 66, 63, 64, 64, 67, 64, 63, 57.
- Temperatura: 20,0–19,9 °C.
- Muestreo: **246–248 muestras cada 5 s** (lo ideal son 250); pausa máxima de **23–38 ms**. La temperatura no interrumpe el pulso.
- La ventana inválida tuvo una variación de 1 480, apenas bajo el `RANGO_MINIMO` de 1 500.
- Después de esta prueba se cambió el texto del panel: un pulso débil ahora es "AVISO" y no "FALLO".

### Prueba 10: integración 2, con movimiento (17-11), ⚠️
- Conteo manual: **66 BPM** (33 en 30 s).
- Paneles: 59, 59, 64, **98**, [inválida ×4, variación 392–860], Calculando, **110**, **89**, [inválida, 1 268].
- La señal se perdió a mitad de la prueba. Causa probable: movimiento de la mano al contar el pulso.
- **Hallazgo:** con artefactos de movimiento, el sistema podía mostrar **BPM falsos** (98 y 110). Se propuso un filtro de regularidad.
- Temperatura 19,9–20,1 °C; pausa máxima 23–43 ms.

### Prueba 11: integración 3, mano quieta (17-11), ✅ **INTEGRACIÓN VALIDADA**
- Conteo manual: **64 BPM** (32 en 30 s).
- Paneles: 59, 57, 59, 60, 61, 64, 67, 72, 60, 57, 53, 54. **12 de 12 válidos.**
- Ventana del conteo manual (paneles 3 a 8): promedio **63,8 BPM** frente a 64 contados a mano.
- Temperatura 20,9–21,1 °C; pausa máxima 29–34 ms.
- **Ojo:** se hizo **antes** de agregar el filtro de regularidad.

## 5. Filtro de regularidad

### Prueba 12: implementación y prueba dedo / sin dedo / dedo (17-11), ⚠️
- Agregado a `prueba_integracion.py`: `MIN_INTERVALOS = 4`, `TOLERANCIA = ±25 %` de la mediana, `MAX_IRREGULARES = 1` y `reiniciar_latidos()` al perder la señal o cuando es inestable. La línea "Control" ahora muestra los intervalos.
- Resultado: 56 y 51 BPM; luego "Señal inestable", "Sin lectura" y "Calculando...". **No inventó ningún BPM.**
- Problema: después de volver a poner el dedo pasaron **25 s sin BPM válido**. Los intervalos de 1,8–2,5 s indicaban latidos no detectados.
- Temperatura 21,2 °C estable; pausa máxima 25–48 ms.

### Prueba 13: 01:35, ❌
- El filtro **aceptó un BPM falso de 129**: los intervalos de 400–520 ms eran regulares, pero no correspondían al pulso.
- Sin dedo aparecieron intervalos de **~2 000 ms casi exactos**. Se planteó como **hipótesis** una interferencia del ciclo de 2 s del DS18B20. **No se comprobó.**

### Prueba 14: 01:38, ❌
- **0 BPM válidos en 60 s.** Varias ventanas con dedo tuvieron una variación del nivel de "sin dedo".
- El patrón de 2 s no apareció con claridad.
- Se observó que la calidad de la señal **empeoraba poco a poco** durante la sesión.

### Prueba 15: 01:43, autorizada por el equipo, ❌
- **0 BPM válidos y 0 BPM falsos.** El filtro no dejó pasar errores, pero tampoco dio resultados.
- Intervalos mayormente de **1,9–4,7 s**: el programa no estaba detectando los latidos.
- Mejora de interfaz detectada: el panel muestra "Estado: OK" mientras dice "Calculando..." durante mucho tiempo, y eso confunde.

## 6. Oscilación anormal del Pulse Sensor

### Prueba 16: diagnóstico analógico con dedo (17-11, 01:48), ❌
- Programa: `prueba_pulso.py`, que lee la señal cruda **sin** el DS18B20 activo en el programa.
- Hallazgo: **oscilación lenta enorme**. La señal varió entre **~22 405 y ~36 553 unidades por ventana de 2 s** (máximo − mínimo), alrededor de **15 veces más** que en la Fase 2 (1 330–2 320).
- **Período de ~3,0–3,4 s** (unas 18 oscilaciones por minuto). Es demasiado lento para ser el pulso y se parece más al ritmo de la respiración o a cambios de presión del dedo, aunque esto **no está comprobado**.
- No se veía la onda del pulso (~1 s).
- Esto explica los intervalos de 2–4 s y los fallos de BPM de las pruebas 13 a 15.

### Prueba 17: repetición con dedo (17-11, 01:51), ✅
- **Señal normal otra vez:** rango de 1 424–2 192 por ventana, media de ~29 900, sin oscilación lenta.
- 20 picos regulares cada 10–13 lecturas (la mediana fue 12 lecturas ≈ 1,2 s ≈ **50 BPM aproximados**). La autocorrelación dio +0,62 a 1 200 ms, lo que indica una señal periódica limpia.
- **No se cambió el código ni las constantes entre las pruebas 16 y 17.** Por eso el problema parece **físico e intermitente**, aunque **la causa no está determinada**.
- Después de esta repetición **no se volvió a ejecutar** `prueba_integracion.py`.

## 6 bis. Diagnóstico sin dedo (19-11-2026)

Condiciones comunes: `prueba_pulso.py` sin modificar, ejecutado con `mpremote run` desde el PC. COM3 y MicroPython v1.29.0 verificados antes de empezar. Sin cambios en el código, los umbrales, el firmware ni las conexiones. El notebook se usó con su alimentación habitual. Período real de lectura medido con la hora del PC: **≈ 100,6 ms** (≈ 9,94 lecturas por segundo).

### Prueba 18: sin dedo sobre un cojín, LED cubierto (15 s, autorizada por el equipo), ⚠️
- 151 lecturas. Total: mín 21 413, máx 32 423, promedio 27 480, desviación estándar 2 116.
- Variación por ventana de 2 s: **4 529 – 11 010**.

| Ventana | 0–2 | 2–4 | 4–6 | 6–8 | 8–10 | 10–12 | 12–14 | 14–15 |
|---|---|---|---|---|---|---|---|---|
| Variación | 6 290 | 11 010 | 9 586 | 6 802 | 4 529 | 7 570 | 8 658 | 5 858 |

- El ruido es **rápido**: entre una lectura y la siguiente la señal salta 1 522 en promedio (máximo 6 417).
- Periodicidad: solo un patrón débil a 3,22 s (autocorrelación +0,30, en el límite). No es concluyente con 15 s.
- Unas 10 veces más ruido que las pruebas anteriores sin dedo (270–1 000).
- El participante confirmó después que el sensor estaba sobre un cojín, con el LED cubierto.

### Prueba 19: sin dedo sobre mesa firme, LED cubierto con material oscuro, seco y no conductor (30 s, autorizada por el equipo), ✅
- 300 lecturas. Total: mín 29 559, máx 30 679, **promedio 29 879**, **desviación estándar 127**.
- Variación por ventana de 2 s: **288 – 992**, típica ~360. El 992 de la primera ventana se debe a la primera lectura (30 679), que fue un salto al arrancar.
- Salto medio entre lecturas seguidas: 77 (máximo 944).

| Ventana | 0–2 | 2–4 | 4–6 | 6–8 | 8–10 | 10–12 | 12–14 | 14–16 | 16–18 | 18–20 | 20–22 | 22–24 | 24–26 | 26–28 | 28–30 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Variación | 992 | 320 | 320 | 288 | 544 | 352 | 336 | 416 | 352 | 352 | 464 | 576 | 368 | 544 | 624 |

- **El ruido volvió al nivel histórico sin dedo** (Fase 2: 270–670; 16-11: 600–1 000). Bajó entre 10 y 20 veces respecto a la prueba 18.
- Periodicidad: un patrón **pequeño pero claro** a **1,51 s** (+0,59) y sus múltiplos (3,02 s con +0,52; 4,63 s con +0,51). Amplitud de unas 200–450 unidades, por debajo de `RANGO_MINIMO` (1 500).

### Hipótesis surgida (NO CONFIRMADA): interferencia eléctrica de 50 Hz vista como una ola lenta falsa (*aliasing*)
- Con lecturas cada ~100,6 ms, una interferencia de la red de **50 Hz** se vería como una ola lenta de **≈ 3,2 s** (calculado: 3,18 s en la prueba 18 y 3,25 s en la prueba 19). Coincide con la oscilación de 3,0–3,4 s del 17-11.
- Un parpadeo de 100 Hz se vería como una ola de ≈ 1,6 s, cercana al patrón de 1,51 s de la prueba 19.
- Esto explicaría por qué la anomalía es mayor con el cuerpo más acoplado al sensor (dedo o cojín): el cuerpo actúa como antena.
- **Limitaciones:** es un cálculo que encaja con los datos, no una medición directa de 50 Hz. Los tiempos los marca el PC, así que son imprecisos. El equipo la considera interesante pero **no confirmada**.

### Prueba 20: con dedo sobre mesa firme (30 s, autorizada por el equipo), ✅
- Condiciones: el dedo apoyado suavemente; protoboard, sensor y antebrazo apoyados e inmóviles sobre la mesa; alimentación del notebook sin cambios; sin tocar los cables. `prueba_pulso.py` sin modificar.
- 300 lecturas. Total: mín 28 919, máx 32 103, **promedio 29 958**, **desviación estándar 769**. Salto medio entre lecturas seguidas: 736.
- Variación por ventana de 2 s: **2 160 – 2 928**, estable durante toda la toma.

| Ventana | 0–2 | 2–4 | 4–6 | 6–8 | 8–10 | 10–12 | 12–14 | 14–16 | 16–18 | 18–20 | 20–22 | 22–24 | 24–26 | 26–28 | 28–30 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Variación | 2 480 | 2 560 | 2 384 | 2 624 | 2 160 | 2 784 | 2 528 | 2 768 | 2 576 | 2 416 | 2 800 | 2 240 | 2 624 | 2 928 | 2 528 |

- Periodicidad dominante: **0,70 s** (autocorrelación **+0,88**), con sus múltiplos (1,41 s con +0,74; 2,11 s con +0,59; 2,82 s con +0,46). Es compatible con el pulso.
- **La oscilación de ~3 s no apareció:** la autocorrelación entre 3,0 y 3,4 s fue negativa (−0,12 a −0,26). El alias calculado de 50 Hz para esta toma (3,07 s) tampoco aparece.
- 44 picos detectados en el PC, con intervalo central de 705 ms (≈ 85 BPM). Es una **estimación propia, no validada**: no hubo conteo manual. Dos intervalos de ~100 ms corresponden probablemente a la onda dícrota.
- Comparación: más fuerte que la Fase 2 con dedo (1 330–2 320) y unas 10 veces menor que la prueba anormal (22 405–36 553). Siempre sobre `RANGO_MINIMO` (1 500).
- Conclusión: con todo apoyado sobre una mesa firme, la señal con dedo es normal. La causa de la anomalía del 17-11 sigue sin confirmarse. La hipótesis de 50 Hz no se confirma ni se descarta.

## 6 ter. BPM individual frente a conteo manual (19-11-2026)

Condiciones comunes: las de la prueba 20 (mesa firme, dedo apoyado suavemente, mano y protoboard inmóviles, alimentación sin cambios). `prueba_bpm.py` sin modificar (GPIO 34, `UMBRAL = 400`, `RANGO_MINIMO = 1500`), ejecutado con `mpremote run`. El participante contó su pulso durante 30 s y multiplicó por 2.

**Sincronización:** un programa auxiliar en el PC, que no forma parte del proyecto, toma como t = 0 el mensaje "Prueba de BPM iniciada" y marca el conteo de t = 5 s a t = 35 s. Para comparar se usan los informes de t = 10 a t = 35 s, que cubren justo esos 30 s.

### Prueba 21: 13:50 (sincronizada solo con pitidos), ⚠️
| t (s) | 5 | 10 | 15 | 20 | 25 | 30 | 35 | 40 | 45 |
|---|---|---|---|---|---|---|---|---|---|
| Resultado | NO válida (variación 1 408) | 86 | 89 | 86 | 89 | 92 | 89 | 84 | 89 |

- Válidas / inválidas: **8 / 1**. La inválida fue al inicio, mientras se acomodaba el dedo (1 408, apenas bajo 1 500).
- Mín 84, máx 92, promedio 88,0 (desviación estándar 2,3). **Promedio durante el conteo: 88,5.**
- Conteo manual: 37 × 2 = **74 BPM** → diferencia de **+14,5 BPM (+19,6 %)**.
- **Hubo una diferencia importante y su causa NO se confirmó.** Posibilidades: latidos no contados en el conteo manual (sin una señal visual clara de inicio y fin), que el programa detecte algo que no es el pulso, o un cambio real del pulso. `prueba_bpm.py` no imprime los intervalos, así que no se pudo revisar.
- Se cortó a los 45 s y no a los 40, por la forma en que el programa auxiliar detiene la lectura. No afecta los resultados.

### Prueba 22: 13:52 (ventana visual de cuenta regresiva + pitidos), ✅
| t (s) | 5 | 10 | 15 | 20 | 25 | 30 | 35 | 40 |
|---|---|---|---|---|---|---|---|---|
| BPM | 84 | 86 | 82 | 86 | 79 | 84 | 82 | 84 |

- Válidas / inválidas: **8 / 0**. Mín 79, máx 86, promedio 83,4 (desviación estándar 2,2). **Promedio durante el conteo: 83,2.**
- Conteo manual: 43 × 2 = **86 BPM** → diferencia de **−2,8 BPM (−3,3 %)**. Cada lectura quedó entre −7 y 0 BPM del conteo.
- Revisada por el equipo: satisfactoria. `prueba_bpm.py` funciona correctamente en estas condiciones.
- Antes de esta prueba la placa se reinició sola, por el fallo conocido `could not enter raw repl` en la primera conexión. Solo se ejecutó el `main.py` de la Etapa 1.

## 6 quater. Integración de pulso y temperatura con conteo manual (19-11-2026)

Condiciones comunes: las de la prueba 22. `prueba_integracion.py` sin modificar (GPIO 34 y GPIO 27, `UMBRAL = 400`, `RANGO_MINIMO = 1500`, filtro de regularidad presente: `MIN_INTERVALOS = 4`, `TOLERANCIA = 0,25`, `MAX_IRREGULARES = 1`), ejecutado 60 s con `mpremote run`. Se usó la ventana visual y los pitidos del programa auxiliar: conteo de t = 5 a t = 35 s, comparado con los paneles de t = 10 a t = 35 s. Al iniciar, en ambas pruebas: "DS18B20 encontrado. Direccion ROM: 2897756f0000009f".

### Prueba 23: 13:57, ⚠️
| t (s) | 5 | 10 | 15 | 20 | 25 | 30 | 35 | 40 | 45 | 50 | 55 | 60 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BPM | 87 | 74 | 80 | 80 | 87 | 85 | 85 | 85 | 80 | 80 | 83 | 83 |
| Muestras | 247 | 247 | 247 | 247 | 247 | 247 | 247 | 247 | 247 | 247 | 246 | 247 |
| Pausa máx. (ms) | 25 | 40 | 37 | 39 | 36 | 40 | 46 | 32 | 46 | 32 | 46 | 48 |

- **12/12 paneles válidos**, todos con estado OK. 0 "Señal inestable", 0 "Sin lectura", 0 "Calculando...".
- BPM: mín 74, máx 87, promedio 82,4 (desviación estándar 3,6). **Promedio durante el conteo: 81,8.**
- Temperatura: **21,6 °C** en los 12 paneles. Intervalos usados: entre 643 y 823 ms, regulares.
- **Conteo manual y su corrección:**
  - El participante informó primero **31 latidos** en 30 s (62 BPM). Con esa cifra la diferencia era de +19,8 BPM (+31,9 %).
  - Después, en el mismo intercambio, el participante **corrigió** la cifra: "conté mal, fue 37 × 30 s".
  - Se usa la cifra corregida: **37 × 2 = 74 BPM**. **No fue el valor registrado originalmente**; es una corrección posterior del propio el participante.
- Diferencia con el conteo corregido: **+7,8 BPM (+10,5 %)**. Fuera del criterio de ±5 BPM de `PLAN_FINALIZACION.md`. La causa (programa o conteo) no se pudo determinar.
- Observación del cálculo: a los 10 s, con 6 intervalos, la "mediana" del código toma el más alto de los dos centrales (804 ms en vez de 757 ms). Por eso dio 74 BPM y no 79. Solo se documenta; no se cambió nada.

### Prueba 24: 14:03, ✅ (revisada por el equipo: correcta)
| t (s) | 5 | 10 | 15 | 20 | 25 | 30 | 35 | 40 | 45 | 50 | 55 | 60 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BPM | 84 | 72 | 80 | 81 | 83 | 79 | 78 | 87 | 87 | 90 | 94 | 82 |
| Muestras | 247 | 247 | 246 | 247 | 246 | 247 | 246 | 247 | 246 | 247 | 246 | 247 |
| Pausa máx. (ms) | 24 | 39 | 45 | 49 | 46 | 49 | 46 | 50 | 45 | 50 | 47 | 48 |

- **12/12 paneles válidos**, todos con estado OK, sin avisos del filtro.
- BPM: mín 72, máx 94, promedio 83,1 (desviación estándar 5,6). **Promedio durante el conteo: 78,8.**
- Conteo manual: 40 × 2 = **80 BPM** → **−1,2 BPM (−1,5 %)**. Cumple el criterio de ±5 BPM.
- Temperatura: **21,6 °C** en los 12 paneles.
- El filtro **toleró dos intervalos raros aislados**, como está programado (`MAX_IRREGULARES = 1`):
  - **1 430 ms** a los 10 s, probablemente un latido no detectado;
  - **362 ms** a los 40 s, probablemente un latido contado de más.
  
  La mediana evitó que distorsionaran el BPM.

### Prueba 25: 14:08, con dedo → sin dedo (45 s, autorizada por el equipo), ✅ con observación
- Condiciones: las de la prueba 24. Dedo apoyado de 0 a 15 s; a los 15 s el participante lo retiró por completo y dejó el sensor inmóvil hasta los 45 s. La ventana visual y los pitidos (cuenta atrás en 12, 13 y 14 s; pitido largo en 15 s) se sincronizaron con el mensaje de inicio del ESP32, no con el «listo» del chat. `prueba_integracion.py` sin modificar.

| t (s) | Fase | BPM o mensaje | Temp. | Estado | Intervalos (ms) | Muestras | Pausa máx. |
|---|---|---|---|---|---|---|---|
| 5 | Con dedo | 89 BPM | 21,8 °C | OK | 685, 665, 667, 685, 646 | 247 | 24 |
| 10 | Con dedo | 90 BPM | 21,8 °C | OK | 622, 636, 662, 683, 675, 662 | 247 | 38 |
| 15 | Con dedo | 80 BPM | 21,8 °C | OK | 720, 743, 682, 703, 751, 803 | 247 | 36 |
| 20 | Transición | **79 BPM (atrasado)** | 21,8 °C | OK | 743, 682, 703, 751, 803, **1216** | 247 | 40 |
| 25 | Sin dedo | Sin lectura válida (variación 404) | 21,8 °C | AVISO | — | 247 | 36 |
| 30 | Sin dedo | Sin lectura válida (variación 408) | 21,8 °C | AVISO | — | 247 | 40 |
| 35 | Sin dedo | Sin lectura válida (variación 620) | 21,8 °C | AVISO | — | 246 | 46 |
| 40 | Sin dedo | Sin lectura válida (variación 504) | 21,8 °C | AVISO | — | 247 | 39 |
| 45 | Sin dedo | Sin lectura válida (variación 544) | 21,8 °C | AVISO | — | 246 | 46 |

- **BPM válidos con dedo:** 3 de 3 (89, 90 y 80).
- **Señal insuficiente detectada tras retirar el dedo:** 5 de 5 paneles desde los 25 s con "Sin lectura válida" y el aviso "Pulso: señal débil. Ajusta la posición del dedo". **0 BPM falsos** después de la transición. La variación sin dedo (404–620) quedó muy por debajo de `RANGO_MINIMO` (1 500).
- **Reinicio del historial:** desde los 25 s desaparece la línea "Control" con los intervalos. Según el código, eso indica que se ejecutó `reiniciar_latidos()`. Es una comprobación indirecta, porque el programa no imprime la lista vacía.
- **Temperatura estable:** 21,8 °C en los 9 paneles (rango 0,0 °C), sin fallos del DS18B20.
- **Muestreo correcto:** 246–247 muestras cada 5 s; pausa máxima de 24–46 ms.
- **Problema: BPM atrasado en la transición.** El panel de 20 s (que resume de 15 a 20 s) mostró 79 BPM:
  - 5 de sus 6 intervalos son los mismos del panel de 15 s, es decir, latidos medidos **antes** de retirar el dedo; solo se agregó uno nuevo, de 1 216 ms.
  - Pasó los controles porque el movimiento de retirar el dedo hizo que la variación superara 1 500, el intervalo de 1 216 ms quedó dentro de 300–1 500 ms y el filtro tolera 1 irregular.
  - No es una cifra inventada (coincide con el pulso real de un momento antes), pero **se muestra cuando ya no hay dedo**.
  - **Debe corregirse antes de activar alertas automáticas.** No se ha aplicado ningún cambio.
- **Decisión del equipo (19-11):** se cierra la Fase 4 de forma provisional como **integración básica validada**, con la corrección de los BPM atrasados pendiente. Se autoriza empezar la Fase 5 (LEDs físicos).

## 6 quinquies. Dashboard con el ESP32 real (25-11-2026)

### Prueba 26: 00:18, puente + dashboard, autorizada por el equipo, ⚠️
- Programas: `prueba_integracion_dashboard.py` (ejecutado con `mpremote run` desde `puente_serial.py`) y `index_esp32.html`. COM3, sin cambios de conexiones, GPIO ni firmware.
- Protocolo pedido: 60 s con dedo y luego 30 s sin dedo. **No se confirmó si el dedo estuvo puesto**: el aviso se dio por el chat justo antes de empezar.
- Evidencia: `evidencias/2026-11-25_0018_dashboard_esp32.txt` (salida completa con la hora del PC).

| Resultado | Detalle |
|---|---|
| Arranque | "DS18B20 encontrado. Direccion ROM: 2897756f0000009f". Sin errores de mpremote. |
| Enlace ESP32 → puente → dashboard | ✅ 19 líneas DATOS, todas en JSON válido. El estado pasó de "esperando" a "conectado" con el primer panel. |
| BPM | **0 de 17 paneles con BPM** en la fase registrada (0–80 s). Todos "Sin lectura válida", con una variación de **612–852** (la primera, 1 128). Es el nivel histórico **sin dedo** (umbral con dedo: 1 500). **0 BPM falsos.** |
| Temperatura | 18,3–18,4 °C en todos los paneles (ambiente más frío que el 19-11). |
| Muestreo | 245–247 muestras cada 5 s (criterio ≥ 240 ✅). **Pausa máxima de 57–74 ms**, frente a 23–50 ms en las pruebas 9 a 25. Solo el primer panel, antes de la primera línea DATOS, tuvo 24 ms. **Hipótesis (no comprobada):** imprimir la línea DATOS (~250 caracteres) agrega unos 20–25 ms de envío por la serie. |
| Caracteres dañados | 5 de 19 paneles empezaron con caracteres ilegibles (`�`) en la línea separadora `=====`. Ninguna línea DATOS se dañó. Causa no determinada. |

**Conclusión:** la comunicación del ESP32 con el dashboard **funciona** y no se inventaron valores. **No se puede evaluar el BPM ni la corrección P7**, porque no se detectó dedo. Hay que repetir la prueba confirmando que el dedo está puesto, y revisar con el equipo si la pausa de ~74 ms es aceptable.
- **Causa confirmada por el participante:** no puso el dedo.

### Prueba 27: 00:24, instrucciones por el chat, ⚠️
- Evidencia: `evidencias/2026-11-25_0021_dashboard_esp32.txt`.
- **Con dedo (60 s):** los primeros 16 s fueron "Sin lectura válida" (variación 1 128–1 492, justo bajo 1 500). Después, **9 de 10 paneles válidos: 62–67 BPM**. El panel inválido tuvo una variación de 1 492. Sin conteo manual.
- **"Sin dedo" (35 s): no concluyente.** Siguieron llegando BPM de 62 a 76 con intervalos nuevos y regulares. La orden "RETIRA EL DEDO" se escribió en el chat mientras el registro estaba en marcha, y probablemente el participante no la vio a tiempo. **No se confirmó** si el dedo seguía puesto.
- Temperatura 19,0–19,2 °C. Pausa máxima 41–72 ms. 246–247 muestras cada 5 s.
- Lección: las órdenes de la prueba deben verse en la pantalla. Por eso se agregó la **prueba guiada** al dashboard.

### Prueba 28: 00:35, prueba guiada desde el dashboard, ✅ con observación
- Novedad: botón "Iniciar prueba guiada" en `index_esp32.html`. Muestra un letrero (PREPÁRATE 10 s → PON EL DEDO 60 s → RETIRA EL DEDO 30 s), con cuenta regresiva y pitidos. Cada cambio de fase queda en la evidencia como `MARCA:` (ruta `/marca` del puente).
- Evidencia: `evidencias/2026-11-25_0033_dashboard_esp32.txt`. Marcas: preparación 00:35:39, con dedo 00:35:49, sin dedo 00:36:49, fin 00:37:19.

| Fase | Paneles | Resultado |
|---|---|---|
| Con dedo (00:35:49–00:36:49) | 12 | Los 3 primeros mientras se acomodaba el dedo: "Señal inestable", "Calculando..." y "Sin lectura válida". Luego **9 seguidos válidos: 56, 56, 61, 61, 56, 56, 65, 60, 58 BPM**, con intervalos de 802–1 117 ms, regulares. **Sin conteo manual**: no se sabe si coinciden con el pulso real. |
| Transición (panel 00:36:52) | 1 | **58 BPM**. La ventana tuvo ~1,8 s con dedo y ~3,2 s sin dedo. Incluye un intervalo de 422 ms, probablemente un artefacto al retirar el dedo. La corrección P7 **no lo bloqueó**, porque hubo ≥ 3 intervalos nuevos. El valor coincide con el pulso de 3 s antes, pero se mostró con el dedo ya retirado. |
| Sin dedo (00:36:57–00:37:17) | 5 | **5/5 "Sin lectura válida"**, **0 BPM falsos**. |

- **Temperatura:** subió de 19,8 a 28,2 °C durante la prueba. Esto indica que la sonda DS18B20 se calentó, probablemente porque estuvo en contacto con la mano (no confirmado). El sensor respondió en todos los paneles.
- **Muestreo:** 245–247 muestras cada 5 s. Pausa máxima de 42–74 ms. Sigue sobre los 23–50 ms anteriores a la línea DATOS.
- **Antes y después de la prueba guiada** (mientras se manipulaba el sensor) hubo paneles con "Señal inestable", "Sin latidos recientes" e intervalos de hasta 5 000 ms. No hubo ningún BPM falso.
- **Semáforo:** gris todo el tiempo, como corresponde con los criterios sin definir.

**Conclusión:** el dashboard muestra en tiempo real el BPM y la temperatura reales, el estado de conexión y el semáforo (gris). El sistema no inventó BPM sin dedo. **Pendientes:**
1. Conteo manual para validar la exactitud.
2. El panel de transición todavía puede mostrar un BPM medido segundos antes. Es menos grave que en la prueba 25, pero hay que decidir con el equipo si se ajusta.
3. Pausa máxima de ~74 ms.
4. `RANGO_MINIMO = 1500` sigue quedando justo al acomodar el dedo.

### Observación entre las pruebas 28 y 29 (00:42), sin protocolo activo
- El sistema aceptó **130, 119 y 106 BPM** (paneles de 00:42:07, 00:42:22 y 00:42:27), con intervalos de 361–602 ms.
- No se sabe qué se estaba haciendo con el sensor en ese momento. Es compatible con el problema conocido **P3** (ruido regular que el filtro acepta), **sin confirmar**.
- No se modificó el algoritmo (decisión del equipo del 25-11).

## 6 sexies. Prueba 29: exactitud del BPM con conteo manual sincronizado (25-11-2026)

**Decisiones del equipo aplicadas:**
- Los LEDs físicos quedan fuera del alcance: solo se usa el semáforo digital.
- La pausa de ~74 ms se acepta provisionalmente si hay ≥ 240 muestras cada 5 s.
- No se cambian `RANGO_MINIMO`, el algoritmo de BPM, los umbrales ni `main.py`.

**Cambio de interfaz:** se reutilizó la prueba guiada existente. Se agregó el botón "Prueba de conteo (29)" con las fases PREPÁRATE (15 s) → EMPIEZA A CONTAR (30 s) → DETÉN EL CONTEO (10 s) → PRUEBA FINALIZADA. Cada marca lleva la hora del puente (el reloj de los datos) y la del navegador. Sin cambios en el firmware, el puente ni el algoritmo. Se reutilizó la conexión a COM3 abierta desde las 00:33, sin abrir otra.

**Preparación comprobada:** puente activo con una sola conexión mpremote; dashboard respondiendo (HTTP 200); `PIN_PULSO = 34` y `PIN_TEMPERATURA = 27`; `origen: esp32`.

**Autorización:** el participante. **Conteo manual:** 31 latidos en 30 s → **62 BPM**.

| Medida | Resultado |
|---|---|
| Marcas del conteo (reloj del PC) | EMPIEZA A CONTAR 00:45:02.317 → DETÉN EL CONTEO 00:45:32.369 (**30,05 s**). Retraso entre el navegador y el puente: 9–13 ms. |
| Paneles con la ventana completa dentro del conteo | 5: **59, 59, [inválido: variación 1 324], 58, 61 BPM** |
| BPM del dashboard | **promedio 59,25**, mín 58, máx 61 |
| Diferencia | **−2,75 BPM (−4,4 %)** → ✅ **cumple** el criterio de ≤ 5 BPM |
| Sensibilidad | Incluyendo el panel de 00:45:32 (92 % de su ventana dentro del conteo): 59,0 → −3,0 BPM, también cumple |
| Temperatura | 21,0–21,1 °C |
| Muestras / pausa máxima | 245–247 cada 5 s (≥ 240 ✅) / 46–64 ms |
| Errores de comunicación | 0 (0 caracteres dañados, 12/12 líneas DATOS válidas) |

**Observaciones:**
- La única ventana inválida del conteo se debió a una variación de 1 324, bajo 1 500, con el dedo puesto. Es otra vez el pendiente P1, que no se modificó por decisión del equipo.
- El sistema tiende a dar BPM levemente **bajos** frente al conteo manual, también en las pruebas 22 y 24. Puede deberse a la regla de la "mediana" con número par de intervalos (P8), que toma el mayor de los dos centrales. No está comprobado.
- Es **una sola toma**. Para afirmar la exactitud con más confianza conviene repetirla 2 o 3 veces.

Análisis completo: `evidencias/2026-11-25_0044_prueba29_analisis.md`.

## 6 septies. Pruebas de repetibilidad (25-11)

Se usa el mismo protocolo y el mismo criterio que en la prueba 29: solo cuentan los paneles con su ventana de 5 s completa dentro del conteo. Sin cambios en el código, el algoritmo, `RANGO_MINIMO` ni el semáforo. Se reutiliza la conexión a COM3 abierta desde las 00:33.

### Prueba 30: 01:16, ✅
- **Desviación del protocolo:** el participante inició la prueba desde el dashboard sin escribir «listo» antes. Después informó **29 latidos**. La prueba quedó completa y con marcas, así que se analiza igual.
- **Marcas (reloj del PC):** EMPIEZA A CONTAR 01:16:59.562 → DETÉN EL CONTEO 01:17:29.730 (**30,17 s**). Retraso entre el navegador y el puente: 7–11 ms.

| Panel | Fase | Ventana completa | Resultado | Variación ADC | Muestras | Pausa máx. |
|---|---|---|---|---|---|---|
| 01:17:02.779 | conteo (64 %) | no | Señal inestable | ≥ 1 500* | 246 | 71 |
| 01:17:07.781 | conteo | **sí** | **Señal inestable** | ≥ 1 500* | 246 | 67 |
| 01:17:12.762 | conteo | **sí** | **55 BPM** (906, 1084, 1077, 1144) | ≥ 1 500* | 245 | 70 |
| 01:17:17.771 | conteo | **sí** | **54 BPM** (1144, 1099, 1023, 1136, 1084, 1015) | ≥ 1 500* | 246 | 63 |
| 01:17:22.776 | conteo | **sí** | **Señal inestable** | ≥ 1 500* | 246 | 61 |
| 01:17:27.769 | conteo | **sí** | **55 BPM** (842, 1086, 1123, 935) | ≥ 1 500* | 246 | 67 |
| 01:17:32.771 | observación (39 % en el conteo) | no | 57 BPM | ≥ 1 500* | 245 | 61 |

\* El ESP32 solo informa el número exacto cuando la ventana es "Sin lectura válida". Si el panel dio BPM o "Señal inestable", la señal pasó el control de 1 500.

| Medida | Resultado |
|---|---|
| Paneles válidos / inválidos | **3 / 2** (los 2 inválidos por "Señal inestable": latidos irregulares, no señal débil) |
| BPM del dashboard | **promedio 54,67**, mín 54, máx 55 |
| BPM manual | 29 × 2 = **58** |
| Diferencia | **−3,33 BPM (−5,7 %)** → ✅ cumple el criterio de ≤ 5 BPM absolutos |
| Informativo (P8) | Con la mediana como promedio de los dos centrales y sin truncar: 56,63 → −1,37 BPM. **No implementado.** |
| Temperatura | 25,2–25,7 °C, bajando desde 26,3 °C: la sonda estaba tibia (¿en la mano?, no confirmado) |
| Muestras / pausa máxima | 245–246 cada 5 s (≥ 240 ✅) / 61–70 ms |
| Errores de comunicación | 0 errores. 1 línea separadora con caracteres dañados (01:16:57). Todas las líneas DATOS válidas. |

**Observaciones:**
- Hubo **2 de 5 ventanas "Señal inestable"** con el dedo puesto. En la prueba 29 fue 1 de 5, por variación baja. El tiempo útil del conteo bajó al 60 %.
- El panel inestable de 01:17:22 reinició el historial, pero el siguiente volvió a dar BPM.
- Antes de empezar (01:16:02–01:16:42) todos los paneles fueron "Sin lectura válida", lo que es compatible con que el dedo aún no estaba puesto.

Análisis: `evidencias/2026-11-25_0116_prueba30_analisis.md`.

### Incidente antes de la prueba 31: cortes de alimentación (01:25 y 01:33)
- A las **01:25:10** el ESP32 se reinició (`RTCWDT_RTC_RESET`), y a las 01:25:16–17 lo hizo varias veces más (`POWERON_RESET`), con caracteres dañados en la salida.
- A las **01:33:45** volvió a pasar lo mismo.
- **Causa informada por el participante:** desconectó el cable y lo volvió a conectar.
- Efecto: después de cada corte arrancó `main.py` (Etapa 1, sin cambios) y el programa de medición dejó de correr. El dashboard lo mostró como "ESP32: sin datos recientes" y el semáforo pasó a gris. **No inventó valores.**
- El puente **no se recupera solo de un reinicio del ESP32**: mpremote sigue abierto, pero el programa ya no corre. Hubo que reiniciar el puente a mano (01:28 y 01:35), cerrando siempre la sesión anterior antes de abrir otra.
- Evidencias: `..._0033_...` (hasta 01:25), `..._0128_...` (01:28–01:33) y `..._0135_...` (desde 01:35).

### Prueba 31: 01:39, ✅
- Protocolo completo: El participante escribió «listo», se confirmó el estado del puente (01:39:25, sin reinicios desde las 01:35) y luego pulsó el botón. **Conteo manual: 30 latidos.**
- **Marcas (reloj del PC):** EMPIEZA A CONTAR 01:39:59.492 → DETÉN EL CONTEO 01:40:29.599 (**30,11 s**). Retraso entre el navegador y el puente: 8–9 ms.

| Panel | Fase | Ventana completa | Resultado | Muestras | Pausa máx. |
|---|---|---|---|---|---|
| 01:39:48.615 | estabilización | — | 68 BPM | 246 | 50 |
| 01:39:53.619 | estabilización | — | **82 BPM** (intervalos 683–754, regulares) | 247 | 53 |
| 01:39:58.615 | estabilización | — | 62 BPM | 246 | 51 |
| 01:40:03.614 | conteo (82 %) | no | 60 BPM | 247 | 54 |
| 01:40:08.614 | conteo | **sí** | **57 BPM** | 246 | 51 |
| 01:40:13.621 | conteo | **sí** | **59 BPM** | 247 | 54 |
| 01:40:18.616 | conteo | **sí** | **57 BPM** | 246 | 51 |
| 01:40:23.630 | conteo | **sí** | **Señal inestable** | 247 | 53 |
| 01:40:28.612 | conteo | **sí** | **56 BPM** | 245 | 61 |
| 01:40:33.617 | observación (20 %) | no | 56 BPM | 247 | 43 |

| Medida | Resultado |
|---|---|
| Paneles válidos / inválidos | **4 / 1**. El inválido fue "Señal inestable": latidos irregulares, con variación ≥ 1 500 |
| BPM del dashboard | **promedio 57,25**, mín 56, máx 59 |
| BPM manual | 30 × 2 = **60** |
| Diferencia | **−2,75 BPM (−4,6 %)** → ✅ cumple |
| Sensibilidad | Incluyendo el panel de 01:40:03 (82 % de su ventana dentro del conteo): 57,8 → −2,2 BPM |
| Informativo (P8) | Mediana como promedio de los dos centrales y sin truncar: 59,01 → −0,99 BPM. **No implementado.** |
| Temperatura | 21,4–21,5 °C (sonda fuera de la mano) |
| Muestras / pausa máxima | 245–247 cada 5 s (≥ 240 ✅) / 51–61 ms |
| Errores de comunicación | 0. 1 línea separadora con caracteres dañados. Todas las líneas DATOS válidas. |

**Observaciones:**
- Esta vez el BPM apareció **desde la estabilización**: el dedo ya estaba puesto antes de pulsar.
- En la estabilización hubo un **82 BPM** con intervalos regulares de 683–754 ms, seguido de 62. No se sabe si fue un cambio real del pulso al acomodarse o un artefacto. Se informa sin clasificarlo.

Análisis: `evidencias/2026-11-25_0139_prueba31_analisis.md`. Informe comparativo: `INFORME_PRUEBAS_29_31.md`.

---

## 6 octies. HW-103 (GSR casero experimental), prueba 1: resistencia de 100K (26-11-2026, 17:53)

Autorizada por el equipo; el participante confirmó «listo». Sin electrodos sobre el cuerpo. **Las lecturas no se interpretan como estrés ni como sudoración.**

**Montaje (informado por el equipo, no verificado con foto):** HW-103 VCC → 3V3, GND → GND, AO → GPIO 33, DO sin conectar, resistencia de 100K entre los dos terminales de entrada. Potenciómetro azul sin tocar. Pulse Sensor (GPIO 34) y DS18B20 (GPIO 27) sin cambios.

**Programa:** `esp32-micropython/pruebas/prueba_hw103_adc.py` (ATTN_11DB, 100 ms entre lecturas, 15 s). Comunicación con COM3 comprobada antes (`print('ok')`).

| Dato | Resultado |
|---|---|
| Lecturas | 150 en 15 s |
| Mínimo / máximo / promedio ADC | 65535 / 65535 / 65535 |
| Variación (máx − mín) | 0 |
| Desviación estándar | 0,0 |
| Deriva (último tercio − primer tercio) | 0 |
| Voltaje (read_uv) | 3,129 V en las 150 lecturas |
| ¿Saturada? | **Sí**: las 150 lecturas están en el tope del ADC (65535) |
| ¿Cerca de cero? | No |

**Conclusión:** ❌ **No se puede evaluar la estabilidad.** La lectura está **saturada**: el ADC marca su valor máximo en todas las lecturas. Una variación de 0 no significa que la señal sea estable. Significa que el voltaje en AO está en el tope de lo que el ADC puede medir (o por encima), así que cualquier cambio queda oculto. 3,129 V es el máximo que entrega `read_uv()` con esta atenuación, no necesariamente el voltaje real en AO.

**Hipótesis (no comprobada):** en este tipo de módulo, la plaquita de entrada forma un divisor de voltaje con una resistencia interna de pocos kΩ. Con 100K, AO quedaría muy cerca de 3,3 V. Si es así, 470K y 1M también saturarían y el módulo, tal como está, no distinguiría ese rango.

**Siguiente paso:** lo decide el equipo. Opciones propuestas, ninguna ejecutada:
- Medir con el multímetro el voltaje real en AO con la resistencia de 100K.
- Medir la resistencia interna del módulo (entre AO y VCC, y entre AO y GND), sin alimentación.
- Probar con resistencias más bajas (por ejemplo 10K) para ver si AO sale del tope.

Evidencia: `evidencias/2026-11-26_1753_hw103_100K.txt` (salida completa).

### HW-103, prueba 2: resistencia de 10K (26-11-2026, 18:24)

Autorizada por el equipo para comprobar si AO deja de estar saturado al bajar la resistencia. El participante respondió «listo». **No se recibió una confirmación aparte** de que la resistencia se cambió con el USB desconectado; se da por incluida en el «listo». Montaje y potenciómetro sin cambios, según lo informado.

**Programa:** `pruebas/prueba_hw103_adc_10k.py`, copia de `prueba_hw103_adc.py` en la que solo cambian el comentario del encabezado y `CONDICION = "10K"`. Misma atenuación y mismos cálculos.

**Comunicación:** el primer intento quedó colgado más de 30 s y se detuvo. El segundo falló con *could not enter raw repl*, pero la placa respondió: se reinició y ejecutó el `main.py` de la Etapa 1 (ya conocido, ver la bitácora del 16-11). El tercer intento respondió `ok`. Después la medición se hizo sin errores.

| Dato | 100K (prueba 1) | 10K (prueba 2) |
|---|---|---|
| Lecturas | 150 | 150 |
| Mínimo / máximo / promedio ADC | 65535 / 65535 / 65535 | 65535 / 65535 / 65535 |
| Variación (máx − mín) | 0 | 0 |
| Desviación estándar | 0,0 | 0,0 |
| Deriva | 0 | 0 |
| Voltaje (read_uv) | 3,129 V | 3,129 V |
| ¿Saturada? | Sí | **Sí** |

**Conclusión:** ❌ **Con 10K la salida sigue saturada; no hay ninguna diferencia con 100K.** Bajar la resistencia 10 veces no cambió nada en la lectura.

**Interpretación (no comprobada):** si el módulo fuera el divisor típico, con una resistencia interna de unos 10 kΩ, con 10K AO debería bajar a la mitad, cerca de 1,6 V. Que siga en el tope sugiere que la lectura **no está siguiendo a la resistencia de entrada**. **No se concluye que el módulo esté dañado.** Causas posibles, sin orden de probabilidad:
1. **Conexión AO incorrecta:** que el cable de GPIO 33 esté en el pin VCC o DO del módulo, o en una fila de la protoboard que lleva 3V3.
2. **La resistencia de prueba no hace contacto** con los dos terminales de entrada. El circuito se comportaría como entrada abierta, que también daría el máximo.
3. **Saturación del ADC:** que AO esté a ≥ 3,1 V por cómo está hecho el circuito, y que el ADC no pueda mostrar lo que pasa por encima.
4. **Limitación del circuito del HW-103:** que su circuito no sea el divisor típico, o que sea distinto de lo esperado.

**Verificaciones propuestas para el equipo** (ninguna ejecutada; se hacen con el multímetro, sin programas nuevos):
- Con el USB conectado y la resistencia de 10K puesta, medir el voltaje entre AO y GND en el propio módulo, y luego entre GPIO 33 y GND.
- Con el USB desconectado, comprobar la continuidad entre el pin AO del módulo y G33. Medir la resistencia entre los dos terminales de entrada con la resistencia de prueba puesta.
- Confirmar con una foto la serigrafía de los pines del módulo (AO, DO, GND, VCC) y en qué orden van.

Evidencia: `evidencias/2026-11-26_1824_hw103_10K.txt` (salida completa).

### Diagnóstico ADC: divisor de voltaje 10K/10K en GPIO 33, sin HW-103 (27-11-2026, 12:45)

Prueba independiente del HW-103. Sirve para comprobar si GPIO 33 lee bien un voltaje conocido.

**Montaje (confirmado por el participante):** 3V3 → 10K → punto central → 10K → GND. El punto central va a GPIO 33. AO del HW-103 desconectado. Voltaje teórico en GPIO 33: ~1,65 V.

**Programa:** `pruebas/prueba_hw103_adc_10k.py`, sin modificar (150 lecturas / 15 s, atenuación 11 dB). La etiqueta "10K" que imprime viene de la constante del programa, que no se tocó. Conexión COM3: comprobada a la primera (MicroPython 1.29.0, ESP32_GENERIC).

| Dato | Valor |
|---|---|
| Lecturas | 150 en 15 s |
| ADC mínimo | 65535 |
| ADC máximo | 65535 |
| ADC promedio | 65535 |
| Variación máx-mín | 0 (0,00 %) |
| Desviación est. / deriva | 0,0 / 0 |
| Voltaje reportado (read_uv) | 3,129 V |

`REGISTRO;10K;150;65535;65535;65535;0;0.0;0;3.129`

**Resultado:** ❌ **El ADC sigue saturado aunque el HW-103 está desconectado.** Esperábamos ~1,65 V y leyó 3,129 V, igual que en las pruebas 1 y 2. Por lo tanto la saturación **no la causa el HW-103**: el problema está entre el divisor y GPIO 33, o en el propio pin.

**Posibles causas (no comprobadas, sin ejecutar más pruebas):**
1. La resistencia que va a GND no hace contacto, o la fila de GND no llega al GND del ESP32. Sin esa pata, GPIO 33 queda a 3V3 a través de la primera resistencia, y eso da justo esta lectura.
2. El cable de GPIO 33 está en la fila de 3V3 y no en el punto central.
3. El cable va a otro pin de la placa y no a G33 (revisar la serigrafía).
4. Un problema del pin o del ADC. Es lo menos probable, pero solo se descarta con el multímetro.

**Verificaciones sugeridas al equipo** (con multímetro, sin programas): medir el voltaje entre el punto central y GND y luego entre el pin G33 y GND, con el USB conectado. Si el punto central da ~1,65 V pero G33 da ~3,3 V, el cable está mal. Si el punto central da ~3,3 V, falla la rama de GND.

Evidencia: `evidencias/2026-11-27_1245_divisor_10K_10K_gpio33.txt` (salida completa).

---

## 7. Pruebas pendientes

| Prueba | Motivo |
|---|---|
| Causa de la oscilación de ~3 s del 17-11 (movimiento de cables, alimentación, 50 Hz) | Sin confirmar. No se ha reproducido sobre una mesa firme (pruebas 19 a 25). |
| Corrección del BPM atrasado en la transición, y su prueba | Necesaria antes de activar alertas automáticas (prueba 25) |
| LEDs individuales y en secuencia | Pines no definidos; `prueba_leds.py` choca con GPIO 27 y **no debe ejecutarse** |
| HW-103 | Pruebas 1 (100K) y 2 (10K), 26-11: lectura **saturada** en las dos (65535). Hay que revisar la conexión de AO y el contacto de la resistencia con el multímetro. 470K y 1M no autorizados (sección 6 octies) |
| Prueba integrada final (sensores + LEDs) | Depende de lo anterior |

## 8. Recomendación sobre las evidencias

En las próximas pruebas conviene **guardar la salida del terminal** en archivos de texto (por ejemplo `documentacion/evidencias/AAAA-MM-DD_hhmm_nombre-prueba.txt`) y tomar **una foto del montaje** antes de cada sesión. Así los resultados pueden revisarse sin depender de los registros de sesión.
