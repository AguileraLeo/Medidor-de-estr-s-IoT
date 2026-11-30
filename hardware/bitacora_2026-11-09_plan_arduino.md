> **Documento histórico.** Bitácora del primer plan del prototipo físico (Arduino C++ con escenarios simulados). Ese plan se reemplazó el 12-11-2026 por el de MicroPython con sensores reales. Los pines y montajes que describe **no corresponden** al montaje actual.

# Avance del prototipo físico ESP32: bitácora para retomar

Última actualización: 09-11-2026, 16:31. Estado: **ETAPA A casi cerrada; ETAPA B en curso** (montaje del LED verde).

Convención de estados: **COMPROBADO** (visto en el PC o en la placa), **INFORMADO** (lo dijo el equipo), **ESTIMADO** (calculado o deducido de fotos), **PENDIENTE**.

## 1. Encargo (resumen del prompt original)

Actuar como profesor de laboratorio y programador para construir la primera versión física del Medidor de Estrés IoT.

**Objetivo:** ESP32 real con 3 LED físicos que reaccionan a escenarios de estrés **simulados por software**. La decisión la toma el ESP32; el PC solo envía comandos y muestra información por el puerto serie.

**Reglas**
- Arduino C++ (no MicroPython). No modificar ni borrar `wokwi/`.
- Sin Wi-Fi, MQTT, Node-RED, web, Bluetooth ni buzzer en esta etapa.
- Nunca conectar un LED a un GPIO sin resistencia.
- No inventar instalaciones, conexiones ni resultados. Distinguir siempre compilado, simulado, comprobado y pendiente.
- Enseñar mientras se trabaja: decir qué se hará, por qué, cambios de código, instrucciones físicas precisas y cómo verificar. **Esperar confirmación antes de la siguiente etapa de montaje.**
- Ante un error, enseñar a diagnosticarlo en vez de reescribir todo.
- No instalar entornos innecesarios.
- El índice es experimental, no un diagnóstico médico.

**Variables simuladas:** HR, SpO₂ (se muestra, no entra en el índice), HRV/RMSSD, GSR, temperatura, movimiento. Valores controlados y reproducibles, marcados como simulados. No asignar el índice directamente: simular las entradas y dejar que calcule el algoritmo.

**Lógica a conservar (`stress_logic.h`):** calibración de línea base, índice `100 × (0,35·GSR + 0,25·HR + 0,25·HRV + 0,15·TEMP)` con componentes normalizadas, EMA α = 0,35, histéresis: NORMAL con índice `> 75` pasa a ALERTA; ALERTA con índice `< 65` pasa a NORMAL; entre 65 y 75, incluidos los límites, se mantiene el estado.

**LED**
- Verde, GPIO 26: parpadea al calibrar, fijo en NORMAL, apagado en ALERTA.
- Rojo, GPIO 25: encendido solo en ALERTA.
- Azul, GPIO 33: parpadeo lento = simulación local activa (temporal; en el original indica MQTT).

**Comandos serie:** `ayuda`, `reposo`, `alto`, `intermedio`, `auto`, `estado`, `recalibrar`.

**Secuencia `auto`:** calibración en reposo; NORMAL (verde); aumento progresivo; ALERTA (rojo); descenso a cerca de 70 % manteniendo la alerta; descenso bajo 65 %; vuelta a NORMAL. Respetar el tiempo del EMA sin forzar estados.

**Formato serie de ejemplo:** `HR: 110 lpm | GSR: 11.5 uS | HRV: 24 ms | Indice: 81.2 % | Estado: ALERTA | Datos: SIMULADOS`

**Etapas**
- A: revisar entorno, puerto, driver, compilar y cargar.
- B: enseñar protoboard, GND, GPIO, polaridad, resistencias, ubicación del ESP32 y Dupont.
- C: programa mínimo de un LED, comprobar físicamente, repetir con los otros, y prueba secuencial de los tres. Solo después, el proyecto completo.
- D: implementar el medidor físico con pocos archivos y comentarios breves.
- E: 9 pruebas físicas: encendido, calibración, NORMAL, alerta, permanencia en banda 65–75, salida bajo 65, cambio manual de escenarios, reinicio y recalibración, funcionamiento sin Wi-Fi.

**Entregables en `hardware/esp32-led-demo/`:** código Arduino, lógica reutilizada, `README_MONTAJE.md`, `GUIA_PRUEBAS.md` y una explicación breve de cómo se incorporarán los sensores reales.

## 2. Hardware

| Elemento | Dato | Estado |
|---|---|---|
| Chip | ESP32-D0WD-V3 rev 3.1, doble núcleo, 240 MHz, flash 4 MB | COMPROBADO con esptool |
| Placa | 38 pines (19 por lado), micro-USB, botones BOOT y RST | COMPROBADO en fotos |
| USB-serie | CP2102 (`VID_10C4&PID_EA60`), driver 6.7.6.2130 | COMPROBADO |
| Puerto | COM3 (ausente con el USB desconectado) | COMPROBADO |
| FQBN | `esp32:esp32:esp32` (ESP32 Dev Module) | Corresponde al chip leído |
| Protoboard | GL No. 12, filas A–J, columnas 1–60 | INFORMADO |
| LED | Rojo 2,0 V, verde 2,2 V, azul 3,0 V | INFORMADO, no medido |
| Resistencias | 220 Ω, tira "220R", bandas rojo-rojo-negro-negro-café | INFORMADO; hay 15 |
| Cable USB | USB-A a micro-USB, transmite datos | COMPROBADO |
| Dupont | Hay M-M, M-H, H-H y uno múltiple; se usan 7 M-M | INFORMADO |

**Cuidado:** en la caja hay una tira parecida rotulada **220K** (rojo-rojo-negro-naranja-café = 220 kΩ). No sirve para los LED.

**Carga de programas:** el reinicio automático falló una vez con `Wrong boot mode detected (0x13)`. Modo descarga manual: mantener BOOT, pulsar y soltar RST, soltar BOOT. Si `upload` se queda en `Connecting...`, mantener BOOT hasta que empiece a escribir.

## 3. Entorno

| Herramienta | Estado |
|---|---|
| Arduino CLI 1.5.1 en `C:\Program Files\Arduino CLI\arduino-cli.exe` | COMPROBADO |
| esptool 5.4.0 | COMPROBADO |
| URL adicional de Espressif en la configuración de Arduino CLI | Configurada |
| Núcleo `esp32:esp32` | **PENDIENTE**: instalación en curso a las 16:31; no había terminado |

**Si la sesión se cerró o la instalación se cortó, repetir** (reanuda lo ya descargado):

```powershell
& "C:\Program Files\Arduino CLI\arduino-cli.exe" core install esp32:esp32
```

## 4. Montaje

**ESP32 insertada** (INFORMADO): V5 en **B20**, CLK en **J20**. USB a la izquierda.

| Columna | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 | 29 | 30 | 31 | 32 | 33 | 34 | 35 | 36 | 37 | 38 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Fila B | V5 | CMD | SD3 | SD2 | G13 | **GND** | G12 | G14 | G27 | **G26** | **G25** | **G33** | G32 | G35 | G34 | SN | SP | EN | 3V3 |
| Fila J | CLK | SD0 | SD1 | G15 | G2 | G0 | G4 | G16 | G17 | G5 | G18 | G19 | GND | G21 | RXD | TXD | G22 | G23 | GND |

La fila A es la única libre junto a los pines. La asignación por columnas supone los pines consecutivos desde B20 (ESTIMADO).

**Tierra común:** cable M-M de **A25** a **A42**. La columna 42 (A–E) es GND.

| LED | Señal | Resistencia 220 Ω | Pata larga (+) | Pata corta (−) | Retorno |
|---|---|---|---|---|---|
| Verde, G26 | A29 a A46 | E46 a G46 | J46 | J47 | F47 a B42 |
| Rojo, G25 | A30 a A52 | E52 a G52 | J52 | J53 | F53 a C42 |
| Azul, G33 | A31 a A58 | E58 a G58 | J58 | J59 | F59 a D42 |

Corrientes ESTIMADAS con 220 Ω: rojo 5,9 mA, verde 5,0 mA, azul 1,4 mA.

## 5. Decisiones de software para la ETAPA D

- Copiar `stress_logic.h` sin cambios dentro de la carpeta del sketch.
- RMSSD con valores fijos por escenario, en lugar del `HrvSimulator` aleatorio, para que sea reproducible.
- `recalibrar` fuerza lecturas de reposo, para no falsear la línea base.
- Temperatura y movimiento simulados; sin DS18B20 ni MPU6050.
- Sin `delay()` largos, para que el puerto serie siga respondiendo.
- Aceptar comandos terminados en `\r`, `\n` o ambos.
- Cada sketch de Arduino debe ir en una carpeta con su mismo nombre.

## 6. Ubicación de los archivos

El proyecto real está en `medidor-estres-iot/medidor-estres-iot/`, un nivel más adentro de lo que dice el prompt.

- Original, no tocar: `wokwi/`
- Fotos de materiales: `hardware/fotos-materiales/`
- Código nuevo, aún no creado: `hardware/esp32-led-demo/`

## 7. Próximos pasos

1. **El equipo:** terminar el LED verde con el USB desconectado y dejar una foto desde arriba en `fotos-materiales`. La última foto recibida (16:18) es anterior a la inserción, así que el montaje **todavía no está verificado**.
2. Revisar la foto y dar el visto bueno antes de energizar.
3. Confirmar que el núcleo ESP32 quedó instalado.
4. Crear el primer programa (LED propio en GPIO 2, si la placa lo tiene, y mensaje por serie), compilarlo y cargarlo en COM3. Cierra la ETAPA A.
5. ETAPA C: LED verde, luego rojo y azul, y prueba secuencial.
6. ETAPA D y ETAPA E; redactar `README_MONTAJE.md` y `GUIA_PRUEBAS.md` con los resultados reales.

**Todavía no se ha compilado, cargado ni probado ningún programa propio.**
