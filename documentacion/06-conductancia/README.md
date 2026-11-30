# Etapa 6 · Medición de conductancia / sudoración

**Tipo de trabajo:** PRUEBAS FÍSICAS **sin electrodos sobre el cuerpo**. Ninguna lectura de esta etapa se interpretó como estrés ni como sudoración.

> **Seguridad.** No se recomienda conectar electrodos (por ejemplo, parches con gel) a un circuito de adquisición eléctrica sin una **evaluación previa de seguridad eléctrica**. En este proyecto no se conectó ningún electrodo al cuerpo.

## 1. Objetivo inicial

En la simulación, la conductancia de la piel (GSR) era la señal con **mayor peso** en el índice (0,35). En el prototipo físico se buscó un **indicador experimental casero** de conductividad. Desde el inicio se aclaró que un módulo de este tipo **no es un sensor GSR clínico**.

## 2. Hardware evaluado

- **HW-103**: módulo detector de lluvia/humedad con salida analógica (AO) y digital (DO), y potenciómetro de ajuste.
- Pin elegido: **GPIO 33** (ADC1, libre).
- Montaje informado: VCC → 3V3, GND → GND, AO → GPIO 33, DO sin conectar. En la entrada del módulo se puso una **resistencia de prueba** en lugar de electrodos, para simular distintas conductancias.

## 3. Pruebas realizadas

| Fecha | Condición | Programa | Resultado |
|---|---|---|---|
| 26-11 17:53 | HW-103 con 100 kΩ en la entrada | `prueba_hw103_adc.py` | ❌ 150/150 lecturas = **65535**, 3,129 V, variación 0 → **saturado** |
| 26-11 18:24 | HW-103 con 10 kΩ | `prueba_hw103_adc_10k.py` | ❌ Igual: 65535, 3,129 V. Bajar la resistencia 10 veces **no cambió nada** |
| 27-11 12:45 | **Divisor 10 kΩ / 10 kΩ** (3V3–GPIO 33–GND), **HW-103 desconectado** | `prueba_hw103_adc_10k.py` sin modificar | ❌ También saturado: 65535, 3,129 V. Se esperaban ~1,65 V |

Evidencias: [`2026-11-26_1753_hw103_100K.txt`](../evidencias/2026-11-26_1753_hw103_100K.txt), [`2026-11-26_1824_hw103_10K.txt`](../evidencias/2026-11-26_1824_hw103_10K.txt), [`2026-11-27_1245_divisor_10K_10K_gpio33.txt`](../evidencias/2026-11-27_1245_divisor_10K_10K_gpio33.txt).

## 4. Lecturas saturadas: qué significan

Una variación de 0 **no indica una señal estable**: el ADC marcó su valor máximo en todas las lecturas, así que cualquier cambio quedó oculto. 3,129 V es el máximo que entrega `read_uv()` con la atenuación de 11 dB, no necesariamente el voltaje real en el pin.

## 5. Conclusión importante

**La saturación también ocurrió con un divisor resistivo simple y el HW-103 desconectado.** Por lo tanto, **no está demostrado que el HW-103 sea el componente defectuoso**. El problema puede estar en el cableado hacia GPIO 33, en la protoboard o en el pin.

## 6. Hipótesis técnicas (ninguna comprobada)

1. La resistencia que va a GND no hace contacto, o la fila de GND no llega al GND del ESP32. Sin esa rama, GPIO 33 queda en 3V3 a través de la primera resistencia, y eso da justo esta lectura.
2. El cable de GPIO 33 está en la fila de 3V3 y no en el punto central.
3. El cable va a otro pin de la placa.
4. Un problema del pin o del ADC (el menos probable).

Para el HW-103 se plantearon además: AO mal conectado, resistencia de prueba sin contacto o un circuito interno distinto del divisor típico.

## 7. Diagnósticos pendientes

Con multímetro y sin programas nuevos:

- Con el USB conectado, medir el voltaje **entre el punto central del divisor y GND**, y luego **entre el pin G33 y GND**. Si el punto central da ~1,65 V y G33 ~3,3 V, el cable está mal. Si el punto central da ~3,3 V, falla la rama de GND.
- Con el USB desconectado, comprobar la continuidad entre AO y G33.
- Confirmar con una foto la serigrafía de los pines del módulo.

Las pruebas con 470 kΩ y 1 MΩ **no se hicieron**.

## 8. Sudoración simulada en el dashboard

Como el HW-103 no midió, el dashboard incluye una tarjeta **"SUDORACIÓN SIMULADA · DEMO"** (28-11-2026):

- Es un **valor ficticio** que se controla a mano (parte en 20 %, botones +10 % y Restablecer).
- Tiene un semáforo **solo de pantalla** (< 40 % verde, 40–69 % amarillo, ≥ 70 % rojo), con umbrales demostrativos.
- No entra en los datos del ESP32, en los gráficos, en el semáforo real, en los registros ni en los LED.

**La sudoración simulada no es una medición fisiológica** y no debe presentarse como tal.

## 9. Limitaciones del circuito

- El HW-103 es un detector de humedad: aunque funcionara, mediría conductividad entre dos pistas, no la respuesta galvánica de la piel con validez fisiológica.
- Su resistencia interna y su respuesta no están caracterizadas.
- Cualquier uso sobre la piel exige primero un análisis de seguridad eléctrica y un aislamiento adecuado.

---
Anterior: [Etapa 5](../05-sensor-temperatura/README.md) · Siguiente: [Etapa 7 · LEDs](../07-leds/README.md)
