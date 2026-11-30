# Auditoría de seguridad de la ventana de diagnóstico — 30-11-2026 (SOLO SIMULACIÓN)

Sin COM3, sin ESP32, sin F3. Firmware A2, P7, umbrales, watchdog de 6 s y copia instrumentada: sin cambios.

## Resultado
| Suite | Antes de corregir | Después |
|---|---|---|
| `auditoria_seguridad.py` (casos A, B, C y combinados) | **94/126** (3 bloqueos indefinidos) | **126/126** |
| `pruebas_ventana_diagnostico.py` | 54/54 (antes de la auditoría) | **59/59** (5 pruebas nuevas de interfaz; 6 oráculos actualizados por cambios intencionales) |
| `pruebas_instrumentado.py` (incluye la suite del firmware 96/96) | 44/44 | **44/44** · 96/96 |
| Suite de la app | 39/39 | no se volvió a correr: las correcciones no tocan la app ni su integración |

## Defectos demostrados y corregidos (archivo: `controlador_diagnostico.py`, salvo D8)
| # | Escenario | Defecto | Corrección mínima |
|---|---|---|---|
| D1 | C-C | Si escribir Ctrl+C lanzaba una excepción, el cierre la repetía para siempre: **bloqueo indefinido** | Todas las escrituras pasan por un hilo `Emisor`; el error se registra, resultado ERROR, se cierra |
| D2 | C-D | Un `write()` trabado dejaba al controlador con el candado tomado: **bloqueo indefinido y ventana congelada** (0,517 s por consulta y subiendo) | `Emisor` + plazo de escritura 1 s (detecta canal bloqueado y cierra el puerto, lo que cancela la E/S); `write_timeout` en el transporte real; la consulta de estado nunca espera más de 50 ms |
| D3 | X8b | Una excepción durante el cierre repetía el error sin fin: **bloqueo indefinido** | Cierre de emergencia (libera recursos, escribe la evidencia, TERMINADO/ERROR) + plazo total de cierre 40 s |
| D4 | B1–B6 | La fase B empezaba al **enviar** MONITOREO, sin confirmación; aceptaba ESPERA, una línea antigua o una referencia distinta; el cronómetro arrancaba en el envío | Fase nueva `CAMBIO_MODO`: B empieza solo con una confirmación válida y actual; reenvío a los 3 y 6 s; a los 10 s, ERROR_MODO con cierre seguro y motivo |
| D5 | B3 | Una línea antigua **completa** reiniciaba el completador (`vivo_compacto_exp.py`, protegido) y las líneas compactas reales heredaban su estado viejo y parecían confirmar | Solo confirma una línea **enviada completa por el ESP32** (`cmp == 0`), que A2 garantiza en todo cambio de modo o de `mc` |
| D6 | A1, A2, X1 | DETENER o el plazo vencido durante la carga **esperaban al ESP32**; CANCELADA no se distinguía de DETENIDA | `cancelar_carga()`: Ctrl+C de cortesía sin esperar respuesta y cierre del puerto; resultado CANCELADA; `cerrar()` cierra el puerto aunque el hilo del puente siga trabado |
| D7 | X6, X7, C-A | No se detectaba la salida de MONITOREO (SIN_PC) ni el reinicio del ESP32; la confirmación de ESPERA aceptaba cualquier línea en ESPERA aunque el comando no hubiera llegado | Vigilancia por línea (n que retrocede, modo inesperado) -> INCOMPLETA; ESPERA confirmada solo con `mc` aumentado, separado de "LED 0000 informados" |
| D8 | interfaz | Faltaba una advertencia visible cuando el apagado no está confirmado | `ventana_diagnostico.py`: aviso rojo con la recomendación de desconectar la alimentación; DETENER "(solicitado)"; nombre de la fase CAMBIO_MODO; tope al cerrar la ventana |

Defectos que eran de las PRUEBAS (no de la herramienta), corregidos y comentados en los archivos de prueba:
`KeyError` en el oráculo B4/B6 de la primera corrida; tras `destroy()`, `raiz.update()` no lanza `TclError` en
Python 3.13 (el cierre de la ventana se verifica ahora con `winfo_exists()`); `\n` mal escrito en un `print`.

## Confirmación del cambio de modo (correlación disponible)
Una línea confirma MONITOREO solo si: llegó después del envío; es completa tal como la envió el ESP32 (`cmp == 0`);
`n` > último `n` antes del envío; `md == MONITOREO`; `ref` igual a la enviada; `mc` (comandos aceptados) aumentó.
**Limitación documentada:** el protocolo no tiene un identificador por comando; `mc` cuenta cualquier comando `#M`
aceptado. Con un solo comando pendiente la correlación es inequívoca en la práctica, pero no es una garantía formal.
No se modificó el protocolo del firmware.

## Plazos (justificación en `controlador_diagnostico.py`)
| Plazo | Valor | Base |
|---|---|---|
| Carga del programa | 25 s | peor caso de los plazos de `puente_serial_vivo.hilo_esp32` ≈ 21 s + 20 % |
| Confirmación de MONITOREO | 10 s | 1 línea/s; reenvíos a 3 y 6 s (como la app) |
| Confirmación de ESPERA | 3 s (DETENER 2,5 s) | 2-3 líneas VIVO |
| Reporte tras Ctrl+C | 8 s | FIN + INSTR ≈ 2 KB ≈ 0,2 s; la app espera 4 s |
| Escritura | 1 s | 20 B tardan ~2 ms a 115200 baudios |
| Aviso / corte por falta de datos | 3 s / 12 s | 3 s = app; 12 s = 2 × watchdog del ESP32 |
| Cierre total | 40 s | 3 + 8 + 3 + análisis ≤ 20 |
Medido en simulación (×12): desde DETENER hasta TERMINADO 0,1–2,6 s; consulta de estado ≤ 0,064 s en todos los escenarios.

## Riesgos pendientes
- El transporte real nunca se ejecutó: `write_timeout`, el cierre del puerto con un hilo trabado y la cancelación de
  la carga se basan en el comportamiento documentado de pyserial/Windows, no comprobado en la placa.
- Sin confirmación (`NO CONFIRMADO`), los LED físicos pueden seguir encendidos si el ESP32 quedó en MONITOREO y sigue
  funcionando sin PC: el firmware pasa solo a ESPERA en ≤ 6-8 s; si se colgó, solo desconectar la alimentación sirve.
- Si Ctrl+C falla, el programa puede seguir corriendo en ESPERA (LED apagados según su última línea).
- `vivo_compacto_exp.py` acepta una línea completa antigua (D5): mitigado en la ventana, no en la app.

## Evidencias (todas rotuladas SIMULACIÓN, en `evidencias_simulacion/`)
`auditoria_2026-11-30_050649_SIMULACION.txt` (antes de corregir), `auditoria_2026-11-30_052828_SIMULACION.txt`
(final), una evidencia `…_diag_rendimiento_SIMULACION.txt/.json` por sesión; salidas `salida_auditoria_ANTES_correcciones.txt`,
`salida_auditoria_DESPUES.txt`, `salida_pruebas_ventana.txt`, `salida_pruebas_instrumentado_post_auditoria.txt`.
Respaldo previo: `respaldo_pre_auditoria_2026-11-30/` (con SHA256).
