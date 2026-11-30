# Bitácora de evolución y estado del Medidor de Estrés IoT

**Fecha de revisión:** 30 de noviembre de 2026, referencia horaria America/Santiago.  
**Último trabajo documentado:** 29 de noviembre de 2026.  
**Versión del repositorio revisada:** `3bf308b`.  
**Propósito:** permitir que otro integrante entienda qué se construyó, en qué fase está, qué decisiones se tomaron y qué problemas siguen pendientes.

Esta es una reconstrucción retrospectiva basada en el código, la documentación, los registros técnicos y Git. Los resultados históricos se atribuyen a esas fuentes; durante esta revisión no se conectó el ESP32 ni se repitieron pruebas físicas o simuladas. No se asignan responsables individuales porque los antecedentes revisados no permiten atribuir cada decisión con certeza.

## 1. Diagnóstico del estado actual

**El proyecto está en la fase de integración y validación de un prototipo físico de monitoreo fisiológico.** Ya existen adquisición de pulso y temperatura, comunicación USB y una aplicación local con participantes e historial. El siguiente hito es validar físicamente la prueba inicial corregida y una sesión prolongada de monitoreo.

Esta clasificación de fase es una conclusión de la revisión, no una numeración oficial del proyecto. Las carpetas de documentación 01–14 organizan temas y etapas; su existencia no significa que las catorce estén terminadas.

Actualmente, el nombre “Medidor de Estrés IoT” expresa el objetivo del proyecto. La versión física mide **frecuencia cardíaca y temperatura de contacto**; todavía no calcula un estado de estrés respecto del reposo personal ni implementa las alertas finales. El índice de estrés, Wi-Fi, MQTT y Node-RED pertenecen a la simulación anterior.

| Área | Qué existe al cierre de la revisión | Nivel de avance comprobable |
|---|---|---|
| Simulación inicial | Wokwi, Arduino C++, señales simuladas, índice ponderado, histéresis y comunicación MQTT | Lógica y escenarios documentados como probados; recepción en vivo Wokwi → HiveMQ → Node-RED pendiente en la documentación original |
| Hardware físico | ESP32, Pulse Sensor en GPIO 34, DS18B20 en GPIO 27 y LED verde/amarillo/rojo en GPIO 18/19/21 | Montados y probados; falta documentar por completo las posiciones actuales en la protoboard |
| Pulso | Detección de latidos, filtros y BPM cada 5 s | Pruebas físicas satisfactorias con dedo en reposo; señal sensible al contacto y al movimiento |
| Temperatura | DS18B20 con conversión sin bloquear el pulso | Pruebas físicas satisfactorias; mide contacto, no temperatura corporal central |
| Dashboard en vivo | Recepción y visualización de datos reales cada segundo | Validación física de la cadena completa en una prueba corta del 29-11 |
| Aplicación de monitoreo | Perfiles, prueba inicial de 60 s, monitoreo continuo, historial y recuperación de archivos parciales | Funciones probadas en simulación; conexión física comprobada, pero prueba inicial corregida y monitoreo largo pendientes |
| Conductancia/sudoración | Ensayos con HW-103 y GPIO 33 | Sin medición válida: ADC saturado; tarjeta de sudoración del dashboard es una demostración simulada |
| Alertas finales | Diseño de estados verde, amarillo, rojo y blanco | Línea base y umbrales pendientes; sin LED blanco ni semáforo flotante implementados |
| Autonomía | Medición ejecutada desde el PC | `main.py` solo es una prueba de arranque; depende de Windows y USB |

Fuentes: [README principal](README.md), [arquitectura](documentacion/13-arquitectura/README.md), [aplicación](documentacion/09-aplicacion-monitoreo/README.md), [alertas](documentacion/10-sistema-alertas/README.md) y [pendientes](documentacion/14-limitaciones-y-pendientes/README.md).

## 2. Qué es hoy y cómo funciona

El sistema físico vigente utiliza esta cadena:

```text
Pulse Sensor, GPIO 34 ─┐
                      ├─ ESP32 con MicroPython ─ USB serie ─ PC con Python ─ navegador
DS18B20, GPIO 27 ──────┘                                     │
                                                           └─ perfiles y sesiones JSON locales
```

El programa de medición vigente es [prueba_dashboard_vivo.py](esp32-micropython/pruebas/prueba_dashboard_vivo.py). El PC lo ejecuta mediante el modo raw REPL de MicroPython, reutilizando [puente_serial_vivo.py](dashboard/puente_serial_vivo.py). La aplicación principal es [app_monitoreo.py](dashboard/app_monitoreo.py), con su HTML y CSS, y atiende en `http://127.0.0.1:8765/`.

| Frecuencia o parámetro | Comportamiento del código vigente |
|---|---|
| Muestreo de pulso | Objetivo de una lectura cada 20 ms, aproximadamente 50 Hz |
| Cálculo de BPM | Un panel nuevo cada 5 s |
| Medición de temperatura | Una conversión cada 2 s; se lee después de 750 ms sin detener el muestreo de pulso durante esa espera |
| Envío al PC | Una línea `VIVO:{json}` por segundo; puede repetir la última temperatura o el BPM aún vigente |
| Calidad de pulso | Umbral 400, variación mínima 1500, al menos 4 intervalos válidos, tolerancia de regularidad ±25 %, máximo 1 irregular y al menos 3 intervalos nuevos por panel |
| Vigencia | Temperatura de hasta 6 s en el ESP32; panel de BPM de hasta 6,5 s en la aplicación |
| Falta de datos | Más de 3 s sin líneas se trata como pérdida de comunicación |
| LED durante el monitoreo vigente | Siempre apagados: `000` |

Enviar temperatura cada segundo **no significa realizar una nueva conversión cada segundo**. Esta distinción resuelve la diferencia de redacción entre algunos resúmenes y las constantes del código.

La prueba inicial comprueba calidad de señal: exige al menos 9/12 paneles con BPM válido, temperatura válida en al menos el 90 % de las líneas esperadas y recepción de al menos el 90 % de las líneas. Antes de habilitar el inicio requiere dos paneles válidos consecutivos y recientes. El conteo manual es informativo. **Esta verificación no equivale a una calibración de estrés ni a una línea base personal ya implementada.**

Los perfiles y sesiones se guardan en [registros_participantes/](registros_participantes/LEEME.md). El servidor escribe JSON de forma atómica y respalda la sesión activa cada 30 s. Ante datos inválidos conserva `null` y la causa, sin completar huecos con mediciones inventadas. La aplicación separa las carpetas de datos reales y simulados.

Fuentes: código vigente y [documentación de la aplicación](documentacion/09-aplicacion-monitoreo/README.md).

## 3. Bitácora cronológica de cambios

### Octubre de 2026 — Diseño y simulación

**Trabajo realizado.** Se construyó una simulación en Wokwi con ESP32 y Arduino C++. Pulso, SpO₂, HRV y GSR se representaron mediante señales simuladas; también se incluyeron modelos de temperatura y movimiento. Se planteó un índice orientativo de 0–100 % con pesos GSR 0,35, frecuencia cardíaca 0,25, HRV 0,25 y temperatura 0,15, respecto de una línea base.

**Decisiones.** El control local y la red se separaron para que la alerta no esperara a Internet. Se utilizó suavizado EMA e histéresis: entrar en alerta sobre 75 % y salir bajo 65 %. La supervisión se diseñó con Wi-Fi → MQTT → Node-RED.

**Resultado y límites.** El 08-10 se documentaron nueve escenarios satisfactorios en Wokwi. También se informaron pruebas de la lógica en PC y de Node-RED con un broker local. La recepción en vivo desde HiveMQ quedó pendiente. El flujo `node-red/flows.json` disponible es una reconstrucción; los archivos originales de pruebas automáticas no están en esta copia.

Fuentes: [simulación](documentacion/02-diseno-y-simulacion/README.md), [README de Wokwi](wokwi/README.md) y [lógica del índice](wokwi/stress_logic.h).

### 09-11-2026 — Identificación del hardware y primer plan físico

**Trabajo realizado.** Se identificó una placa ESP32-D0WD-V3, flash de 4 MB, conversor CP2102 y puerto COM3 en el equipo de desarrollo. Se registraron materiales, fotografías y un plan para trasladar la lógica simulada a una placa real con LED.

**Problema y solución.** La entrada automática en modo de grabación falló con `Wrong boot mode detected (0x13)`. Se recurrió a BOOT/RST para entrar manualmente en modo descarga.

**Estado de esa fecha.** El plan era Arduino C++, escenarios simulados y LED verde/rojo/azul en GPIO 26/25/33. La bitácora de ese día deja explícito que aún no se había compilado, cargado ni probado un programa propio. Es un antecedente histórico, no la configuración vigente.

Fuente: [bitácora del plan Arduino](hardware/bitacora_2026-11-09_plan_arduino.md).

### 12-11-2026 — Cambio de rumbo a sensores reales y MicroPython

**Decisión central.** Se reemplazó el plan físico anterior por MicroPython, Pulse Sensor y DS18B20 reales, más LED verde/amarillo/rojo. El avance se organizó mediante pruebas separadas de componentes e integración gradual.

**Consecuencia.** La implementación física evolucionó hacia USB serie y una aplicación local. No heredó automáticamente el índice, MQTT ni el conjunto completo de sensores de Wokwi. No está documentado el motivo concreto de cada elección de lenguaje o sensor; sí consta el cambio de plan.

Fuente: [origen y cambio de objetivos](documentacion/01-origen-y-objetivos/README.md).

### 16-11-2026 — MicroPython y primeras mediciones de pulso

**Trabajo realizado.** Se grabó MicroPython v1.29.0, se verificó la escritura y se probó `main.py`. Se conectó el Pulse Sensor a GPIO 34 y se desarrollaron las primeras pruebas analógicas y de BPM.

**Problemas y correcciones.** Fue necesario mantener BOOT durante toda la grabación. En el pulso, `UMBRAL = 150` contaba una segunda elevación de la señal, atribuida a la onda dícrota, y aparecieron 128 BPM falsos. Se elevó el umbral a 400 y se exigió `RANGO_MINIMO = 1500` para rechazar ruido sin dedo.

**Resultado.** Se obtuvieron comparaciones favorables frente al conteo manual, por ejemplo 67–75 BPM frente a 68. Ya se observó que la amplitud con dedo podía quedar cerca de 1500: el límite de detección era justo y seguiría siendo un problema.

Fuentes: [montaje](documentacion/03-montaje-fisico/README.md), [pulso](documentacion/04-sensor-pulso/README.md) e [historial detallado, pruebas 2–6](documentacion/11-pruebas-y-resultados/historial-detallado-09-al-27-nov.md).

### 17-11-2026 — Temperatura, integración y filtro de regularidad

**Trabajo realizado.** Se verificó el DS18B20 en GPIO 27 con resistencia pull-up de 2,2 kΩ, sustituyendo la propuesta de GPIO 4 y 4,7 kΩ. La temperatura respondió al calentamiento con la mano. Se integró con el pulso mediante temporización sin bloquear durante la conversión de 750 ms.

**Problemas y decisiones.** El movimiento produjo BPM falsos de 98 y 110. Se añadió un filtro que exige suficientes intervalos y regularidad respecto de la mediana. Una prueba de integración dio 12/12 paneles y 63,8 BPM frente a 64 manuales, antes de ese filtro.

**Resultado parcial.** El filtro redujo artefactos, pero después aceptó 129 BPM falsos de ruido regular y hubo ensayos sin lecturas válidas. También se observó una oscilación anormal de unos 3 s que desapareció al repetir sin cambiar el código. Su causa no quedó demostrada. No corresponde afirmar que el filtro resolvió todos los falsos positivos.

Fuentes: [temperatura](documentacion/05-sensor-temperatura/README.md), [pulso](documentacion/04-sensor-pulso/README.md) e [historial, pruebas 7–17](documentacion/11-pruebas-y-resultados/historial-detallado-09-al-27-nov.md).

### 19-11-2026 — Estabilización del montaje y mejora del procedimiento

**Trabajo realizado.** Se comparó el sensor sobre un cojín y sobre una mesa firme. En la mesa el ruido sin dedo regresó a valores normales. Se repitieron comparaciones manuales y pruebas de integración y retiro del dedo.

**Decisiones.** Se adoptaron mesa firme, mano quieta, ventana visual de cuenta regresiva y pitidos para sincronizar el conteo. Se eligieron GPIO 18/19/21 para los LED porque facilitaban el cableado en la fila opuesta a los sensores, con GND próximo.

**Resultados.** Las pruebas 22 y 24 dieron diferencias de −3,3 % y −1,5 %. La prueba 25 no dio BPM falsos durante la fase estable sin dedo, pero mostró un BPM de transición calculado con latidos previos. Esto originó la corrección P7. La hipótesis de interferencia de 50 Hz para la oscilación lenta siguió sin confirmarse.

Fuentes: [historial, pruebas 18–25](documentacion/11-pruebas-y-resultados/historial-detallado-09-al-27-nov.md) y [elección de LED](documentacion/07-leds/README.md).

### 25-11-2026 — Dashboard con datos reales y análisis de exactitud

**Trabajo realizado.** Se incorporaron `puente_serial.py`, `index_esp32.html` y `prueba_integracion_dashboard.py`. El ESP32 enviaba `DATOS:{json}` cada 5 s. Se añadieron instrucciones de prueba y marcas de tiempo en pantalla, evitando depender del chat para coordinar al participante.

**Decisiones técnicas.** Se aplicó P7: exigir al menos tres intervalos nuevos por panel para evitar reutilizar latidos antiguos al retirar el dedo. Se mantuvo el umbral de amplitud de 1500; los rangos con dedo débil y sin dedo se solapaban, por lo que bajarlo podía aceptar ruido. La corrección de mediana P8 se exploró en una copia experimental, sin adoptarla en el flujo vigente.

**Resultados.** La prueba 26 verificó comunicación, pero no pulso por falta de detección de dedo. La prueba guiada 28 consiguió lecturas con dedo y cero falsos en la fase sin dedo; permaneció un BPM residual de transición. Las pruebas 29–31 cumplieron el criterio del proyecto de diferencia de hasta 5 BPM frente al conteo manual: diferencia media −2,94 BPM y 11/15 ventanas válidas.

**Incidente.** Desconectar y reconectar USB reinició el ESP32. Arrancó el `main.py` de prueba y la medición dejó de ejecutarse; hubo que reiniciar el puente manualmente. El dashboard mostró ausencia de datos.

Fuentes: [informe 29–31](documentacion/11-pruebas-y-resultados/informe-pruebas-29-31.md), [registro de pruebas 29–30](documentacion/evidencias/2026-11-25_0033_dashboard_esp32.txt) y [registro de prueba 31](documentacion/evidencias/2026-11-25_0135_dashboard_esp32.txt).

### 26 y 27-11-2026 — Conductancia: ensayos fallidos y diagnóstico abierto

**Trabajo realizado.** Se ensayó el HW-103 con resistencias de 100 kΩ y 10 kΩ. En ambos casos GPIO 33 entregó 65535 de forma constante. El 27-11 se retiró el módulo y se probó un divisor 10 kΩ/10 kΩ: también saturó, en lugar de representar el punto medio esperado de aproximadamente 1,65 V.

**Decisión y conclusión.** No atribuir la falla al HW-103 sin más comprobaciones. El problema también puede estar en cableado, tierra, protoboard o pin. Se propuso comprobar voltajes y continuidad con multímetro. No hubo medición válida de conductancia ni pruebas con electrodos en el cuerpo.

Fuentes: [conductancia](documentacion/06-conductancia/README.md), [HW-103 con 100 kΩ](documentacion/evidencias/2026-11-26_1753_hw103_100K.txt), [con 10 kΩ](documentacion/evidencias/2026-11-26_1824_hw103_10K.txt) y [divisor sin HW-103](documentacion/evidencias/2026-11-27_1245_divisor_10K_10K_gpio33.txt).

### 28-11-2026 — Reorganización física, LED y preparación del dashboard en vivo

**Trabajo realizado.** Se reorganizó el ESP32 entre dos protoboards y se volvieron a probar sensores. Se montaron LED en GPIO 18/19/21 con resistencias de 330 Ω y se verificaron individualmente y en conjunto. La prueba del amarillo se repitió con aviso sonoro para confirmar los cinco parpadeos.

**Resultados de integración.** Un primer ensayo de sensores y LED tuvo 0/12 BPM. La repetición de las 19:29 dio 12/12 y estado verde en el registro; la confirmación visual del verde quedó pendiente. El ensayo de sensores sin LED de las 19:37 dio 12/12 BPM y 31 lecturas de temperatura sin errores.

**Prueba de ubicación.** Tres intentos en la muñeca dieron 0/12 cada uno. El control con dedo volvió a dar 12/12. Se mantuvo el dedo como ubicación comprobada y la muñeca quedó pendiente de otro montaje o sujeción.

**Cambios de software.** Se incorporó `ventana_prueba.py`, con ejecución raw REPL y parada mediante Ctrl+C sin reiniciar, para observar el apagado del programa. Se preparó el dashboard en vivo con JSON cada segundo y verificación de lo mostrado en pantalla. Se añadió una tarjeta de sudoración explícitamente simulada, sin conexión con los datos reales o LED.

Fuentes: [pruebas del 28-11](documentacion/11-pruebas-y-resultados/README.md), [LED e integración](documentacion/evidencias/2026-11-28_1929_integracion_sensores_leds_2.txt) y [sensores sin LED](documentacion/evidencias/2026-11-28_1937_sensores_simultaneos_sin_leds.txt).

### 29-11-2026 — Dashboard validado y aplicación de monitoreo en desarrollo

**01:14, prueba física del dashboard.** La cadena ESP32 → puente → navegador recibió 61/61 líneas, produjo 12/12 BPM válidos y registró 61/61 coincidencias con la pantalla. Hubo 31 conversiones de temperatura correctas y cero errores; la diferencia frente al conteo manual fue −2,2 BPM (−3,0 %). Esta prueba corresponde al dashboard en vivo, no al flujo completo de perfiles y sesiones.

**Aplicación nueva.** Se desarrollaron perfiles, prueba inicial de 60 s, monitoreo continuo, gráficos e historial. Se eligieron JSON locales administrados por Python, escritura atómica, respaldo parcial cada 30 s y recuperación de sesiones interrumpidas. La documentación informa 44/44 comprobaciones de API y un recorrido de interfaz en simulación satisfactorios; no se repitieron durante esta revisión.

**12:55, prueba inicial física fallida.** Se obtuvieron 0/12 BPM por amplitud débil, con variaciones de 676–1032. Se incorporó la verificación previa de dos paneles válidos y la sincronización del inicio con los paneles del ESP32.

**13:27 y 13:28, cancelaciones antes de medir.** Un solo panel de amplitud 1404 o 1460 cancelaba la preparación. Se corrigió la aplicación para avisar “ESTABILIZA EL DEDO”, continuar y registrar los paneles inválidos como `null`. Se mantuvieron los umbrales del ESP32. El resultado separa problemas de señal, comunicación, secuencia y tiempo.

**13:45, validación simulada de la corrección.** Se documentaron seis escenarios satisfactorios: 12, 11, 10 y 8 paneles válidos, corte de comunicación y error de secuencia. La corrección aún no tiene una prueba física completada documentada.

**Publicación.** Se incorporaron al repositorio código, respaldos, registros anonimizados, guías y documentación. Los diez commits de la rama revisada se concentran entre las 21:34:51 y las 21:34:52 del 29-11, con zona `-03:00`. Su fecha representa la incorporación al repositorio, no el momento de desarrollo de cada función.

Fuentes: [prueba del dashboard](documentacion/evidencias/2026-11-29_0113_dashboard_vivo.txt), [registro de la aplicación y prueba inicial](documentacion/evidencias/2026-11-29_0205_app_monitoreo.txt), [intentos posteriores](documentacion/evidencias/2026-11-29_1321_app_monitoreo.txt), [seis escenarios simulados](documentacion/evidencias/2026-11-29_1345_tolerancia_movimiento_simulacion.txt), [documentación de la aplicación](dashboard/LEEME_APP_MONITOREO.md) y `git log`.

## 4. Decisiones que explican la versión actual

| Decisión | Razón o contexto documentado | Consecuencia actual |
|---|---|---|
| Pasar de Arduino/simulación a MicroPython/sensores reales | Cambio de plan del 12-11; no consta una justificación comparativa de tecnologías | Conviven dos implementaciones con alcances distintos |
| Mantener originales, pruebas y copias experimentales | Se conservaron antecedentes y respaldos antes de cambios | Hay que elegir el programa por su función y vigencia; el nombre `main.py` no identifica el medidor final |
| DS18B20 en GPIO 27 y pull-up de 2,2 kΩ | Configuración utilizada y comprobada durante el montaje | Las instrucciones antiguas de GPIO 4 no corresponden al montaje vigente |
| LED en GPIO 18/19/21 con 330 Ω | Mejor disposición del cableado; resistencias del montaje del 28-11 | El programa antiguo de LED que ocupa GPIO 27 entra en conflicto con temperatura |
| Mantener `RANGO_MINIMO = 1500` | Solapamiento de amplitudes con dedo débil y sin dedo | Se rechazan algunas ventanas reales; bajar el umbral no es una corrección demostrada |
| Añadir P7 y conservar P8 solo como experimento | P7 atiende latidos antiguos; P8 modifica el cálculo de mediana y requiere evaluación | P7 está vigente con un caso residual; P8 no está adoptado |
| Cambiar de `DATOS` cada 5 s a `VIVO` cada 1 s | Mejorar seguimiento y reducir pausas de envío con claves compactas | El BPM sigue calculándose cada 5 s; no hay cinco mediciones nuevas por panel |
| Usar raw REPL con pyserial y detener con Ctrl+C | Evitar reinicios al finalizar y comprobar el bloque de apagado | Mejora el control de las pruebas; no equivale a recuperación automática ante cortes de alimentación |
| Guardar datos en JSON desde Python | Historial persistente sin depender del almacenamiento del navegador | Perfiles y sesiones locales; recuperación de parciales probada en simulación |
| Tolerar un panel fisiológico inválido | Cancelaciones físicas del 29-11 por una sola caída de amplitud | La prueba sigue con `null`; se conserva el criterio final de calidad |
| Posponer alertas personales | Faltan línea base, criterios y validación de señal | El semáforo real del dashboard queda gris y la aplicación mantiene LED apagados |

Fuentes: [pulso](documentacion/04-sensor-pulso/README.md), [LED](documentacion/07-leds/README.md), [comunicación](documentacion/08-dashboard-y-comunicacion/README.md), [aplicación](documentacion/09-aplicacion-monitoreo/README.md) e [informe de exactitud](documentacion/11-pruebas-y-resultados/informe-pruebas-29-31.md).

## 5. Problemas, soluciones y estado de cierre

“Mitigado” indica que hubo una mejora o una forma de operar, pero no una solución definitiva demostrada.

| Problema observado | Diagnóstico o grado de certeza | Solución o acción aplicada | Estado al 30-11 |
|---|---|---|---|
| Error `0x13` y grabación interrumpida | Entrada o permanencia en modo descarga insuficiente en los ensayos | BOOT/RST manual y mantener BOOT durante la escritura | Resuelto para las grabaciones documentadas |
| Dificultad para entrar a raw REPL después de una prueba | Reinicio y arranque del programa inicial | Comprobación previa con mpremote; posteriormente ejecución y parada controladas con pyserial | Mitigado |
| BPM duplicados por onda dícrota | Observado con umbral 150 | Subir a 400 | Corrección validada en pruebas posteriores |
| BPM sin dedo | Ruido confundido con pulso | Variación mínima de 1500 | Mejorado; no garantiza rechazo de todo ruido |
| BPM falsos por movimiento | Artefactos en pruebas físicas | Filtro de intervalos y regularidad | Mitigado; permanece P3 |
| P3: ruido regular aceptado como 129 BPM | Falso positivo documentado; el filtro de regularidad no basta | Sin corrección definitiva | Abierto |
| Oscilación anormal de unos 3 s | Causa sin confirmar; se plantearon contacto, presión, alimentación e interferencia | Mesa firme y repetición de pruebas | No volvió a observarse en las pruebas descritas; causa abierta |
| Ruido alto sobre un cojín | Diferencia observada al cambiar de superficie | Mesa firme | Mitigación comprobada |
| P1: ventanas con dedo bajo amplitud 1500 | Amplitudes válidas e inválidas próximas; contacto sensible | Mantener el umbral y mejorar posición/estabilidad | Abierto |
| P4: demora al recuperar BPM | Hasta 25 s sin BPM al recolocar el dedo | Sin solución definitiva documentada | Abierto |
| P7: BPM antiguo al retirar el dedo | Intervalos anteriores aún presentes | Exigir al menos tres intervalos nuevos por panel | Parcial: la prueba 28 aún mostró un panel de transición |
| P8: tendencia del BPM a quedar bajo | Cálculo usa central superior con cantidad par y división entera; contribución al sesgo evaluada por recálculo | Copia experimental con mediana alternativa | No adoptada; no confundir el recálculo con una prueba física nueva |
| Conteo manual desincronizado | Procedimiento inicial sin referencias suficientemente claras; no explica con certeza todas las diferencias | Ventana visual, pitidos y marcas de tiempo | Mejorado |
| Pausas de muestreo asociadas a salida serie | Se observaron pausas de 57–74 ms en versiones previas; el envío se planteó como causa | JSON compacto `VIVO` | Mejorado: máximo de 39 ms en la prueba del 29-11 |
| Reinicio al desconectar USB | Se deja de ejecutar el programa de medición y arranca `main.py` | Reiniciar el puente manualmente | Abierto: sin arranque autónomo del medidor ni recuperación automática validada |
| GPIO 33 saturado con HW-103 y también sin él | Saturación comprobada; componente o conexión causante no identificado | Diagnóstico con multímetro propuesto | Abierto |
| Sin BPM en muñeca | Tres ensayos fallidos, con control de dedo satisfactorio | Usar el dedo como montaje comprobado | Muñeca pendiente |
| Prueba inicial 0/12 | Señal débil en el ensayo de 12:55 | Dos paneles válidos antes de habilitar el inicio | Cambio implementado; no resuelve por sí solo la amplitud del sensor |
| Prueba cancelada por un panel débil | Lógica demasiado estricta durante preparación | Continuar con aviso y datos ausentes; separar errores de señal y comunicación | Simulación 6/6; validación física final pendiente |

Fuentes: [registro de errores y soluciones](documentacion/12-errores-y-soluciones/README.md), [pendientes P1–P8](documentacion/14-limitaciones-y-pendientes/README.md) y registros enlazados en la cronología. También se conservan P2, presentación de “OK” mientras calcula en programas anteriores, y P5, falta de impresión de intervalos en `prueba_bpm.py`, como pendientes de diagnóstico/documentación de esas versiones.

## 6. Qué respaldan realmente las pruebas

| Evidencia | Resultado documentado | Alcance de la conclusión |
|---|---|---|
| Pruebas 29–31 del 25-11 | Diferencias −2,75, −3,33 y −2,75 BPM; promedio −2,94 BPM; 11/15 ventanas válidas | Buen acuerdo frente al conteo manual en tres tomas cortas; disponibilidad de datos incompleta |
| Sensores sin LED, 28-11 19:37 | 12/12 BPM; 31 lecturas de temperatura sin errores; −2,8 BPM frente al conteo | Integración física de sensores comprobada durante aproximadamente un minuto |
| LED individuales y secuencia conjunta | Encendido y apagado confirmados | Cableado y control de los tres LED comprobados |
| Sensores + LED, 28-11 19:29 | 12/12 paneles verdes en el registro | No valida amarillo/rojo con datos reales ni la alerta por reposo personal; confirmación visual del verde pendiente |
| Dashboard en vivo, 29-11 01:14 | 61/61 líneas y coincidencias de pantalla; 12/12 BPM | Cadena de datos y presentación comprobada en esa prueba corta |
| Aplicación, pruebas de API e interfaz | 44/44 comprobaciones informadas y recuperación tras cierre brusco | Evidencia de software en simulación, no validación física de sesiones largas |
| Tolerancia, 29-11 13:45 | Seis escenarios simulados satisfactorios | La lógica maneja los escenarios registrados; falta repetir con ESP32 real |

Las pruebas de exactitud corresponden a una persona en reposo y utilizan conteo manual, que también tiene error. No constituyen validación clínica, no prueban medición de estrés y no demuestran funcionamiento en movimiento o uso cotidiano prolongado. No se verificó la exactitud térmica frente a un termómetro de referencia.

Fuentes: [informe comparativo](documentacion/11-pruebas-y-resultados/informe-pruebas-29-31.md) y [consolidado de pruebas](documentacion/11-pruebas-y-resultados/README.md).

## 7. Pendientes para retomar el trabajo

El orden siguiente es una propuesta de continuidad derivada del estado encontrado; no es un nuevo acuerdo del equipo ni trabajo realizado durante esta revisión.

1. **Completar la validación física de la aplicación.** Repetir la prueba inicial con la tolerancia corregida, registrar todos los paneles y comprobar calidad, secuencia y tiempos. Después realizar una sesión prolongada y revisar archivos, huecos, cierre y recuperación. Para 60 s, conservar los criterios vigentes de al menos 9/12 BPM y 90 % de temperatura/recepción.
2. **Mejorar la repetibilidad de la señal.** Documentar posición, presión y sujeción del dedo; estudiar P1, ruido regular P3, recuperación P4 y transición P7. Evaluar P8 en su copia experimental antes de sustituir el cálculo vigente.
3. **Definir el comportamiento de alerta.** Acordar cómo obtener la línea base personal, qué desviaciones activan amarillo/rojo y cómo evitar cambios erráticos. La prueba inicial actual verifica señal; aún no implementa esta lógica.
4. **Integrar los indicadores.** Asignar y montar el LED blanco, programar las alertas y sincronizarlas con la aplicación y el semáforo flotante de Windows. Probar físicamente cada estado. Hoy solo existe un ensayo LED por rangos fijos demostrativos de BPM.
5. **Resolver reinicios y arranque.** Definir el relanzamiento del programa tras pérdida de alimentación y, cuando corresponda, sustituir el `main.py` de prueba por el programa final. Comprobarlo mediante un protocolo de desconexión/reconexión.
6. **Cerrar el diagnóstico de conductancia antes de incorporarla.** Comprobar punto medio del divisor, GND y GPIO 33 con multímetro. Cualquier eventual medición sobre piel requiere la evaluación eléctrica prevista por el proyecto; los ensayos actuales se hicieron con resistencias, sin electrodos en el cuerpo.
7. **Completar la documentación del montaje y ampliar pruebas.** Registrar la distribución actual fila por fila, dejar una foto general y definir ensayos adicionales con más personas y condiciones. El uso en muñeca sigue pendiente si se conserva como objetivo.

Fuentes de los pendientes existentes: [limitaciones y pendientes](documentacion/14-limitaciones-y-pendientes/README.md), [alertas](documentacion/10-sistema-alertas/README.md) y [conductancia](documentacion/06-conductancia/README.md).

## 8. Cómo interpretar los archivos históricos y la evidencia

| Archivo o grupo | Interpretación para quien retoma |
|---|---|
| `esp32-micropython/main.py` y `main_etapa1_copia.py` | Prueba de MicroPython; no ejecutan el medidor completo |
| `esp32-micropython/pruebas/prueba_dashboard_vivo.py` | Programa de sensores utilizado por la aplicación vigente |
| `dashboard/app_monitoreo.*` | Aplicación más reciente de participantes y sesiones |
| `dashboard/index_esp32_vivo.html` y `puente_serial_vivo.py` | Dashboard en vivo y comunicación reutilizada por la aplicación |
| `dashboard/index_esp32.html` y `puente_serial.py` | Versión anterior de datos cada 5 s, útil para reproducir las pruebas del 25-11 |
| `dashboard/original/index.html` | Referencia visual con datos de demostración; su texto de MQTT no demuestra una conexión real |
| `dashboard/respaldo/` y archivos `_exp.py` | Antecedentes y experimentos, no versiones activas por defecto |
| `esp32-micropython/pruebas/prueba_leds.py` | Plan anterior: usa GPIO 27 para un LED y entra en conflicto con el DS18B20 del montaje vigente |
| `esp32-micropython/pruebas/prueba_temperatura.py` | Plan anterior de GPIO 4 y 4,7 kΩ; el montaje actual usa GPIO 27 y 2,2 kΩ |
| `wokwi/`, `node-red/` y bitácora Arduino del 09-11 | Simulación y plan histórico; no describen la arquitectura física vigente |

**Trazabilidad y límites de la reconstrucción:**

- Git contiene diez commits de publicación el 29-11. La secuencia resume estructura, simulación, hardware, firmware, dashboards, evidencias y documentación. No permite reconstruir diferencias diarias originales entre octubre y noviembre; para eso se usaron las fuentes fechadas.
- Las pruebas del 09 al 19-11 se conocen por el historial reconstruido, sin archivos de salida originales en el repositorio. Desde el 25-11 sí hay registros técnicos, incluidos los de dashboard y aplicación. Algunos coinciden con patrones de `.gitignore`, pero están versionados; se confirmó su presencia con `git ls-files` y lectura directa.
- `test/test_logic.cpp` y `test/registro_wokwi.md`, citados para la simulación, no están disponibles. Sus resultados se conocen por el resumen documental, sin poder inspeccionar esas pruebas originales.
- Algunos textos acumulan estados anteriores. Por ejemplo, el encabezado de `dashboard/LEEME_APP_MONITOREO.md` conserva la indicación de prueba física pendiente, aunque el consolidado y los registros sí documentan conexión e intentos físicos posteriores. Se priorizaron registros fechados, código vigente y secciones más recientes para describir el estado.
- Los registros publicados están anonimizados según la documentación. Los perfiles y sesiones personales no se publican; esta bitácora no reproduce nombres ni identificadores personales.
- No se encontraron resultados posteriores al 29-11 entre los antecedentes revisados. El 30-11 es la fecha de esta revisión, no una nueva prueba del prototipo.

## 9. Fuentes principales para profundizar

- [Registro de cambios](CHANGELOG.md): cronología resumida original.
- [Índice de documentación](documentacion/README.md): acceso a las catorce secciones temáticas.
- [Historial detallado del 09 al 27-11](documentacion/11-pruebas-y-resultados/historial-detallado-09-al-27-nov.md): pruebas 1–31 y conductancia.
- [Pruebas y resultados](documentacion/11-pruebas-y-resultados/README.md): consolidado que distingue simulación y hardware.
- [Carpeta de evidencias](documentacion/evidencias/README.md): procedencia y criterio de anonimización.
- [Guías prácticas](guias/instalacion.md): punto de entrada para instalar; continuar con montaje, configuración y ejecución.
- [Limitaciones y pendientes](documentacion/14-limitaciones-y-pendientes/README.md): trabajo técnico que sigue abierto.
