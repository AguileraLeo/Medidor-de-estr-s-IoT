# Protocolo físico PROPUESTO — instrumentación ESPERA vs MONITOREO (NO EJECUTADO)

Estado: **diseño solamente**. Requiere autorización explícita del equipo. No es F3.

## Objetivo
Medir en la placa real cuánto tiempo consume cada tarea del firmware en ESPERA y en MONITOREO, para explicar la
baja de muestras observada en F2 (243,5 → 239,9 cada 5 s). Usa `firmware_instrumentado_exp.py` **sin modificar**,
ejecutado temporalmente por raw REPL (no se escribe en la flash; `main.py` no se toca).

## Herramienta del PC (a crear solo con autorización)
Copia de `herramientas_pc/ventana_f0_alertas_exp.py` (que ya usa la conexión validada del puente y el heartbeat),
con estas diferencias:
- programa: `diagnostico_rendimiento_instrumentado/firmware_instrumentado_exp.py`;
- referencia BPM leída del perfil real (`registros_pruebas_exp/F1_2026-11-30/participantes.json`, perfil con
  `verificacion.apto = true`, hoy 68,8 BPM del 30-11 03:45). Nunca escrita a mano. Si el equipo pide una referencia nueva,
  primero F1 con la app experimental;
- guarda las líneas INSTR del final en la evidencia y ejecuta `analizar_reporte.py` sobre ella.

## Pantalla
Estado de COM3 y del ESP32 · heartbeat (`hp`) · calidad de señal y BPM reales · temperatura · modo (`md`) y estado
(`es`) informados por el ESP32 · LED 18/19/21/22 informados · cuenta de 5 s · cronómetro continuo (fase y total) ·
sonidos al iniciar cada fase y al terminar · botón **DETENER** siempre visible.

## Secuencia
1. Verificaciones: hashes del manifiesto, COM3 libre, ninguna app abierta, carpeta de evidencias.
2. Abrir la ventana (no se conecta sola). Pulsar **Conectar**: el ESP32 arranca en ESPERA, LED `0000`.
3. Pulse Sensor en un dedo de la mano izquierda, DS18B20 en la muñeca, mano apoyada.
4. El botón **INICIAR** se habilita con 2 paneles válidos seguidos (señal real).
5. Cuenta regresiva de 5 s (pitidos). **Fase A: 60 s en ESPERA** (12 paneles), LED apagados.
6. Al terminar A: la ventana envía `#M MONITOREO <ref>` (la referencia real del perfil). **Fase B: 60 s en
   MONITOREO** con las reglas reales de LED (no se fuerza ningún GPIO; si hay SIN_SEÑAL se enciende el blanco).
7. Fin: `#M ESPERA` → 3 s → Ctrl+C. El firmware apaga los 4 LED, imprime `FIN`, luego el reporte `INSTR_INICIO` …
   `INSTR_FIN` (~2 KB, ~0,2 s). La ventana confirma `leds_al_reportar = 0000`, pide confirmación visual y libera COM3.
8. Opcional (segunda autorización): repetir en orden inverso (B primero, luego A) para separar el efecto del modo
   del efecto del tiempo transcurrido.

## Seguridad
- DETENER en cualquier momento: `#M ESPERA` + Ctrl+C (el `finally` apaga los 4 LED antes del reporte).
- Si la ventana o el PC se cierran: sin heartbeat, el ESP32 pasa solo a ESPERA con LED apagados en ≤ 8 s.
- Un panel inválido nunca detiene la prueba; no se usan pulsos simulados; no se cambian umbrales.

## Qué se registra
Todo lo VIVO (igual que en F2) + el reporte: por modo, llamadas / total / media / máximo de ADC, P7, lectura de
comandos, heartbeat, procesamiento de comandos, LED, JSON, escritura serial, DS18B20 (conversión, lectura, búsqueda),
BPM, armado del panel, evaluación por estado, watchdog, vuelta completa, duración real de `sleep_ms(1)`,
histograma de separación entre muestras, muestras y duración por panel, eventos de modo, líneas y bytes.

## Criterios para aceptar los datos (no son criterios de F3)
- Reporte completo (`INSTR_FIN`) con `fin = CTRL_C` y `leds_al_reportar = 0000`.
- 0 líneas VIVO perdidas; ≥ 11 paneles por fase; 4 LED apagados en ESPERA y solo el LED del estado en MONITOREO.
- Sobrecarga: muestras por panel en ESPERA dentro de ±1,5 de lo medido en F1/F2 (241–244) y sobrecarga calculada
  con la calibración de la placa < 0,5 % del tiempo. Si no, la instrumentación altera lo que mide: informar.

## Limitaciones conocidas
- Reinicio, desconexión USB o corte de energía: **no hay reporte** (está solo en RAM; no se escribe en la flash).
- Un segundo Ctrl+C durante el reporte lo corta (`INSTR_INCOMPLETO`); los LED ya están apagados.
- La recolección de basura no se mide directamente (consultarla recorre toda la memoria y agregaría pausas);
  se observa de forma indirecta en el histograma de separaciones y en el tiempo máximo de la vuelta.
