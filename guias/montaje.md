# Guía de montaje

> Monta y cambia las conexiones **siempre con el USB desconectado**. Revisa todo antes de energizar.
> Los GPIO del ESP32 trabajan a **3,3 V**: no conectes ninguna salida de 5 V a un GPIO.
> **No conectes electrodos al cuerpo** sin una evaluación previa de seguridad eléctrica.

## 1. Materiales

| Componente | Cantidad |
|---|---|
| ESP32 de 38 pines (ESP32-D0WD-V3, CP2102, micro-USB) | 1 |
| Protoboard (el montaje actual usa dos, con la ESP32 entre ellas) | 1–2 |
| Pulse Sensor de 3 cables | 1 |
| DS18B20 tipo sonda (rojo, negro, amarillo) | 1 |
| Resistencia de 2,2 kΩ (pull-up del DS18B20) | 1 |
| LED verde, amarillo y rojo | 3 |
| Resistencias de 330 Ω (una por LED) | 3 |
| Cables Dupont | varios |
| Cable USB-A a micro-USB **con datos** | 1 |

Fotos de referencia: [`hardware/fotos-montaje/`](../hardware/fotos-montaje/) y [`hardware/fotos-materiales/`](../hardware/fotos-materiales/).

## 2. Tabla de conexiones

| Pin del ESP32 | Conectar a |
|---|---|
| GPIO 34 | Pulse Sensor **S** (morado) |
| 3V3 | Pulse Sensor **+** (gris), DS18B20 **VDD** (rojo), extremo superior del pull-up |
| GND | Pulse Sensor **−** (blanco), DS18B20 **GND** (negro), cátodos de los LED |
| GPIO 27 | DS18B20 **DATA** (amarillo) + 2,2 kΩ hacia 3V3 |
| GPIO 18 | 330 Ω → ánodo del LED **verde** |
| GPIO 19 | 330 Ω → ánodo del LED **amarillo** |
| GPIO 21 | 330 Ω → ánodo del LED **rojo** |
| V5 / VIN | No se usa |

## 3. Pasos sugeridos

1. Inserta la ESP32 en la protoboard con el USB accesible.
2. Lleva 3V3 y GND a los rieles de alimentación y comprueba que los dos lados del riel estén unidos si la protoboard los tiene separados.
3. **Pulse Sensor:** S → GPIO 34, + → 3V3, − → GND.
4. **DS18B20:** rojo → 3V3, negro → GND, amarillo → GPIO 27. Pon la resistencia de 2,2 kΩ **entre la línea DATA y 3V3** (no en serie).
5. **LED, uno por uno:** GPIO → 330 Ω → pata larga (ánodo); pata corta (cátodo) → GND.
6. Antes de conectar el USB, revisa que ningún cable de 3V3 toque GND y que ningún LED quede sin resistencia.

## 4. Diagramas

```
Pulse Sensor:  S ── GPIO34     + ── 3V3     − ── GND

DS18B20:       3V3 ──┬────── rojo
                  [2,2 kΩ]
               GPIO27┴────── amarillo
               GND ───────── negro

LED:           GPIO18/19/21 ──[330 Ω]──►|── GND
```

## 5. Buenas prácticas comprobadas en las pruebas

- Apoya el sensor, la protoboard y el antebrazo sobre una **mesa firme**: sobre un cojín el ruido fue 10 veces mayor.
- Apoya el **dedo** suavemente sobre el sensor, sin apretar ni moverlo. En la muñeca no se obtuvo BPM.
- No dejes la sonda DS18B20 en la mano si no quieres medir la temperatura de la mano.
- No muevas el cable USB durante una prueba: desconectarlo reinicia el ESP32.
- **No uses** `prueba_leds.py` (pone el LED rojo en GPIO 27, que es el DS18B20).

Siguiente: [Configuración del ESP32](configuracion-esp32.md).
