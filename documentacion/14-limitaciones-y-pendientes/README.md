# Limitaciones y pendientes

## 1. Limitaciones del prototipo

**Generales**
- Proyecto académico experimental: **no es un dispositivo médico** y no mide ni diagnostica estrés.
- Las pruebas de exactitud son de **una sola persona**, en reposo, sentada y con el dedo sobre una mesa firme.
- El conteo manual de referencia también tiene error humano.
- El prototipo depende de un PC con Windows conectado por USB (puerto configurado por defecto: COM3). No es portátil ni inalámbrico.

**Pulso**
- No se obtuvo BPM en la **muñeca** (3 intentos, 0/12).
- La señal real es **limítrofe**: muchas ventanas válidas quedan entre 1500 y 2100 de variación, cerca del mínimo.
- BPM cada 5 s, no latido a latido; no hay HRV.

**Temperatura**
- Temperatura de contacto de una sonda metálica, de respuesta lenta. **No es la temperatura corporal central.**

**Conductancia**
- No hay medición: el ADC de GPIO 33 está saturado. La sudoración del dashboard es **simulada**.

**Alertas**
- No hay alertas automáticas respecto de la línea base personal. El semáforo del dashboard queda en gris. No existen el LED blanco ni el semáforo flotante.

## 2. Pendientes técnicos del algoritmo (sin aplicar)

| # | Pendiente | Detalle |
|---|---|---|
| P1 | `RANGO_MINIMO = 1500` queda justo | Ventanas con dedo de 1324–1492 fueron inválidas |
| P2 | Panel engañoso | "Estado: OK" mientras dura "Calculando..." (programas antiguos) |
| P3 | Ruido regular aceptado | El filtro aceptó 129 BPM falsos una vez |
| P4 | Recuperación lenta | Hasta 25 s sin BPM al volver a poner el dedo |
| P5 | `prueba_bpm.py` no imprime intervalos | Dificulta el diagnóstico |
| P7 | BPM de transición | Corregido con `MIN_NUEVOS = 3`; caso residual en la prueba 28 |
| P8 | Mediana con número par de intervalos | Sesgo a la baja (≈ −1,4 BPM según la comparación de la etapa de estabilización); corrección solo en la copia experimental |

## 3. Funcionalidades pendientes

| Pendiente | Depende de |
|---|---|
| Prueba física de la prueba inicial con la tolerancia a movimientos | Autorización y sesión supervisada |
| Monitoreo continuo largo con el ESP32 | Lo anterior |
| Línea base personal y criterios verde/amarillo/rojo | Decisión del equipo |
| LED blanco (pérdida de señal) | Pin, montaje y prueba |
| Semáforo flotante vertical para Windows sincronizado con los LED | Criterios de alerta |
| Integración de los LED con la aplicación de monitoreo | Criterios de alerta; copia experimental del programa del ESP32 |
| Diagnóstico de GPIO 33 con multímetro | — |
| Medición de conductancia con seguridad eléctrica evaluada | Diagnóstico anterior y análisis de seguridad |
| Pulse Sensor en la muñeca | Otro método de sujeción |
| Recuperación automática del puente tras un reinicio del ESP32 | — |
| Programa final en `main.py` (arranque autónomo) | Todo lo anterior |
| Registro fila por fila del montaje actual en la protoboard | Foto del montaje |

## 4. Diferencias conocidas entre documentos antiguos y el estado actual

| Documento o archivo | Dice | Realidad |
|---|---|---|
| `wokwi/README.md` | DS18B20 en GPIO 4; MAX30102, GSR, MPU6050; Wi-Fi y MQTT | Describe **solo la simulación** |
| `hardware/bitacora_2026-11-09_plan_arduino.md` | Arduino C++, LED en GPIO 25/26/33 | Plan anterior, reemplazado el 12-11 |
| `prueba_leds.py` | LED rojo en GPIO 27 | GPIO 27 es el DS18B20: **no ejecutar** |
| `prueba_temperatura.py` | GPIO 4 y 4,7 kΩ | El montaje usa GPIO 27 y 2,2 kΩ |
| `prueba_leds.py` (comentarios) | 220 Ω | El montaje usa 330 Ω |
| `main.py` | Programa de arranque | Solo imprime mensajes de la Etapa 1 |

---
Anterior: [Arquitectura](../13-arquitectura/README.md) · [Volver al índice](../README.md)
