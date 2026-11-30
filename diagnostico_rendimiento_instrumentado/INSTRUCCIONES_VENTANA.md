# Ventana «Diagnóstico de rendimiento ESP32» — instrucciones

Estado (30-11-2026): **probada solo en SIMULACIÓN** (ventana 59/59; auditoría de seguridad 126/126, ver `INFORME_auditoria_seguridad.md`). No validada físicamente. El modo real requiere
autorización explícita del equipo.

## Archivos
| Archivo | Función |
|---|---|
| `ventana_diagnostico.py` | Ventana tkinter. Solo muestra el estado del controlador; no tiene lógica del protocolo. |
| `controlador_diagnostico.py` | Protocolo (fases, heartbeat, comandos, finalización segura), verificaciones previas, evidencia y `TransporteReal`. |
| `simulador_diagnostico.py` | `TransporteSimulado`: ejecuta la **copia instrumentada real** con el hardware simulado del banco de pruebas. |
| `pruebas_ventana_diagnostico.py` | 54 comprobaciones sin hardware (un módulo `serial` falso impide abrir puertos). |
| `analizar_reporte.py` (existente) | Se ejecuta automáticamente al final sobre la evidencia. |

Reutiliza sin modificar: `dashboard/puente_serial_vivo.py` (raw REPL, Ctrl+C sin reinicio), `dashboard/vivo_compacto_exp.py`
y el banco `dashboard/pruebas_pc/prueba_alertas_leds_exp.py` (cargado en memoria).

## Uso
```
python ventana_diagnostico.py --simulacion [--escenario normal|colores|sin_senal|corte|desconexion|falla_adc|falla_conexion] [--rapidez 1]
python ventana_diagnostico.py --real [--puerto COM3]      # SOLO con autorización de prueba física
```
(Python 3.13 con pyserial; en Windows, el ejecutable `python` de esa versión.)

## Protocolo implementado
1. **Al abrir**: verificaciones previas (identidad sha256 de la copia instrumentada; referencia BPM de una prueba
   inicial apta guardada en un perfil — en real exige origen `esp32`, hoy 68,8 BPM del 30-11 03:45; en real, presencia
   de COM3 en la lista de puertos **sin abrirlo** y app de monitoreo cerrada). INICIAR solo se habilita si todo está OK.
   **Nada se conecta al abrir la ventana.**
2. **INICIAR** (usuario): se carga el programa por raw REPL. Al llegar la primera línea VIVO (ESP32 en ESPERA,
   LED apagados) empieza la **preparación de 5 s** con pitidos.
3. **Fase A — ESPERA, 60 s**: solo heartbeats `#H` cada 2 s. LED deben estar 0000.
4. **Cambio de modo**: se envía `#M MONITOREO <ref>`; la fase espera una confirmación VÁLIDA y ACTUAL (línea completa
   enviada por el ESP32, posterior al envío, `md` MONITOREO, misma `ref`, `mc` aumentado). Reenvío a los 3 y 6 s; a los
   10 s sin confirmar: ERROR_MODO y cierre seguro.
   **Fase B — MONITOREO, 60 s contados desde la confirmación.** LED según las reglas reales del firmware. Si el ESP32
   sale de MONITOREO (p. ej. SIN_PC) o se reinicia: INCOMPLETA y cierre seguro.
   Los 60 s son una fase de diagnóstico, no un límite del monitoreo normal.
5. **Finalización** (fin normal, DETENER, error o pérdida de comunicación): `#M ESPERA` → espera la línea que lo
   confirma (LED 0000; hasta 3 s, o 2,5 s con DETENER) → Ctrl+C (sin reiniciar) → espera `FIN` e `INSTR_FIN`
   (hasta 8 s) → cierre del puerto → `analizar_reporte.py` → resultados → confirmación visual de los 4 LED (Sí/No).

## Seguridad
- DETENER habilitado desde el instante en que se pulsa INICIAR y en todas las fases; nunca espera al controlador
  ni al puerto (deja el pedido; un 2.º pedido se ignora). Durante la carga: CANCELADA sin esperar al ESP32; cerrar la ventana durante la
  prueba también ejecuta la finalización segura antes de cerrarse.
- Nunca se muestra un BPM que el ESP32 no informó como actual (panel ≤ 6,5 s y línea ≤ 3 s); sin datos frescos, BPM,
  temperatura y LED se muestran como «sin datos» / «?» (no como apagados).
- Pérdida de comunicación: aviso a los 3 s; a los 12 s, finalización segura. Si el ESP32 no responde, el resultado
  dice **«LED NO CONFIRMADO»** (no se afirma el apagado); el firmware pasa solo a ESPERA sin heartbeat en ≤ 6–8 s.
- No se modifican umbrales, watchdog, P7 ni reglas de LED; no se fuerzan GPIO; no se generan pulsos en modo real.
- Modo real: rapidez fija 1 y fases fijas 5/60/60 (el controlador rechaza otros valores).

## Evidencia (privada, nunca sobrescrita)
- Real: `documentacion/evidencias/AAAA-MM-DD_HHMMSS_diag_rendimiento_REAL.txt` + `.json` + `_crudo_puente.txt`.
- Simulación: `diagnostico_rendimiento_instrumentado/evidencias_simulacion/…_SIMULACION.txt` + `.json`, con la
  primera línea «SIMULACIÓN — SIN ESP32 CONECTADO».
- Archivos creados con modo exclusivo (`x`): una segunda ejecución nunca reemplaza a la primera.
- Contenido: fecha/hora, sha256 de la copia, referencia y su origen, verificaciones, inicio/fin de cada fase,
  todas las líneas VIVO completadas, comandos enviados, eventos, FIN, reporte INSTR, análisis, resultado, LED finales.
  La confirmación visual se guarda en `…_confirmacion.txt` (archivo aparte).

## Limitaciones antes de una prueba física
- El transporte real no se ejecutó nunca (prohibido en esta etapa); solo se comprobó que no se crea sin INICIAR.
- En simulación el firmware corre con reloj virtual: muestras siempre 250/5 s y µs de CPython. No mide la placa.
- Con rapidez > 1, la ventana se redibuja cada 200 ms reales (2,4 s del protocolo a ×12): solo afecta la simulación.
- El reporte INSTR se pierde si el ESP32 se reinicia, se desconecta o pierde energía.
- Antes de usar `--real`: cerrar la app de monitoreo, verificar hashes, Pulse Sensor en dedo izquierdo, DS18B20 en
  la muñeca, mano apoyada, y autorización explícita.

## Auditoría de seguridad (30-11-2026)
Escrituras en un hilo emisor con plazo de 1 s; la consulta de estado nunca espera más de 50 ms; plazo total de
cierre 40 s con cierre de emergencia; aviso rojo visible si el apagado de los LED no está confirmado (recomienda
desconectar la alimentación). Resultados posibles: COMPLETA, DETENIDA, CANCELADA, ERROR, ERROR_MODO, INCOMPLETA,
SIN_COMUNICACION. Detalle y plazos: `INFORME_auditoria_seguridad.md`.

## Indicador de calidad de señal (30-11-2026, solo visual)
Durante VALIDANDO_PULSO y siempre que haya una línea ACTUAL (≤ 3 s, completa, panel ≤ 6,5 s): variación ADC, umbral
de P7 (1500, leído del firmware), margen, barra con zonas <1500 «Amplitud insuficiente», 1500-1799 «Amplitud con poco
margen», ≥1800 «Amplitud con margen favorable», y por separado «Panel según P7: VÁLIDO/INVÁLIDO» con su motivo.
Es ORIENTATIVO: no cambia P7 ni el criterio 3/3, no diagnostica estrés y un panel puede ser INVÁLIDO aunque la
amplitud sea suficiente. Sin datos actuales muestra «SIN DATOS ACTUALES» (nunca una variación anterior).
Pruebas: `pruebas_calidad_senal.py` 26/26; ventana 70/70; auditoría 126/126 (simulación).
