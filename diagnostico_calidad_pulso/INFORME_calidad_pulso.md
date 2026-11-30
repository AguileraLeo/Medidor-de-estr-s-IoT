# Diagnóstico comparativo de la señal del Pulse Sensor — 30-11-2026

Solo análisis de software sobre registros físicos existentes. Sin COM3, sin ESP32, sin pruebas nuevas, sin cambios en
P7 (RANGO_MINIMO = 1500 y demás parámetros intactos), A2, `main.py` ni registros originales.
Script reproducible: `analizar_calidad_pulso.py` (verifica el SHA-256 de cada fuente antes de leerla).

## 1. Fuentes (todas REALES: `origen=esp32`, `modo REAL` o ventana física; ninguna con marcas de simulación)
| Segmento | Archivo (`documentacion/evidencias/`) | Formato | Firmware | Instrum. |
|---|---|---|---|---|
| REF 28-11 19:37 (antes de extender) | `2026-11-28_1937_sensores_simultaneos_sin_leds.txt` | texto | prueba_sensores_simultaneos_sin_leds | no |
| REF 29-11 01:14 (antes de extender) | `2026-11-29_0113_dashboard_vivo.txt` | VIVO | prueba_dashboard_vivo | no |
| EXT-1 / EXT-2 (tras soldar) | `2026-11-30_0326_…`, `…_0330_…_2.txt` | texto | prueba_sensores_simultaneos_sin_leds | no |
| F1 (paneles 5–16) | `2026-11-30_0342_app_monitoreo.txt` | VIVO | prueba_alertas_leds_exp (A2) | no |
| F2 (ESPERA previa / MONITOREO / posterior) | `2026-11-30_0352_app_monitoreo.txt` | VIVO | A2 | no |
| D1 A / B | `2026-11-30_054451_diag_rendimiento_REAL.txt` | VIVO | copia instrumentada | sí |
| D1-R2 validación / A / B | `2026-11-30_061137_diag_rendimiento_REAL.txt` | VIVO | copia instrumentada | sí |
| P-S1 #1 / #2 | `2026-11-30_062758_…`, `…_063106_…_2.txt` | texto | prueba_sensores_simultaneos_sin_leds | no |
| D1 cancelado | `2026-11-30_054353_diag_rendimiento_REAL.txt` | — | — | sin datos VIVO |

Hashes en `MANIFIESTO_fuentes_sha256.txt`. **Datos faltantes:** no hay ADC crudo (solo la variación por panel de 5 s);
en los registros VIVO, los paneles INESTABLE no muestran sus intervalos (P7 los borra al reiniciar); conteo manual
solo en F1, REF 28-11 y P-S1 #2; sin forma de onda, sin presión del dedo ni temperatura del dedo; F2 "posterior"
incluye un retiro del dedo hecho por el usuario.

## 2. Tabla comparativa (paneles de 5 s; fuente `tabla_comparativa.csv`)
| Segmento | Válidos | BPM prom (mín–máx) | Variación mín / mediana / máx | < 1500 | 1500–1799 | Inválidos con var ≥ 1500 | Mediana intervalo | Muestras | Pausa máx | Temp. |
|---|---|---|---|---|---|---|---|---|---|---|
| REF 28-11 | **12/12** | 76,2 (69–80) | 1924 / 2440 / 2700 | 0 | 0 | 0 | 765 ms | 246–247 | 57 | 30,6–32,6 |
| REF 29-11 | **12/12** | 71,1 (62–86) | 2296 / 2728 / 2892 | 0 | 0 | 0 | 836 | 242–245 | 39 | 25,4–27,4 |
| EXT-1 | 5/12 | 52,8 (50–55) | 1464 / 2342 / 3052 | 1 | 0 | 6 | 1091 | 245–247 | 66 | 25,8–27,9 |
| EXT-2 | 10/12 | 54,5 (50–61) | 1868 / 2064 / 2908 | 0 | 0 | 2 | 1073 | 246–247 | 63 | 27,2–30,1 |
| **F1** | **12/12** | 68,8 (66–74) | 1612 / 1906 / 2344 | 0 | 1 | 0 | 855 | 241–243 | 61 | 31,2–31,4 |
| F2 MONITOREO | 27/33 | 68,0 (58–85) | 1304 / 2008 / 22321 | 1 | 5 | 5 | 881 | 239–243 | 66 | 29,9–31,2 |
| D1 A | 0/12 | — | 944 / 1186 / 1564 | 11 | 1 | 1 | — | 240–243 | 68 | 26,8–27,4 |
| D1 B | 0/12 | — | 952 / 1316 / 3328 | 9 | 2 | 3 | — | 240–244 | 77 | 27,4–27,5 |
| D1-R2 validación | 6/19 | 86,7 (55–**140**) | 1336 / 3700 / **64067** | 2 | 1 | 11 | 874 | 240–243 | 64 | 21,5–21,6 |
| D1-R2 A | 10/12 | 59,5 (57–63) | 1608 / 1942 / 2208 | 0 | 2 | 2 | 998 | 241–242 | 69 | 21,4–21,5 |
| D1-R2 B | 7/12 | 58,7 (52–77) | 1772 / 2086 / 2540 | 0 | 1 | 5 | 1003 | 242–244 | 62 | 21,4 |
| P-S1 #1 | 0/12 | — | 964 / 1062 / 1600 | 11 | 1 | 1 | — | 245–247 | 64 | **19,9–20,1** |
| **P-S1 #2** | 9/12 | 56,8 (53–60) | 1276 / 1646 / 1976 | 2 | **7** | 1 | 1048 | 245–247 | 63 | 23,6–28,0 |

Gráficos (solo datos reales): `graficos/variacion_por_panel.svg`, `porcentaje_validos.svg`, `bpm_validos.svg`,
`intervalos_por_prueba.svg`, `pausas_validos_invalidos.svg`.

## 3. Estudio de señal débil
1. **Cerca del umbral:** P-S1 #2 tiene 7 de 12 paneles entre 1500 y 1799 y 2 entre 1276 y 1440. F1 tiene 1 en esa franja.
   Las referencias anteriores a la extensión tenían 0 (mínimo 1924).
2. **Amplitud suficiente pero inválido (INESTABLE o sin latidos):** 36 paneles en total. Los más frecuentes: D1-R2
   validación (11), EXT-1 (6), F2 MONITOREO (5) y D1-R2 B (5).
3. **Rachas inválidas:** D1 y P-S1 #1 tienen 12 de 12. Fuera de ellas, la racha máxima fue de 6 (D1-R2 validación) y de
   4 (EXT-1 y F2 MONITOREO, cuando el usuario retiró el dedo).
4. **Primeros segundos:** EXT-1 (0/3 al inicio, 56 % después) y D1-R2 validación mejoran con el tiempo. F1, F2 y P-S1 #2
   fueron válidos desde el inicio.
5. **Doble detección:** sí, con dos formas distintas (ver la sección 6, hipótesis F).
6. **Pausas de muestreo:** la media fue de 52,8 ms en los paneles válidos y 56,6 ms en los inválidos. Es una diferencia
   pequeña y no muestra una relación clara.
7. **ESPERA frente a MONITOREO:** no hay un patrón consistente. En D1-R2, A dio 10/12 y B 7/12, pero los 5 inválidos
   de B tenían amplitud de sobra (1868–2540) y eran INESTABLES. F2 MONITOREO dio 82 %.
8. **Pruebas instrumentadas frente a normales:** 34 % frente a 74 % de paneles válidos, pero la comparación está
   **confundida** por D1, donde no hubo contacto. Sin D1, D1-R2 A + B da 17/24 (71 %), un valor similar al de las
   pruebas normales.

## 4. F1 frente a P-S1 #2 (valores verificados en los registros)
| | F1 | P-S1 #2 |
|---|---|---|
| Válidos | 12/12 | 9/12 (paneles 7 y 8 con variación 1276 y 1440; panel 11 INESTABLE) |
| Variación | 1612–2344 (mediana 1906) | 1276–1976 (mediana 1646) |
| BPM | 66–74 (68,8) | 53–60 (56,8) |
| Mediana de intervalos | 855 ms | 1048 ms |
| Conteo manual | 35 × 2 = **70** frente a **69,0** (−1,4 %) | 31 × 2 = **62** frente a **58,0** (−6,5 %) |
| Pares partidos | 0 | 1 (panel 11: 362 + 731 = 1093) |
Con la nueva fijación, la amplitud quedó ~14 % más baja y más cerca del umbral, y el pulso de la persona fue más lento.
La diferencia de −6,5 % **no se explica** con los datos: un latido partido subiría el BPM, no lo bajaría, y no aparecen
intervalos largos. Un error de ±1 latido en el conteo manual equivale a ±2 BPM.

## 5. Interferencias, falsos contactos y rendimiento del ADC
- **Interferencia (E):** sin dedo o con mal contacto, la variación quedó en 944–1384 (D1, P-S1 #1) y en 936–1224
  (F2 posterior). Es estable y algo mayor que la de 16/17-11 (270–1000, con otros montajes). No hay registro crudo con el
  que buscar ruido periódico (50 Hz) ni medir el efecto de mover los cables.
- **Falso contacto (D):** los saltos enormes (6317–64067) coinciden con momentos de manipulación conocidos (los retiros
  de dedo de F2 a las 03:56:18–28) o con el comienzo de la validación de D1-R2. No hay caídas aisladas al nivel sin dedo
  dentro de tramos estables, salvo 2 paneles seguidos en P-S1 #2. Nada demuestra un falso contacto, pero tampoco se
  puede descartar.
- **ADC:** 239–247 muestras por panel en todas las pruebas. La validez no se relaciona con las muestras ni con la pausa.

## 6. Hipótesis (ordenadas por evidencia)
| Hipótesis | A favor | En contra | Falta | Confianza | Cómo comprobarla |
|---|---|---|---|---|---|
| **A. Presión o posición del dedo** | D1 y P-S1 #1 con variación de nivel «sin dedo»; en P-S1 #1 la temperatura era ambiente (20 °C, el DS18B20 tampoco tocaba la piel); P-S1 #2, tras recolocar, recuperó 9/12; la amplitud cambia entre sesiones (1646–2728) | — | presión y posición registradas; ADC crudo | **Alta** para D1 y P-S1 #1; media para la amplitud justa de P-S1 #2 | prueba guiada con la posición marcada y presión controlada; `prueba_pulso.py` (ADC crudo) con 2–3 presiones |
| **F. Doble detección de P7 ante una onda secundaria** | 6 pares partidos (latido = intervalo corto + resto) con la segunda detección a **362–368 ms**, justo después de la espera mínima de 350 ms; solo con pulso lento (~52–57 BPM); el 16-11 se documentó la onda dícrota contada a ~365 ms; P7 aceptó **140 y 138 BPM** (todos los intervalos a la mitad) en D1-R2 | con F1 (~70 BPM) no ocurre; con amplitud alta tampoco | forma de onda cruda | **Media** (patrón repetido y coherente, causa no demostrada) | registrar ADC crudo con pulso lento; observar si hay un segundo pico ~360 ms después del principal. **No** cambiar P7 sin esa evidencia |
| **B. Movimiento** | saltos de variación de 4 000–64 000 y rachas INESTABLES durante la colocación (D1-R2) y los retiros (F2) | en tramos quietos (F1, D1-R2 A) casi no hay inválidos | marcas de movimiento | **Media** | sesión con marcas «quieto / movimiento» en la ventana |
| **C. Tensión en los cables extendidos** | la amplitud tras la extensión (mediana 1646–2342) es menor que antes (2440–2728) | son días y montajes distintos; F1 (1906) y D1-R2 (~2000), tras la extensión, funcionan bien | estado mecánico real | **Baja** | revisión visual; fijar los cables a la mesa; repetir con y sin tensión |
| **D. Falso contacto en las soldaduras** | 2 paneles débiles seguidos en P-S1 #2 sin manipulación conocida | los saltos grandes coinciden con manipulación; muchos tramos estables tras la extensión | continuidad mientras se flexiona el cable | **Baja** (no descartada) | multímetro y ADC crudo mientras se flexiona cada soldadura |
| **E. Interferencia eléctrica** | el nivel sin dedo es algo mayor que el 16/17-11 | sin patrón periódico visible a nivel de panel | ADC crudo, espectro | **Baja** | ADC crudo sin dedo, con y sin LED/USB, cables separados |
| **G. Temporización o carga del firmware** | — | validez igual con o sin instrumentación cuando hay contacto; pausas iguales en válidos e inválidos | — | **Muy baja** | — |

## 7. Recomendaciones antes de F3 (bajo riesgo, en orden)
1. **Colocación reproducible:**
   - la yema centrada sobre la ventana del sensor, cubriéndola entera;
   - fijación **suave y estable** (velcro o elástico ancho, sin blanquear el dedo);
   - mano apoyada y dedo tibio;
   - una marca en la fijación para repetir siempre la misma posición.
2. **DS18B20:** asegurar el contacto con la piel. Una temperatura cercana a la ambiente sirve como alarma de mala colocación.
3. **Cables:**
   - alivio de tensión: fijarlos a la mesa o a la muñequera, para que el tirón no llegue a las soldaduras;
   - revisar el aislamiento (termorretráctil);
   - separar el cable de señal (S → GPIO34) de los de alimentación y de los LED.
4. **Procedimiento:** mantener VALIDANDO_PULSO (3/3) antes de cualquier fase y registrar la variación. El equipo podría
   evaluar un aviso de **margen** (por ejemplo, una mediana < 1800), sin cambiar P7. Es solo una propuesta.
5. **Investigar P7 (sin implementar):** hay evidencia **suficiente para investigar, no para cambiar**. El patrón de 360 ms
   con pulso lento y la aceptación de BPM duplicados piden primero un registro crudo del ADC (física, con autorización).
6. Ninguna de estas medidas exige tocar el firmware.

## 8. Limitaciones
Hay una sola persona y una sola noche, con un pulso que fue bajando (71–76 → ~55 BPM). No hay forma de onda cruda y la
variación es un resumen de 5 s. Los intervalos de los paneles INESTABLES no están en los registros VIVO. Hay pocos conteos
manuales. Algunos factores se confunden entre sí (hora, montaje, fijación, firmware). **Todas las causas de la sección 6
son hipótesis; ninguna está demostrada.**

## Anexo (30-11-2026, posterior al análisis) — intervención física del usuario
30/11/2026 — Ajuste manual de conexiones y fijación de cables realizado por el usuario. Impacto sobre calidad de señal
pendiente de comprobación. El usuario afirmó algunos cables sueltos y ajustó varias uniones del montaje. Todavía no se
ha realizado una nueva medición después de esta intervención. Los datos de este informe corresponden al montaje
anterior; no se atribuye ninguna mejora a este ajuste. Detalle: `NOTA_intervencion_usuario_2026-11-30.md`.
