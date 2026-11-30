# Alertas con 4 LED físicos — EXPERIMENTAL (29-11-2026)

**Estado:** programado y probado **solo en el PC** (SIMULACIÓN). **Prueba física pendiente de autorización.** Umbrales **aprobados provisionalmente** como parámetros experimentales (29-11-2026); no son diagnósticos clínicos.

> El estado describe un **cambio observado del pulso** respecto de una referencia individual. **No es un diagnóstico de estrés** ni una medición clínica.

## 1. Archivos

| Archivo | Tipo | Qué es |
|---|---|---|
| `esp32-micropython/pruebas/prueba_alertas_leds_exp.py` | NUEVO (ESP32) | Copia de `prueba_dashboard_vivo.py` + evaluador de estado + 4 LED + comandos del PC |
| `dashboard/app_monitoreo_alertas_exp.py` | NUEVO (PC) | Copia de `app_monitoreo.py` que envía el modo al ESP32 y guarda los estados |
| `dashboard/app_monitoreo_alertas_exp.html` | NUEVO (PC) | Copia de `app_monitoreo.html` con la tarjeta "Estado del ESP32 · LED físicos" |
| `dashboard/pruebas_pc/prueba_alertas_leds_exp.py` | NUEVO (prueba) | Evaluador, series reales y firmware completo con hardware simulado |
| `dashboard/pruebas_pc/prueba_app_alertas_exp.py` | NUEVO (prueba) | Aplicación experimental de principio a fin en modo simulación |
| `dashboard/pruebas_pc/prueba_ui_alertas_exp.mjs` | NUEVO (prueba) | Interfaz en Chrome sin ventana (CDP): cuenta regresiva, cronómetro, sonidos, finalización |
| `dashboard/respaldo/2026-11-29_pre_heartbeat/` | Respaldo | Versión experimental anterior al heartbeat, con `SHA256.txt` |
| `dashboard/respaldo/2026-11-29_pre_alertas_leds/` | Respaldo | Copia de los archivos de referencia con `SHA256.txt` |

**Sin cambios** (verificado por hash): `main.py`, `prueba_dashboard_vivo.py`, `puente_serial_vivo.py`, `app_monitoreo.py/.html/.css`, `prueba_led_blanco_gpio22.py` y los demás programas validados. El puente validado `puente_serial_vivo.py` se **importa** sin modificarlo.

En el firmware experimental, las funciones `leer_pulso`, `calcular_bpm`, `reiniciar_latidos`, `buscar_sensor_temperatura`, `gestionar_temperatura` y `temperatura_reciente`, y todas las constantes del algoritmo, son **idénticas** al original (comparación del árbol sintáctico).

## 2. Arquitectura

```
Pulse Sensor + DS18B20 ─► ESP32: BPM cada 5 s (algoritmo P7 sin cambios)
                                 │
                                 ▼
                          Evaluador (solo paneles válidos) ─► LED del estado (solo en MONITOREO)
                                 │
                                 ▼
                          línea VIVO cada 1 s con md, es, mo, dv, ref ... ─USB─► PC: app_monitoreo_alertas_exp.py
                                 ▲                                                   │ guarda los estados en la sesión
                                 └──────────── "#M ESPERA" / "#M MONITOREO <ref>" ◄──┘ muestra el estado (no lo recalcula)
```

- **El ESP32 decide** el estado y enciende el LED. No depende de Internet ni del navegador.
- El PC **solo** indica el modo (y la referencia) y muestra o guarda lo que informa el ESP32. La futura ventana flotante deberá leer el mismo campo `es`.

## 3. Modos (PC → ESP32)

| Situación en la aplicación | Comando enviado | LED |
|---|---|---|
| Programa recién iniciado / preparación | (ninguno; el ESP32 arranca en ESPERA) | 4 apagados |
| Prueba inicial de 60 s | `#M ESPERA` | 4 apagados |
| Inicio del monitoreo continuo | `#M MONITOREO <ref>` | 1 encendido según el estado |
| Fin del monitoreo / cierre de la aplicación | `#M ESPERA` y luego Ctrl+C | 4 apagados |
| Interrupción (Ctrl+C) o error del programa | — | `finally`: 4 apagados |

- Los comandos viajan por el **mismo USB** (stdin de MicroPython). El ESP32 los lee **sin esperar** (`select.poll` con tiempo 0, máximo 32 caracteres por vuelta), así no atrasa el muestreo de 20 ms.
- El ESP32 confirma con `md` (modo), `ref` y los contadores `mc` (aceptados) y `mx` (rechazados).
- **Reconciliación:** si el ESP32 informa un modo distinto del esperado (reinicio, reconexión del USB, comando perdido), la aplicación lo reenvía como máximo cada 3 s y lo anota en la sesión.
- La **referencia** es el **BPM promedio de la prueba inicial apta** del participante (solo paneles válidos; ≥ 9/12). Sin referencia válida (40–150 BPM) no se puede iniciar el monitoreo.

## 3 bis. Heartbeat PC → ESP32 (protección frente al cierre inesperado del PC)

| Parámetro | Valor | Justificación |
|---|---|---|
| Mensaje | `#H` + salto de línea (3 bytes) | Mínimo; el ESP32 ya lee comandos sin esperar, como máximo 32 caracteres por vuelta |
| Intervalo (`LATIDO_S`) | **2 s** | 1,5 bytes/s frente a ~400 bytes/s de líneas VIVO: no compite con el USB ni con el muestreo de 20 ms |
| Tiempo límite (`HB_TIMEOUT_MS`) | **6 s** (3 heartbeats perdidos) | Tolera demoras de Windows o del USB sin falsos cortes (probado con huecos de 5,9 s); es más rápido que SIN_SEÑAL (10 s) |

- El heartbeat lo envía un **hilo propio** del PC (`hilo_latido`), separado de la lectura de las líneas VIVO.
- En el ESP32, `Evaluador.revisar_pc()` se ejecuta en cada vuelta del ciclo. **Solo en MONITOREO**, si pasan más de 6 s sin heartbeat ni comando MONITOREO: pasa a **ESPERA** con motivo **`SIN_PC`**, apaga los **4 LED** y suma 1 a `ht`.
- **No inventa mediciones ni toca el algoritmo P7.** El pulso y la temperatura se siguen midiendo e informando cada segundo, y los BPM válidos recientes se conservan.
- **Reconciliación:** cuando el PC vuelve, la aplicación ve `md=ESPERA` mientras espera MONITOREO y reenvía `#M MONITOREO <ref>`. El ESP32 reclasifica con lecturas reales y la sesión registra el paso a estado seguro y la reconciliación.
- Campos nuevos en VIVO: `hp` (ms desde el último heartbeat) y `ht` (pasos a estado seguro por falta del PC).
- **Cierre abrupto de la aplicación:** el ESP32 apaga los LED en 6–8 s. Al volver a abrir la aplicación, la sesión cortada aparece en el historial como **"interrumpida"** (respaldo parcial cada 30 s); la conexión nueva detiene el programa anterior con Ctrl+C (`finally`: LED apagados) y arranca en ESPERA.
- Si el PC **se suspende**, ocurre lo mismo (se observó en una simulación: al reanudarse, el ESP32 simulado ya había pasado a estado seguro).

## 3 ter. Interfaz experimental de la prueba

| Fase | Pantalla | Sonido | LED |
|---|---|---|---|
| **Preparación** (5 s) | Capa "PREPÁRATE" con cuenta 5 → 1 e indicaciones; botón Cancelar | Pitido corto cada segundo (600 Hz) | **Apagados** (el ESP32 sigue en ESPERA; MONITOREO se envía al terminar la cuenta) |
| **Inicio** | — | Pitido largo agudo (990 Hz) | El del estado |
| **Ejecución** | Barra fija "EN EJECUCIÓN" con **cronómetro** (avanza aunque no lleguen datos), estado del ESP32 y heartbeat; tarjeta con las 4 luces | Al cambiar de estado: NORMAL 1 corto, AVISO 2, ALERTA 3 agudos, SIN_SEÑAL 1 grave largo; pérdida de conexión: 2 graves | El del estado |
| **Finalización** | Capa "MONITOREO FINALIZADO" con la duración y la **confirmación del ESP32** (`md=ESPERA`, LED `0000`) | Pitido largo grave (440 Hz) | Apagados |

Los LED **nunca** señalan la cuenta regresiva ni las fases.

## 4. Estados

| Estado | LED | Condición |
|---|---|---|
| NORMAL | verde GPIO 18 | Mediana de 3 paneles válidos bajo el umbral de AVISO |
| AVISO | amarillo GPIO 19 | Aumento leve sostenido respecto de la referencia |
| ALERTA | rojo GPIO 21 | Aumento importante sostenido |
| SIN_SEÑAL | blanco GPIO 22 | 2 paneles seguidos sin BPM válido (10 s), o aún sin 3 paneles válidos |

Prioridad: **SIN_SEÑAL > ALERTA > AVISO > NORMAL**. Un error de medición **nunca** produce ALERTA: produce SIN_SEÑAL. Siempre hay **un solo LED** encendido; `aplicar_leds()` apaga primero los demás y después enciende el que corresponde.

## 5. Criterios experimentales propuestos

**Variable:** `d = (mediana de los últimos 3 BPM válidos − referencia) / referencia`. Se reevalúa con cada panel (cada 5 s).

| Parámetro | Valor | Motivo |
|---|---|---|
| `N_MEDIANA` | 3 (15 s) | Un panel alto aislado no cambia la mediana |
| `AVISO_ENTRA` / `AVISO_SALE` | +15 % / +10 % | Histéresis de 5 puntos |
| `ALERTA_ENTRA` / `ALERTA_SALE` | +30 % / +25 % | Histéresis de 5 puntos; desde ALERTA se baja a AVISO, no directo a NORMAL |
| `PERSISTENCIA` | 3 evaluaciones (15 s) | Un cambio de color exige 3 evaluaciones seguidas con el mismo objetivo |
| `INVALIDOS_SIN_SENAL` | 2 paneles (10 s) | 1 panel inválido mantiene el color 5 s; 2 seguidos dan SIN_SEÑAL |
| `SOLO_AUMENTO` | Sí | Una baja del pulso se informa en `dv`, pero no cambia el color |

**Ejemplo con referencia 72 BPM:**

| | Entra | Sale |
|---|---|---|
| AVISO | mediana ≥ 72 × 1,15 = **82,8 BPM** | mediana < 72 × 1,10 = **79,2 BPM** |
| ALERTA | mediana ≥ 72 × 1,30 = **93,6 BPM** | mediana < 72 × 1,25 = **90,0 BPM** (pasa a AVISO) |

Secuencia 72 → 84 BPM: la mediana supera 82,8 cuando 2 de los 3 últimos paneles son altos (≈ 10 s) y luego hacen falta 3 evaluaciones (≈ 15 s): **AVISO a los ~20–25 s**. En las pruebas en el PC: AVISO a 20–34 s y ALERTA a 20–30 s del aumento.

**Fundamento y comprobación con datos reales:** en las 6 series reales en reposo disponibles (25 al 29-11), los paneles individuales llegaron hasta **+21 %** sobre su propio promedio (por ejemplo, 86 BPM con promedio 71,1). Por eso **un panel aislado no puede** cambiar el color. Con la mediana de 3 y la persistencia, **ninguna** de las 6 series produjo AVISO ni ALERTA.

**Por qué no se usa la temperatura:** el DS18B20 mide temperatura de contacto, de respuesta lenta, y en las pruebas cambió por el apoyo de la sonda (19,8 → 28,2 °C al quedar en la mano). No hay base técnica en el proyecto para una regla. Se informa (`tc`, `tv`), pero **no** cambia el estado.

**Falla solo de la temperatura:** funcionamiento **degradado**: el estado sigue por el pulso, `tv = 0` y `est = FALLO` lo muestran. El LED blanco se reserva para cuando no se puede interpretar el pulso, que es la única base del estado.

**No se usan:** el índice 0–100 % de la simulación (no validado con sensores reales) ni la sudoración simulada.

### Limitaciones de la detección (deben explicarse en toda demostración)
- El estado se evalúa con **paneles de BPM cada 5 s**, no latido a latido.
- Una alerta fisiológica puede tardar **más de 20 s** en aparecer: la mediana necesita 2 paneles altos (~10 s) y luego 3 evaluaciones seguidas (~15 s). En simulación: 20–34 s.
- **Un aumento del pulso no demuestra estrés.**
- El **LED blanco** significa **señal inválida** (no se puede interpretar el pulso). **No es una alerta fisiológica.**

### Limitaciones de los criterios
- Los porcentajes son **supuestos de diseño**, no valores clínicos. Un aumento del pulso también ocurre por movimiento, ejercicio, café, hablar o cambiar de postura.
- Dependen mucho de la **referencia**: con la serie del 28-11 19:20 y una referencia de 68 (su primer panel) en vez de 84 (su promedio), la misma serie da AVISO y ALERTA. Una prueba inicial mal hecha produce alertas falsas.
- La referencia de la prueba inicial puede quedar antigua si el monitoreo empieza mucho después.
- Los datos de respaldo son de **una sola persona** y en reposo; no hay datos de situaciones de estrés.
- Al volver la señal (o al iniciar el monitoreo) se clasifica directamente con la mediana de 3 paneles válidos nuevos, sin la persistencia extra.

## 6. Pérdida y recuperación de la señal

- **Pérdida:** 1 panel sin BPM válido → se mantiene el color 5 s (`mo = INVALIDO_1`), sin usar el BPM anterior. 2 seguidos → **SIN_SEÑAL**, LED blanco, y se descartan los BPM previos.
- **La sesión sigue**: el cronómetro no se detiene, el BPM queda `null`, el hueco se ve en el historial y los cambios de estado se guardan en `estados`.
- **Recuperación:** se exigen **3 paneles válidos nuevos** (15 s); entonces se apaga el blanco y se pasa a NORMAL/AVISO/ALERTA según la mediana.
- **Corte del USB:** la aplicación marca la pérdida de conexión y **no cierra** la sesión. Si el ESP32 sigue alimentado (fuente externa), su evaluación local continúa. Si el USB era su única alimentación, se apaga y **los LED no indican nada**. Al reconectar, la aplicación vuelve a enviar el programa (arranca en ESPERA) y la reconciliación restablece MONITOREO con la misma referencia, sin inventar datos del intervalo perdido.

## 7. Línea VIVO: campos nuevos (no se eliminó ninguno)

| Campo | Significado |
|---|---|
| `md` | Modo: `ESPERA` o `MONITOREO` |
| `es` | `NORMAL` / `AVISO` / `ALERTA` / `SIN_SEÑAL`, o `null` en ESPERA |
| `mo` | Motivo: `ESPERA`, `PANELES`, `INVALIDO_1`, `SIN_PULSO`, `DESVIACION`, `PERSISTENCIA:<estado> k/3` |
| `dv` | Desviación de la mediana respecto de la referencia (%), o `null` |
| `ref` | BPM de referencia, o `null` |
| `ee` | Edad de la última evaluación (ms) |
| `bv` / `tv` | 1 si el último panel tiene BPM válido / si la temperatura es válida |
| `lb` | Estado de GPIO 22 (`leds` sigue siendo GPIO 18/19/21, mismo formato que antes) |
| `mc` / `mx` | Comandos del PC aceptados / rechazados |

**Costo:** la línea crece de ~231 a ~366 bytes (~301 a ~433 con panel), unos **12 ms más** de transmisión a 115 200 baudios. Hay que medir en la prueba física si se mantienen **≥ 240 muestras cada 5 s** y una **pausa máxima ≤ 74 ms** (criterios ya aceptados). Si no se cumplen, se propone acortar claves o enviar los campos de estado solo cuando cambian.

## 7 bis. VIVO compacto (30-11-2026, después de F0)

**Motivo:** en la prueba física F0 (29-11 23:23) el muestreo bajó a 238–240 muestras cada 5 s (mínimo 240) y la pausa máxima subió de 39 a 54–58 ms. Las líneas medían 416 bytes (510 con panel), frente a ~235/303 del firmware validado.

**Análisis:** los 13 campos nuevos sumaban ~147 bytes por línea, y los campos que solo cambian con el panel (`txt`, `cal`, `var`, `est`, `bpm`) se repetían cada segundo. Sin dedo, `txt` ("Sin lectura válida (variación …)") ocupaba 48 bytes por segundo. Con dos mediciones físicas, la pausa encaja con unos 20 ms más el tiempo de envío de la línea, lo que es compatible con que el envío por USB retrase el muestreo (**hipótesis**).

| Frecuencia de cambio | Campos |
|---|---|
| Cada segundo (viajan siempre) | `n t pn np pe tc te tok terr mu pa lat ul leds lb hp k` |
| Con cada panel (5 s) | `bpm txt cal var est bv dv ee` (+ `mu5 pa5 iv prob`, ya solo en el panel) |
| Solo cuando cambia el estado o el modo | `md es mo ref mc mx ht` |
| Derivable en el PC | `tv` (de `tc`) |

**Cambio (solo en los mensajes):** los campos de panel y de estado viajan **solo en las líneas completas**: el panel nuevo (cada 5 s), cualquier línea en que cambie el estado o el modo (comando, estado seguro) y las líneas anteriores al primer panel. `k` cuenta los cambios de estado. El PC completa las demás líneas con `dashboard/vivo_compacto_exp.py`:
- los campos del panel, solo si `np` coincide (mismo panel);
- los de estado, solo si `k` coincide (no se perdió un cambio);
- si `n` retrocede (reinicio), se descarta todo lo guardado;
- si no se puede completar, los campos quedan **ausentes**, no `null`, y se marca `cmp = -1` (la siguiente línea completa llega en ≤ 5 s). La conexión no se da por perdida.

Sin cambios: algoritmo P7, umbrales, muestreo de 20 ms, temperatura, heartbeat de 2 s y tiempo límite de 6 s, frecuencia de lectura de comandos, GPIO y lógica de los LED.

**Tamaño (mismo hardware simulado y mismas condiciones; bytes por 5 s):**

| Versión | ESPERA con dedo | ESPERA sin dedo (condición de F0) | MONITOREO con dedo |
|---|---|---|---|
| Validado | 1221 | 1515 | 1221 |
| Experimental anterior (F0) | 1954 | 2247 | 1996 |
| **Experimental compacto** | **1177** | **1261** | **1183** |

Línea compacta: ~183 bytes (antes 377–429); línea de panel: 455–543 bytes. En la condición de F0 se ahorran 986 bytes cada 5 s (−44 %), unos **86 ms menos de envío** cada 5 s a 115 200 baudios.

**Estimación (modelo lineal calibrado con las 2 mediciones físicas; HIPÓTESIS):** ~243 muestras cada 5 s, similar al validado (242–245 medido). El tamaño **no es la única causa posible**: la lectura de comandos en cada vuelta, el evaluador y `aplicar_leds()` también consumen tiempo. Ese efecto no está separado ni medido. Si F0 sigue bajo 240, el siguiente paso sería revisar los comandos con menos frecuencia (opción B), sin combinarla con esta.

## 7 ter. A2: primer panel (30-11-2026, después de la 2.ª F0)

**Resultado de la 2.ª F0 (30-11 00:14, sin dedo):** paneles 238, 243, 243, 243, 243, 242. Solo el primero quedó bajo 240.

**Causa:** en la versión compacta, `completa = panel_nuevo or panel is None` hacía que **todas** las líneas anteriores al primer panel viajaran completas (~402 bytes). La razón era que `est` (OK/FALLO) cambia con la temperatura antes del primer panel.

**Cambio A2 (solo en los mensajes):**
- Antes del primer panel solo van completas la **primera línea** (estado inicial identificable: `k = 1`, `np = 0`, BPM `null`, "Esperando el primer panel", CALCULANDO) y las líneas en que **cambia `est`**. Para eso `est` previo al panel entra en la firma de cambios, de modo que cada cambio incrementa `k` y sale en una línea completa.
- Completador: mientras `np = 0`, los campos del panel se completan **solo si también coincide `k`**. Si se perdió la línea del cambio de `est`, no se reutiliza el valor anterior (`cmp = -1`, campo ausente).
- Los campos aún no medidos siguen en `null` o pendientes ("Esperando el primer panel"): nunca se inventa una lectura.
- Si el ESP32 se reinicia, `n` retrocede y el completador descarta todo lo guardado.

Sin cambios: algoritmo P7, umbrales, muestreo de 20 ms, heartbeat de 2 s y tiempo límite de 6 s, revisión de comandos en cada vuelta, estados y GPIO de los LED. A3 y B **no** se aplicaron.

**Primeras 5 líneas (mismo hardware simulado, sin dedo como en F0):**

| Versión | Bytes por línea | Total |
|---|---|---|
| Compacto (2.ª F0) | 400, 402, 400, 402, 538 | 2142 |
| **Compacto + A2** | **400, 180, 178, 180, 538** | **1476** |

Se ahorran **666 bytes (−31 %)** en el primer panel, unos **58 ms menos de envío**. Desde el segundo panel no cambia nada (1261 bytes cada 5 s).

**Estimación (modelo lineal con 4 mediciones físicas; HIPÓTESIS):** primer panel ~242 muestras (2.ª F0 real: 238). El mismo modelo sobreestimó en 0,8 muestras los paneles compactos reales, así que el margen sobre 240 es **estrecho (~1–2 muestras)**. **Solo una prueba física puede confirmar las muestras reales.**

## 8. Pruebas en el PC (29-11-2026, sin ESP32 ni COM3)

**Cuarta ronda (A2, 30-11):** firmware **96/96** (83 anteriores + 13 de A2: estado inicial identificable, ≤ 2 líneas completas antes del primer panel, estado completado igual al interno con inicio con dedo, sin dedo y sin DS18B20 que aparece después, pérdida de la primera línea, pérdida de la línea del cambio de `est`, reinicio al inicio); aplicación **39/39**; interfaz **16/16**; ensayo de la ventana F0: APROBADA en criterios automáticos.

**Tercera ronda (VIVO compacto, 30-11):** firmware **83/83** (las 68 anteriores + 15 nuevas: en cada línea, el estado completado coincide con el estado interno real del firmware en el recorrido NORMAL→AVISO→ALERTA→SIN_SEÑAL→recuperación, con heartbeat y estado seguro y tras un reinicio; cada cambio de estado o modo sale en una línea completa; y el completador no usa datos viejos si se pierde una línea de panel o de cambio); aplicación **39/39** (+3: completado en pantalla, historial con un BPM por panel sin repeticiones); interfaz **16/16**; ensayo de la ventana F0 con un ESP32 falso compacto: 10/10 criterios. Las 120 comprobaciones anteriores siguen pasando.


**Segunda ronda (heartbeat e interfaz):** firmware **68/68** (las 50 anteriores + 18 de heartbeat, estado seguro, huecos de 5,9 s y reconexión); aplicación **36/36** (agrega PC sin heartbeat, reconciliación, cierre abrupto del proceso con recuperación de la sesión "interrumpida" y arranque en ESPERA); interfaz en Chrome **16/16** (cuenta regresiva con LED apagados, 5 pitidos + inicio, cronómetro, barra fija, luces, sonido de SIN_SEÑAL, finalización con confirmación del ESP32, 0 errores de consola). Total de la segunda ronda: **120/120**.

Errores reales encontrados y corregidos gracias a la prueba de interfaz: (1) la capa de preparación estaba después del `<script>` y su botón no existía al registrar el evento; (2) `datoActual()` no copiaba los campos nuevos, así que la tarjeta del ESP32 nunca mostraba el estado (este error venía de la primera ronda, cuando la interfaz no se había probado en un navegador).

**Primera ronda:**

| Prueba | Resultado |
|---|---|
| `prueba_alertas_leds_exp.py` (A) evaluador: NORMAL, AVISO, ALERTA, histéresis, persistencia, panel aislado, oscilación cerca del umbral, pérdida, recuperación, inválidos, baja del pulso, ESPERA/MONITOREO, 1 h simulada | ✅ |
| (B) 6 series reales en reposo | ✅ 0 AVISO / 0 ALERTA |
| (C) firmware completo con hardware simulado y el algoritmo de BPM real: ESPERA con LED apagados, NORMAL, AVISO, ALERTA, SIN_SEÑAL, recuperación, falla de temperatura, comando inválido, fin, Ctrl+C con el rojo encendido, 30 min seguidos; cada escritura de LED revisada | ✅ **50/50**; nunca dos LED encendidos |
| `prueba_app_alertas_exp.py`: aplicación completa en simulación (prueba inicial con LED apagados, los 4 estados, corte, reinicio del ESP32 y reconciliación, fin, historial) | ✅ **25/25** |

**No probado:** con el ESP32 real (lectura de comandos por stdin en raw REPL, pausa de muestreo, LED a la vista) ni la interfaz en un navegador real.

## 9. Riesgos

1. La lectura de stdin mientras corre el programa por raw REPL **no se ha comprobado en esta placa**. La primera prueba física debe confirmar `mc`, `md` y `hp`. Si no funcionara, el heartbeat haría pasar al ESP32 a estado seguro a los 6 s: la falla sería **segura** (LED apagados).
2. Mayor tamaño de la línea VIVO (punto 7).
3. Señal limítrofe de la persona (variación 1500–2100): puede haber períodos SIN_SEÑAL frecuentes.
4. ~~Si el programa del PC se cierra de golpe, el ESP32 sigue en MONITOREO con el último LED.~~ **Resuelto con el heartbeat**: estado seguro en 6–8 s.
6. Cerrar el puerto en Windows podría reiniciar el ESP32 (señales DTR/RTS); en ese caso los LED también se apagan. Se verificará en la prueba física.
7. La línea VIVO suma `hp` y `ht` (~20 bytes más).
5. Sin alimentación, los LED no indican nada.

## 10. Procedimiento de validación física (PREPARADO, NO EJECUTADO)

Requisitos: autorización explícita, "listo" antes de cada etapa, COM3 libre, montaje revisado (LED 18/19/21/22 con 330 Ω, sensores sin cambios) y el dedo sobre una mesa firme. Se usa la **aplicación experimental** (`python app_monitoreo_alertas_exp.py`), que muestra la preparación de 5 s, el cronómetro, los sonidos y la finalización. El registro técnico queda en `documentacion/evidencias/`.

| Etapa | Acción | Criterio de aprobación |
|---|---|---|
| F0 | Conectar el ESP32 desde la aplicación | `md=ESPERA`, LED `0000` a la vista, `hp` < 2,5 s (llegan los heartbeats), `mc=0`, `mx=0` |
| F1 | Prueba inicial de 60 s | LED apagados todo el tiempo; apta con ≥ 9/12; queda una referencia |
| F2 | Iniciar el monitoreo (cuenta de 5 s) | Durante la cuenta, LED apagados; después `md=MONITOREO`, `mc=1` y **solo el verde** a la vista |
| F3 | 3 min en reposo | Verde estable; **≥ 240 muestras cada 5 s** y **pausa máxima ≤ 74 ms** con la línea más larga |
| F4 | Retirar el dedo 30 s y volver a ponerlo | **Blanco** a los ~10 s; verde ~15 s después de volver; sesión abierta; BPM `null` sin dedo |
| F5 | Simular el cierre del PC: terminar la aplicación a la fuerza (Administrador de tareas) | LED apagados en ≤ 8 s, o reinicio del ESP32 al cerrarse el puerto (los dos son seguros; anotar cuál ocurre) |
| F6 | Abrir otra vez la aplicación y conectar | Arranca en ESPERA con `0000`; la sesión cortada figura como "interrumpida" |
| F7 | Monitoreo y luego "Finalizar" | Capa de finalización con la confirmación del ESP32: `ESPERA`, LED `0000` |
| F8 | Cerrar la aplicación con Ctrl+C | `FIN` con `leds 000` y `lb 0` |

**Amarillo y rojo:** no se fuerzan cambiando los umbrales. Si se decide probar el camino de esos LED, debe hacerse como **prueba técnica rotulada** (por ejemplo, con una referencia técnica más baja), con una autorización aparte, y no se presentará como un resultado fisiológico.
