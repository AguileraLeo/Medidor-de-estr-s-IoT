# Documentación del Medidor de Estrés IoT

Se recomienda leer en orden: cada etapa corresponde a una fase real del desarrollo.

| # | Documento | Contenido |
|---|---|---|
| 01 | [Origen y objetivos](01-origen-y-objetivos/README.md) | Problema, motivación, objetivos iniciales y cambio de rumbo |
| 02 | [Diseño y simulación](02-diseno-y-simulacion/README.md) | Wokwi, MQTT, Node-RED, índice y resultados de la simulación |
| 03 | [Montaje físico](03-montaje-fisico/README.md) | ESP32, MicroPython, USB/COM3, alimentación y primeros errores |
| 04 | [Sensor de pulso](04-sensor-pulso/README.md) | Pulse Sensor, algoritmo de BPM, parámetros reales y su evolución |
| 05 | [Sensor de temperatura](05-sensor-temperatura/README.md) | DS18B20, 1-Wire, pull-up y lectura sin bloquear |
| 06 | [Conductancia](06-conductancia/README.md) | HW-103, GPIO 33, saturación del ADC y diagnósticos pendientes |
| 07 | [LEDs](07-leds/README.md) | GPIO 18/19/21, pruebas individuales, conjuntas e integración |
| 08 | [Dashboard y comunicación](08-dashboard-y-comunicacion/README.md) | Puente serie, servidor local, línea VIVO y versiones |
| 09 | [Aplicación de monitoreo](09-aplicacion-monitoreo/README.md) | Participantes, prueba inicial, monitoreo continuo e historial |
| 10 | [Sistema de alertas](10-sistema-alertas/README.md) | Diseño previsto de 4 luces y estado real |
| 11 | [Pruebas y resultados](11-pruebas-y-resultados/README.md) | Todas las pruebas: simulaciones y pruebas físicas |
| 12 | [Errores y soluciones](12-errores-y-soluciones/README.md) | Qué falló, por qué y cómo se resolvió |
| 13 | [Arquitectura](13-arquitectura/README.md) | Capas, responsabilidades y programas vigentes |
| 14 | [Limitaciones y pendientes](14-limitaciones-y-pendientes/README.md) | Qué no hace el prototipo y qué falta |
| — | [Evidencias](evidencias/README.md) | Registros técnicos anonimizados de las pruebas |

Guías prácticas: [`../guias/`](../guias/).

## Convenciones

- **SIMULACIÓN**: sin el hardware real. **PRUEBA FÍSICA**: con el ESP32 y los sensores. **HIPÓTESIS**: explicación no comprobada.
- ✅ exitosa · ⚠️ parcial · ❌ fallida · ⏳ pendiente.
- Las fechas son de 2026, en formato día-mes.
- Los resultados fisiológicos publicados están **anonimizados** y corresponden a pruebas técnicas del prototipo, no a estudios con participantes.
