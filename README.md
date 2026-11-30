# Medidor de Estrés IoT

Prototipo académico basado en un **ESP32 con MicroPython** que mide la **frecuencia cardíaca** (Pulse Sensor) y la **temperatura de contacto** (DS18B20). Envía los datos por USB a una **aplicación local** que verifica la calidad de la señal, registra sesiones de monitoreo y conserva el historial.

> **Aviso.** Es un proyecto académico y experimental. **No es un dispositivo médico**, no diagnostica estrés ni ninguna condición de salud, y sus lecturas no tienen validez clínica.

---

## 1. Qué es el proyecto

Un medidor de señales fisiológicas que busca, como objetivo final, **estimar si una persona se aleja de su estado de reposo** y avisarle con un semáforo luminoso. El proyecto tuvo dos fases:

| Fase | Qué es | Estado |
|---|---|---|
| **Simulación** (octubre 2026) | ESP32 en Wokwi con sensores simulados, índice de estrés 0–100 %, Wi-Fi + MQTT + Node-RED | Terminada |
| **Prototipo físico** (desde el 12-11-2026) | ESP32 real con MicroPython, Pulse Sensor, DS18B20, LED y aplicación de monitoreo en el PC | En desarrollo |

## 2. Qué problema aborda

El estrés sostenido casi nunca se mide mientras ocurre: normalmente se nota tarde. Faltan la medición continua y un aviso en el momento, y un aviso que dependa de Internet deja de funcionar si falla la red. → [Origen y objetivos](documentacion/01-origen-y-objetivos/README.md)

## 3. Qué se busca conseguir

- Medir señales del cuerpo de forma continua.
- Compararlas con la **línea base en reposo de cada persona**.
- Avisar con luces **verde / amarillo / rojo**, y **blanco** para la pérdida de señal.
- **No inventar nunca un dato**: si una lectura no es válida, se registra como ausente.

## 4. Cómo funciona

```
Pulse Sensor (GPIO 34) ─┐
                         ├─► ESP32 (MicroPython) ── USB ──► PC: app_monitoreo.py ──► Navegador
DS18B20 (GPIO 27) ───────┘    BPM cada 5 s,                 verifica, sincroniza,     127.0.0.1:8765
                              temperatura cada 1 s,         guarda las sesiones
                              línea VIVO:{json} por segundo
```

1. El ESP32 lee el pulso **50 veces por segundo**, detecta los latidos con una línea base adaptativa y, cada 5 s, calcula el BPM con la **mediana** de los intervalos, después de tres controles de calidad.
2. La temperatura se lee cada 2 s **sin interrumpir** el muestreo del pulso.
3. El PC recibe una línea JSON por segundo, la valida y la muestra en el navegador.
4. La aplicación verifica la señal, hace una prueba inicial de 60 s y registra el monitoreo continuo.

→ [Sensor de pulso](documentacion/04-sensor-pulso/README.md) · [Arquitectura](documentacion/13-arquitectura/README.md)

## 5. Hardware

| Componente | Uso |
|---|---|
| ESP32-D0WD-V3 (placa de 38 pines, CP2102, micro-USB) | Microcontrolador |
| Pulse Sensor de 3 cables | Pulso óptico (fotopletismografía) |
| DS18B20 tipo sonda + resistencia de 2,2 kΩ | Temperatura de contacto (1-Wire) |
| LED verde, amarillo y rojo + 3 resistencias de 330 Ω | Indicadores (probados; aún sin integrarse con la aplicación) |
| HW-103 | Evaluado para conductancia; **sin medición válida** |

## 6. Software

| Parte | Tecnología | Carpeta |
|---|---|---|
| Firmware | MicroPython v1.29.0 | [`esp32-micropython/`](esp32-micropython/) |
| Comunicación y aplicación | Python 3.13, pyserial, servidor HTTP con SSE | [`dashboard/`](dashboard/) |
| Interfaz | HTML, CSS y JavaScript sin frameworks | [`dashboard/`](dashboard/) |
| Herramienta de pruebas supervisadas | Python + tkinter | [`herramientas_pc/`](herramientas_pc/) |
| Simulación | Arduino C++ en Wokwi, MQTT, Node-RED | [`wokwi/`](wokwi/), [`node-red/`](node-red/) |

## 7. Conexiones

| ESP32 | Componente |
|---|---|
| GPIO 34 | Pulse Sensor S (morado) · + → 3V3 · − → GND |
| GPIO 27 | DS18B20 DATA (amarillo) + 2,2 kΩ a 3V3 · rojo → 3V3 · negro → GND |
| GPIO 18 / 19 / 21 | 330 Ω → LED verde / amarillo / rojo → GND |

→ [Guía de montaje](guias/montaje.md)

## 8. Instalación

```
python -m pip install -r requirements.txt
```

Grabar MicroPython en el ESP32 → [instalación](guias/instalacion.md) y [configuración del ESP32](guias/configuracion-esp32.md).

## 9. Iniciar la aplicación

```
cd dashboard
python app_monitoreo.py                 # con el ESP32 (puerto por defecto COM3; usa --puerto COMx)
python app_monitoreo.py --simulacion --datos C:\temp\sim   # sin ESP32, datos simulados
```

Se abre `http://127.0.0.1:8765/`. → [Ejecución](guias/ejecucion-dashboard.md)

## 10. Uso del monitoreo

1. Conectar el ESP32 desde la aplicación.
2. Crear o elegir un participante.
3. **Prueba inicial de 60 s**: se habilita con 2 paneles válidos seguidos; resultado apto con ≥ 9/12 BPM válidos, ≥ 90 % de temperatura y ≥ 90 % de datos.
4. **Monitoreo continuo** sin límite de tiempo; termina solo cuando el usuario lo indica.
5. **Historial** de sesiones por participante.

→ [Funcionamiento](guias/funcionamiento.md) · [Aplicación de monitoreo](documentacion/09-aplicacion-monitoreo/README.md)

## 11. Pruebas que respaldan el funcionamiento

| Resultado | Tipo |
|---|---|
| BPM frente a conteo manual: diferencia media de **−2,94 BPM (−4,9 %)** en las pruebas 29–31; entre −0,4 % y −4,3 % en las pruebas del 28-11; −3,0 % en el dashboard en vivo | PRUEBA FÍSICA |
| **0 BPM falsos** sin dedo en las pruebas 25 y 28 | PRUEBA FÍSICA |
| DS18B20: misma ROM en todas las sesiones y 0 errores en 31 lecturas (28 y 29-11) | PRUEBA FÍSICA |
| LED verde, amarillo y rojo: pruebas individuales y conjunta correctas | PRUEBA FÍSICA |
| Dashboard en vivo: 61/61 líneas, 12/12 BPM y 61/61 pantallas coincidentes | PRUEBA FÍSICA |
| Aplicación: 44/44 comprobaciones de la API, recuperación tras un cierre brusco y 6/6 escenarios de tolerancia | SIMULACIÓN |

Pruebas fallidas también documentadas: BPM falsos por movimiento y onda dícrota, oscilación anormal, muñeca 0/12, ADC saturado, prueba inicial 0/12. → [Pruebas y resultados](documentacion/11-pruebas-y-resultados/README.md)

## 12. Problemas resueltos

Onda dícrota contada dos veces · BPM sin dedo · BPM falsos por movimiento (filtro de regularidad) · BPM "atrasado" al retirar el dedo (P7) · ruido por superficie blanda · reinicios por `raw repl` (ejecución sin reinicio) · conteo manual desincronizado (ventana visual) · prueba inicial cancelada por un solo panel débil (tolerancia a movimientos). → [Errores y soluciones](documentacion/12-errores-y-soluciones/README.md)

## 13. Limitaciones

- Validado solo **con el dedo**, en reposo, con una sola persona; en la muñeca no se obtuvo BPM.
- `RANGO_MINIMO = 1500` queda justo para la señal real.
- La temperatura es de **contacto**, no corporal central.
- La conductancia no mide (ADC saturado); la sudoración del dashboard es **simulada**.
- Depende de un PC con Windows conectado por USB.

## 14. Pendientes

- Prueba física de la prueba inicial con tolerancia a movimientos y de un monitoreo continuo largo.
- Línea base personal y criterios de alerta verde/amarillo/rojo/blanco.
- LED blanco y **semáforo flotante** para Windows sincronizado con los LED.
- Diagnóstico de GPIO 33 y medición segura de conductancia.

→ [Limitaciones y pendientes](documentacion/14-limitaciones-y-pendientes/README.md) · [Sistema de alertas](documentacion/10-sistema-alertas/README.md)

---

## Estructura del repositorio

```
├── README.md · CHANGELOG.md · requirements.txt · .gitignore
├── esp32-micropython/        firmware: main.py (Etapa 1) y programas de prueba
├── dashboard/                puentes serie, dashboards, aplicación de monitoreo, versiones anteriores
├── herramientas_pc/          ventana de pruebas supervisadas
├── wokwi/                    simulación (Arduino C++), su README e imágenes
├── node-red/                 flujo de la simulación
├── hardware/                 fotos de materiales y montaje, bitácora del plan inicial
├── registros_participantes/  datos locales de la aplicación (no se publican)
├── documentacion/            etapas 01–14 y evidencias anonimizadas
└── guias/                    instalación, montaje, configuración, ejecución, uso y problemas
```

## Privacidad

El repositorio **no contiene** perfiles, sesiones ni identificadores de participantes. Los registros técnicos publicados están anonimizados: no se cambió ningún valor medido. `.gitignore` excluye `registros_participantes/` y los nuevos registros que generan las aplicaciones.

En esta copia publicada se generalizaron algunos comentarios del código y dos textos de la interfaz que nombraban a personas (por ejemplo, el botón "Iniciar cuenta regresiva" de `puente_serial_vivo.py`). No cambió ninguna instrucción: se verificó por comparación del árbol sintáctico (AST) que la lógica, los umbrales, los GPIO, los tiempos y la comunicación serie son idénticos a los de los archivos validados.

## Créditos y procedencia

Proyecto desarrollado por el equipo del Medidor de Estrés IoT en un curso universitario de programación robótica. Parte del código y de la documentación se elaboró con apoyo de asistentes de IA. El diseño visual del dashboard original toma como referencia un sistema de diseño retro de terceros (ver `dashboard/original/prompt.md`).
