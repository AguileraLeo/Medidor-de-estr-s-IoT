# Etapa 1 · Origen del proyecto y objetivos

> **Aviso.** El Medidor de Estrés IoT es un proyecto académico y experimental. **No es un dispositivo médico** y no diagnostica estrés ni ninguna condición de salud.

## 1. Problema que se buscaba abordar

Según los documentos del proyecto, el punto de partida fue una observación simple: **el estrés sostenido casi nunca se mide mientras ocurre**. Normalmente la persona lo nota tarde, cuando ya lleva horas o días acumulándolo.

El equipo identificó tres carencias:

1. **No hay medición continua**: las señales del cuerpo no se registran mientras ocurren.
2. **Sin una señal en el momento no hay oportunidad de reaccionar.**
3. **Si el aviso depende de un servidor**, basta con que falle Internet para que deje de funcionar.

La pregunta que guió el proyecto fue: **¿cómo avisar a tiempo, de forma continua y sin depender de la red?**

## 2. Por qué un medidor de estrés IoT

La propuesta inicial fue un **dispositivo de muñeca basado en un ESP32** que hiciera tres cosas una vez por segundo:

- **Medir** señales del cuerpo que cambian con la activación fisiológica.
- **Decidir** en el propio dispositivo, comparando cada lectura con el **reposo de la misma persona**.
- **Avisar** en el mismo dispositivo (LED y zumbador) y, además, enviar los datos a un panel de supervisión. El aviso nunca debía depender de ese panel.

**Información no disponible:** los archivos del proyecto no registran por qué se eligió este tema frente a otras ideas posibles, ni quién lo propuso. Esta sección se limita a la motivación técnica que sí está documentada.

## 3. Objetivos iniciales

| Objetivo | Origen en los archivos |
|---|---|
| Adquirir señales fisiológicas con un ESP32 | README de la simulación (`wokwi/README.md`) |
| Calcular un **índice de estrés orientativo de 0 a 100 %** respecto de una línea base personal | `wokwi/stress_logic.h`, `wokwi/README.md` |
| Activar una alerta local con **histéresis** (entra sobre 75 %, sale bajo 65 %) para que no se encienda y apague a cada rato | `wokwi/README.md` |
| Publicar los datos por **Wi-Fi + MQTT** hacia **Node-RED** | `wokwi/sketch.ino`, `node-red/flows.json` |
| Funcionar aunque falle la red | `wokwi/README.md`, §3.1 |

## 4. Funcionalidades previstas al inicio

- Medición de frecuencia cardíaca, oxigenación (SpO₂), variabilidad cardíaca (HRV/RMSSD), conductancia de la piel (GSR), temperatura de la piel y movimiento.
- Calibración inicial del reposo de cada persona (20 muestras válidas, unos 40 s).
- Índice ponderado: `100 · (0,35·GSR + 0,25·HR + 0,25·HRV + 0,15·TEMP)`, suavizado con un filtro EMA.
- Estados CALIBRANDO → NORMAL → ALERTA con LED verde, rojo y azul y un zumbador.
- Descarte de muestras con movimiento (MPU6050).
- Envío de los datos a un panel Node-RED por MQTT.

Los pesos y escalas del índice son **supuestos de diseño del equipo**, no umbrales clínicos.

## 5. Componentes y tecnologías considerados

| Tipo | En el diseño inicial (simulación) | En el prototipo físico (desde el 12-11-2026) |
|---|---|---|
| Microcontrolador | ESP32 | ESP32 (ESP32-D0WD-V3) |
| Lenguaje | Arduino C++ | **MicroPython v1.29.0** |
| Pulso | MAX30102 (simulado con potenciómetro) | **Pulse Sensor** analógico de 3 cables |
| SpO₂ | MAX30102 (simulado) | No incluido |
| Conductancia / sudoración | Sensor GSR (simulado) | Módulo **HW-103** evaluado (sin éxito, ver etapa 6) |
| Temperatura | DS18B20 (GPIO 4) | **DS18B20** (GPIO 27) |
| Movimiento | MPU6050 | No incluido |
| Indicadores | LED verde, rojo y azul + zumbador | LED verde, amarillo y rojo (GPIO 18/19/21) |
| Comunicación | Wi-Fi + MQTT (HiveMQ) → Node-RED | **USB serie** → programa Python en el PC → dashboard web local |

## 6. Limitaciones iniciales reconocidas

- **Wokwi no incluye** el MAX30102 ni un sensor GSR; esas señales se simularon con potenciómetros.
- El índice de estrés **no está validado** clínicamente.
- La calibración de 40 s se acortó para la demostración.
- El servidor MQTT usado (HiveMQ público) no tiene TLS.
- No había almacenamiento local de datos sin conexión.

## 7. Cambio de rumbo hacia el prototipo físico

El **12-11-2026** el equipo reemplazó el plan del primer prototipo físico (Arduino C++ con escenarios de estrés **simulados por software** y LED verde/rojo/azul, registrado en [`hardware/bitacora_2026-11-09_plan_arduino.md`](../../hardware/bitacora_2026-11-09_plan_arduino.md)) por un plan con:

- **MicroPython** en lugar de Arduino C++;
- **sensores reales**: Pulse Sensor y DS18B20;
- LED **verde, amarillo y rojo**;
- estados experimentales calculados respecto de una línea base en reposo;
- avance por etapas, sin pasar a la siguiente sin confirmación y sin afirmar pruebas no hechas.

El prototipo físico **no usa** Wi-Fi, MQTT, Node-RED ni el índice ponderado de la simulación. Su evolución se documenta desde la [etapa 3](../03-montaje-fisico/README.md).

---
Siguiente: [Etapa 2 · Diseño y simulación](../02-diseno-y-simulacion/README.md)
