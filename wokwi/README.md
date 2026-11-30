# Medidor de Estrés IoT con MQTT: simulación en Wokwi

Wearable basado en **ESP32** que adquiere señales fisiológicas, calcula un **índice de estrés orientativo (0–100 %)**, controla una alerta local con **histéresis 75 % / 65 %** y publica los datos por **Wi-Fi + MQTT** hacia **Node-RED**.

> **Aviso.** El índice de estrés es una **estimación experimental con fines académicos**. **No es un diagnóstico médico** ni está validado clínicamente.

Simulación: https://wokwi.com/projects/477330863911824385

## 1. Componentes: reales en Wokwi y simulados

**DS18B20** y **MPU6050** existen en Wokwi. **MAX30102** y **GSR** no existen, por eso se simulan.

| Componente | En la simulación | Tipo de dato |
|---|---|---|
| ESP32 | `board-esp32-devkit-c-v4` | real (modelo Wokwi) |
| MAX30102: frecuencia cardíaca | Potenciómetro "Pulso" (GPIO34), 40–180 lpm | SIMULADO |
| MAX30102: SpO₂ | Potenciómetro "SpO2" (GPIO35), 85–100 % | SIMULADO |
| MAX30102: HRV | Intervalos RR sintéticos generados desde el pulso; sobre ellos se calcula un RMSSD real | SIMULADO |
| Sensor GSR | Potenciómetro "GSR" (GPIO32), 0,5–20 µS | SIMULADO |
| DS18B20 | GPIO4, 1-Wire, pull-up 4,7 kΩ. Valor inicial 33 °C | modelo de sensor Wokwi |
| MPU6050 | I²C 21/22, dirección 0x68 | modelo de sensor Wokwi |
| LED + buzzer | LED rojo, verde y azul + buzzer | real (modelo Wokwi) |
| Wi-Fi | `Wokwi-GUEST` (red abierta, canal 6) | real |
| Broker MQTT | `broker.hivemq.com:1883` (público) | real (Internet) |
| Node-RED | Fuera de Wokwi, en el PC del estudiante | real |

Los datos simulados se marcan con `*` en el monitor serie y en el campo JSON `"simulado":["hr","spo2","hrv","gsr"]`.

## 2. Circuito y pines

| ESP32 | Conectado a | Función |
|---|---|---|
| GPIO34 (ADC1) | Potenciómetro Pulso | Frecuencia cardíaca simulada |
| GPIO35 (ADC1) | Potenciómetro SpO2 | SpO₂ simulada |
| GPIO32 (ADC1) | Potenciómetro GSR | Conductancia de la piel simulada |
| GPIO4 | DS18B20 DQ + 4,7 kΩ a 3V3 | Temperatura de la piel |
| GPIO21 / GPIO22 | MPU6050 SDA / SCL | Detección de movimiento |
| GPIO25 → 220 Ω → LED rojo | | ALERTA |
| GPIO26 → 220 Ω → LED verde | | NORMAL (parpadea = calibrando) |
| GPIO33 → 220 Ω → LED azul | | MQTT: fijo = conectado · parpadeo = conectando · apagado = sin red |
| GPIO23 | Buzzer | Pitido intermitente en ALERTA |
| GPIO27 | Interruptor deslizante | Corte de red: izquierda = ON · derecha = CORTE |
| GPIO14 | Pulsador "CAL" | Recalibrar |

Solo pines ADC1 porque el ADC2 no funciona con el Wi-Fi activo.

## 3. Cómo funciona

### 3.1 Dos núcleos
- Núcleo 1 — `loop()`, lazo de control local cada 1 s: lee sensores, RR sintéticos → RMSSD, calibración → índice → EMA, máquina de estados con histéresis, LED y buzzer. **Nunca espera a la red.**
- Núcleo 0 — tarea "net": Wi-Fi y MQTT (con LWT), publica JSON y eventos, recibe "recalibrar", cuenta muestras sin conexión.
- Comunicación entre ambos con `xQueueOverwrite` (cola de 1 elemento, no bloquea). Si el Wi-Fi o el broker caen, las alertas siguen funcionando.

### 3.2 Estados
CALIBRANDO (verde parpadea) → tras 20 muestras válidas → NORMAL (verde fijo) → índice > 75 % → ALERTA (rojo + buzzer) → índice < 65 % → NORMAL. Entre 65 y 75 % se mantiene el estado. El botón CAL o el comando MQTT "recalibrar" vuelven a CALIBRANDO.

### 3.3 Calibración
Espera 20 latidos (ventana del RMSSD) y promedia 20 muestras de 1 s (~35–40 s). Descarta muestras con movimiento. Línea base acotada a reposo: HR 50–90 lpm, RMSSD 20–120 ms, GSR 0,5–8 µS.

### 3.4 Índice (supuestos del equipo)
| Componente (0–1) | Fórmula | Fisiología |
|---|---|---|
| c_GSR | (GSR − GSR₀) / 8 µS | ↑ sudoración |
| c_HR | (HR − HR₀) / 40 lpm | ↑ frecuencia cardíaca |
| c_HRV | (RMSSD₀ − RMSSD) / (0,6 · RMSSD₀) | ↓ variabilidad |
| c_TEMP | (T₀ − T) / 2 °C | ↓ temperatura periférica |

Índice_bruto = 100 · (0,35·c_GSR + 0,25·c_HR + 0,25·c_HRV + 0,15·c_TEMP)
Índice = 0,35 · Índice_bruto + 0,65 · Índice_anterior (filtro EMA)

SpO₂ no entra en el índice (solo se informa y avisa bajo 90 %). Pesos y escalas son supuestos de diseño, no umbrales clínicos.

### 3.5 Movimiento (MPU6050)
Si |a| se aleja más de 0,35 g de 1 g, o el giro supera 60 °/s, la muestra se descarta y el índice conserva su valor.

## 4. MQTT

| Tópico | Contenido | QoS / retenido |
|---|---|---|
| `medidor-estres-iot/esp32-01/datos` | JSON cada 1 s | 0 |
| `medidor-estres-iot/esp32-01/estado` | `online` al conectar; `offline` lo publica el broker (LWT) | LWT QoS 1, retenido |
| `medidor-estres-iot/esp32-01/alerta` | Evento al cambiar de estado | 0 |
| `medidor-estres-iot/esp32-01/cmd` | Node-RED → ESP32: `recalibrar` | suscripción QoS 0 (PubSubClient) |

Ejemplo de `datos` (≈ 467 B):
```json
{"dispositivo":"esp32-01","uptime_s":77,"estado":"ALERTA","calibracion_pct":100,
 "hr_lpm":125,"spo2_pct":98.0,"hrv_rmssd_ms":23.0,"gsr_us":12.00,"temp_c":33.00,
 "indice_estres":75.1,"indice_bruto":85.0,
 "componentes":{"gsr":1.00,"hr":1.00,"hrv":1.00,"temp":0.00},
 "alerta":true,"movimiento":false,"temp_sensor_ok":true,"mpu_ok":true,
 "muestras_offline":0,"simulado":["hr","spo2","hrv","gsr"],
 "umbrales":{"on":75,"off":65},"aviso":"estimacion experimental, no diagnostico"}
```
Desempeño CALCULADO (no medido): paquete MQTT ≈ 505 B, ≈ 4,4 kbit/s con TCP/IP, aviso de caída ≈ 15 s (1,5 × keepAlive 10 s), alerta ≈ 5 muestras tras un salto fuerte.

## 5. Pruebas
- **Wokwi (ejecución real, 08-10-2026):** 9 escenarios OK (calibración, reposo, alerta > 75 %, LED y buzzer, histéresis 65–75 %, bajo 65 %, corte de red, autonomía sin red, reconexión) + recalibración con pulsador.
- **Pruebas automáticas en PC** con los mismos `.h`: umbrales exactos (75,0 no activa y 75,1 sí; 65,0 mantiene y 64,9 libera); índice oscilando 72–78 %: 1 cambio con histéresis vs 99 sin ella; filtro de movimiento; temperatura; línea base acotada. Todo OK.
- **Node-RED:** el flujo original se probó con broker local y JSON de prueba. **Pendiente:** recepción en vivo desde HiveMQ con Wokwi y botón Recalibrar del panel.

## 6. Limitaciones
Señales simuladas (no fisiológicas reales) · índice no validado · calibración de 40 s para la demo · corte de red controlado · broker público sin TLS · sin almacenamiento offline · en Wokwi el tiempo puede correr más lento.
