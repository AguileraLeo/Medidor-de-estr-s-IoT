# Plan para generar `presentacion.htm` — Medidor de Estrés IoT

**Preparado:** 30-11-2026.  
**Entrega prevista:** `pitch final/presentacion.htm`, presentación de diapositivas en español, preparada para exponer sin Internet.  
**Estado de esta entrega:** planificación y selección de imágenes. La presentación todavía no se ha creado.  
**Base técnica:** repositorio revisado en `3bf308b`, documentación y registros hasta el 29-11-2026.

## 1. Enfoque de la presentación

La presentación debe responder la pregunta de la pauta: **¿logramos lo que prometimos en el pitch?** Se propone contar el paso de una simulación de un dispositivo de muñeca a un prototipo físico que obtiene pulso y temperatura, mostrar resultados medidos y explicar con precisión qué parte de la promesa sigue pendiente.

**Mensaje central propuesto:** “Construimos y probamos la adquisición de pulso y temperatura con ESP32. El trabajo con señales reales nos obligó a priorizar la calidad de lectura. La estimación personal de estrés y la integración de red exigida para la entrega aún requieren validación o desarrollo”. Ajustar la última oración únicamente cuando existan pruebas nuevas que permitan hacerlo.

El archivo anterior es un **primer avance**, no la presentación final: [presentación anterior](<Presentacion_Profesional_Medidor_Estres(no es la actual).html>). Se puede conservar su identidad visual y su mecanismo de navegación, pero hay que rehacer la narrativa, la arquitectura y las conclusiones. Sus etiquetas de criterios corresponden a la evaluación anterior; no deben copiarse a la nueva.

### Fuentes y prioridad cuando se contradicen

1. [Pauta y rúbrica oficial](Presentacion_Rubrica_Final_TINF1121.pptx): determina qué se evalúa.
2. Presentación anterior, diapositivas 2–11: determina qué se prometió; no demuestra funcionamiento físico actual.
3. [Registros técnicos](../documentacion/evidencias/README.md), código vigente y [consolidado de pruebas](../documentacion/11-pruebas-y-resultados/README.md): determinan qué se implementó y probó.
4. [Bitácora de revisión del 30-11](BITACORA_PROYECTO_2026-11-30.md): síntesis del estado del repositorio.
5. [Bitácora de conversación fechada 29-11](BITACORA_MEDIDOR_ESTRES_IOT_2026-11-29.md): aporta contexto sobre materiales y decisiones. Es una fuente retrospectiva; algunas partes quedaron superadas por los registros posteriores.

Ejemplos de conciliación: la bitácora de conversación dice que los LED estaban sin instalar, mientras que las pruebas del 28-11 documentan su montaje y ensayo. También aporta el motivo logístico de sustituir el MAX30102 y la falta de acceso físico a GPIO 4. Estos motivos deben atribuirse a esa bitácora; la configuración vigente y el estado de los LED deben apoyarse en los registros y el código. No presentar una propuesta del chat como una implementación comprobada.

## 2. Requisitos de la rúbrica y brecha principal

La pauta exige **10 a 15 minutos de presentación, demostración incluida, más 5 minutos de preguntas**. La entrega es grupal, con los mismos integrantes del pitch. No todos deben exponer, pero todos deben conocer el proyecto completo. Si se usa presentación, se debe subir a Educa Blackboard antes de exponer.

La distribución es: **producto y prototipo, 16 puntos (40 %); conclusiones, 16 puntos (40 %); presentación, 8 puntos (20 %)**. Son diez criterios de cuatro puntos y una sección no presentada recibe cero. La pauta indica 24/40 puntos como nota 4,0. No estimar una nota a partir del plan: la ejecución y la demostración siguen pendientes.

### Brecha que la presentación no puede corregir por sí sola

Las diapositivas 4 y 5 de la pauta exigen un sistema con **ESP32 reportando mediante MQTT a un dashboard propio en el Node-RED del servidor de la sala**; la pauta identifica Mosquitto para el reporte.

**Lo que existe en la versión física revisada:** Pulse Sensor + DS18B20 → ESP32/MicroPython → USB → aplicación Python → navegador local. No utiliza MQTT ni el Node-RED de la sala. Además, la aplicación vigente mantiene los LED apagados. El programa separado de integración con LED no es el mismo que ejecuta el dashboard.

**Implicación:** mostrar el dashboard local, una animación o capturas de Wokwi no acredita esa integración. En el criterio 1, la rúbrica describe como nivel parcial un sistema que no logra reportar a Node-RED o que solo se muestra mediante respaldo. El ciclo completo del criterio 2 también tiene una brecha: el sensado, la validación y el reporte local existen, pero la actuación física no está integrada en el flujo vigente. Reconocerlo ayuda a explicar cambios; no sustituye el requisito técnico.

### Trabajo previo recomendado para cerrar la brecha — no ejecutado en este encargo

- **Ruta preferida:** preparar y probar una copia experimental en MicroPython que conserve la adquisición validada, publique por Wi-Fi al Mosquitto indicado por el curso y alimente un dashboard propio en el Node-RED de la sala. Mantener los GPIO de sensores y no sustituir el programa validado antes de comprobar la copia. El repositorio no tiene esta integración física terminada.
- **Actuación mínima propuesta:** integrar una indicación física de calidad de adquisición: BPM válido y temperatura reciente → LED verde; lectura inválida → apagarlo e informar el motivo. Es una regla propuesta para demostrar el ciclo técnico, no la alerta de estrés prometida. Requiere implementación y ensayo; no corresponde al comportamiento vigente de `prueba_dashboard_vivo.py` ni a los rangos del antiguo ensayo LED.
- **Supervisión que debe verse:** BPM, temperatura, calidad de señal, estado de adquisición, secuencia o antigüedad del dato y estado de conexión. Los valores inválidos deben verse como ausentes. No incluir índice de estrés, GSR ni SpO₂ como mediciones reales.
- **Condición de cierre:** demostrar sensor → decisión en MicroPython → LED → publicación MQTT → dashboard de la sala, y una variación controlada de pérdida/recuperación de contacto. Guardar registro y capturas de la misma ejecución.
- **Configuración por obtener del curso:** dirección y puerto de Mosquitto, credenciales si corresponden, red accesible desde ESP32, acceso al Node-RED de la sala y espacio/tópicos del grupo. No inventar estos datos ni reutilizar HiveMQ como si fuera el servidor de la sala.
- **Alternativa si la publicación directa no resulta viable:** USB → PC → MQTT → Mosquitto → Node-RED. Debe mostrarse el PC como intermediario y comprobarse con el docente si satisface el requisito; este plan no supone que esté aceptada. También requiere desarrollo y pruebas.

La integración de red no convierte las lecturas en una medición de estrés ni completa el uso en muñeca. Si no se cierra la brecha antes de generar la presentación, la versión final debe mostrar la arquitectura USB real, presentar el resultado parcial y explicar lo pendiente. No dibujar MQTT como operativo ni encender indicadores ficticios.

## 3. Cobertura de los diez criterios

Las referencias “diapositiva de la rúbrica” corresponden al PPTX oficial; las referencias D01–D14 corresponden a la presentación propuesta.

| Criterio, 4 puntos cada uno | Qué pide el nivel destacado, resumido | Dónde se abordará | Evidencia y condición de cumplimiento |
|---|---|---|---|
| C1. Prototipo funcional; rúbrica 8 | ESP32 y Node-RED/MQTT funcionando, situación completa y respuesta a variaciones | D03, D06 | Hardware real y demo. MQTT/Node-RED físico sigue pendiente; no prometer 4/4 por mostrar solo el dashboard local |
| C2. Sensar → decidir → actuar → reportar; rúbrica 9 | Cuatro etapas integradas, regla y código explicados | D04–D06 | Funciones reales de MicroPython, regla de calidad y actuación. La actuación integrada propuesta necesita prueba nueva |
| C3. Reporte y supervisión; rúbrica 10 | MQTT y dashboard propio claro y actualizado | D04, D06, anexo A04 | Captura del dashboard de la sala y mensaje MQTT de la misma ejecución; todavía no disponibles |
| C4. Diagrama final; rúbrica 11 | Diagrama legible, coherente y con cambios respecto del pitch | D04 | Comparación con la arquitectura original y bloques de la versión que realmente se demuestre |
| C5. Objetivos del pitch; rúbrica 12 | Contraste de cada objetivo con evidencia concreta | D08–D09 | Dos matrices de objetivos, registros y límites; actualizar estados solo con pruebas nuevas |
| C6. Desviaciones y cambios; rúbrica 13 | Problema inicial, decisión propia y efecto sobre objetivos | D10 | Tres casos concretos con causa, decisión y consecuencia, no solo lista de cambios |
| C7. Valoración; rúbrica 14 | Evaluación del problema y comparación con alternativas | D11 | Argumentar qué automatiza el prototipo y qué no resuelve; distinguir alternativas analizadas ahora de las consideradas originalmente |
| C8. Aprendizajes y proyecciones; rúbrica 15 | Aprendizajes técnicos y de equipo concretos; mejoras priorizadas | D12–D13 | Casos de pruebas, método de trabajo y próximos hitos verificables |
| C9. Estructura, claridad y tiempo; rúbrica 16 | Problema → producto → resultados → conclusiones, en 10–15 minutos | Todas | Guion de 12:40, fuentes en notas y ensayo cronometrado |
| C10. Dominio del grupo; rúbrica 17 | Cualquier integrante explica el proyecto, código y cambios | Ensayo y anexos | Rotación de preguntas; no se acredita solo repartiendo diapositivas |

## 4. Estructura y cronograma de exposición

**14 diapositivas principales, 12 minutos y 40 segundos.** Los anexos se reservan para preguntas. Las conclusiones ocupan D08–D14: **5 minutos y 30 segundos**, para darles el peso que corresponde. Quedan 2:20 de margen hasta el máximo de 15 minutos para una demo más lenta o transiciones; no son tiempo adicional a planificar. Las preguntas de evaluación van después.

| Diapositiva | Título orientativo | Tiempo | Acumulado | Criterio principal |
|---|---|---|---|---|
| D01 | Del diseño simulado al prototipo físico | 0:25 | 0:25 | C9 |
| D02 | ¿Qué prometimos resolver? | 0:40 | 1:05 | C5, C9 |
| D03 | Qué construimos y qué mide | 0:45 | 1:50 | C1 |
| D04 | Cómo quedó realmente el sistema | 0:55 | 2:45 | C4, C3 |
| D05 | Sensar, decidir, actuar y reportar | 1:05 | 3:50 | C2 |
| D06 | Demostración: contacto, pérdida y recuperación | 2:20 | 6:10 | C1, C2, C3 |
| D07 | Resultados: acuerdo y disponibilidad | 1:00 | 7:10 | C1, C5 |
| D08 | Objetivos: sensores y uso en muñeca | 0:40 | 7:50 | C5 |
| D09 | Objetivos: decisión, alertas y supervisión | 0:40 | 8:30 | C5 |
| D10 | Tres problemas que cambiaron el proyecto | 1:05 | 9:35 | C6 |
| D11 | Qué resuelve y qué alternativa conviene | 1:00 | 10:35 | C7 |
| D12 | Qué aprendimos en técnica y equipo | 1:00 | 11:35 | C8 |
| D13 | Qué haríamos después, en qué orden | 0:40 | 12:15 | C8 |
| D14 | Resultado final y límites | 0:25 | 12:40 | C5, C9 |

### D01. Del diseño simulado al prototipo físico

- **En pantalla:** “Medidor de Estrés IoT”; subtítulo “Prototipo académico de adquisición de pulso y temperatura”; curso TINF1121 Programación Robótica, equipo y fecha real de exposición. Usar la foto A03 como evidencia de montaje inicial o sustituirla por una foto general nueva del montaje final.
- **Guion base:** “Partimos de una simulación de un dispositivo de muñeca. Hoy presentamos lo que construimos con sensores reales, las pruebas que lo respaldan y las partes de la promesa inicial que aún no están completas”.
- **Composición:** título y mensaje breve a la izquierda; foto grande a la derecha. Un pie discreto: “Prototipo experimental; no diagnostica estrés”. No usar un reloj o producto comercial como si fuera el resultado construido.
- **Equipo para esta exposición, actualizado por el usuario:** Alfredo San Juan, Leonardo Aguilera, Matías Mcintire y Roberto Villouta. Usar estos cuatro nombres completos en la portada final; la portada del pitch anterior es un antecedente histórico y no determina los integrantes actuales. Profesor indicado en la pauta: Félix Rodrigo Vilches Acuña.

### D02. ¿Qué prometimos resolver?

- **En pantalla:** pregunta original: “¿Cómo avisar a tiempo, de forma continua y sin depender de Internet?”. Tres compromisos: medir señales, compararlas con el reposo personal y avisar localmente; además, reportar al panel. Añadir la miniatura A01 con rótulo “Pitch anterior”.
- **Guion base:** “Nuestra promesa incluía uso en muñeca, varias señales, un índice personal y una alerta autónoma. Hoy no basta con mostrar números: vamos a contrastar esa promesa con lo que medimos y con lo que queda pendiente”.
- **Visual:** imagen histórica más cuatro palabras: medir / decidir / avisar / supervisar. Explicar el problema sin estadísticas de prevalencia que no estén respaldadas en las fuentes del proyecto.
- **Fuente:** diapositivas 2–4 y 7–10 de la presentación anterior. El índice de 0–100 %, la calibración y la autonomía se muestran como compromisos históricos, no como funciones del prototipo físico.

### D03. Qué construimos y qué mide

- **En pantalla:** ESP32 con MicroPython; Pulse Sensor en GPIO 34; DS18B20 en GPIO 27, pull-up de 2,2 kΩ; LED en GPIO 18/19/21, resistencias de 330 Ω. Separar “sensores operativos” de “indicadores probados por separado”.
- **Guion base:** “La parte comprobada del prototipo es el pulso con el dedo en reposo y la temperatura de contacto. Los tres LED se probaron, pero en la aplicación vigente permanecen apagados. El HW-103 no produjo una lectura válida”.
- **Visual:** A03/A04 y A05 con etiquetas externas legibles; foto nueva del conjunto completo si se obtiene. Las fotos del 16-11 no muestran el montaje reorganizado del 28-11 y no deben presentarse como foto final del circuito completo.
- **Fuentes:** [montaje](../documentacion/03-montaje-fisico/README.md), [temperatura](../documentacion/05-sensor-temperatura/README.md) y [LED](../documentacion/07-leds/README.md). Si se integra red/actuación antes de exponer, añadir su estado y fecha de prueba.

### D04. Cómo quedó realmente el sistema

- **En pantalla:** un diagrama de bloques nuevo y legible del prototipo que se llevará a la demo. Cada flecha debe indicar transporte: señal analógica, 1-Wire, USB, HTTP/SSE o MQTT. A un lado, un resumen pequeño de lo que cambió frente al pitch.
- **Diagrama base, hoy comprobado:** Pulse Sensor + DS18B20 → ESP32/MicroPython → USB → PC/Python → navegador local; desde PC, rama a archivos JSON. LED probados en un programa separado, sin flecha de control desde la aplicación vigente.
- **Diagrama si se completa la integración prevista:** sensores → ESP32/MicroPython, con rama local a LED de adquisición y rama Wi-Fi/MQTT → Mosquitto del curso → Node-RED de la sala → dashboard del grupo. Mostrar la app local como rama adicional solo si funciona simultáneamente; de lo contrario, como herramienta de otra prueba.
- **Guion base:** “Este es el recorrido que efectivamente usamos. Cambiamos los sensores, el lenguaje y la comunicación. La arquitectura de octubre no describe automáticamente el circuito físico”.
- **Visual:** diagrama editable en SVG o HTML/CSS dentro de la futura presentación. Usar A02 solo como miniatura “antes”; no superponer bloques propuestos con líneas que aparenten funcionamiento. Fuente: [arquitectura](../documentacion/13-arquitectura/README.md) y nuevas pruebas, si las hay.

### D05. Sensar → decidir → actuar → reportar

- **En pantalla:** cuatro bloques con una regla concreta y un fragmento real de MicroPython de 8–12 líneas como máximo. El resto del código queda en anexo.
- **Sensar:** pulso cada 20 ms; temperatura cada 2 s con conversión no bloqueante. **Decidir:** calidad de señal con amplitud, intervalos, regularidad y recencia. **Actuar:** indicar exactamente qué hace el programa ejecutado; hoy la aplicación no tiene actuación LED integrada. **Reportar:** `VIVO` cada segundo en la versión actual; MQTT solo si fue implementado y ensayado.
- **Guion base:** “Aquí la decisión comprobada es si una lectura es utilizable. No es una clasificación de estrés. Si falta señal, el dato es nulo. El código mide y valida antes de mostrar o actuar”.
- **Código fuente para preparar la lámina:** `leer_pulso`, `calcular_bpm`, `gestionar_temperatura` y `enviar` de [prueba_dashboard_vivo.py](../esp32-micropython/pruebas/prueba_dashboard_vivo.py). Para los antecedentes de actuación: `color_semaforo` y `encender_solo` de [integración con LED](../esp32-micropython/pruebas/prueba_integracion_sensores_leds.py).
- **Condición:** mostrar la nueva regla de LED de calidad y publicación MQTT como operativas solo después de implementarlas y comprobarlas. No unir fragmentos de programas distintos como si ya formaran un ciclo integrado.

### D06. Demostración: contacto, pérdida y recuperación

- **En pantalla:** una lámina de transición con tres pasos: contacto válido → pérdida de contacto → recuperación. Cambiar al dashboard y al prototipo físico. No sustituir la demo por una animación dentro del HTML.
- **Objetivo:** mostrar una situación de adquisición completa, su regla de decisión, su salida física y el dato recibido por MQTT en Node-RED, si se cerró esa integración. Si no se cerró, demostrar el camino local y declarar la limitación al comenzar.
- **Guion:** seguir el protocolo de la sección 7; un integrante opera y otro explica, sin competir por el teclado. La preparación del dedo debe empezar antes de D06.
- **Visual de respaldo:** captura o video de la misma versión y fecha de ensayo, con origen visible. A08/A09 sirven para explicar tolerancia simulada; no respaldan una demo física por MQTT. No hay en esta revisión una captura nueva del Node-RED de la sala.

### D07. Resultados: acuerdo y disponibilidad

- **En pantalla:** gráfico pequeño de comparación manual/prototipo para las pruebas 29–31, más dos métricas claramente separadas: diferencia media de −2,94 BPM y 11/15 ventanas válidas. Añadir una tarjeta de la prueba del dashboard en vivo: 61/61 líneas, 12/12 BPM y 61/61 coincidencias de pantalla.
- **Guion base:** “En tres tomas el promedio del sensor quedó unos tres BPM por debajo del conteo manual y dentro del criterio de cinco BPM del proyecto. Eso no significa disponibilidad perfecta: solo 11 de 15 ventanas fueron válidas. Otra prueba corta comprobó la transmisión y la pantalla”.
- **Límite visible:** una persona, reposo, dedo y conteo manual; no validación clínica. No convertir −4,9 % de diferencia en una cifra de ‘95,1 % de precisión’.
- **Datos exactos para el gráfico:**

| Prueba física, 25-11 | Referencia manual, BPM | Promedio del prototipo, BPM | Diferencia, BPM | Ventanas válidas |
|---|---|---|---|---|
| 29 | 62 | 59,25 | −2,75 | 4/5 |
| 30 | 58 | 54,67 | −3,33 | 3/5 |
| 31 | 60 | 57,25 | −2,75 | 4/5 |

El gráfico se generará después con estos valores y etiquetas directas; el promedio global de diferencia es el del informe, con redondeo. Fuentes: [informe 29–31](../documentacion/11-pruebas-y-resultados/informe-pruebas-29-31.md) y [registro físico del dashboard](../documentacion/evidencias/2026-11-29_0113_dashboard_vivo.txt). Las 44 comprobaciones de API y los seis escenarios de tolerancia son pruebas de software en simulación; reservarlas para anexo o identificarlas expresamente si se mencionan.

### D08. Objetivos: sensores y uso en muñeca

- **En pantalla:** primera mitad de la matriz de cumplimiento de la sección 5: pulso, temperatura, otras señales y uso en muñeca/continuo. Usar texto “cumplido en condiciones de ensayo / parcial / no logrado en físico”, además de color.
- **Guion base:** “El pulso y la temperatura funcionaron en condiciones controladas. El reemplazo del MAX30102 dejó fuera SpO₂; GSR y las demás señales no se validaron. La muñeca no funcionó en tres ensayos, por lo que la ubicación comprobada es el dedo”.
- **Visual:** una foto de sensor y una tabla de cuatro filas, con las subvariables SpO₂, GSR, HRV y movimiento explícitas en la fila correspondiente. Fuentes por fila en notas.

### D09. Objetivos: decisión, alertas y supervisión

- **En pantalla:** segunda mitad de la matriz: línea base e índice; alerta local e histéresis; autonomía; MQTT/Node-RED con estados y recalibración. El almacenamiento de sesiones aparece como logro adicional, separado de los objetivos originales.
- **Guion base:** “La lógica del índice y la histéresis existen en la simulación. En físico priorizamos validar las señales y no trasladamos esa lógica como si ya estuviera probada. La prueba inicial actual verifica calidad, no calibra estrés. La red debe juzgarse por la ejecución que efectivamente mostremos”.
- **Visual:** tabla de cuatro filas y una franja “añadido durante el desarrollo: perfiles e historial local; validación principal en simulación”. Si hubo nuevas pruebas de red, actualizar solo esa fila, sin marcar por ello como completas las alertas personales.

### D10. Tres problemas que cambiaron el proyecto

- **En pantalla:** tres columnas con la misma estructura: problema → decisión → consecuencia. Una línea de tiempo inferior puede situar octubre / 12–17 de noviembre / 25–29 de noviembre.
- **Caso 1, componentes:** según la bitácora de conversación, no se consiguió el MAX30102 a tiempo → se usó Pulse Sensor → pulso analógico real, sin SpO₂ y con nuevas necesidades de filtrado.
- **Caso 2, contacto y ruido:** doble conteo, movimiento y señal próxima al mínimo → umbral 400, amplitud mínima 1500, filtro de regularidad y P7 → menos artefactos, pero lecturas ausentes y un caso residual de transición. La muñeca quedó sin validar.
- **Caso 3, alimentación y comunicación:** según la aclaración del equipo del 30-11, el profesor no contaba con una pieza de alimentación para el ESP32 → se eligió USB en lugar de Wi-Fi para alimentar y comunicar el equipo desde el computador → se obtuvo registro local y quedó pendiente MQTT/Node-RED. No se especificó el tipo de pieza de alimentación.
- **Guion:** explicar una consecuencia medible de cada decisión. Apoyar el segundo caso con A08 y los registros; A08 es simulación de la corrección, no una foto del fallo físico. Fuentes: bitácora de conversación, [pulso](../documentacion/04-sensor-pulso/README.md), [comunicación](../documentacion/08-dashboard-y-comunicacion/README.md).

### D11. Qué resuelve y qué alternativa conviene

- **En pantalla:** responder las dos preguntas de C7: “¿Resuelve el problema original?” y “¿Automatizar fue la mejor opción?”. Comparar tres alternativas: conteo manual puntual, adquisición automática local y supervisión de red.
- **Argumento propuesto:** el conteo manual es útil como referencia y no necesita electrónica, pero no genera una serie continua ni un historial automático. El prototipo automatiza adquisición, registro y señalización de datos inválidos bajo condiciones controladas. La red facilita supervisión compartida, aunque añade dependencias de configuración y conectividad.
- **Valoración final:** hoy la solución resuelve una parte de la adquisición y visualización; no demuestra detección de estrés ni uso cotidiano en muñeca. Automatizar es pertinente para obtener series y eventos, pero todavía no está demostrado que esta configuración sea adecuada para una alerta personal diaria.
- **Visual:** comparación de tres columnas con ventajas, límites y situación de uso. Son alternativas para valorar la solución ahora; no afirmar que todas fueron estudiadas en el pitch si no hay registro. No introducir productos, precios ni beneficios clínicos sin fuentes.

### D12. Qué aprendimos en técnica y equipo

- **En pantalla, aprendizajes técnicos:** calidad de señal antes de interpretar BPM; conversión de temperatura sin bloquear el pulso; separar muestreo, cálculo, envío y visualización; probar desconexiones y no rellenar datos ausentes.
- **En pantalla, aprendizajes de trabajo:** validar un componente antes de integrarlo; conservar la versión funcional y ensayar copias; coordinar pruebas con cronómetro/pitidos; vincular cada afirmación con su registro; revisar temprano los requisitos de la entrega para no posponer MQTT.
- **Guion base:** “La dificultad principal no fue dibujar un número en pantalla, sino decidir cuándo ese número merecía mostrarse. También aprendimos que una integración pendiente debe detectarse contra la rúbrica antes de preparar las diapositivas”.
- **Visual:** dos columnas, tres aprendizajes destacados en cada una. A08/A09 y un fragmento de registro como apoyo; confirmar con el equipo la formulación de aprendizajes personales antes de ponerlos en primera persona.

### D13. Qué haríamos después, en qué orden

- **En pantalla:** tres prioridades con criterio de cierre. **P0, entrega:** ciclo integrado, Mosquitto y Node-RED de la sala, con prueba y respaldo. **P1, fiabilidad:** prueba inicial corregida y monitoreo prolongado, falsos positivos y recuperación de señal. **P2, alcance original:** línea base y alertas personales; luego uso en muñeca, GSR y autonomía, cada uno con su validación.
- **Guion base:** “Primero debemos cerrar lo que hace demostrable el sistema. Después, mejorar la repetibilidad. La ampliación de sensores y la estimación personal solo tienen sentido con señales confiables y pruebas específicas”.
- **Visual:** tres hitos, sin fechas inventadas. Si P0 se completó antes de exponer, marcarlo como resuelto con fecha y reemplazarlo en la proyección por el siguiente pendiente real. Fuentes: [pendientes](../documentacion/14-limitaciones-y-pendientes/README.md) y requisitos oficiales.

### D14. Resultado final y límites

- **En pantalla:** tres frases cortas: “Sensores reales y trazabilidad comprobados en ensayos”; “Objetivo de estrés y uso en muñeca aún parciales”; “Próximo paso: validar el ciclo y la fiabilidad que faltan”. Ajustar la tercera si la integración ya se acreditó.
- **Guion base:** “El resultado comprobado es un prototipo de adquisición de pulso y temperatura. El contraste con el pitch muestra avances concretos y objetivos pendientes. Nuestro siguiente trabajo se apoya en las pruebas, no en asumir que medir estas señales equivale a medir estrés”.
- **Visual:** foto real, mensaje final y “Preguntas”. Mantener preparada la navegación a anexos. No concluir con ‘proyecto terminado’ ni ‘detecta estrés’ mientras esas afirmaciones no estén respaldadas.

## 5. Matriz de contraste con el pitch

Estos son los estados al revisar el repositorio. La diapositiva 3 del pitch concentra la propuesta de solución; las 4 y 7–10 la detallan. Las promesas agrupadas deben conservar sus subcomponentes para no ocultar objetivos incumplidos.

| Objetivo o compromiso del pitch | Estado físico comprobable | Evidencia / explicación que debe acompañarlo | Ubicación |
|---|---|---|---|
| Medir pulso con sensores reales | Cumplido en condiciones de ensayo | Pulse Sensor con dedo y reposo; pruebas 29–31 y 28–29 de noviembre; no generalizar a todo uso | D08 |
| Medir temperatura | Cumplido funcionalmente como temperatura de contacto | DS18B20 detectado y con respuesta térmica; no validación de temperatura corporal central | D08 |
| Medir SpO₂, GSR, HRV y movimiento | No logrado en el prototipo físico | SpO₂ no disponible con el reemplazo; HW-103 saturado; HRV y MPU6050 fuera del flujo físico validado | D08 |
| Uso en muñeca y monitoreo continuo cotidiano | Parcial: dedo comprobado; muñeca no lograda | Tres intentos de muñeca con 0/12; monitoreo largo de la aplicación pendiente | D08 |
| Calibrar reposo personal y calcular índice 0–100 % con EMA | Solo simulación, no logrado en físico | Código Wokwi; la verificación de señal de 60 s de la app no equivale a esta calibración | D09 |
| Alerta local mediante LED y buzzer, con histéresis 75/65 | Solo simulación como alerta de índice; indicadores físicos probados aparte | Ensayos individuales de LED y un ensayo verde por BPM no validan la alerta personal; buzzer fuera del físico | D09 |
| Mantener alerta ante caída de Internet | Simulado; no acreditado en la versión física actual | No hay alerta personal integrada que permita validar esa autonomía en físico | D09 |
| Reportar por Wi-Fi/MQTT a Node-RED, estados de conexión y recalibración remota | Pendiente en el físico; USB local sí comprobado | Flujo de Node-RED reconstruido para la simulación; LWT/recalibración del pitch no validados físicamente. La exigencia final es el servidor de la sala | D09 |
| Logro añadido: participantes, verificación y sesiones locales | Implementado; validación de software en simulación | 44/44 comprobaciones informadas; prueba inicial física fallida antes de la corrección final; sesiones largas pendientes | D09 o anexo |

**Nota de interpretación:** “cumplido” aquí se limita a la función y a las condiciones de prueba indicadas. No acredita por sí mismo C1 o el problema completo del pitch. Si se implementa una salida LED de calidad para la demo, debe aparecer como logro técnico adicional; no como cumplimiento de la alerta de estrés original.

## 6. Banco de imágenes y evidencias seleccionado

Todas las imágenes siguientes están disponibles. Las dos capturas A01/A02 se prepararon para este plan abriendo el HTML anterior, sin modificarlo. Los demás archivos proceden del repositorio. No se generaron imágenes del producto con IA: las fotografías y registros existentes aportan evidencia más útil para esta exposición.

| ID | Archivo | Uso previsto | Rótulo y precaución de interpretación |
|---|---|---|---|
| A01 | [Objetivos del pitch](recursos_plan/pitch_anterior_03_objetivos.png) | D02 y D08–D09 | “Pitch anterior: compromisos iniciales”. No es funcionamiento actual |
| A02 | [Arquitectura del pitch](recursos_plan/pitch_anterior_04_arquitectura.png) | D04 o anexo A01 | “Arquitectura propuesta en el primer avance” |
| A03 | [Primer montaje](../hardware/fotos-montaje/2026-11-16_esp32_pulse_sensor_protoboard.jpg) | D01/D03 | “Montaje inicial, 16-11-2026”; no muestra el conjunto final del 28-11 |
| A04 | [Detalle de ESP32 y Pulse Sensor](../hardware/fotos-montaje/2026-11-16_esp32_pulse_sensor_detalle.jpg) | D03 | “Hardware real, detalle del montaje inicial”; añadir etiquetas fuera de la foto |
| A05 | [Sonda DS18B20](../hardware/fotos-montaje/2026-11-16_ds18b20_sonda.jpg) | D03/anexo | “Sonda de temperatura utilizada”; la foto de componente no demuestra una medición |
| A06 | [Circuito Wokwi](../wokwi/img/circuito_wokwi_con_numeros.png) | D10/anexo A01 | “Simulación de octubre”; no es el cableado físico actual |
| A07 | [Curva de histéresis](../wokwi/img/grafico_histeresis_calculado.png) | Anexo A01 | “Curva calculada de la lógica simulada; no es medición” |
| A08 | [Aviso ESTABILIZA EL DEDO](../documentacion/evidencias/2026-11-29_tolerancia_capturas/9_medicion_estabiliza.png) | D10/D12 | “Simulación en PC, prueba abreviada de 20 s”; se ve explícitamente MODO SIMULACIÓN |
| A09 | [Resultado de tolerancia y corte](../documentacion/evidencias/2026-11-29_tolerancia_capturas/11_resultado.png) | D12/anexo A03 | “Simulación en PC: 2/4 paneles válidos y resultado insuficiente”; no es una prueba física ni una prueba de 60 s |
| E01 | [Informe comparativo 29–31](../documentacion/11-pruebas-y-resultados/informe-pruebas-29-31.md) | Gráfico nuevo de D07 | Mediciones físicas; usar los valores exactos de la tabla de D07 |
| E02 | [Registro físico dashboard en vivo](../documentacion/evidencias/2026-11-29_0113_dashboard_vivo.txt) | D07/anexo A03 | Prueba física del 29-11; 61/61 líneas no equivale a 61 mediciones nuevas de BPM |
| E03 | [Sensores y LED](../documentacion/evidencias/2026-11-28_1929_integracion_sensores_leds_2.txt) | D05/anexo A02 | Verde en el registro; confirmación visual del verde pendiente. No acredita amarillo/rojo con datos reales |
| E04 | [Seis pruebas de tolerancia](../documentacion/evidencias/2026-11-29_1345_tolerancia_movimiento_simulacion.txt) | D12/anexo A03 | Simulación de lógica; no reemplaza validación física |

### Vistas previas incluidas en el plan

**A01. Promesa original que se contrastará con resultados.** Esta captura conserva el texto histórico; la futura presentación debe identificarlo como tal.

![Captura del pitch anterior: medir señales, calcular un índice personal y avisar en la muñeca](recursos_plan/pitch_anterior_03_objetivos.png)

**A02. Arquitectura anterior para el contraste “antes / después”.** La arquitectura vigente se dibujará nuevamente según la versión demostrada.

![Captura de la arquitectura del pitch anterior con sensores, ESP32, Wi-Fi MQTT y Node-RED](recursos_plan/pitch_anterior_04_arquitectura.png)

**A04. Hardware real disponible para explicar los componentes.** Es una foto del montaje inicial del 16-11, anterior al montaje de dos protoboards y los LED.

![Detalle real del ESP32 y del Pulse Sensor en el montaje inicial del 16 de noviembre](../hardware/fotos-montaje/2026-11-16_esp32_pulse_sensor_detalle.jpg)

**A06. Evidencia del trabajo de simulación.** Los pines y componentes de este circuito no corresponden a la configuración física vigente.

![Circuito de Wokwi con potenciómetros para entradas simuladas y componentes numerados](../wokwi/img/circuito_wokwi_con_numeros.png)

**A08. Comportamiento de la aplicación ante señal débil, probado con datos simulados.** El reloj muestra una prueba abreviada de 20 s; no usarla como evidencia de 9/12 paneles en 60 s.

![Captura de simulación en PC que muestra ESTABILIZA EL DEDO y BPM ausente](../documentacion/evidencias/2026-11-29_tolerancia_capturas/9_medicion_estabiliza.png)

**A09. Resultado simulado que separa señal insuficiente y pérdida de comunicación.** La pantalla informa 2/4 BPM válidos y prueba insuficiente; no representa un ensayo exitoso con hardware.

![Resultado de una prueba simulada abreviada con dos paneles válidos de cuatro y un corte de comunicación](../documentacion/evidencias/2026-11-29_tolerancia_capturas/11_resultado.png)

### Imágenes o respaldos nuevos por obtener antes de la versión definitiva

| Recurso aún pendiente | Qué debe mostrar | Uso |
|---|---|---|
| Foto general del montaje final | Dos sensores, placa, alimentación y LED realmente conectados; fecha y versión | Portada y D03; reemplaza las fotos históricas como imagen principal |
| Captura de Node-RED de la sala | Dashboard propio con datos reales, calidad, conexión y hora; sin credenciales ni nombres de participantes | D06 y anexo A04 |
| Captura del mensaje MQTT correspondiente | Tópico del grupo y carga útil recibida en la misma prueba; origen real identificado | Anexo A04; respaldo de C3 |
| Video breve del ensayo integrado | Prototipo y dashboard durante contacto → pérdida → recuperación, con regla visible | Respaldo de D06, aproximadamente 60–90 s |
| Gráfico de resultados 29–31 | Referencia manual y promedios del prototipo con unidades, fuente y disponibilidad | D07; generar desde la tabla de este plan |
| Diagrama final actualizado | Arquitectura de la versión efectivamente ensayada y diferencias respecto del pitch | D04; generar como vector legible |

No hay que inventar estas capturas ni reemplazarlas por imágenes de una interfaz diseñada para parecer conectada. La falta de un recurso se registra como pendiente al generar el HTML.

## 7. Protocolo propuesto de demostración y contingencia

### Antes de comenzar a exponer

Ensayar en el entorno de la sala, con el mismo ESP32, red, broker, Node-RED y programa que se demostrarán. Identificar la versión por archivo/commit o copia de ensayo y registrar qué componentes están integrados. Confirmar la alimentación y el contacto del dedo sobre una mesa firme. Dejar estabilizar la señal antes de D06; el repositorio documenta demoras de recuperación de hasta 25 s.

La demo principal debe ser de adquisición y calidad; no se necesita provocar ‘estrés’, elevar deliberadamente el pulso ni cambiar los umbrales para que aparezca un color. La sonda térmica responde lentamente: no basar la demo en obtener un cambio instantáneo de temperatura. No realizar la prueba inicial de 60 s de la aplicación en vivo como requisito previo si aún no se ha completado de forma repetible en ensayo; utilizar el dashboard de supervisión del ciclo validado.

### D06: 2 minutos y 20 segundos

| Tramo | Acción | Evidencia que debe ver la audiencia |
|---|---|---|
| 0:00–0:20 | Identificar prototipo y dashboard; declarar la versión y el transporte real | Nodo ESP32, dashboard del grupo y origen de los datos; si no se cerró MQTT, declarar USB local |
| 0:20–0:45 | Mostrar contacto estable ya preparado | BPM válido, temperatura de contacto, secuencia/recencia y salida física si está integrada |
| 0:45–1:05 | Retirar el dedo sin mover cables | Dato de pulso ausente después de evaluarse el panel; aviso de calidad; la temperatura y comunicación pueden continuar |
| 1:05–1:40 | Reponer el dedo y esperar recuperación | Nuevo panel válido y transición física/digital coherente; explicar que el cálculo se renueva cada 5 s y puede necesitar más de una ventana |
| 1:40–2:00 | Mostrar el reporte MQTT y los valores del dashboard | Concordancia de estado, secuencia y datos entre la publicación y Node-RED; no confundir pérdida de señal con pérdida de red |
| 2:00–2:20 | Cerrar el caso de uso y volver a las diapositivas | Explicación de las cuatro etapas del ciclo y del límite del ensayo |

Si la recuperación tarda, usar hasta el margen disponible sin superar 15 minutos totales. Mantener el criterio de validez: no bajar el umbral en plena exposición. La desconexión física del USB no forma parte de la demo principal: el proyecto tiene un problema conocido de reinicio y relanzamiento.

### Contingencia

1. Si el sistema no responde, dedicar **como máximo 20 s** a una comprobación ya ensayada; no convertir la exposición en una depuración abierta.
2. Pasar a un video del ensayo real si se obtuvo. Decir: “Este es el registro del ensayo de la versión X, fecha Y; ahora la demostración en sala no se completó por Z”. La rúbrica considera parcial el uso exclusivo de respaldo en C1; el video reduce el riesgo de perder toda evidencia, pero no garantiza el nivel de una demo en vivo.
3. Si no hay video, mostrar capturas auténticas y los registros históricos, con fecha y origen. Presentar lo que sí prueban: sensores, comunicación USB y/o lógica simulada, según corresponda.
4. No mostrar A08/A09 como rescate de una medición física o MQTT: son capturas de software en simulación. No dejar una animación de “conectado” como si fuera telemetría.

## 8. Plan de construcción de la futura `presentacion.htm`

### Diseño y funcionamiento

- Mantener el formato 16:9 y la línea gráfica de la presentación anterior: fondo azul oscuro, texto claro y acento turquesa. Dar prioridad a fotos reales, diagramas simples y resultados; reservar el ámbar para pendientes y texto visible para indicar estado, sin depender solo del color.
- Una idea principal por diapositiva. Preferir títulos que expresen un resultado. Evitar párrafos y archivos de terminal completos. Usar aproximadamente 3–5 elementos visuales o ideas cortas; matrices de objetivos en dos láminas para que se lean desde el fondo de la sala.
- Para una base de 1920×1080: títulos de alrededor de 60–72 px, texto principal de 30–36 px y pies de fuente de al menos 20–22 px. Revisar en el proyector; no reducir tipografía para que quepa contenido.
- Reutilizar los controles útiles del HTML anterior: flechas/Espacio, Inicio/Fin, pantalla completa, índice, notas y progreso. Añadir acceso directo a anexos y un reloj de ensayo que no avance las diapositivas automáticamente. Las notas del presentador deben contener guion, criterio y fuente, fuera de la vista normal.
- Diseñar diagramas como SVG o elementos nativos, no como capturas pequeñas. En el gráfico de D07, unidades y fuente explícitas. Las capturas de aplicación pueden abrirse ampliadas; conservar el rótulo de simulación y los resultados originales.
- El HTML de exposición debe ser **autocontenido para uso sin Internet**: CSS y JavaScript locales/integrados, imágenes incrustadas y tipografías del sistema o incorporadas. El archivo anterior carga fuentes de Google; esa dependencia se debe quitar al producir la nueva versión. El dashboard de la demo se abre aparte y depende del entorno real de la sala.
- Prever una vista de impresión para un PDF de respaldo, con una diapositiva por página y sin notas. La versión navegable debe mantener el nombre exacto `presentacion.htm`.

### Organización prevista de la entrega posterior

```text
pitch final/
  PLAN_PRESENTACION_FINAL.md          ← este documento
  recursos_plan/                      ← dos capturas del pitch anterior ya preparadas
  presentacion.htm                    ← se generará en el siguiente encargo
  recursos_presentacion/              ← si se necesitan originales de gráficos o nuevas capturas
  presentacion_respaldo.pdf           ← respaldo futuro de la versión definitiva
```

Los archivos futuros del esquema no existen por efecto de este plan. Las imágenes del repositorio se pueden referenciar durante el armado, pero la entrega de exposición debe incluirlas dentro del HTML o en un paquete probado; mover el HTML solo no debe romperlas. Si Blackboard no permite o no previsualiza `.htm`, preparar el PDF y el paquete permitido por el curso, sin cambiar el contenido evaluado.

### Secuencia de producción propuesta

1. Actualizar el estado técnico con el último ensayo y registrar si se cerraron MQTT y actuación. Hasta entonces, el estado de este plan es el punto de partida.
2. Completar evidencia faltante: foto final, demo, dashboard de sala, mensaje MQTT y registros de la misma ejecución, si se logra la integración.
3. Congelar los textos de D01–D14 y los estados de las matrices. Contrastar cada afirmación con su fuente; el gráfico histórico no cambia por una nueva prueba distinta.
4. Generar el diagrama final, el gráfico de resultados y las composiciones con las imágenes seleccionadas. Mantener los originales y su fecha.
5. Construir `presentacion.htm` y sus notas. No importar simuladores, indicadores de conexión ni resultados aleatorios del pitch anterior como funciones del producto actual.
6. Revisar todas las diapositivas a 1920×1080 y en el portátil de exposición; comprobar que no se corta texto y que todos los recursos funcionan sin Internet.
7. Ensayar una vuelta de 12:40 y otra con contingencia. Exportar el PDF, probar el paquete desde otra carpeta y subirlo a Blackboard antes de exponer.

## 9. Reparto sugerido y preparación de preguntas

El equipo de esta exposición está formado por Leonardo, Matías, Roberto y Alfredo. Leonardo lleva la arquitectura, el código y la demostración por ser quien más conoce el tema. El siguiente reparto se desarrolla en el [guion para cuatro personas](GUION_PRESENTACION_CUATRO_PERSONAS.md); no atribuye autoría técnica y todos deben conocer el proyecto completo.

| Rol de exposición | Diapositivas | Tiempo aproximado | Preparación adicional |
|---|---|---|---|
| Matías Mcintire | D01–D03 | 1:50 | Problema, promesa original, componentes y límites; opera el computador durante la demo |
| Leonardo Aguilera | D04–D06 | 4:20 | Arquitectura, MicroPython, regla y demostración; Matías apoya la operación del computador |
| Roberto Villouta | D07–D10 | 3:25 | Mediciones, disponibilidad, objetivos y decisiones; prepara el respaldo de la demo |
| Alfredo San Juan | D11–D14 | 3:05 | Comparación de alternativas, aprendizajes y prioridades; controla el tiempo |

Todos deben practicar estas respuestas con sus propias palabras:

| Pregunta probable | Respuesta que debe dominar cualquier integrante |
|---|---|
| ¿Mide estrés o solo señales relacionadas? | El físico mide pulso y temperatura de contacto. El índice del pitch era experimental y simulado; no hay validación de estrés |
| ¿Por qué cambiaron el MAX30102? | Según la bitácora de conversación, no se obtuvo dentro del plazo y se permitió el reemplazo. El Pulse Sensor resolvió pulso, pero dejó fuera SpO₂ |
| ¿Por qué no se usa en la muñeca? | Tres ensayos tuvieron 0/12; el control con dedo dio 12/12. Falta resolver el montaje/sujeción de muñeca |
| ¿Qué parte decide y qué parte muestra? | El ESP32 calcula y valida BPM/temperatura; Python administra prueba/sesiones y el navegador presenta. Si hay integración nueva, explicar también regla LED y MQTT reales |
| ¿Por qué un dato por segundo no es un BPM nuevo por segundo? | El ADC se intenta leer cada 20 ms, el BPM se calcula cada 5 s, la temperatura convierte cada 2 s y el envío se hace cada segundo |
| ¿Qué pasa al quitar el dedo? | Se evalúa la calidad y se envía `null` si no hay BPM válido. Puede existir un panel de transición y recuperación lenta; no se garantiza ausencia instantánea en la misma fracción de segundo |
| ¿Por qué el umbral 1500 no se baja simplemente? | Se solapan amplitudes con dedo débil y sin dedo; bajarlo puede aceptar ruido. Es una limitación registrada, no un parámetro clínico |
| ¿El dashboard local equivale a Node-RED? | No. Son implementaciones diferentes. La pauta exige MQTT y el Node-RED de la sala; señalar si la demo nueva ya lo acredita o sigue pendiente |
| ¿Qué ocurre si se corta la red o se reinicia la placa? | Diferenciar pérdida de red de pérdida de USB/alimentación. La autonomía del pitch se probó en simulación; la recuperación física y el arranque permanente siguen pendientes salvo pruebas nuevas |
| ¿Los tres LED ya detectan estrés? | Se probaron como salidas; un programa separado usa rangos demostrativos de BPM. La app vigente los mantiene apagados. Una nueva regla de calidad tampoco es diagnóstico de estrés |
| ¿Qué significan −2,94 BPM y 73 %? | Diferencia media frente al conteo manual en tres tomas; 11/15 ventanas válidas. Son acuerdo y disponibilidad diferentes, con una sola persona y una referencia manual |
| ¿Qué se hizo con apoyo de IA y qué verificó el equipo? | La documentación reconoce asistencia en código y análisis. Explicar qué archivos se usaron, qué conexiones/pruebas verificó el equipo y qué código puede defender cada integrante; no atribuir validación física a un asistente |

### Anexos propuestos, fuera del tiempo principal

- **A01. Pitch y simulación:** A01/A02/A06/A07; índice, pesos y umbrales de histéresis identificados como simulados.
- **A02. Hardware y código:** mapa de GPIO, resistencias, lectura no bloqueante, filtros, P7/P8 y separación entre programa de LED y programa de dashboard.
- **A03. Pruebas y fallos:** tabla 29–31 completa, disponibilidad, prueba inicial física 0/12, simulaciones de tolerancia y problemas abiertos de pulso/GPIO 33.
- **A04. Reporte MQTT/Node-RED:** captura y carga útil de la nueva integración si existe; en caso contrario, arquitectura USB comprobada y brecha explícita. No reciclar el flujo de HiveMQ como prueba del servidor de sala.
- **A05. Fuentes y reproducibilidad:** nombres de archivos, fechas, programa exacto de la demo y procedimiento para repetirla. Acceder desde el índice sin recorrer todas las diapositivas.

## 10. Criterios para dar por lista la presentación posterior

- [ ] Los diez criterios aparecen en el guion; ninguna sección evaluada se omitió.
- [ ] Cada compromiso del pitch se contrasta con un resultado, una evidencia y un límite; los logros añadidos se distinguen de los objetivos originales.
- [ ] El diagrama, el código explicado y el programa de la demo corresponden a la misma versión real.
- [ ] MQTT/Mosquitto y Node-RED de la sala tienen evidencia nueva o se presentan expresamente como pendientes, con la consecuencia para la rúbrica.
- [ ] La decisión de calidad y la actuación demostradas no se presentan como una medición de estrés.
- [ ] Las fotos históricas, simulaciones, curvas calculadas y mediciones físicas están identificadas en pantalla y notas.
- [ ] Los resultados −2,94 BPM, 11/15 ventanas y 61/61 líneas conservan fecha, significado y alcance; no se mezclan con el resultado simulado 2/4 de A09.
- [ ] No se afirma que el HW-103 mide GSR, que se mide SpO₂/HRV o que existe una alerta personal que aún no se implementó.
- [ ] La demo tiene ensayo y respaldo auténtico; las fallas se explican sin ocultar el origen de los datos.
- [ ] La exposición completa, demo y transiciones incluidas, dura entre 10 y 15 minutos; las preguntas tienen sus 5 minutos aparte.
- [ ] Cualquier integrante responde sobre sensores, código, arquitectura, resultados y cambios.
- [ ] El HTML funciona sin dependencias externas de presentación, los controles son utilizables y no hay texto cortado.
- [ ] Se generó y revisó el PDF de respaldo y se comprobó la entrega en Blackboard antes de exponer.

**Límite de este encargo:** se preparó este plan y dos capturas del pitch anterior como recursos. No se creó `presentacion.htm`, no se modificó el prototipo ni se realizaron nuevas pruebas de sensores o de integración MQTT.
