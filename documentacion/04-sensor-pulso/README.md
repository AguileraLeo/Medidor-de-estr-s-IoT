# Etapa 4 · Sensor de pulso (Pulse Sensor)

**Tipo de trabajo:** PRUEBAS FÍSICAS (salvo donde se indica SIMULACIÓN).

## 1. Funcionamiento del Pulse Sensor

Es un sensor óptico de **fotopletismografía**. Un LED verde ilumina la piel y un fotodetector mide cuánta luz vuelve. En cada latido aumenta la sangre en el tejido, cambia la luz absorbida y la señal sube y baja. Un amplificador en la misma placa entrega un **voltaje analógico**.

No se pudo verificar el fabricante ni el modelo exacto (puede ser el original o un clon).

## 2. Conexiones eléctricas

```
 Pulse Sensor            ESP32
 S  (morado) ─────────── GPIO 34  (entrada analógica, ADC1)
 +  (gris)   ─────────── 3V3
 −  (blanco) ─────────── GND
```

- La asignación S/+/− se verificó con una foto del PCB del sensor (16-11-2026).
- No lleva resistencias externas.

## 3. Uso de GPIO 34 y del ADC

- GPIO 34 es **solo de entrada**, sin resistencias internas, y pertenece al **ADC1**, que sigue funcionando si en el futuro se activa el Wi-Fi.
- `ADC.read_u16()` entrega un valor de **0 a 65 535** (MicroPython escala el ADC de 12 bits a 16 bits).
- Atenuación `ATTN_11DB`, para leer hasta unos 3,3 V. Con el dedo, el nivel medio fue de unos 29 900 (≈ 1,5 V).

## 4. Método de adquisición y procesamiento

Parámetros reales del programa vigente ([`prueba_dashboard_vivo.py`](../../esp32-micropython/pruebas/prueba_dashboard_vivo.py), el mismo algoritmo validado en las pruebas del 28-11):

| Constante | Valor | Función |
|---|---|---|
| `PIN_PULSO` | 34 | Entrada analógica |
| `MUESTRA_MS` | 20 | Una lectura cada 20 ms (50 por segundo) |
| `UMBRAL` | 400 | Subida mínima sobre la línea base para contar un latido |
| `RANGO_MINIMO` | 1500 | Variación mínima de la señal en 5 s para aceptar que hay un dedo |
| `TIEMPO_MINIMO_MS` | 350 | Separación mínima entre latidos (evita contar dos veces el mismo) |
| `INTERVALO_MIN_MS` / `INTERVALO_MAX_MS` | 300 / 1500 | Intervalos aceptados (≈ 200 a 40 BPM) |
| `INFORME_MS` | 5000 | Un cálculo de BPM ("panel") cada 5 s |
| `MIN_INTERVALOS` | 4 | Intervalos válidos necesarios para dar BPM |
| `TOLERANCIA` | 0,25 | Un intervalo es regular si está a ±25 % de la mediana |
| `MAX_IRREGULARES` | 1 | Se tolera como máximo 1 intervalo irregular |
| `MIN_NUEVOS` | 3 | Corrección P7: intervalos nuevos necesarios en los últimos 5 s |

## 5. Algoritmo de detección de latidos

1. **Leer cada 20 ms** el ADC.
2. **Suavizar**: promedio de las últimas 4 lecturas (`suave`).
3. **Línea base lenta**: `base = base + (suave − base) × 0,01`. Sigue los cambios lentos del nivel medio, pero no los latidos.
4. **Diferencia**: `diferencia = suave − base`.
5. **Latido**: se cuenta cuando `diferencia > 400` y pasaron más de 350 ms desde el anterior. Para contar otro, la diferencia debe bajar antes de `400 / 2 = 200` (evita contar varias veces el mismo pico).
6. Se guarda el intervalo desde el latido anterior. Se conservan los **últimos 6 intervalos**.

## 6. Cálculo del BPM y criterios de validación (cada 5 s)

| Control | Condición | Resultado si falla |
|---|---|---|
| 1. ¿Hay dedo? | Variación (máx − mín) en 5 s ≥ 1500 | "Sin lectura válida (variación N)" y se **borran** los latidos anteriores |
| 1 bis (P7). ¿Latidos recientes? | ≥ 3 intervalos nuevos en esta ventana | "Sin latidos recientes" |
| 2. ¿Suficientes intervalos? | ≥ 4 intervalos entre 300 y 1500 ms | "Calculando..." |
| 3. ¿Son regulares? | Como máximo 1 intervalo a más de ±25 % de la mediana | "Señal inestable" y se borran los latidos |

Si pasa los controles: **`BPM = 60000 // mediana`**, donde la mediana es `ordenados[len // 2]`. Con un número par de intervalos se toma el mayor de los dos centrales (ver P8 en [limitaciones](../14-limitaciones-y-pendientes/README.md)).

**Ejemplo:** intervalos `[930, 950, 940, 1400, 945]` → ordenados `[930, 940, 945, 950, 1400]` → mediana 945 ms → 60000 // 945 = **63 BPM**. El valor 1400 cuenta como 1 irregular, que se tolera.

**Regla del proyecto:** cuando la lectura no es válida, el sistema **no muestra ningún BPM** (envía `null`). Nunca inventa ni repite un valor anterior.

## 7. Evolución del algoritmo

| Versión / fecha | Cambio | Motivo (prueba) |
|---|---|---|
| `prueba_bpm.py`, 16-11 | `UMBRAL = 150` | Primera versión |
| 16-11 | `UMBRAL = 400`, `RANGO_MINIMO = 1500` | Con 150 contaba la **onda dícrota** (intervalos de ~365 ms → 128 BPM falsos) y daba BPM sin dedo (prueba 4) |
| `prueba_integracion.py`, 17-11 | Pulso + temperatura sin bloquear (`ticks_ms`) | Leer el DS18B20 con `sleep(750)` habría hecho perder latidos |
| 17-11 | **Filtro de regularidad** (`MIN_INTERVALOS = 4`, ±25 %, `MAX_IRREGULARES = 1`, `reiniciar_latidos()`) | BPM falsos de 98 y 110 por movimiento (prueba 10) |
| `prueba_integracion_dashboard.py`, 25-11 | **Corrección P7** (`MIN_NUEVOS = 3`) + línea `DATOS:` en JSON | BPM "atrasado" al retirar el dedo (prueba 25) |
| `prueba_integracion_sensores_leds.py`, 28-11 | Mismo algoritmo + semáforo LED demostrativo | Integración con LED |
| `prueba_sensores_simultaneos_sin_leds.py`, 28-11 | Mismo algoritmo, LED siempre apagados | Prueba de sensores sin LED |
| `prueba_dashboard_vivo.py`, 28/29-11 | Mismo algoritmo (comprobado por AST) + línea `VIVO:` cada 1 s | Dashboard en vivo y aplicación de monitoreo |

`prueba_integracion_dashboard_exp.py` (25-11) es una **copia experimental** con la mediana corregida (P8) y datos de diagnóstico. **No se usa** en el flujo actual.

## 8. Problemas de contacto y movimiento

- **Movimiento** al contar el pulso (prueba 10, 17-11): la señal se perdió y aparecieron BPM falsos (98, 110). Llevó al filtro de regularidad.
- **Oscilación lenta anormal** (prueba 16, 17-11 01:48): variación de 22 405–36 553 por ventana de 2 s y período de 3,0–3,4 s. Tres minutos después la señal volvió a ser normal sin cambiar nada (prueba 17). **Causa no confirmada.** Hipótesis abiertas: presión o respiración, contacto intermitente, alimentación e interferencia de 50 Hz vista como una ola lenta (*aliasing*). Detalle en el [historial](../11-pruebas-y-resultados/historial-detallado-09-al-27-nov.md), §6 y §6 bis.
- **Superficie blanda** (prueba 18): sobre un cojín el ruido sin dedo fue unas 10 veces mayor. Sobre una mesa firme volvió a lo normal (pruebas 19 y 20).
- **Señal limítrofe**: con el dedo, varias ventanas válidas tuvieron una variación de 1500–2100, muy cerca de `RANGO_MINIMO`. Un movimiento leve basta para invalidar un panel (29-11).
- **Muñeca** (28-11): en 3 pruebas con pulsera casera, 0/12 paneles válidos (variación 576–1856). El control con el dedo (19:20) dio 12/12, así que el sensor funciona; el problema es la posición o la sujeción en la muñeca.

## 9. Pruebas exitosas y fallidas (resumen)

| Prueba | Fecha | Resultado | Frente al conteo manual |
|---|---|---|---|
| 5 | 16-11 | ✅ 89–98 BPM | Manual 88 |
| 11 | 17-11 | ✅ 12/12 | 63,8 frente a 64 |
| 13–15 | 17-11 | ❌ BPM falso (129) o 0 válidos | — |
| 22 | 19-11 | ✅ | −2,8 BPM (−3,3 %) |
| 24 | 19-11 | ✅ 12/12 | −1,2 BPM (−1,5 %) |
| 29 / 30 / 31 | 25-11 | ✅ | −4,4 % / −5,7 % / −4,6 % |
| Muñeca 1–3 | 28-11 | ❌ 0/12 | — |
| Control con dedo | 28-11 19:20 | ✅ 12/12 | −0,3 BPM (−0,4 %) |
| Sensores simultáneos | 28-11 19:37 | ✅ 12/12 | −2,8 BPM (−3,5 %) |
| Dashboard en vivo | 29-11 01:14 | ✅ 12/12 | −2,2 BPM (−3,0 %) |
| Prueba inicial de la aplicación | 29-11 12:55 | ❌ 0/12 (variación 676–1032) | — |

Criterio de exactitud del proyecto: **±5 BPM** frente al conteo manual de 30 s. Tabla completa en [11-pruebas-y-resultados](../11-pruebas-y-resultados/README.md).

## 10. Limitaciones conocidas

- Validado **solo con el dedo**, en reposo, sentado y sobre una mesa firme. En la muñeca no se obtuvo BPM.
- `RANGO_MINIMO = 1500` queda **justo** para la señal real (P1).
- El filtro no detecta ruido **regular** que no es pulso (P3: aceptó 129 BPM falsos una vez).
- La mediana con número par de intervalos da BPM levemente **bajos** (P8; tendencia media de −2,9 BPM en las pruebas 29–31).
- El BPM se actualiza cada 5 s y necesita al menos 5 latidos seguidos; tras recolocar el dedo puede tardar en aparecer (P4).
- Todas las pruebas de exactitud son de **una sola persona** y el conteo manual también tiene error.

---
Anterior: [Etapa 3](../03-montaje-fisico/README.md) · Siguiente: [Etapa 5 · Temperatura](../05-sensor-temperatura/README.md)
