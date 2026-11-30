# Bitácora del proyecto — Medidor de Estrés IoT

**Fecha de actualización:** 29 de noviembre de 2026  
**Período documentado:** noviembre de 2026, desde la búsqueda de componentes hasta la preparación de la ampliación del circuito.  
**Tipo de proyecto:** prototipo universitario de electrónica y programación.  
**Estado:** dos sensores operativos y dashboard conectado; estabilización del pulso y ampliación del hardware pendientes.

> Esta bitácora resume la conversación de trabajo entre Leonardo, ChatGPT (Orion) y Claude Code. Está escrita para entender el proyecto, retomar las tareas y explicar su evolución, sin tener que leer todo el chat. No es una certificación médica ni eléctrica.

## Índice

1. Descripción y objetivos
2. Equipo y metodología
3. Estado actual
4. Componentes y conexiones
5. Historial cronológico de cambios y eventos
6. Resultados de las pruebas
7. Dashboard y funcionamiento del semáforo
8. Decisiones y problemas pendientes
9. Ampliación: GSR casero y LEDs
10. Archivos y documentación
11. Plan de continuación
12. Alcance y limitaciones de la bitácora

---

## 1. ¿De qué trata el proyecto?

El Medidor de Estrés IoT es un prototipo académico que utiliza una placa ESP32 para obtener señales relacionadas con el estado fisiológico de una persona. La idea es mostrar las mediciones en un panel visual (dashboard) y utilizar un semáforo que represente cambios respecto de una referencia individual.

El diseño contempla tres variables principales:

- **Pulso:** estimación de las pulsaciones por minuto (BPM) con un sensor óptico.
- **Temperatura:** lectura de una sonda DS18B20, que registra la temperatura de la propia sonda y puede responder al contacto con la piel.
- **Actividad electrodérmica:** cambios en la conductancia eléctrica de la piel, relacionados con la actividad de las glándulas sudoríparas. Se busca incorporar un sensor GSR casero, idealmente en la muñeca.

Originalmente las alertas iban a representarse mediante tres LEDs físicos. Más adelante se decidió sustituirlos por un semáforo dentro del dashboard. En las últimas conversaciones se volvió a plantear añadir los LEDs al circuito junto con el GSR, recuperando las características iniciales sin perder la interfaz digital.

### Objetivo final

Construir un circuito que obtenga datos reales de los tres sensores, los transmita al dashboard y permita representar estados experimentales mediante colores. Como ampliación, se pretende que los LEDs físicos reproduzcan los estados del semáforo digital.

**Límite importante:** las señales del pulso, la temperatura y la conductancia de la piel no identifican por sí solas el estrés. Pueden variar por actividad física, temperatura ambiental, movimiento, contacto con el sensor y otros factores. El sistema será demostrativo y no un instrumento de diagnóstico clínico.

## 2. Equipo y metodología

| Participante | Responsabilidad |
|---|---|
| Leonardo | Realizar las conexiones físicas, conseguir materiales, ejecutar las pruebas de contacto y tomar decisiones del proyecto. |
| ChatGPT (Orion) | Orientación electrónica, revisión de conexiones, análisis de resultados, planificación y elaboración de instrucciones para Claude. |
| Claude Code | Inspeccionar y programar los archivos locales, comunicarse con el ESP32, ejecutar pruebas autorizadas, analizar registros y documentar los cambios. |
| Profesor | Facilitar materiales y revisar aspectos técnicos y de seguridad del montaje universitario. |

Se acordó trabajar por etapas: conectar un componente, probarlo de manera individual, revisar los resultados y solo después integrarlo. Los programas que funcionan deben conservarse y los cambios experimentales deben probarse en copias. Claude no debe borrar la memoria, reinstalar firmware ni sobrescribir `main.py` sin autorización.

Las fotografías y dibujos de la protoboard sirven para comunicarse sobre el cableado. Como algunas imágenes generadas presentaban errores en los nombres y posiciones de los pines, la referencia definitiva es la placa real, sus etiquetas y las conexiones comprobadas. Siempre se debe desconectar la alimentación antes de modificar el montaje.

## 3. Estado actual del proyecto

| Área | Estado al cierre de la conversación | Evidencia o pendiente |
|---|---|---|
| ESP32 y MicroPython | Funcional | Comunicación comprobada en COM3. |
| Pulse Sensor | Funcional en condiciones controladas | Las pruebas 29–31 cumplen la tolerancia acordada, pero hay ventanas inválidas y lecturas altas sin explicación confirmada. |
| DS18B20 | Validado funcionalmente | Detectado en GPIO27; respondió al calentamiento. |
| Integración de pulso y temperatura | Funcional, con mejoras pendientes | Ambos sensores se leen simultáneamente. |
| Dashboard web local | Funcional | Recibe datos reales por USB a través de un puente en el computador. |
| Semáforo digital | Implementado, sin alertas automáticas activas | Permanece gris porque no se han definido criterios. |
| GSR casero | En planificación | Falta inventario del laboratorio, diseño, revisión de seguridad, montaje y calibración. |
| HW-103 prestado | No integrado | Detector de agua; no equivale a un GSR. |
| LEDs físicos | Reconsiderados; sin instalar | Se conocen los pines propuestos; falta confirmar materiales disponibles e integrarlos si se mantiene la ampliación. |
| Programa final `main.py` | Pendiente | Según los últimos informes, sigue siendo el programa básico de prueba de la primera etapa. |
| Comunicación inalámbrica | No implementada | El enlace actual es USB/COM3. |
| Versión experimental de estabilización | Instrucciones entregadas | No se recibió un informe posterior que confirme su creación o ejecución. |

**Fase actual:** el sistema de dos sensores y su dashboard ya tienen una base funcional. En software se está preparando una mejora de la calidad de las mediciones. En hardware, la prioridad más reciente es reunir los materiales para ampliar el circuito con el tercer sensor y, si se confirma, los LEDs.

No se ha comprobado si el puente serie continúa encendido al 29 de noviembre. El último informe de Claude decía que ocupaba COM3; se deberá verificar al retomar el proyecto.

## 4. Componentes y conexiones

### 4.1. Hardware ya utilizado

- ESP32 de desarrollo, de 38 pines, identificado por Claude como ESP32-D0WD-V3, con conversor USB CP2102.
- Protoboard, cables Dupont y cable micro-USB.
- Pulse Sensor óptico circular de tres cables, en reemplazo del MAX30102.
- DS18B20 impermeable con sonda metálica y tres conductores.
- Resistencia de 2,2 kΩ para el DS18B20.
- Computador con Windows, Visual Studio Code, MicroPython y Claude Code.

### 4.2. Cableado utilizado y probado

| Componente | Cable o terminal | Conexión ESP32 |
|---|---|---|
| Pulse Sensor | Morado (S, señal) | GPIO34 / G34 |
| Pulse Sensor | Gris (+) | 3V3 |
| Pulse Sensor | Blanco (−) | GND |
| DS18B20 | Amarillo (DATA) | GPIO27 / G27 |
| DS18B20 | Rojo (VCC) | 3V3 |
| DS18B20 | Negro (GND) | GND |
| Resistencia de 2,2 kΩ | Pull-up | Entre GPIO27 y 3V3 |
| Dupont rojo | Distribución de alimentación | Desde 3V3 hacia el riel positivo de la protoboard |

La resistencia del DS18B20 mantiene la línea de datos en nivel alto cuando no está transmitiendo. No va entre 3V3 y GND. Se utilizó una de 2,2 kΩ porque era la disponible y las pruebas del sensor fueron exitosas.

La alimentación de los dos sensores se distribuyó mediante un tramo del riel lateral de la protoboard; los negativos se conectaron al GND común. Como Leonardo no tenía multímetro, se revisaron las conexiones mediante fotografías, descripción del montaje y pruebas funcionales. Esto no reemplaza la comprobación eléctrica de continuidad y de ausencia de cortocircuitos.

### 4.3. Pines propuestos para la ampliación

| Componente | GPIO | Estado |
|---|---|---|
| GSR casero | GPIO33 (ADC1) | Propuesto, no conectado; depende del circuito de protección y acondicionamiento. |
| LED verde | GPIO18 | Aprobado para el diseño anterior, no instalado. |
| LED amarillo | GPIO19 | Aprobado para el diseño anterior, no instalado. |
| LED rojo | GPIO21 | Aprobado para el diseño anterior, no instalado. |
| Tierra común de los LEDs | GND entre G19 y G21 | Propuesto para los tres LEDs. |

Cada LED necesita su propia resistencia en serie, de 220 Ω según el inventario original. Se eligieron los GPIO18, 19 y 21 para mantener el cableado de las luces separado de los sensores. Si se retoma el montaje, hay que verificar que los agujeros correspondientes sean accesibles.

---

## 5. Historial cronológico de cambios y eventos

### Etapa A — Búsqueda y cambio de componentes (primera mitad de noviembre)

El diseño inicial contemplaba un MAX30102 para medir pulso y estimar saturación de oxígeno. Se buscaron opciones en tiendas físicas de Santiago, en el sector San Diego, en Mercado Libre y en tiendas electrónicas en línea. Las opciones encontradas no ofrecían una entrega confirmada dentro del plazo original del lunes 16 de noviembre.

El profesor permitió sustituir componentes. Se evaluaron el MAX30100, el AD8232 y el Pulse Sensor óptico. Finalmente se consiguió el Pulse Sensor circular de tres cables, más sencillo de utilizar con la ESP32.

**Decisión:** abandonar el MAX30102 y medir el pulso con el Pulse Sensor. Se dejó fuera la saturación de oxígeno (SpO₂), porque el reemplazo no puede medirla. La variabilidad del pulso tampoco quedó validada como medida de HRV.

### Etapa B — Configuración del ESP32 (sesiones iniciales)

Claude Code instaló MicroPython v1.29.0 (compilación ESP32_GENERIC del 24-08-2026, según su informe). La primera grabación se interrumpió al 33 % después del borrado de la memoria. La repetición, manteniendo BOOT durante la escritura, terminó con verificación correcta del firmware.

Se confirmó el arranque normal del ESP32, el puerto COM3, la respuesta de MicroPython y la ejecución de `main.py`, que imprimía mensajes de prueba. En una revisión posterior también se verificaron una suma sencilla y una pausa de un segundo.

**Decisión:** conservar el firmware funcional y evitar reinstalarlo o borrar la memoria en cada sesión. Usar `mpremote run` para ejecutar pruebas desde el computador sin reemplazar el programa permanente.

### Etapa C — Montaje y validación individual del Pulse Sensor (16–17 de noviembre)

Se identificaron los tres cables por las fotografías y las marcas de la placa: morado a señal, gris a positivo y blanco a tierra. Se escogió GPIO34 para recibir la señal analógica. Hubo varias revisiones fotográficas por confusión entre los pines G12 y GND; Leonardo confirmó que el blanco estaba conectado realmente a GND.

En las primeras pruebas, la señal era relativamente estable sin dedo (variación aproximada de 270–670 unidades ADC), y aumentaba con el dedo (1.330–2.320 unidades). El sensor mostraba oscilaciones compatibles con los latidos.

Posteriormente se utilizó `prueba_bpm.py`, que convierte la señal en pulsaciones por minuto. Una comparación inicial obtuvo 67–75 BPM frente a 68 BPM de un conteo manual. Las notas de Claude también mencionaban una sesión anterior con 89–98 BPM frente a 88 manuales.

**Decisión:** mantener GPIO34, utilizar una mesa firme y evitar la presión excesiva o el movimiento del dedo.

### Etapa D — Montaje y validación del DS18B20 (17 de noviembre)

Se detectó que GPIO4 no tenía un agujero libre accesible en la protoboard. Se cambió la conexión de datos a GPIO27 y se adaptó una copia del programa de temperatura. El original con GPIO4 se conservó.

Se organizó la alimentación compartida en el riel positivo y se conectó una resistencia de 2,2 kΩ entre datos y 3V3. Las conexiones se revisaron usando fotos y dibujos con la placa horizontal y el micro-USB a la izquierda.

Claude detectó un dispositivo 1-Wire, identificado como DS18B20. En una prueba inicial obtuvo 20,1 °C de manera estable durante 12 lecturas. En la prueba de calentamiento la temperatura aumentó de 21,9 a 27,7 °C y después descendió a 27,1 °C.

**Decisión:** dar por validada la detección y respuesta térmica del sensor. No asumir que la sonda mide la temperatura corporal interna.

### Etapa E — Integración inicial y aparición de ruido (17 de noviembre)

Se creó `prueba_integracion.py` para leer ambos sensores simultáneamente. El pulso necesita mediciones rápidas, mientras que el DS18B20 tarda hasta 750 ms en realizar su conversión. Se organizó el programa para que la espera de la temperatura no detenga las lecturas de pulso.

Las primeras pruebas integradas mostraron una frecuencia cardíaca coherente, temperaturas estables y unas 246–248 muestras de pulso cada cinco segundos. Una comparación posterior obtuvo 63,8 BPM del programa frente a 64 BPM contados manualmente.

Sin embargo, otras mediciones perdieron la señal y mostraron valores de 98 y 110 BPM que resultaron sospechosos en su contexto. Se cambió el mensaje de error por un aviso de señal débil y se incorporó un filtro de regularidad de los intervalos. También se planteó reiniciar el cálculo cuando se pierde la señal para evitar mezclar datos antiguos y nuevos.

Una prueba posterior con el filtro no consiguió BPM válidos. En una medición analógica se observó una oscilación anormal de unos 3,0–3,4 segundos, con variaciones reportadas de aproximadamente 22.405–36.553 unidades ADC.

**Decisión:** detener la ampliación de hardware y diagnosticar primero la señal del pulso. Se guardó el contexto para retomar el trabajo en otra sesión.

### Etapa F — Recuperación de la señal (19 de noviembre, según los informes)

Se retomó el proyecto y se organizó la documentación. En una prueba sin dedo, el sensor estaba sobre una silla con cojín y la superficie óptica cubierta. La variación fue de 4.529–11.010 unidades, muy superior a las mediciones iniciales.

Al repetir la prueba sobre una mesa firme, con el sensor quieto y protegido de la luz, la variación volvió a 288–992 unidades, con una desviación estándar de 127. Con el dedo colocado en esa misma condición, la variación fue de 2.160–2.928 y apareció una señal periódica cada 0,70 s, compatible con un pulso cercano a 85 BPM. No se reprodujo la oscilación anormal de tres segundos.

Se consideró la hipótesis de una interferencia eléctrica de 50 Hz y su aparición como una oscilación lenta por el modo de muestreo (aliasing). También se consideraron el movimiento, la presión del dedo y contactos eléctricos inestables. Ninguna causa quedó confirmada.

Se repitió el cálculo individual de BPM con una cuenta regresiva visual y avisos sonoros para sincronizar el conteo manual. Una repetición obtuvo 83,2 BPM frente a 86 BPM manuales. Después, el programa integrado obtuvo 78,8 BPM frente a 80 manuales, con 12/12 paneles válidos y temperatura de 21,6 °C.

**Decisión:** recuperar el uso normal del Pulse Sensor en condiciones controladas, sin cambiar sus umbrales todavía. Mantener la causa del ruido como pendiente de investigación.

### Etapa G — Retirada del dedo y planificación de LEDs

En la prueba 25 se retiró el dedo mientras el programa integrado seguía leyendo la temperatura. Se observó que todavía aparecía un BPM de 79 en el primer panel posterior al retiro, pero luego el sistema indicó correctamente que no había lectura válida. Esto puso en evidencia un problema de datos atrasados en las ventanas de transición.

Se inventariaron LEDs verde, amarillo y rojo, y tres resistencias de 220 Ω. Claude propuso dos grupos de GPIO y Orion aprobó GPIO18, GPIO19 y GPIO21, con GND común en la hilera opuesta a los sensores. No se ejecutó la prueba de LEDs.

**Cambio de decisión:** Leonardo pidió retirar las luces físicas y mostrar las alertas mediante un semáforo digital. El plan se redirigió hacia el dashboard existente. La posibilidad de volver a instalar los LEDs se retomó más adelante.

### Etapa H — Adaptación del dashboard y comunicación real (sesión del 25 de noviembre)

Leonardo aportó `dashboard.rar`, una plantilla web con estilo retro de Windows. La plantilla original funcionaba como demostración y contenía datos aleatorios. ChatGPT preparó una adaptación en ZIP; posteriormente Claude informó que trabajó sobre la plantilla local y creó su propia versión integrada. No se debe asumir que ambas versiones son idénticas o que el ZIP de ChatGPT se instaló en el equipo.

Claude creó un dashboard con datos reales de BPM y temperatura, gráficos, estado de conexión, eventos, un tercer sensor pendiente y un semáforo digital. Eliminó las métricas simuladas de SpO₂, GSR y HRV. También creó un puente en Python para conectar la salida serie del ESP32 con el navegador.

Se incorporó una prueba guiada en pantalla con pitidos, cuenta regresiva y marcas temporales. Esto permitió mejorar la sincronización entre las instrucciones, el movimiento del dedo y el conteo manual.

**Decisión:** conservar el dashboard original, usar el puerto USB/COM3 para el prototipo y no mostrar datos simulados como reales. El semáforo permanece gris mientras no existan criterios experimentales definidos.

### Etapa I — Validación del dashboard y del cálculo de BPM (25 de noviembre)

Las pruebas 26–28 comprobaron la comunicación del ESP32 con el dashboard y la detección de ausencia del dedo. En la prueba 28 hubo nueve paneles válidos consecutivos con dedo y cinco paneles sin lectura válida una vez terminada la transición, sin BPM falsos durante esa fase. Persistió un valor de 58 BPM en la ventana de transición.

Las pruebas 29, 30 y 31 se realizaron con un conteo manual sincronizado de 30 segundos. Las tres cumplieron el margen acordado de ±5 BPM, aunque el dashboard tendió a medir alrededor de 3 BPM por debajo y algunas ventanas fueron rechazadas por señal débil o inestable.

Fuera de los protocolos aparecieron valores altos de 165, 130, 119, 106 y 97 BPM. Como no se registró qué estaba ocurriendo físicamente con el sensor, no se pudo determinar si eran reales o artefactos.

También se comprobó que, al desconectar y reconectar el USB, el dashboard quedaba en gris y el puente no se recuperaba automáticamente. Claude tuvo que reiniciarlo manualmente.

**Decisión:** validar provisionalmente el pulso en reposo, investigar las lecturas sospechosas y preparar una versión experimental del software sin reemplazar los archivos que funcionan.

### Etapa J — Ampliación del proyecto con GSR casero (última parte de la conversación)

Leonardo planteó aprovechar el laboratorio de la universidad para conseguir las piezas necesarias, incorporar la medición de sudoración y recuperar las luces físicas del diseño original.

Se recordó que el HW-103 prestado es un detector de agua, no un sensor de actividad electrodérmica. Se propuso un GSR comercial como primera alternativa, pero Leonardo mostró interés en construir uno completamente casero y colocarlo en la muñeca.

Se identificaron materiales básicos: dos electrodos, resistencias de alto valor, cables, correa y componentes de acondicionamiento. Leonardo comunicó que habló con el profesor y que este autorizó el uso de la ESP32 conectada por USB. La orientación posterior mantuvo la necesidad de verificar la seguridad eléctrica de cualquier circuito con electrodos en la piel.

**Punto exacto de continuación:** Leonardo se dispone a ir al laboratorio y comunicará qué materiales encuentra. Todavía no se ha seleccionado, montado ni validado el circuito GSR definitivo.

---

## 6. Resultados de las pruebas

### 6.1. Resumen de los hitos de hardware

| Prueba o evento | Resultado principal |
|---|---|
| Instalación de MicroPython | Firmware grabado y verificado; COM3 funcional. |
| Pulse Sensor individual | 67–75 BPM frente a 68 BPM manuales en una prueba inicial. |
| DS18B20 inicial | 12 lecturas estables de 20,1 °C. |
| DS18B20 calentamiento | De 21,9 a 27,7 °C (+5,8 °C); final 27,1 °C. |
| Integración inicial | Ambos sensores simultáneos; 63,8 BPM frente a 64 manuales en una repetición. |
| Prueba 18: sin dedo sobre cojín | Variación ADC de 4.529–11.010; ruido elevado. |
| Prueba 19: sin dedo sobre mesa | Variación de 288–992; recuperación de la estabilidad. |
| Prueba 20: con dedo sobre mesa | Variación de 2.160–2.928; periodicidad de 0,70 s. |
| Prueba 21: BPM individual | 88,5 frente a 74 manuales; diferencia +19,6 %, causa no confirmada. |
| Prueba 22: BPM individual | 83,2 frente a 86 manuales; diferencia −3,3 %. |
| Prueba 23: integración | 81,8 frente a 74 manuales (conteo corregido); diferencia +10,5 %. |
| Prueba 24: integración | 78,8 frente a 80 manuales; diferencia −1,5 %; 12/12 paneles válidos. |
| Prueba 25: retiro del dedo | Apareció un BPM atrasado durante la transición; posteriormente se invalidó la lectura. |

La numeración corresponde al historial comunicado por Claude. No se reconstruyen los números de las pruebas anteriores que no aparecen identificados de forma inequívoca en la conversación.

### 6.2. Pruebas del dashboard

| N.º | Resultado | Observación |
|---|---|---|
| 26 | Enlace de datos reales operativo; 19 líneas válidas. | No hubo BPM porque no se colocó el dedo. Algunas líneas de presentación se dañaron, no los datos. |
| 27 | Con dedo: 9/10 paneles válidos, 62–67 BPM. | Retiro no concluyente debido a la sincronización de instrucciones. |
| 28 | Nueve BPM consecutivos de 56–65; cinco paneles sin BPM después de retirar el dedo. | Persistió un valor en transición. Temperatura 19,8–28,2 °C. |
| 29 | Conteo sincronizado; cumple criterio de ±5 BPM. | Una ventana inválida por señal débil. |
| 30 | Conteo sincronizado; cumple criterio de ±5 BPM. | Dos ventanas inválidas por señal inestable. Se inició desde el dashboard sin el aviso previo acordado. |
| 31 | Conteo sincronizado; cumple criterio de ±5 BPM. | Una ventana inválida por señal inestable. |

### 6.3. Comparación de las pruebas 29–31

| Prueba | Latidos en 30 s | BPM manual | BPM del dashboard | Diferencia (dashboard − manual) | Diferencia relativa | Ventanas válidas |
|---|---:|---:|---:|---:|---:|---:|
| 29 | 31 | 62 | 59,25 | −2,75 | −4,4 % | 4/5 |
| 30 | 29 | 58 | 54,67 | −3,33 | −5,7 % | 3/5 |
| 31 | 30 | 60 | 57,25 | −2,75 | −4,6 % | 4/5 |
| **Resumen** | — | **60,0** | **57,06** | **−2,94** | **≈ −4,9 %** | **11/15** |

Las tres comparaciones cumplieron la tolerancia absoluta de 5 BPM. La disponibilidad de lecturas válidas fue del 73,3 % (11 de 15 ventanas completas). Por tanto, no es correcto afirmar que el sistema siempre entrega datos fiables ni que su precisión clínica está demostrada.

Los promedios se calcularon usando únicamente los paneles válidos cuya ventana de cinco segundos estaba completamente dentro del conteo manual. Esto permite una comparación más ordenada, pero también excluye las ventanas inválidas. Las pruebas corresponden a una sola persona, en condiciones de reposo, y no validan el rendimiento ante pulsos elevados o movimiento.

La comunicación mantuvo 245–247 muestras cada cinco segundos, por encima del mínimo experimental de 240. Las pausas máximas fueron de 46–70 ms en estas pruebas. Las 36 líneas de datos llegaron correctamente, aunque hubo dos líneas separadoras de texto con caracteres dañados entre las tres pruebas.

## 7. Dashboard y semáforo digital

### 7.1. Funcionamiento actual

```text
Pulse Sensor (GPIO34) ─┐
                       ├── ESP32 / MicroPython
DS18B20 (GPIO27) ──────┘           │
                                   │ USB / COM3
                                   ▼
                         Puente serie en Python
                                   │
                                   ▼
                       Dashboard web en el navegador
                       http://127.0.0.1:8765/
```

El puente ejecuta el programa de integración mediante `mpremote`, interpreta los datos y los publica para el navegador. El informe de Claude indica que utiliza SSE (eventos enviados por el servidor) y guarda evidencias de las lecturas. El puerto COM3 debe estar ocupado por una única sesión para evitar conflictos.

El dashboard muestra BPM, temperatura, conexión, gráficos, eventos y prueba guiada. Si se pierde la conexión o la medición no es válida, no debe inventar datos. El tercer sensor aparece como pendiente.

### 7.2. Significado de los colores

| Color | Significado previsto |
|---|---|
| Verde | Datos válidos dentro de la referencia experimental. |
| Amarillo | Cambio que alcanza un nivel de advertencia configurado. |
| Rojo | Cambio sostenido que alcanza el nivel de alerta experimental. |
| Gris | Sin datos suficientes, lectura inválida, desconexión o criterios aún no configurados. |

Los criterios automáticos todavía están sin configurar. Claude informó que `CRITERIOS_SEMAFORO` contiene valores `null` para la línea base de BPM y los umbrales amarillo y rojo. El semáforo permanece gris deliberadamente.

Se propuso calcular una línea base individual en reposo, exigir varias lecturas válidas antes de cambiar de color y evitar que una pérdida de contacto se interprete como una alerta de estrés. Se planteó empezar por el pulso, con temperatura informativa, y evaluar posteriormente las tres señales. Aún no se definieron valores numéricos para las alertas ni una regla definitiva para combinar sensores.

---

## 8. Decisiones y problemas pendientes

| Tema | Decisión o situación | Próxima acción |
|---|---|---|
| Cambio del MAX30102 | Se sustituyó por Pulse Sensor. | Mantener el sensor actual mientras funcione; no prometer SpO₂. |
| GPIO del DS18B20 | Se cambió de G4 a G27 por falta de espacio. | Conservar G27 y resistencia de 2,2 kΩ. |
| P1: señal mínima | Mantener `RANGO_MINIMO = 1500`. | Comparar señal con y sin dedo; los rangos observados se solapan. |
| P3: BPM elevados sospechosos | No se confirmó si son artefactos. | Hacer pruebas controladas de contacto y registrar la situación física. |
| P7: BPM atrasado | Persiste durante algunas transiciones. | Mejorar detección de pérdida de contacto y vigencia de los datos. |
| P8: cálculo de mediana | Autorizada una corrección experimental. | Usar el promedio de los dos intervalos centrales cuando hay cantidad par, redondear y volver a validar. |
| Ventanas inválidas | 4 de 15 en las últimas tres comparaciones. | Investigar causas sin relajar los filtros arbitrariamente. |
| Diagnóstico ADC | Autorizado agregar información al JSON experimental. | Medir variación exacta, cantidad de intervalos y antigüedad del último latido. |
| Muestreo | Pausas de hasta aproximadamente 74 ms aceptadas provisionalmente. | Conservar al menos 240 muestras por cinco segundos y revisar el impacto de los cambios. |
| Reconexión | El puente no se recuperó automáticamente después de cortes USB. | Preparar una copia experimental con reconexión y registro de errores. |
| Semáforo | Gris hasta definir criterios. | Calibrar y validar reglas antes de habilitar los colores automáticos. |
| LEDs | Primero aprobados, después descartados; recientemente reconsiderados. | Confirmar alcance final y disponibilidad física antes del montaje. |
| GSR | Preferencia reciente por un sensor casero de muñeca. | Inventariar piezas, diseñar y revisar seguridad antes de probar sobre el cuerpo. |

### Detalles del algoritmo (solo lo necesario)

El programa de pulso toma unas 50 lecturas por segundo (aproximadamente cada 20 ms). Suaviza la señal, estima una línea de referencia y detecta cruces de un umbral para identificar latidos. Los intervalos entre latidos permiten calcular BPM. El algoritmo inicialmente descrito utilizaba un umbral de 400 unidades, histéresis de 200, un tiempo mínimo de 350 ms entre detecciones y un filtro de intervalos de 300 a 1.500 ms. Se agregó un control de regularidad y reinicio del historial cuando la señal es insuficiente.

La corrección de la mediana es importante porque el programa actual, según Claude, toma el intervalo central superior cuando tiene una cantidad par de intervalos, además de truncar el BPM. El recálculo retrospectivo sugirió una mejora, pero no se ha confirmado todavía en el hardware mediante una versión corregida.

No se debe aplicar una corrección fija de +3 BPM a todas las lecturas ni asumir que los valores altos son falsos: se requiere evidencia adicional.

## 9. Ampliación del circuito: GSR casero y LEDs

### 9.1. Qué se quiere construir

El GSR casero utilizaría dos electrodos separados para estudiar cambios de conductancia de la piel. Se quiere experimentar en la parte interna de la muñeca, donde la medición puede ser menos sensible y más variable que en los dedos. No será una medición directa de la cantidad de sudor ni un detector clínico de estrés.

El HW-103 prestado se puede utilizar para demostrar detección de agua en una superficie, pero no se debe utilizar sobre la piel como sustituto del GSR.

### 9.2. Inventario para consultar en el laboratorio

| Material | Cantidad orientativa | Uso |
|---|---|---|
| Resistencias de 1 MΩ | 3–5 | Pruebas y diseño de alta impedancia. |
| Resistencias de 470 kΩ | 2–3 | Alternativas y calibración. |
| Resistencias de 2,2 MΩ | 2 | Comparación y calibración. |
| Resistencias de 100 kΩ y 10 kΩ | 2–3 de cada una | Pruebas y acondicionamiento. |
| Condensadores de 100 nF (104) | 2–3 | Filtrado y desacoplamiento. |
| Amplificador operacional compatible con 3,3 V (p. ej., MCP6002) | 1 | Posible acondicionamiento de señal. |
| Electrodos adecuados para piel, Ag/AgCl o acero inoxidable liso | 2 | Contactos cutáneos; preferibles a piezas improvisadas. |
| Cables flexibles y conectores | Varios | Conexiones de electrodos. |
| Correa de tela o velcro | 1 | Sujeción suave en la muñeca. |
| Protoboard adicional | 1, si hace falta | Ampliar espacio sin alterar los sensores actuales. |
| Multímetro digital | 1 prestado | Verificar resistencias, continuidad y tensiones. |
| Alimentación autónoma por batería y regulación adecuada | 1 conjunto | Alternativa para una etapa corporal segura, junto con las protecciones necesarias. |
| Componentes de protección y aislamiento | Por definir | Dependen del diseño que revise el profesor. |
| LED verde, amarillo y rojo | 1 de cada color | Indicadores físicos, si se reincorporan. |
| Resistencias de 220 Ω | 3 | Una por LED. |
| Cables Dupont adicionales | 10–15 orientativos | Alimentación y señales de la ampliación. |

Las cantidades sirven para reunir alternativas y repuestos; **no constituyen un diseño eléctrico definitivo**. Ya se había informado de un inventario de tres LEDs y sus resistencias, pero la última conversación mencionó falta de recursos de hardware; hay que confirmar cuáles siguen disponibles.

### 9.3. Seguridad antes de utilizar electrodos en la muñeca

Leonardo informó que el profesor aprobó trabajar con la ESP32 conectada al USB. Se debe distinguir esa autorización general del diseño concreto de un circuito con electrodos conductores en el cuerpo. No consta una revisión del circuito GSR específico ni de sus corrientes de contacto, protecciones y aislamiento.

Primero se debe montar y ensayar la etapa GSR usando resistencias conocidas que simulen la piel, sin contacto corporal. No conectar electrodos directamente a GPIO, 3V3 o GND. Antes de ensayos sobre una persona, el profesor debe revisar la limitación de corriente incluso ante fallos, la alimentación y el aislamiento de todas las conexiones. No utilizar electrodos caseros sobre el cuerpo con una conexión USB ordinaria al computador o a un cargador de red; evaluar una alimentación autónoma y comunicación aislada o inalámbrica para esa etapa.

## 10. Archivos y documentación del proyecto

Los siguientes nombres provienen de los informes y conversaciones con Claude. Las rutas son relativas a la carpeta local del proyecto, no enlaces de descarga.

| Archivo o carpeta | Función |
|---|---|
| `esp32-micropython/main.py` | Programa básico de arranque de la primera etapa. |
| `esp32-micropython/main_etapa1_copia.py` | Respaldo del programa inicial. |
| `esp32-micropython/pruebas/prueba_pulso.py` | Lectura analógica del Pulse Sensor. |
| `esp32-micropython/pruebas/prueba_bpm.py` | Cálculo individual de BPM. |
| `esp32-micropython/pruebas/prueba_temperatura.py` | Prueba original de temperatura, con GPIO4. |
| `esp32-micropython/pruebas/prueba_temperatura_gpio27.py` | Prueba adaptada al montaje actual. |
| `esp32-micropython/pruebas/prueba_integracion.py` | Lectura simultánea de pulso y temperatura. |
| `esp32-micropython/pruebas/prueba_integracion_dashboard.py` | Versión para comunicar mediciones al dashboard. |
| `esp32-micropython/pruebas/prueba_leds.py` | Prueba antigua; no ejecutar sin revisar pines. |
| `esp32-micropython/pruebas/prueba_leds_gpio18_19_21.py` | Prueba de LEDs informada como preparada y no ejecutada. |
| `dashboard/index_esp32.html` | Dashboard real con semáforo, eventos y prueba guiada. |
| `dashboard/puente_serial.py` | Puente local que gestiona la comunicación con el ESP32. |
| `dashboard.rar` | Plantilla original aportada por Leonardo. |
| `dashboard_semaforo_ESP32.zip` | Adaptación anterior preparada por ChatGPT; incorporación local no confirmada. |
| `documentacion/DOCUMENTACION_TECNICA.md` | Descripción de hardware y software. |
| `documentacion/CONEXIONES_ESP32.md` | Cableado del proyecto. |
| `documentacion/HISTORIAL_PRUEBAS.md` | Registro de pruebas y resultados. |
| `documentacion/ESTADO_Y_PENDIENTES.md` | Estado de las fases y problemas pendientes. |
| `documentacion/PLAN_FINALIZACION.md` | Prioridades y criterios de aceptación. |
| `documentacion/INFORME_PRUEBAS_29_31.md` | Comparación de las últimas tres pruebas de BPM. |
| `documentacion/evidencias/` | Registros y análisis de pruebas. |

Los archivos de evidencia mencionados incluyen `2026-11-25_0033_dashboard_esp32.txt`, `2026-11-25_0044_prueba29_analisis.md`, `2026-11-25_0116_prueba30_analisis.md` y `2026-11-25_0139_prueba31_analisis.md`.

También se prepararon durante el chat un respaldo de contexto del 17 de noviembre y una documentación consolidada del 19 de noviembre. Esta nueva bitácora actualiza el relato, pero no reemplaza automáticamente esos documentos ni modifica los archivos locales de Claude.

## 11. Plan de continuación

### Prioridad inmediata: inventario del laboratorio

- [ ] Consultar al profesor por las resistencias, los electrodos, condensadores, amplificador, conectores, multímetro y alimentación/protecciones disponibles.
- [ ] Confirmar si todavía se dispone de los tres LEDs y las resistencias de 220 Ω.
- [ ] Fotografiar las piezas desconocidas mostrando sus códigos y etiquetas.
- [ ] Comunicar el inventario a Orion antes de realizar conexiones.

### Ampliación física

- [ ] Diseñar la etapa GSR en función de los materiales reales y revisarla con el profesor.
- [ ] Probar el GSR con resistencias conocidas, sin contacto con el cuerpo.
- [ ] Validar la seguridad eléctrica y definir el método de alimentación y comunicación para las pruebas de muñeca.
- [ ] Integrar el GSR al GPIO33 solo si la salida y protecciones son compatibles con la ESP32.
- [ ] Si se confirma recuperar los LEDs, montar uno a la vez con una resistencia de 220 Ω y probar los GPIO18, 19 y 21.

### Software y dashboard

- [ ] Confirmar si Claude creó las copias experimentales autorizadas después de la prueba 31.
- [ ] Verificar el cálculo de la mediana, los datos de diagnóstico y la reconexión antes de sustituir cualquier versión validada.
- [ ] Comprobar la pérdida de contacto y los BPM altos sospechosos mediante pruebas controladas.
- [ ] Repetir la comparación manual con el algoritmo corregido y evaluar disponibilidad de lecturas válidas.
- [ ] Integrar los datos reales del GSR cuando esté validado.
- [ ] Definir la línea base y los criterios experimentales del semáforo, con confirmación temporal y estado gris ante datos inválidos.
- [ ] Si se instalan LEDs, sincronizarlos con el semáforo digital.
- [ ] Preparar el programa final permanente y actualizar la documentación solo después de las pruebas.

### Mensaje breve para retomar con Claude Code

> Lee esta bitácora y los documentos actuales del proyecto. Comprueba qué cambios experimentales se implementaron realmente después de las pruebas 29–31. Por ahora estamos reuniendo materiales para fabricar un GSR casero y reconsiderar los LEDs físicos. Conserva el circuito, los archivos validados, el dashboard y los GPIO actuales. No cambies el firmware, no sobrescribas `main.py` y no actives alertas automáticas sin criterios aprobados. Cuando Leonardo informe las piezas disponibles, prepara una propuesta para revisión de Orion y del profesor. Registra las nuevas decisiones y espera autorización antes de ejecutar pruebas físicas.

## 12. Alcance y limitaciones de esta bitácora

- Se elaboró a partir de la conversación y de los informes de Claude que quedaron transcritos en ella. No se inspeccionó directamente el código actual del computador ni el circuito físico durante esta actualización.
- Algunos archivos de texto adjuntos de sesiones anteriores no pudieron recuperarse por una limitación de acceso. Se conservaron los resultados visibles en la conversación; no se completaron detalles faltantes ni se inventaron datos.
- Las fechas de algunas sesiones antiguas aparecen de forma distinta en los mensajes; se utilizaron las fechas explícitas de los informes cuando estaban disponibles y, en el resto, se organizó el historial por etapas.
- Los materiales sugeridos para el GSR y los GPIO de ampliación son propuestas, no conexiones ya realizadas. La causa del ruido del pulso sigue sin confirmarse.
- Esta bitácora no acredita precisión clínica, seguridad eléctrica ni un diagnóstico de estrés. Tampoco confirma que las correcciones experimentales o la reconexión automática ya estén implementadas.

---

**Resumen para continuar:** el ESP32 ya mide pulso y temperatura y transmite ambos valores a un dashboard real. El semáforo está preparado pero no tiene criterios automáticos. El próximo paso elegido por Leonardo es reunir materiales en el laboratorio para construir el GSR casero de muñeca y evaluar la reincorporación de los LEDs, mientras se conservan las pruebas y el software que ya funcionan.
