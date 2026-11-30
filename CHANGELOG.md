# Registro de cambios

Cronología reconstruida a partir de los documentos y las evidencias del proyecto. Las fechas son de **2026**. Los commits de este repositorio tienen la fecha en que se publicó el proyecto, no la fecha original de cada cambio: la fecha real de cada etapa es la de este registro.

## 29-11 — Aplicación de monitoreo
- **Agregado:** `dashboard/app_monitoreo.py/.html/.css`: participantes, prueba inicial de 60 s, monitoreo continuo sin límite, historial, guardado atómico, respaldo parcial cada 30 s y recuperación de sesiones interrumpidas. SIMULACIÓN: 44/44 comprobaciones.
- **Agregado:** verificación de la señal antes de la prueba (2 paneles válidos seguidos).
- **Agregado:** sincronización de la prueba con los paneles del ESP32.
- **Corregido:** la prueba ya no se detiene por un panel débil ("ESTABILIZA EL DEDO"); el resultado separa señal, comunicación, secuencia y tiempo. SIMULACIÓN 6/6.
- **Prueba física:** dashboard en vivo (01:14) 12/12 BPM y 61/61 líneas; prueba inicial (12:55) 0/12 por señal débil; dos intentos (13:27 y 13:28) detenidos antes de medir.

## 28-11 — Montaje reorganizado, LED y dashboard en vivo
- **Cambiado:** la ESP32 se reubicó entre dos protoboards; se volvieron a verificar el DS18B20 y el Pulse Sensor.
- **Agregado:** LED verde (GPIO 18), amarillo (19) y rojo (21) con 330 Ω; pruebas individuales y conjunta correctas.
- **Agregado:** `prueba_integracion_sensores_leds.py` (semáforo LED demostrativo por BPM): 12/12 en verde.
- **Probado:** Pulse Sensor en la muñeca: 0/12 en 3 intentos; control con dedo 12/12.
- **Agregado:** `prueba_sensores_simultaneos_sin_leds.py` (12/12, −3,5 %).
- **Agregado:** `herramientas_pc/ventana_prueba.py` (raw REPL, Ctrl+C sin reinicio, cronómetro, pitidos y conteo manual).
- **Agregado:** `prueba_dashboard_vivo.py`, `puente_serial_vivo.py` e `index_esp32_vivo.html` (línea VIVO cada 1 s).
- **Agregado:** tarjeta de sudoración **simulada** en el dashboard (valor ficticio, solo en pantalla).

## 27-11 — Diagnóstico de GPIO 33
- **Probado:** un divisor 10K/10K sin el HW-103 también satura el ADC → no está demostrado que el HW-103 esté dañado.

## 26-11 — Conductancia con HW-103
- **Agregado:** `prueba_gsr_gpio33.py`, `prueba_hw103_adc.py`, `prueba_hw103_adc_10k.py`.
- **Probado:** con 100 kΩ y 10 kΩ, lectura saturada (65535).

## 25-11 — Dashboard con datos reales
- **Agregado:** `puente_serial.py`, `index_esp32.html` (a partir del dashboard original) y `prueba_integracion_dashboard.py` (línea `DATOS:` + corrección **P7**).
- **Agregado:** prueba guiada y prueba de conteo en el dashboard; marcas en el registro.
- **Probado:** pruebas 26–31; exactitud media −2,94 BPM (−4,9 %).
- **Agregado:** `prueba_integracion_dashboard_exp.py` y `pruebas_pc/comparar_mediana.py` (análisis P8, no adoptado).

## 19-11 — Diagnóstico del pulso y plan de LED
- **Probado:** pruebas 18–25: mesa firme frente a cojín, BPM frente a conteo (−3,3 %, −1,5 %), retiro del dedo sin BPM falsos.
- **Agregado:** documentación técnica, conexiones, historial de pruebas y plan de finalización (su contenido está integrado en `documentacion/`; el historial se publica como copia anonimizada).
- **Decidido:** pines GPIO 18/19/21 para los LED; `prueba_leds_gpio18_19_21.py`.

## 17-11 — Temperatura e integración
- **Agregado:** `prueba_temperatura_gpio27.py` (GPIO 27, 2,2 kΩ) y `prueba_integracion.py` (pulso + temperatura sin bloquear).
- **Agregado:** filtro de regularidad de los intervalos.
- **Probado:** integración validada (12/12); BPM falsos por movimiento; oscilación anormal intermitente.

## 16-11 — MicroPython y Pulse Sensor
- **Agregado:** MicroPython v1.29.0 en el ESP32; `main.py` (Etapa 1); `prueba_pulso.py` y `prueba_bpm.py`.
- **Corregido:** `UMBRAL` 150 → 400 (onda dícrota) y `RANGO_MINIMO = 1500` (BPM sin dedo).

## 12-11 — Cambio de plan
- **Cambiado:** de Arduino C++ con escenarios simulados a **MicroPython con sensores reales** (Pulse Sensor y DS18B20) y LED verde/amarillo/rojo.

## 09-11 — Primer contacto con el hardware
- **Probado:** identificación de la placa (ESP32-D0WD-V3, CP2102, COM3) con esptool.
- **Agregado:** bitácora del plan Arduino y fotos de los materiales.

## Octubre — Simulación
- **Agregado:** simulación en Wokwi (`wokwi/`): sensores simulados, índice de estrés, histéresis 75/65 %, Wi-Fi + MQTT, flujo de Node-RED.
- **Probado (08-10):** 9 escenarios en Wokwi y pruebas automáticas de la lógica.
