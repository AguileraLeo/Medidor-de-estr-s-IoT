# Arquitectura del prototipo físico

## 1. Vista general

```
┌──────────────────────── ESP32 (MicroPython v1.29.0) ────────────────────────┐
│ prueba_dashboard_vivo.py                                                     │
│  • Pulse Sensor (GPIO 34, ADC1) ─ lectura cada 20 ms ─ detección de latidos  │
│  • DS18B20 (GPIO 27, 1-Wire)    ─ medición cada 2 s sin bloquear             │
│  • Panel de BPM cada 5 s (algoritmo P7 + filtro de regularidad)              │
│  • Línea VIVO:{json} cada 1 s por el puerto serie                            │
│  • LED GPIO 18/19/21 fijos en 0 en esta versión                              │
└──────────────────────────────┬───────────────────────────────────────────────┘
                               │ USB (CP2102, COM3), raw REPL
┌──────────────────────────────▼──────────────── PC (Python 3.13) ─────────────┐
│ puente_serial_vivo.py  ── conexión, lectura y validación de las líneas VIVO  │
│        ▲ importado por                                                       │
│ app_monitoreo.py       ── participantes, prueba inicial, monitoreo, historial│
│  • Servidor HTTP local 127.0.0.1:8765 (API JSON + eventos SSE)               │
│  • registros_participantes/  (JSON locales, NO se publican)                  │
│  • documentacion/evidencias/AAAA-MM-DD_hhmm_*.txt (registro técnico)         │
└──────────────────────────────┬───────────────────────────────────────────────┘
                               │ HTTP + SSE (solo en el mismo PC)
┌──────────────────────────────▼──────────────── Navegador ────────────────────┐
│ app_monitoreo.html / index_esp32_vivo.html                                   │
│  BPM, temperatura, calidad de la señal, conexión, gráficos, historial        │
└──────────────────────────────────────────────────────────────────────────────┘
```

## 2. Responsabilidades

| Capa | Decide | No hace |
|---|---|---|
| ESP32 | Si hay un latido, si el BPM es válido y si la temperatura es reciente | No guarda datos ni conoce a los participantes |
| Puente (PC) | Si una línea es válida y si se perdió alguna | No recalcula el BPM |
| Aplicación (PC) | Criterio de "apto", sincronización, sesiones, eventos | No cambia los valores recibidos ni rellena huecos |
| Navegador | Presentación | No guarda las series (las guarda Python) |

**Principio de diseño:** cuando falta un dato, se registra como ausente (`null`) y se informa el motivo. Nunca se inventa.

## 3. Programas por capa

| Capa | Archivo vigente | Versiones anteriores conservadas |
|---|---|---|
| ESP32 | `esp32-micropython/pruebas/prueba_dashboard_vivo.py` | `prueba_pulso.py`, `prueba_bpm.py`, `prueba_integracion*.py`, `prueba_sensores_simultaneos_sin_leds.py`, programas de LED y HW-103 |
| ESP32 (arranque) | `esp32-micropython/main.py` (Etapa 1, sin sensores) | `main_etapa1_copia.py` |
| Puente | `dashboard/puente_serial_vivo.py` | `dashboard/puente_serial.py` (mpremote) |
| Aplicación | `dashboard/app_monitoreo.py/.html/.css` | `dashboard/respaldo/2026-11-29_pre_*` |
| Dashboard simple | `dashboard/index_esp32_vivo.html` | `index_esp32.html`, `original/index.html` |
| Herramienta de pruebas | `herramientas_pc/ventana_prueba.py` | — |
| Análisis | `dashboard/pruebas_pc/comparar_mediana.py` | — |

## 4. Simulación (arquitectura anterior, octubre)

La simulación en Wokwi usaba otra arquitectura: decisión en el ESP32 con dos núcleos, Wi-Fi + MQTT hacia HiveMQ y supervisión en Node-RED. Ver [etapa 2](../02-diseno-y-simulacion/README.md).

---
Anterior: [Errores y soluciones](../12-errores-y-soluciones/README.md) · Siguiente: [Limitaciones y pendientes](../14-limitaciones-y-pendientes/README.md)
