# Etapa 7 · LEDs físicos

**Tipo de trabajo:** PRUEBAS FÍSICAS.

## 1. Asignación de pines

| LED | GPIO | Resistencia limitadora | Retorno |
|---|---|---|---|
| Verde | **GPIO 18** | 330 Ω | GND |
| Amarillo | **GPIO 19** | 330 Ω | GND |
| Rojo | **GPIO 21** | 330 Ω | GND |

### Cómo se eligieron
- **19-11:** se compararon dos opciones. La A (GPIO 25/26/33) quedaba junto a los cables de los sensores; la B (GPIO 18/19/21) quedaba en la fila opuesta, con un GND al lado. **Se eligió la B.**
- Se descartaron: GPIO 27 y 34 (sensores), 35/36/39 (solo entrada), 6–11 (flash), 0/2/5/12/15 (arranque), 1/3 (USB serie) y 14 (emite una señal al arrancar).
- `prueba_leds.py`, del plan anterior, usa GPIO 27 para el LED rojo, que **choca con el DS18B20**. **No debe ejecutarse**; se conserva como antecedente.
- **25-11:** los LED se dejaron temporalmente fuera del alcance (solo semáforo digital). **28-11:** se retomaron con la opción B.

## 2. Resistencias limitadoras

- El plan de 19-11 indicaba 220 Ω. **El montaje físico del 28-11 usa 330 Ω**. El comentario de `prueba_leds_gpio18_19_21.py` se actualizó para indicar el montaje de 330 Ω; `prueba_leds.py` (plan antiguo, no ejecutar) conserva 220 Ω.
- Corriente aproximada con 330 Ω: (3,3 V − V_LED) / 330 Ω ≈ 3–4 mA por LED (voltajes de LED típicos, no medidos). Es suficiente para verlos y está muy por debajo del límite de un GPIO.
- **Regla:** nunca conectar un LED a un GPIO sin resistencia.

## 3. Conexiones físicas

```
GPIO ──[ 330 Ω ]──►|── GND
                ánodo   cátodo
            (pata larga) (pata corta)
```

Ubicación documentada del LED rojo en la protoboard (28-11): GPIO 21 → H53; resistencia de 330 Ω entre G53 y G55; ánodo en F55; cátodo en F56 → G56 → C20 (GND); GND del ESP32 → A20, con un puente B20–A10. Las ubicaciones del verde y del amarillo no quedaron registradas fila por fila.

## 4. Pruebas individuales (28-11-2026)

Programa: 5 ciclos de 1 s encendido / 1 s apagado y lectura final del pin.

| LED | Programa | Ejecuciones | Resultado |
|---|---|---|---|
| Verde | `prueba_led_verde_gpio18.py` | 2 | ✅ 5 parpadeos, brillo correcto, apagado al final (GPIO 18 = 0) |
| Amarillo | `prueba_led_amarillo_gpio19.py` | 3 | ✅ En la 2.ª se vieron 4 parpadeos (probablemente el primero no se vio por falta de aviso). En la 3.ª, con 3 pitidos de aviso, se confirmaron 5 |
| Rojo | `prueba_led_rojo_gpio21.py` | 1 | ✅ 5 parpadeos, apagado al final, los otros LED apagados |

## 5. Prueba conjunta (28-11, 17:18)

`prueba_leds_gpio18_19_21.py`: verde 2 s → amarillo 2 s → rojo 2 s → los tres juntos 2 s → todo apagado. **✅ Secuencia correcta y los tres apagados al final** (confirmación visual).

## 6. Integración con los sensores

| Fecha | Programa | Resultado |
|---|---|---|
| 28-11 17:21 | `prueba_integracion_sensores_leds.py` (semáforo DEMOSTRATIVO por BPM: verde 60–100, amarillo 50–59 y 101–120, rojo < 50 y > 120; sin BPM válido = todo apagado) | ⚠️ 0/12 BPM válidos (variación 760–1288): probablemente el dedo no estaba puesto al iniciar. **Ningún LED rojo por una señal inválida.** LED apagados al final |
| 28-11 19:29 | Mismo programa | ✅ 12/12 BPM válidos (68–83), semáforo **VERDE** en los 12 paneles. El bloque `finally` apagó los LED tras Ctrl+C **sin reiniciar** el ESP32. Conteo manual: −3,3 BPM (−4,3 %). **La confirmación visual del LED verde quedó pendiente** |
| 28-11 19:37 y posteriores | Programas sin LED (`prueba_sensores_simultaneos_sin_leds.py`, `prueba_dashboard_vivo.py`) | LED en `000` durante toda la prueba |

## 7. Comportamiento validado y pendiente

| Comportamiento | Estado |
|---|---|
| Cada LED enciende y apaga desde su GPIO | ✅ Comprobado |
| Secuencia y encendido simultáneo | ✅ Comprobado |
| Apagado garantizado al terminar (`finally`) | ✅ Comprobado sin reinicio (19:29) |
| Semáforo LED con BPM en zona **verde** | ✅ Según el registro del programa; confirmación visual pendiente |
| Semáforo LED en **amarillo** o **rojo** con datos reales | ⏳ No ocurrió (no hubo BPM en esos rangos) |
| Semáforo basado en la **línea base personal** | ⏳ No implementado: los rangos de BPM usados son solo demostrativos |
| LED sincronizados con el dashboard o la aplicación | ⏳ No implementado: `prueba_dashboard_vivo.py` mantiene los LED en `000` |

## 8. Cuarto LED (pérdida de señal)

El sistema de alertas previsto incluye una cuarta luz, **blanca**, para la pérdida de señal o una lectura inválida (ver [etapa 10](../10-sistema-alertas/README.md)).

**Estado:** **no montado y no programado.** No hay pin asignado, prueba ni evidencia. Hoy la pérdida de señal se representa con los **tres LED apagados**.

---
Anterior: [Etapa 6](../06-conductancia/README.md) · Siguiente: [Etapa 8 · Dashboard y comunicación](../08-dashboard-y-comunicacion/README.md)
