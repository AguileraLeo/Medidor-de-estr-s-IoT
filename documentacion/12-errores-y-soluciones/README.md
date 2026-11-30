# Errores encontrados y soluciones

Cada fila indica si la causa está **comprobada** o es una **hipótesis**.

## 1. Placa y comunicación

| Error | Causa | Solución adoptada | Estado |
|---|---|---|---|
| `Wrong boot mode detected (0x13)` al grabar | Falló el reinicio automático a modo descarga | Modo descarga manual: mantener BOOT, pulsar RST, soltar BOOT | Comprobado |
| La grabación de MicroPython se cortaba | No se mantenía el modo descarga | Mantener BOOT durante toda la escritura (~110 s) | Comprobado |
| `could not enter raw repl` en la primera conexión | Tras cortar una prueba, la siguiente conexión reinicia la placa | 1) "Calentamiento" con `mpremote exec "print('ok')"`; 2) desde el 28-11, ejecución por raw REPL con pyserial y parada con Ctrl+C sin reiniciar | Comprobado |
| El ESP32 se reinició varias veces (25-11) | Desconexión y reconexión del cable USB | Reiniciar el puente a mano; no mover el cable durante las pruebas | Comprobado |
| El puente no se recupera tras un reinicio del ESP32 | Tras el reinicio corre `main.py` y el programa de medición deja de ejecutarse | Reiniciar el puente cerrando antes la sesión anterior | Comprobado; sin recuperación automática |
| Caracteres ilegibles en líneas separadoras | Causa no determinada | Las líneas de datos se validan como JSON; ninguna línea `DATOS` se dañó | Observado |
| Pausa del muestreo de 57–74 ms con la línea `DATOS` | HIPÓTESIS: el envío de ~250 caracteres por serie | Línea `VIVO` con claves cortas: pausa máxima de 39 ms (29-11) | Mejorado |

## 2. Pulse Sensor y algoritmo

| Error | Causa | Solución | Estado |
|---|---|---|---|
| 128 BPM falsos | Se contaba la **onda dícrota** con `UMBRAL = 150` | `UMBRAL = 400` | Comprobado |
| BPM sin dedo | El ruido superaba el umbral | `RANGO_MINIMO = 1500` | Comprobado |
| BPM falsos con movimiento (98, 110) | Artefactos de movimiento | Filtro de regularidad (±25 %, 1 irregular) | Comprobado |
| 129 BPM falsos aceptados por el filtro | Ruido **regular** que no es pulso | Ninguna todavía (P3) | Abierto |
| Oscilación de ~3 s, 15 veces mayor | No determinada. HIPÓTESIS: presión o respiración, contacto, alimentación o 50 Hz con *aliasing* | Montaje sobre mesa firme; no se volvió a observar | Causa abierta |
| Ruido 10 veces mayor sin dedo | Sensor sobre un cojín | Superficie firme | Comprobado |
| BPM "atrasado" al retirar el dedo (prueba 25) | Se usaban latidos medidos antes de retirarlo | Corrección P7: exigir ≥ 3 intervalos nuevos | Corregido; caso residual en la prueba 28 |
| BPM levemente bajos frente al conteo | HIPÓTESIS: mediana con número par de intervalos (P8) | Copia experimental con la mediana corregida (`_exp.py`), no adoptada | Abierto |
| 0/12 en la muñeca | Posición o sujeción (el control con dedo dio 12/12) | Usar el dedo; la muñeca queda pendiente | Comprobado |

## 3. Procedimiento de pruebas

| Error | Causa | Solución | Estado |
|---|---|---|---|
| Diferencias grandes con el conteo manual (+19,6 %) | Sin una señal clara de inicio y fin del conteo | Ventana visual con cuenta regresiva y pitidos | Mejorado |
| Pruebas iniciadas sin el dedo puesto (26, 17:21) | Orden dada por el chat, no vista a tiempo | Prueba guiada en pantalla y esperar la confirmación "listo" | Comprobado |
| Un parpadeo de LED no visto | Sin aviso de inicio | 3 pitidos antes de iniciar | Comprobado |
| No se podía saber si el `finally` apagó los LED | `mpremote` con tiempo límite reiniciaba la placa | `ventana_prueba.py`: raw REPL + Ctrl+C sin reinicio | Comprobado (19:29) |

## 4. Conductancia (GPIO 33)

| Error | Causa | Solución | Estado |
|---|---|---|---|
| ADC saturado (65535) con el HW-103 a 100 kΩ y 10 kΩ | HIPÓTESIS: cableado de AO o resistencia sin contacto | — | Abierto |
| ADC saturado con un divisor 10K/10K **sin** HW-103 | HIPÓTESIS: rama de GND o cable en la fila de 3V3 | Medición con multímetro propuesta | Abierto |

## 5. Aplicación de monitoreo

| Error | Causa | Solución | Estado |
|---|---|---|---|
| Prueba inicial 0/12 (12:55) | Señal débil (variación 676–1032) | Verificación previa: 2 paneles válidos seguidos para habilitar el botón | SIMULACIÓN OK |
| Paneles contados con datos anteriores al inicio | Faltaba alinear la prueba con los paneles del ESP32 | Sincronización: el panel siguiente marca t = 0 | SIMULACIÓN OK |
| Prueba detenida por **un** panel débil (13:27 y 13:28) | Criterio demasiado estricto durante la preparación | Tolerancia a movimientos leves: el panel queda `null` y la prueba sigue | SIMULACIÓN OK; prueba física pendiente |

---
Anterior: [Pruebas y resultados](../11-pruebas-y-resultados/README.md) · Siguiente: [Arquitectura](../13-arquitectura/README.md)
