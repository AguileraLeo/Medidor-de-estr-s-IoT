# Etapa 2 · Diseño y simulación en Wokwi

**Tipo de trabajo:** SIMULACIÓN. Ninguna señal de esta etapa proviene del cuerpo de una persona.

Archivos: [`wokwi/`](../../wokwi/) (código y circuito), [`wokwi/README.md`](../../wokwi/README.md) (documentación original de la simulación) y [`node-red/flows.json`](../../node-red/flows.json).

## 1. Uso de Wokwi

Wokwi es un simulador de electrónica en línea. Se usó para diseñar y probar la lógica del medidor antes de tener el hardware. Proyecto público: <https://wokwi.com/projects/477330863911824385>.

| Archivo | Contenido |
|---|---|
| `wokwi/sketch.ino` | Programa principal Arduino C++ (dos núcleos: control local y red) |
| `wokwi/stress_logic.h` | Calibración, índice, filtro EMA e histéresis |
| `wokwi/simulated_sensors.h` | Generadores de señales simuladas (pulso, SpO₂, RR, GSR) |
| `wokwi/diagram.json` | Circuito reorganizado (mismas 35 conexiones que el original) |
| `wokwi/diagram_original.json` | Circuito original |
| `wokwi/libraries.txt` | Bibliotecas de Wokwi |
| `wokwi/img/` | Capturas del circuito y gráfico **calculado** de la histéresis |

![Circuito simulado en Wokwi](../../wokwi/img/circuito_wokwi_reorganizado.png)

## 2. Circuito simulado

| ESP32 | Componente | Función |
|---|---|---|
| GPIO 34 (ADC1) | Potenciómetro "Pulso" | Frecuencia cardíaca SIMULADA (40–180 lpm) |
| GPIO 35 (ADC1) | Potenciómetro "SpO2" | SpO₂ SIMULADA (85–100 %) |
| GPIO 32 (ADC1) | Potenciómetro "GSR" | Conductancia SIMULADA (0,5–20 µS) |
| GPIO 4 | DS18B20 + 4,7 kΩ a 3V3 | Temperatura (modelo de Wokwi) |
| GPIO 21 / 22 | MPU6050 SDA / SCL | Movimiento (modelo de Wokwi) |
| GPIO 25 / 26 / 33 | LED rojo / verde / azul (220 Ω) | Alerta / normal / estado MQTT |
| GPIO 23 | Zumbador | Pitido en ALERTA |
| GPIO 27 | Interruptor | Simular un corte de red |
| GPIO 14 | Pulsador "CAL" | Recalibrar |

Solo se usaron pines **ADC1** para las entradas analógicas, porque el ADC2 del ESP32 no funciona con el Wi-Fi activo.

## 3. Flujo de adquisición de datos (simulación)

```
Potenciómetros / modelos de Wokwi
        │  (1 lectura por segundo, núcleo 1)
        ▼
ESP32: calibración → índice → EMA → estados con histéresis → LED y zumbador
        │  cola de 1 elemento (no bloquea)
        ▼
ESP32 núcleo 0: Wi-Fi + MQTT ──► broker.hivemq.com:1883 ──► Node-RED (PC)
```

- El control local **nunca espera a la red**: si el Wi-Fi o el broker fallan, la alerta sigue funcionando.
- Tópicos: `medidor-estres-iot/esp32-01/{datos,estado,alerta,cmd}`. Los datos simulados se marcan con `"simulado":["hr","spo2","hrv","gsr"]`.
- `node-red/flows.json` es un flujo **reconstruido** a partir del README, porque el flujo original no estaba disponible; usa los mismos tópicos y el mismo broker.

## 4. Resultados de la simulación

| Prueba | Tipo | Resultado documentado |
|---|---|---|
| 9 escenarios en Wokwi (08-10-2026): calibración, reposo, alerta > 75 %, LED y zumbador, histéresis 65–75 %, bajo 65 %, corte de red, autonomía sin red, reconexión + recalibración | SIMULACIÓN | OK |
| Pruebas automáticas en el PC con los mismos `.h`: 75,0 no activa y 75,1 sí; 65,0 mantiene y 64,9 libera; con el índice oscilando entre 72 y 78 %, 1 cambio con histéresis frente a 99 sin ella | SIMULACIÓN | OK |
| Node-RED con broker local y JSON de prueba | SIMULACIÓN | OK |
| Recepción en vivo desde HiveMQ con Wokwi y botón "Recalibrar" del panel | — | **Pendiente**, según el README original |

Los archivos de prueba automática (`test/test_logic.cpp`, `test/registro_wokwi.md`) **no están disponibles** en el proyecto; sus resultados solo se conocen por el resumen del README.

![Gráfico calculado de la histéresis](../../wokwi/img/grafico_histeresis_calculado.png)

*Gráfico generado con la fórmula del firmware. Es un cálculo, no una medición.*

## 5. Limitaciones de la simulación

- Las señales de pulso, SpO₂, HRV y GSR son **simuladas**, no fisiológicas.
- El índice y sus pesos no están validados.
- El corte de red se provoca con un interruptor; en Wokwi el tiempo puede correr más lento que el real.
- Broker público sin TLS y sin almacenamiento de datos sin conexión.

## 6. Cambios respecto del diseño original al pasar al hardware

| Aspecto | Simulación | Prototipo físico | Motivo documentado |
|---|---|---|---|
| Lenguaje | Arduino C++ | MicroPython | Nuevo plan del 12-11-2026 |
| Pulso | MAX30102 simulado | Pulse Sensor real | Nuevo plan del 12-11-2026 (el motivo de la elección no está documentado) |
| DS18B20 | GPIO 4, 4,7 kΩ | GPIO 27, 2,2 kΩ | Cambio decidido durante el montaje (17-11) |
| GSR | Potenciómetro | HW-103 evaluado; sin medición válida | Ver [etapa 6](../06-conductancia/README.md) |
| MPU6050, SpO₂, zumbador | Incluidos | No incluidos | Fuera del alcance del prototipo físico |
| Red | Wi-Fi + MQTT + Node-RED | USB serie + dashboard local | Nuevo plan del 12-11-2026; la red no forma parte del prototipo actual |
| Índice ponderado | Implementado | **No implementado** | El prototipo físico mide BPM y temperatura; los estados respecto de la línea base están pendientes |

---
Anterior: [Etapa 1](../01-origen-y-objetivos/README.md) · Siguiente: [Etapa 3 · Montaje físico](../03-montaje-fisico/README.md)
