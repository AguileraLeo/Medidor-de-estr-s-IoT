# Guion de exposición — Leonardo Aguilera, Matías Mcintire, Roberto Villouta y Alfredo San Juan

**Preparado:** 30-11-2026.  
**Presentación de referencia:** [plan de las 14 diapositivas](PLAN_PRESENTACION_FINAL.md).  
**Duración objetivo:** 12 minutos y 40 segundos, incluida la demostración; después, 5 minutos de preguntas.

El texto en citas es lo que se dice en voz alta. Las indicaciones entre corchetes son acciones y no se leen. Los tiempos incluyen señalar imágenes, cambiar de diapositiva y observar el prototipo; son una guía para ensayar, no una garantía de duración.

Este guion parte del estado documentado: sensores reales, comunicación USB y dashboard local. Al final se incluyen sustituciones para el caso de que, antes de exponer, se haya implementado y probado MQTT/Node-RED. Se ensaya una sola versión, correspondiente al sistema que efectivamente se mostrará.

## Reparto y coordinación

Leonardo concentra la arquitectura, el algoritmo y la demostración porque es quien más conoce el proyecto. Los otros tres presentan bloques completos con argumentos y resultados propios; todos deben practicar las preguntas del final.

| Persona | Diapositivas | Contenido | Tiempo del bloque |
|---|---|---|---|
| Matías Mcintire | D01–D03 | Presentación, problema, compromisos y componentes | 1:50 |
| Leonardo Aguilera | D04–D06 | Arquitectura real, código y demostración | 4:20 |
| Roberto Villouta | D07–D10 | Resultados, cumplimiento y cambios de objetivos | 3:25 |
| Alfredo San Juan | D11–D14 | Valoración, aprendizajes, prioridades y cierre | 3:05 |
| **Total** | **D01–D14** | **Demostración incluida** | **12:40** |

**Durante la demostración:** Leonardo manipula el sensor y explica; Matías maneja el computador y cambia entre dashboard y diapositivas; Roberto tiene preparado el respaldo y los resultados; Alfredo controla el tiempo. Dejar la pantalla de respaldo lista antes de comenzar. No abrir dos programas que intenten ocupar el mismo puerto serie.

## D01. Del diseño simulado al prototipo físico

**Habla Matías · 0:25 · acumulado 0:25.**

[Mostrar la portada con los cuatro nombres actuales. Mirar al público antes de comenzar.]

> Buenos días. Somos Alfredo San Juan, Leonardo Aguilera, Matías Mcintire y Roberto Villouta, y presentamos el Medidor de Estrés IoT.
>
> Partimos de una simulación y avanzamos hacia un prototipo con sensores reales. Vamos a mostrar qué construimos, qué resultados obtuvimos y cuánto de la propuesta inicial logramos cumplir.

## D02. ¿Qué prometimos resolver?

**Habla Matías · 0:40 · acumulado 1:05.**

[Señalar la captura del pitch anterior; identificarla como propuesta inicial.]

> Nuestra pregunta inicial fue: ¿cómo observar cambios en las señales del cuerpo y avisar a tiempo, sin depender de Internet?
>
> Propusimos un dispositivo de muñeca que midiera varias señales, las comparara con el reposo de cada persona y activara una alerta local. Además, enviaría los datos a un panel de supervisión.
>
> Ese era el compromiso del pitch. Para evaluar el resultado, vamos a distinguir lo que funcionó en simulación, lo que probamos con hardware y lo que todavía falta completar.

## D03. Qué construimos y qué mide

**Habla Matías · 0:45 · acumulado 1:50.**

[Señalar el ESP32, el Pulse Sensor y la sonda de temperatura en las imágenes o en el montaje.]

> El prototipo utiliza un ESP32 con MicroPython y dos sensores operativos. El Pulse Sensor se conecta al pin 34 y permite calcular las pulsaciones por minuto con el dedo apoyado. El DS18B20 utiliza el pin 27 y mide temperatura de contacto.
>
> También montamos y probamos tres LED, aunque la aplicación actual los mantiene apagados. El módulo evaluado para conductancia no produjo una medición válida.
>
> La parte comprobada es, entonces, la adquisición de pulso y temperatura. Leonardo explicará cómo se procesan y cómo llegan a la pantalla.

## D04. Cómo quedó realmente el sistema

**Habla Leonardo · 0:55 · acumulado 2:45.**

[Recorrer el diagrama final de izquierda a derecha. Si no hubo una integración nueva, el diagrama debe mostrar USB y la aplicación local.]

> En la versión física, los sensores entregan sus señales al ESP32. Allí se calcula el pulso y se comprueba la temperatura. Después, los datos viajan por USB a un programa Python, que los muestra en el navegador. La aplicación de monitoreo también permite guardar sesiones en archivos locales.
>
> Esto cambió respecto del pitch: el profesor no contaba con una pieza de alimentación para el ESP32. Optamos por USB para alimentarlo desde el computador y transmitir los datos. El prototipo utiliza MicroPython.
>
> Hay una diferencia pendiente con la pauta final: exige reportar por MQTT al Node-RED de la sala. El dashboard local que tenemos no acredita esa integración. Este diagrama representa el recorrido que sí comprobamos.

## D05. Sensar, decidir, actuar y reportar

**Habla Leonardo · 1:05 · acumulado 3:50.**

[Señalar los cuatro bloques y el fragmento real de código. No leer nombres de variables uno por uno.]

> El ciclo empieza al sensar. El programa intenta leer el pulso cada veinte milisegundos. La temperatura se convierte cada dos segundos, sin detener durante esa espera el muestreo del pulso.
>
> Después viene la decisión: comprobar si la señal permite calcular un BPM válido. Revisamos su amplitud, si hay suficientes intervalos entre latidos, su regularidad y si llegaron latidos nuevos. El BPM se calcula cada cinco segundos.
>
> En la actuación todavía hay una separación: probamos los LED con otro programa, pero no están integrados en la aplicación actual.
>
> Finalmente, reportamos una línea de datos por segundo. Si la lectura es inválida, enviamos un dato nulo. La decisión que sí está implementada es sobre calidad de lectura; la clasificación personal de estrés sigue pendiente.

## D06. Demostración: contacto, pérdida y recuperación

**Explica Leonardo · opera el computador Matías · 2:20 · acumulado 6:10.**

[Preparar el contacto del dedo antes de llegar a esta diapositiva. Mantener el montaje sobre una mesa firme. La demostración base es USB/local; usar las sustituciones del final únicamente si se probó la integración de red.]

### 0:00–0:20 — Identificar la versión demostrada

[Matías cambia al dashboard. Leonardo muestra el montaje sin mover sus conexiones.]

> Vamos a mostrar la versión con sensores reales y comunicación USB. Aquí está el prototipo y aquí está el dashboard local. Observaremos una lectura con contacto, qué ocurre al retirar el dedo y cómo se recupera la señal.

### 0:20–0:45 — Mostrar una lectura válida

[Esperar a que aparezca un panel válido. Decir el texto siguiente solo cuando sea visible. Si no aparece, usar la contingencia.]

> Ahora tenemos un BPM válido y una temperatura de contacto. También podemos ver la calidad y la antigüedad del panel. Aunque la pantalla recibe datos cada segundo, el BPM se renueva cada cinco segundos.

### 0:45–1:05 — Retirar el dedo

[Leonardo retira el dedo sin mover el sensor ni los cables. Observar la siguiente evaluación del panel.]

> Voy a retirar el dedo. El sistema evalúa la ventana de lectura, así que el cambio puede tardar unos segundos. Cuando la señal deja de ser válida, el pulso debe aparecer como ausente; la temperatura puede seguir llegando.

### 1:05–1:40 — Recuperar el contacto

[Volver a apoyar el dedo suavemente. Dejar unos segundos de silencio para observar. No afirmar que se recuperó hasta verlo en pantalla.]

> Vuelvo a apoyar el dedo. El cálculo necesita reunir latidos suficientes y regulares. Por eso la recuperación puede requerir más de una ventana. Vamos a observar cuándo aparece un panel nuevo válido.

[Si se recupera, señalar el panel. Si sigue inválido, decir: “La señal todavía no reúne las condiciones de validez; el sistema la mantiene como ausente”. Pasar al respaldo si impide continuar.]

### 1:40–2:00 — Mostrar el reporte

[Matías señala los campos de calidad, número de panel o recencia disponibles en el dashboard. Abrir el registro de esa ejecución solo si está preparado.]

> Aquí distinguimos dos situaciones: perder el contacto del dedo y perder la comunicación. Si siguen llegando temperatura y mensajes, el enlace continúa funcionando aunque no haya un BPM válido.

### 2:00–2:20 — Cerrar la demostración

[Matías vuelve a D07. Leonardo deja el sensor estable.]

> Esta prueba muestra cómo adquirimos, evaluamos y presentamos las lecturas. La integración de la salida física y del reporte MQTT sigue siendo un trabajo pendiente en esta versión. Roberto mostrará ahora los resultados de las pruebas registradas.

## D07. Resultados: acuerdo y disponibilidad

**Habla Roberto · 1:00 · acumulado 7:10.**

[Señalar primero el gráfico manual/prototipo y después la cantidad de ventanas válidas. No leer todas las cifras de la tabla.]

> Para evaluar el pulso, comparamos el prototipo con un conteo manual de treinta segundos. En las pruebas 29, 30 y 31, el promedio quedó 2,94 pulsaciones por minuto por debajo del conteo. Las tres cumplieron el criterio del proyecto de una diferencia de hasta cinco BPM.
>
> Pero acuerdo y disponibilidad son cosas distintas: solo once de quince ventanas entregaron un BPM válido. Las otras cuatro se descartaron por señal débil o inestable.
>
> En otra prueba corta del dashboard recibimos 61 de 61 líneas y doce paneles válidos, con coincidencia entre datos y pantalla. Son resultados de una persona en reposo, con el dedo; no demuestran todavía funcionamiento cotidiano ni medición de estrés.

## D08. Objetivos: sensores y uso en muñeca

**Habla Roberto · 0:40 · acumulado 7:50.**

[Recorrer las cuatro filas de la primera matriz.]

> Frente a los objetivos del pitch, el pulso y la temperatura funcionaron en las condiciones de ensayo.
>
> El reemplazo del MAX30102 por el Pulse Sensor dejó fuera la medición de oxígeno. La conductancia no produjo lecturas válidas y tampoco validamos HRV ni movimiento.
>
> El uso en muñeca sigue pendiente: hicimos tres intentos sin BPM válidos y el control con dedo volvió a funcionar. Por eso podemos defender las pruebas con dedo, pero todavía no el uso continuo en una pulsera.

## D09. Objetivos: decisión, alertas y supervisión

**Habla Roberto · 0:40 · acumulado 8:30.**

[Señalar la segunda matriz y distinguir los logros añadidos.]

> La línea base personal, el índice y la histéresis se trabajaron en simulación; no están validados en el prototipo físico. La prueba inicial de la aplicación comprueba calidad de señal, pero no calibra estrés.
>
> También siguen pendientes la alerta personal, su autonomía y el reporte físico por MQTT a Node-RED, con estados y recalibración remota.
>
> Como avance adicional, implementamos perfiles e historial local, principalmente probados en simulación. Son funciones útiles, pero no equivalen a cumplir los objetivos de alerta y supervisión originales.

## D10. Tres problemas que cambiaron el proyecto

**Habla Roberto · 1:05 · acumulado 9:35.**

[Señalar problema → decisión → consecuencia en cada columna.]

> Hubo tres cambios importantes.
>
> Primero, según la bitácora de trabajo, el MAX30102 no se consiguió dentro del plazo. Se eligió el Pulse Sensor y pudimos medir pulso real, pero perdimos la posibilidad de medir oxígeno con ese componente.
>
> Segundo, aparecieron dobles conteos, movimiento y señales débiles. Ajustamos el umbral, incorporamos filtros y exigimos latidos recientes. Eso mejoró las pruebas, pero también dejó ventanas sin BPM y problemas de transición por resolver.
>
> Tercero, el profesor no contaba con una pieza de alimentación para el ESP32. Elegimos USB en lugar de Wi-Fi para alimentar y comunicar el equipo desde el computador. La aplicación local permitió guardar mediciones, pero MQTT quedó pendiente.
>
> Estas decisiones hicieron avanzar el prototipo y también redujeron su alcance inicial. Alfredo explicará qué valor tiene el resultado y qué deberíamos hacer después.

## D11. Qué resuelve y qué alternativa conviene

**Habla Alfredo · 1:00 · acumulado 10:35.**

[Señalar la comparación entre conteo manual, adquisición automática local y supervisión por red.]

> La pregunta es si el resultado responde al problema original y si valió la pena automatizarlo.
>
> Un conteo manual sirve para una comprobación puntual y requiere pocos recursos. Sin embargo, no genera por sí solo una serie continua ni guarda automáticamente las pérdidas de señal.
>
> Nuestro prototipo aporta adquisición repetida, visualización y registro. La supervisión por red permitiría consultar el sistema desde el panel de la sala, pero añade una integración que todavía debemos cerrar.
>
> Por lo tanto, sí avanzamos en obtener y registrar señales del cuerpo bajo condiciones controladas. Todavía no demostramos el aviso personal de estrés ni el uso diario en muñeca. El valor actual es la base de medición, con sus límites identificados.

## D12. Qué aprendimos en técnica y equipo

**Habla Alfredo · 1:00 · acumulado 11:35.**

[Mostrar primero los aprendizajes técnicos y luego los de coordinación.]

> El aprendizaje técnico principal fue que mostrar un número no basta: hay que justificar cuándo ese número es válido. Una señal puede variar por contacto o movimiento y producir un resultado engañoso.
>
> También aprendimos a separar los tiempos del sistema. Leer el pulso, convertir temperatura, calcular BPM y actualizar la pantalla son tareas diferentes; esperar una conversión no debe detener el muestreo.
>
> En el trabajo del equipo nos sirvió probar un componente antes de integrarlo, conservar las versiones que funcionaban y coordinar los ensayos con avisos y cronómetro.
>
> Además, debimos contrastar antes el avance con la pauta. Tener un dashboard local no resolvía el requisito de MQTT y Node-RED. Esa revisión debe acompañar el desarrollo, no quedar para el final.

## D13. Qué haríamos después, en qué orden

**Habla Alfredo · 0:40 · acumulado 12:15.**

[Señalar las tres prioridades, sin leer todos los pendientes del repositorio.]

> Continuaríamos en tres prioridades.
>
> Primero, cerrar el ciclo de demostración: integrar la salida física y comprobar MQTT con el Node-RED de la sala.
>
> Segundo, mejorar la repetibilidad del pulso y completar la prueba inicial corregida y un monitoreo prolongado.
>
> Tercero, retomar la línea base y las alertas personales; después, la muñeca y los sensores adicionales. Cada incorporación debe tener una prueba propia antes de presentarla como parte del sistema. Ese orden evita ampliar funciones sobre lecturas todavía poco confiables.

## D14. Resultado final y límites

**Habla Alfredo · 0:25 · acumulado 12:40.**

[Mirar al público. Mantener la diapositiva final visible durante las preguntas.]

> Construimos y probamos una base de adquisición de pulso y temperatura con ESP32. También identificamos qué objetivos del pitch siguen pendientes.
>
> El siguiente avance debe convertir esa base en un ciclo integrado y más repetible, con evidencia para cada función. Ese es el resultado que podemos defender hoy. Muchas gracias. Quedamos atentos a sus preguntas.

## Qué decir si falla la demostración

Estas frases reemplazan la parte de D06 que no pudo completarse. No deben leerse todas ni añadirse después de una demo exitosa.

**Si no aparece un BPM válido — Leonardo:**

> En este intento la señal no está cumpliendo las condiciones de validez. El sistema la deja como ausente. Vamos a pasar al respaldo para mostrar el comportamiento registrado y mantener el tiempo de exposición.

[Matías cambia al respaldo. Dedicar como máximo 20 s a una comprobación previamente ensayada; no cambiar umbrales en vivo.]

**Si se muestra un video real obtenido antes de exponer — Leonardo:**

> Este video corresponde al ensayo de la misma versión, realizado el [fecha del ensayo]. Permite ver la secuencia que no pudimos completar ahora. Lo presentamos como respaldo grabado, no como una ejecución en vivo.

[Completar la fecha antes de ensayar. Usar esta frase solo si existe ese video y se conoce su versión.]

**Si solo se cuenta con los registros históricos — Leonardo:**

> Vamos a mostrar los registros de las pruebas del 28 y 29 de noviembre. Respaldan la adquisición de sensores y la comunicación local de esas versiones. No prueban una integración MQTT posterior ni reemplazan la demostración en sala.

**Si se usa una captura de tolerancia con datos simulados — Leonardo:**

> Esta captura corresponde a una simulación en el computador. Sirve para explicar cómo la aplicación trata una lectura inválida y una pérdida de comunicación; no es una medición física del participante.

**Para retomar la exposición — Leonardo:**

> La limitación de esta demostración queda señalada. Ahora Roberto presentará los resultados medidos que sí tenemos documentados.

## Sustituciones si se completa MQTT/Node-RED antes de exponer

Usar estas variantes solo después de una prueba real de la versión que se llevará a la sala. Actualizar también las diapositivas, el diagrama y la matriz de objetivos del plan. No añadir estos párrafos al texto base: **reemplazan los pasajes afectados** y deben respetar sus tiempos.

### D04 — Leonardo: arquitectura de red

**Si publica directamente el ESP32:**

> En la versión que demostramos, los sensores llegan al ESP32 con MicroPython. El equipo procesa las lecturas y publica por Wi-Fi y MQTT al broker Mosquitto del curso. Node-RED se suscribe y muestra los datos en el dashboard del grupo. La aplicación USB quedó como herramienta de las pruebas anteriores. Este es el recorrido que comprobamos en el ensayo final.

**Si publica un PC intermediario, en una solución admitida para la entrega:**

> En esta versión el ESP32 entrega los datos por USB al computador. El programa del PC los publica por MQTT al broker Mosquitto del curso, y Node-RED los muestra en el dashboard del grupo. El computador es un intermediario necesario: la publicación no sale directamente del ESP32. El diagrama incluye ese paso porque forma parte de la versión ensayada.

[Elegir solo la variante que corresponda. No afirmar que se eliminó la aplicación USB si sigue participando en el recorrido.]

### D05 — Leonardo: actuación integrada

Solo si se implementó y probó la regla de calidad propuesta en el plan, sustituir el párrafo de actuación por:

> La actuación indica calidad de adquisición: si hay BPM válido y temperatura reciente, encendemos el LED verde. Si no se cumple, lo apagamos y reportamos el motivo. Esta luz informa sobre la lectura disponible; no clasifica estrés.

Si la regla ensayada es otra, describir esa regla exacta y su código. Los rangos demostrativos de BPM de un programa anterior no deben presentarse como una línea base personal.

### D06 — Leonardo: inicio y reporte de la demo

**Apertura alternativa:**

> Vamos a mostrar el prototipo reportando por MQTT al Node-RED de la sala. Aquí está el dashboard del grupo. Seguiremos el mismo dato desde la adquisición hasta su reporte y observaremos la pérdida y recuperación del contacto.

**En 1:40–2:00, sustituir el párrafo de reporte:**

> Aquí vemos el mensaje publicado en el tópico del grupo y el dato recibido en Node-RED. Vamos a comparar su secuencia, calidad y valores con el panel. Así comprobamos el reporte de esta ejecución y distinguimos la señal inválida de una pérdida de comunicación.

**Cierre alternativo, si también se demostró la actuación:**

> En este ensayo mostramos adquisición, decisión de calidad, salida física y reporte. Eso completa el ciclo técnico de esta versión. Roberto contrastará ahora este avance con los resultados y con el objetivo original de alerta personal.

### D09 — Roberto: actualizar únicamente lo demostrado

Si se completó el reporte MQTT, reemplazar la oración sobre esa integración pendiente por:

> En la versión final sí comprobamos el reporte por MQTT y el dashboard de Node-RED. La alerta personal de estrés, su autonomía, los estados de conexión del pitch y la recalibración remota deben evaluarse por separado: publicar datos no demuestra automáticamente esas funciones.

[Si además se validó alguna de esas funciones, describir su resultado concreto. La línea base, el índice y la histéresis siguen siendo solo simulados mientras no tengan prueba física.]

### D10 y D12 — Roberto y Alfredo: explicar el cambio sin dejar el estado desactualizado

En D10, sustituir el tercer caso por:

> Tercero, elegimos USB porque el profesor no contaba con una pieza de alimentación para el ESP32. El computador permitió alimentar el equipo y registrar los datos. Antes de esta entrega retomamos la integración de red y comprobamos el recorrido que acabamos de mostrar.

En D12, sustituir las últimas dos oraciones por:

> También aprendimos a revisar la pauta durante el desarrollo: el dashboard local no cubría el reporte exigido. Esa diferencia nos obligó a completar y ensayar la integración de red antes de exponer.

### D13 — Alfredo: prioridades después de la integración

Si red y actuación ya se completaron, sustituir el primer hito pendiente por:

> Primero, repetir el ciclo integrado en sesiones prolongadas y comprobar su recuperación ante pérdida de señal y comunicación. Después, mejorar la repetibilidad del pulso y retomar la línea base y las alertas personales.

[Actualizar la lámina de prioridades para que no muestre como pendiente lo demostrado. Mantener el guion total dentro de 10–15 minutos.]

## Preparación de preguntas para las cuatro personas

Las referencias de persona indican quién prepara inicialmente la respuesta con más detalle; cualquiera debe poder contestarla. Leonardo puede completar un aspecto técnico después de que otro responda, sin asumir todas las preguntas.

| Pregunta probable | Respuesta breve para practicar | Referencia de preparación |
|---|---|---|
| ¿El proyecto mide estrés? | Hoy el físico mide pulso y temperatura de contacto. La clasificación personal de estrés sigue pendiente de implementación y validación; el índice anterior pertenece a la simulación | Todos |
| ¿Qué hace el ESP32 y qué hace el PC? | El ESP32 adquiere y valida sensores. En la versión USB, el PC recibe y presenta; la app también administra sesiones. Si hubo una versión MQTT, explicar su recorrido real | Leonardo |
| ¿Por qué eligieron Pulse Sensor? | La bitácora registra dificultades para conseguir el MAX30102 a tiempo. El reemplazo permitió medir pulso, pero dejó fuera SpO₂ | Matías |
| ¿Por qué no funciona en la muñeca? | Tres ensayos no produjeron paneles válidos; el control con dedo sí. El montaje y la sujeción de muñeca siguen por resolver | Matías |
| ¿Qué significa el error medio de −2,94 BPM? | En tres tomas, el promedio del prototipo quedó por debajo del conteo manual. Cumplió el criterio de diferencia de cinco BPM del proyecto; no equivale a precisión clínica ni a ‘95 % de exactitud’ | Roberto |
| ¿Por qué descartan lecturas con el dedo puesto? | Una lectura puede no tener amplitud o regularidad suficiente. En las pruebas 29–31 fueron válidas once de quince ventanas; no se rellenan las cuatro restantes | Roberto |
| ¿Por qué no bajan el umbral de amplitud? | Los rangos de señal débil con dedo y ruido sin dedo se solapan. Bajarlo puede aumentar falsos positivos; hay que probar cualquier cambio | Leonardo |
| ¿La línea base del detector es el reposo personal? | No. La referencia adaptativa usada para detectar latidos sigue la señal óptica. La calibración personal para un índice de estrés es otra función y aún no está implementada en físico | Leonardo |
| ¿Qué pasa si se retira el dedo o se desconecta USB? | Retirar el dedo invalida el pulso después de evaluar la ventana. Desconectar USB puede reiniciar el equipo y requerir relanzar la medición. Son fallas diferentes | Leonardo |
| ¿La prueba inicial de 60 s calibra estrés? | Comprueba calidad: al menos nueve de doce BPM válidos, 90 % de temperatura y 90 % de recepción, además de controles de sincronización. No calibra estrés | Roberto |
| ¿Qué funciones de la aplicación se probaron en simulación? | Perfiles, historial, guardado y recuperación, entre otras. Se informaron 44 comprobaciones de API y seis escenarios de tolerancia. Eso no acredita sesiones largas con hardware | Alfredo |
| ¿Por qué automatizar? | Para adquirir y registrar series y eventos con más continuidad que un conteo manual. El conteo sigue siendo útil como referencia; la utilidad de una alerta cotidiana aún debe demostrarse | Alfredo |
| ¿Por qué hay una tarjeta de sudoración? | Es una demostración simulada y está rotulada como tal. El HW-103 no produjo lecturas válidas y la tarjeta no demuestra GSR real | Todos |
| ¿Qué falta para cumplir el reporte de la pauta? | Si no hubo prueba nueva, MQTT y Node-RED de la sala siguen pendientes. Si se completaron, explicar broker, tópico, editor/dashboard y el mensaje de la prueba real, sin inventar parámetros | Todos |

## Ensayo final

Hacer una primera vuelta con el texto completo y una segunda usando solo palabras clave. Matías practica problema y componentes; Leonardo, el recorrido del dato y la demo; Roberto, diferencia media, ventanas válidas y objetivos; Alfredo, valoración y prioridades.

Comprobar los cambios de persona en **1:50, 6:10 y 9:35**, y el cierre en torno a **12:40**. Si hace falta recortar, reducir ejemplos y transiciones; conservar el contraste de objetivos y las conclusiones. Practicar una vuelta con falla de demo y otra ronda en que cada integrante responda una pregunta de un bloque ajeno.

**Antes de exponer:** elegir la versión USB o la variante integrada, quitar del libreto de ensayo los textos que no correspondan y comprobar que diapositivas, guion y prototipo describen el mismo sistema. Este guion acompaña el plan; no crea todavía la presentación HTML.
