# Informe — Copia instrumentada del firmware (30-11-2026)

Solo software en el PC. **COM3 no se usó, no hubo ESP32, no se cargó nada, no es F3.**

## 1. Objetivo
Preparar una copia del firmware A2 que mida, en la placa real y por modo (ESPERA / MONITOREO), el tiempo de cada
tarea, para comprobar o descartar la hipótesis de que alguna operación de MONITOREO reduce las muestras
(F2: 243,5 → 239,9 cada 5 s). La hipótesis **no** se da por demostrada.

## 2. Archivos inspeccionados
`esp32-micropython/pruebas/prueba_alertas_leds_exp.py` (A2, sha 525786dd…), `dashboard/puente_serial_vivo.py`
(procesar_linea: líneas no VIVO solo se registran), `dashboard/vivo_compacto_exp.py`, `dashboard/app_monitoreo_alertas_exp.py/.html`,
`dashboard/pruebas_pc/prueba_alertas_leds_exp.py` (banco de pruebas) y los registros reales de F0–F2.

## 3. Copia instrumentada
`firmware_instrumentado_exp.py` (sha 5d0c716a…), generada por `generar_instrumentado.py` con reemplazos exactos
(cada fragmento debe aparecer una sola vez; verifica antes el hash de A2). **242 líneas agregadas; solo 3 líneas
originales sustituidas por equivalentes**: el `print` VIVO (ahora `_txt = …; print(_txt)`, mismo texto),
`leer_comandos()` y la condición del watchdog (las mismas llamadas, en el mismo orden, en las dos ramas).

## 4. Qué se mide (por modo, [llamadas, total µs, máx µs])
| Categoría | Dónde | Frecuencia de medición |
|---|---|---|
| A. ADC (`read_u16`) | dentro de `leer_pulso`, 2 marcas | cada muestra |
| B. P7 (suavizado, base, latidos) | fin de `leer_pulso` | cada muestra |
| B. BPM (`calcular_bpm`), armado del panel | bloque del panel | cada panel |
| C. Evaluación de estados, por estado resultante + transiciones | bloque del panel | cada panel |
| D. LED (`aplicar_leds`, 4 escrituras GPIO por llamada) | envoltura | cada llamada |
| E. Lectura de comandos (poll) · procesamiento · heartbeat · JSON · escritura serial | envolturas / `enviar` | poll 1 de 16 vueltas; el resto siempre |
| F. DS18B20: conversión, lectura, búsqueda | envoltura del objeto | cada llamada |
| G. Watchdog (`revisar_pc`), vuelta completa, duración real de `sleep_ms(1)` | ciclo principal | 1 de 16 vueltas |
| Extra | vueltas por modo · histograma de separación entre muestras (≤20, 21, 22–25 … >74 ms) · muestras, pausa y duración por panel · eventos de modo · líneas y bytes | siempre (contadores enteros) |

Solapamientos (no sumar): `panel` incluye BPM + armado + evaluación + LED + JSON + escritura; `cmd_proc` incluye su
LED; `vuelta` incluye todo el trabajo de esa vuelta.

## 5. Variables nuevas
`_m` (modo 0/1, cambia solo con comandos o estado seguro), `INSTR_CADA = 16`, `_k`, `_med`, `_t_sleep`, `_fin`,
contadores `I_ADC, I_P7, I_CMD_LEER, I_WD, I_VUELTA, I_SLEEP, I_CMD_PROC, I_HB, I_LED, I_JSON, I_PRINT, I_TEMP_CONV,
I_TEMP_LEER, I_TEMP_SCAN, I_BPM, I_ARMAR, I_EVAL, I_PANEL, I_EVAL_ESTADO, I_TRANS, VUELTAS, LINEAS, BYTES, HUECOS,
PANEL_I, EVENTOS, I_TEMP_OK`; funciones `_c, _ac, _envolver, _registrar_panel, _reportar` y las envolturas de
`procesar_comando` y `aplicar_leds` (llaman a la original sin cambios).

## 6. Reporte
Solo al final, en el `finally`, **después** de apagar los 4 LED, de `FIN:` y de "LED apagados": `INSTR_INICIO {…}`,
20 líneas `INSTR {…}` y `INSTR_FIN` (~2,1 KB ≈ 0,2 s). La calibración del costo de medir se hace ahí, no durante la
adquisición. `fin` distingue `CTRL_C` (finalización controlada que usa la app) de `EXCEPCION <tipo>` (se relanza igual
que en A2). Si el reporte se interrumpe (2.º Ctrl+C) sale `INSTR_INCOMPLETO` y los LED ya están apagados.
**Sin reporte** tras reinicio, desconexión USB o corte de energía: los datos están solo en RAM; no se escribe en flash.

## 7. Resultados de las simulaciones (reloj virtual)
| Prueba | Resultado |
|---|---|
| Suite existente del firmware (sin modificar; `ticks_us` agregado en memoria) | A2 96/96 · instrumentado **96/96** |
| Equivalencia exacta con A2 en 10 escenarios (NORMAL, AVISO, ALERTA, SIN_SEÑAL, recuperación, falla de temperatura, comandos inválidos, heartbeat perdido y reconciliación, sin dedo, DS18B20 ausente, tramas partidas/ruido/ráfagas, heartbeats irregulares, 30 min, Ctrl+C con rojo, ESPERA↔MONITOREO) | **10/10**: líneas VIVO idénticas byte a byte, estado interno, textos, LED |
| Reinicio con el mismo completador · 10 % de líneas perdidas | 0 diferencias · 0 valores obsoletos |
| Reporte: posición, LED 0000, fin, cuadre de contadores (líneas, bytes, ADC, histograma, paneles, vueltas 1/16, heartbeats, comandos, eventos, estados, transiciones, temperatura, LED, sin_pc) | todo OK |
| Excepción en la adquisición · 2.º Ctrl+C durante el reporte | OK · OK |
| Puente de la app (procesar_linea) y palabras de alarma | OK |
| Suite de la aplicación experimental | **39/39** |
| **Total `pruebas_instrumentado.py`** | **44/44** |

Fallo informado y corregido en la PRUEBA (no en el firmware): la comprobación de transiciones esperaba "≥ 5" y luego
"= 6"; el valor real 4 es correcto porque en t = 65 s y t = 510 s el cambio lo produce el **comando**, aplicado en el
mismo ms que el panel. El oráculo ahora excluye esos instantes (comentado en el archivo).

## 8. Sobrecarga de la medición
- Llamadas a `ticks_us`: ~530/s en el simulador (≈ 3 por muestra, 6 por vuelta medida, 3 por línea, 9 por panel).
- CPython: +23 % a +51 % de CPU del PC (variable; el simulador casi no tiene trabajo propio, por eso el % se infla).
  **No representa al ESP32.**
- Estimación teórica para la placa (supuesto: 5–10 µs por llamada; a confirmar con la calibración del reporte):
  ~3–8 ms por segundo (0,3–0,8 %), repartidos por igual en ESPERA y MONITOREO; efecto esperado < 0,5 muestras cada 5 s,
  menor que la diferencia que se busca (~3,6). El reporte trae `us_ticks` y `us_acumular` medidos en la placa y
  `analizar_reporte.py` calcula la sobrecarga real.

## 9. Riesgos
- La sobrecarga real podría ser mayor que la estimada (MicroPython más lento que lo supuesto): se detecta con la
  calibración y con las muestras en ESPERA (criterio ±1,5 respecto de F1/F2).
- Medir 1 de cada 16 vueltas estima bien la media de tareas frecuentes, pero puede no captar un máximo raro.
- La recolección de basura no se mide directamente (consultar `gc.mem_alloc` recorre la memoria y agregaría pausas).
- Las envolturas del DS18B20 dependen de que el objeto acepte atributos; si no, `temp_medida = false` y el resto sigue.

## 10. Limitaciones del simulador
Reloj virtual en ms: el trabajo no consume tiempo, siempre 250 muestras cada 5 s; los µs son de CPython. Comprueba
lógica, equivalencia, formato y reporte; **no** valida tiempos ni muestras de la placa.

## 11. Protocolo físico propuesto (no ejecutado)
Ver `PROTOCOLO_FISICO_PROPUESTO.md`: 60 s ESPERA + 60 s MONITOREO con referencia real del perfil (68,8 de F1),
ventana con cuenta de 5 s, cronómetro, sonidos, BPM/temperatura/LED/heartbeat, DETENER, cierre seguro y COM3 libre.

## 12. Archivos nuevos (todos en `diagnostico_rendimiento_instrumentado/`)
`firmware_instrumentado_exp.py`, `generar_instrumentado.py`, `pruebas_instrumentado.py`, `analizar_reporte.py`,
`PROTOCOLO_FISICO_PROPUESTO.md`, `INFORME_instrumentacion.md`, `MANIFIESTO_hashes_antes.txt`,
`MANIFIESTO_hashes_despues.txt`, `salida_pruebas_instrumentado.txt`, `salida_suite_A2.txt`,
`salida_suite_INSTRUMENTADO.txt`, `salida_suite_app.txt`, `costo_sim.json`, `reporte_SIMULADO_protocolo.txt`
(rotulado SIMULACIÓN). Datos temporales de la suite de la app en el scratchpad de la sesión.

## 13–15. Hashes, COM3, GitHub
Manifiesto de 52 archivos (firmware, app, HTML, completador, puente, herramientas, pruebas, participantes)
**idéntico antes y después**. COM3 no se abrió. Repositorio de GitHub local en `3bf308b` = `origin/main`, sin cambios
pendientes; sin push.
