> **Copia anonimizada** del informe original del 25-11-2026. Solo se cambiaron nombres de personas; los valores medidos no se modificaron.

# Informe comparativo: pruebas 29, 30 y 31 (25-11-2026)

**Para:** el equipo.

**Qué se evaluó:** la exactitud y la repetibilidad del BPM que muestra el dashboard (`index_esp32.html` + `puente_serial.py` + `prueba_integracion_dashboard.py`), comparado con un conteo manual de 30 s sincronizado desde el propio dashboard.

**Condiciones:**
- No se cambiaron `main.py`, el firmware, los GPIO, el algoritmo de BPM, `RANGO_MINIMO` ni el semáforo.
- Siempre hubo una sola conexión a COM3.
- Mismo protocolo en las tres pruebas: PREPÁRATE 15 s → EMPIEZA A CONTAR 30 s → DETÉN EL CONTEO 10 s.
- Mismo criterio de análisis, fijado antes de la prueba 29: solo cuentan los paneles con su ventana de 5 s completa dentro del conteo.
- El script de análisis se verificó reproduciendo el resultado de la prueba 29.

---

## 1. Exactitud del BPM

| Prueba | Hora | Latidos (30 s) | BPM manual | BPM del dashboard (prom.) | Mín–máx | Diferencia | % | Criterio ±5 |
|---|---|---|---|---|---|---|---|---|
| 29 | 00:45 | 31 | 62 | 59,25 | 58–61 | **−2,75** | −4,4 % | ✅ |
| 30 | 01:17 | 29 | 58 | 54,67 | 54–55 | **−3,33** | −5,7 % | ✅ |
| 31 | 01:40 | 30 | 60 | 57,25 | 56–59 | **−2,75** | −4,6 % | ✅ |
| **Promedio** | | | 60,0 | 57,06 | | **−2,94** | **−4,9 %** | **3/3** |

- **Las tres cumplen** el criterio de ≤ 5 BPM. La mayor diferencia fue de 3,33 BPM.
- **Sesgo sistemático a la baja:** las tres diferencias son negativas y muy parecidas (−2,75 a −3,33). Las pruebas 22 y 24 del 19-11 también dieron por debajo.
- **Explicación probable (P8), calculada y no implementada:**
  - Con un número par de intervalos, el código toma el **central superior** (`ordenados[len // 2]`), que es el intervalo más largo de los dos centrales. Eso da un BPM menor.
  - Además, `60000 // mediana` **trunca** hacia abajo.
  - Recalculando con el promedio de los dos centrales y sin truncar, las diferencias serían **−1,41, −1,37 y −0,99 BPM** (promedio −1,26). Ese cambio explicaría unos **1,7 de los 2,9 BPM** de sesgo.
  - El resto puede venir del conteo manual (±1 latido equivale a ±2 BPM) o del propio detector. No está determinado.
- **Repetibilidad de la diferencia:** rango de 0,58 BPM entre las tres pruebas. Es baja.

## 2. Disponibilidad de lecturas válidas

| Prueba | Ventanas dentro del conteo | Válidas | Inválidas | Motivo |
|---|---|---|---|---|
| 29 | 5 | 4 | 1 | Variación 1 324 < `RANGO_MINIMO` 1 500, con el dedo puesto |
| 30 | 5 | 3 | 2 | "Señal inestable" ×2: ≥ 2 intervalos irregulares (variación ≥ 1 500) |
| 31 | 5 | 4 | 1 | "Señal inestable" ×1 |
| **Total** | **15** | **11 (73 %)** | **4 (27 %)** | 1 por señal débil y 3 por irregularidad |

- Con el dedo quieto, **1 de cada 4 ventanas** no da BPM.
- Tras una ventana inestable, el historial de latidos se reinicia. Aun así, en las tres pruebas el panel siguiente volvió a dar BPM.
- **Tiempo hasta el primer BPM después de poner el dedo:** unos 18–20 s en las pruebas 28 y 29. En la 31 hubo BPM desde la estabilización, porque el dedo ya estaba puesto.

## 3. Estabilidad del muestreo y de la comunicación

| Prueba | Muestras cada 5 s | Pausa máx. (conteo) | Líneas DATOS válidas | Líneas con caracteres dañados | Errores |
|---|---|---|---|---|---|
| 29 | 246–247 | 46–64 ms | 12/12 | 0 | 0 |
| 30 | 245–246 | 61–70 ms | 12/12 | 1 (separador) | 0 |
| 31 | 245–247 | 51–61 ms | 12/12 | 1 (separador) | 0 |

- Siempre **≥ 240 muestras cada 5 s**. La pausa máxima nunca superó los **70 ms**, dentro del límite provisional aceptado por el equipo.
- Los caracteres dañados aparecen solo en la línea separadora `=====` del panel de texto. **Nunca** en una línea DATOS.
- Temperatura: 21,1 °C (29), 25,2–25,7 °C (30, sonda tibia) y 21,4–21,5 °C (31). El DS18B20 respondió en todos los paneles.
- **Incidente (01:25 y 01:33):** cortes de alimentación al desconectar y reconectar el cable USB. El ESP32 se reinició, arrancó `main.py` y **el puente no se recuperó solo**: hubo que reiniciarlo a mano. Durante el corte, el dashboard mostró "sin datos recientes" y el semáforo quedó en gris, sin valores inventados.

## 4. Problemas pendientes y posible impacto en el semáforo

| # | Problema | Evidencia | Impacto posible en el semáforo |
|---|---|---|---|
| P8 | Sesgo a la baja de ~3 BPM (mediana superior + truncado) | Pruebas 29–31, todas negativas | Bajo si la línea base se mide con el mismo sistema, porque el sesgo se cancela al comparar. Pesaría si se usan umbrales en BPM absolutos. |
| P1 | Ventanas con dedo bajo 1 500 | 1 en el conteo (1 324). En la estabilización, 1 252–1 496. Sin dedo, el 25-11 se midió hasta 1 288 | Gris intermitente (~7 % de las ventanas en el conteo). Los rangos con y sin dedo **se solapan**: bajar el umbral arriesgaría aceptar ventanas sin dedo. |
| — | "Señal inestable" con el dedo quieto | 3 de 15 ventanas | Gris intermitente (~20 %). Si el semáforo cambia en cada panel, puede parpadear entre color y gris. |
| P3 | BPM altos aceptados fuera del protocolo | 165 (00:41:02), 130, 119 y 106 (00:42), 97 (00:38). Intervalos repetidos de 351–362 ms, justo sobre `TIEMPO_MINIMO_MS` = 350 | **Riesgo principal:** podrían encender amarillo o rojo sin un cambio fisiológico real. **No se pueden clasificar como falsos**: no hay registro de la condición física del sensor en esos minutos. |
| — | BPM alto en la estabilización | Prueba 31: 82 BPM con intervalos regulares, seguido de 62 | Un color transitorio al comenzar. Sugiere no evaluar el semáforo durante los primeros segundos con el dedo. |
| P7 | Panel de transición al retirar el dedo | Prueba 28: 58 BPM mostrado 3,2 s después del retiro | El color anterior se mantiene un panel (~5 s) después de retirar el dedo. |
| — | El puente no se recupera de un reinicio del ESP32 | Incidente de 01:25 y 01:33 | Gris permanente hasta reiniciar el puente a mano. Seguro (no inventa datos), pero hay que vigilarlo en una demostración. |
| — | Variación ADC no informada en las ventanas válidas | Limitación del formato DATOS | Impide cuantificar el margen sobre 1 500 y analizar P1 a fondo. |

**Limitaciones de este informe:**
- Solo 3 tomas de 30 s, de una sola persona (el participante), en reposo y sentado.
- El conteo manual tiene un error propio de ±1 latido (±2 BPM).
- No se evaluó la exactitud con pulso alto (por ejemplo, después de actividad física), que es justamente donde actuaría el semáforo.

## 5. Decisiones que requieren al equipo

**No se implementó ninguna corrección.**

1. **P8:** ¿usar el promedio de los dos centrales y redondear en lugar de truncar? Es un cambio pequeño y cuantificado arriba.
2. **P3:** ¿hacer una prueba controlada para reproducir los BPM altos? Por ejemplo, el dedo apoyado a medias o con presión variable, con el protocolo guiado y anotando la condición física.
3. **"Señal inestable" y P1:** ¿se aceptan ~27 % de ventanas sin BPM, o se revisa el filtro o el montaje del sensor (presión, fijación del dedo)?
4. **Semáforo:** definir la línea base (cómo y cuánto tiempo), los umbrales y una regla para evitar parpadeos. Por ejemplo, exigir N paneles seguidos antes de cambiar de color e ignorar los primeros 15–20 s con el dedo.
5. **Diagnóstico:** ¿agregar la variación ADC de todas las ventanas a la línea DATOS? Es un cambio en el script del ESP32 que **no altera el algoritmo**.
6. **Puente:** ¿agregar la detección de un reinicio del ESP32 y el relanzamiento automático del programa?
7. **Exactitud con pulso alto:** ¿hacer una prueba de conteo después de actividad leve?

## Evidencias

- Paneles y marcas: `evidencias/2026-11-25_0033_dashboard_esp32.txt` (pruebas 29 y 30) y `evidencias/2026-11-25_0135_dashboard_esp32.txt` (prueba 31).
- Análisis: `evidencias/2026-11-25_0044_prueba29_analisis.md`, `..._0116_prueba30_analisis.md` y `..._0139_prueba31_analisis.md`.
- Registro: `HISTORIAL_PRUEBAS.md`, secciones 6 sexies y 6 septies.
