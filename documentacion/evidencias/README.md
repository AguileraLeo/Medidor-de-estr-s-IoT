# Evidencias técnicas

Registros de salida guardados durante las pruebas, desde el 25-11-2026. El nombre de cada archivo indica la fecha y la hora de inicio (`AAAA-MM-DD_hhmm_descripcion`).

## Anonimización

Estos archivos son **copias anonimizadas** de los registros originales. Se cambiaron solamente:

| Original | Publicado |
|---|---|
| Nombres de personas | "el participante" o "el equipo" |
| Identificador del participante en la aplicación | `p_ANONIMIZADO` |
| Rutas de carpetas del computador | `<proyecto>` o `%USERPROFILE%` |

**No se modificó ningún valor medido** (BPM, temperatura, variación, tiempos). Los originales se conservan en un respaldo privado y no se publican.

## Contenido

| Tipo | Archivos |
|---|---|
| Dashboard con el ESP32 (pruebas 26–31) | `2026-11-25_*_dashboard_esp32.txt` y `*_analisis.md` |
| Conductancia (HW-103 y divisor en GPIO 33) | `2026-11-26_*`, `2026-11-27_*` |
| Montaje reorganizado: DS18B20, BPM, LED, muñeca e integración | `2026-11-28_*` |
| Dashboard en vivo | `2026-11-29_0113_dashboard_vivo.txt` |
| Aplicación de monitoreo (registros técnicos) | `2026-11-29_0205_*`, `2026-11-29_1321_*`, `2026-11-29_1342_*` |
| Simulación de la tolerancia a movimientos | `2026-11-29_1345_*` y `2026-11-29_tolerancia_capturas/` (capturas con datos **simulados**) |

Las pruebas anteriores al 25-11 no tienen archivo de salida. Están reconstruidas en [`../11-pruebas-y-resultados/historial-detallado-09-al-27-nov.md`](../11-pruebas-y-resultados/historial-detallado-09-al-27-nov.md).
