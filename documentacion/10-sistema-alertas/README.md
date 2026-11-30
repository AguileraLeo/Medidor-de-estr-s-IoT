# Etapa 10 · Sistema de alertas

> **Estado general: PREVISTO, no completo.** Las alertas automáticas respecto de la línea base personal **no están implementadas ni validadas**. Esta sección describe el diseño acordado y aclara qué existe hoy.

## 1. Diseño previsto: cuatro estados

| Luz | Significado previsto |
|---|---|
| 🟢 **Verde** | Condición normal respecto de la línea base personal |
| 🟡 **Amarillo** | Desviación leve |
| 🔴 **Rojo** | Desviación importante |
| ⚪ **Blanco** | Pérdida de señal o lectura inválida |

Los estados serían **experimentales** y se calcularían respecto del reposo de cada persona (obtenido, por ejemplo, de la prueba inicial). **No serían un diagnóstico.** Los umbrales concretos **no están definidos**.

## 2. Semáforo flotante para Windows (concepto)

- Una **ventana flotante vertical**, siempre visible sobre las demás ventanas de Windows.
- Muestra **solo las cuatro luces** (verde, amarillo, rojo y blanco), **sin BPM ni temperatura**.
- Debe mostrar el mismo estado que los LED físicos, sincronizado con ellos.

**Estado de implementación:** **no implementado.** El proyecto solo tiene ventanas siempre visibles para las **pruebas supervisadas** (`herramientas_pc/ventana_prueba.py` y la ventana de `puente_serial_vivo.py --prueba`), que muestran cronómetro y avisos, no el semáforo.

## 3. Qué existe hoy

| Elemento | Dónde | Qué hace | Estado |
|---|---|---|---|
| Semáforo digital del dashboard | `index_esp32.html`, `index_esp32_vivo.html` | Gris/verde/amarillo/rojo según `CRITERIOS_SEMAFORO` | Los criterios valen `null`, así que **siempre queda en gris** |
| Semáforo LED **demostrativo** por rangos fijos de BPM | `prueba_integracion_sensores_leds.py` | Verde 60–100, amarillo 50–59 y 101–120, rojo < 50 y > 120; sin BPM válido = todo apagado | PRUEBA FÍSICA 28-11 19:29: solo se observó el **verde** (12/12). Amarillo y rojo no se activaron. Confirmación visual pendiente |
| Semáforo DEMO de sudoración simulada | `index_esp32*.html` | Solo en pantalla, con un valor ficticio | **No es una medición** y no controla los LED |
| Aplicación de monitoreo | `app_monitoreo.*` | Muestra BPM, temperatura y calidad de la señal | Sin semáforo de alertas; los LED siempre en `000` |

Los rangos fijos de BPM del semáforo LED demostrativo **no son criterios clínicos** ni personales: sirvieron solo para probar el encendido de los LED con datos reales.

## 4. Condiciones previas antes de activar alertas automáticas

1. Definir con el equipo la **línea base** y los umbrales de amarillo y rojo.
2. Validar que el BPM no muestre valores de latidos anteriores al retirar el dedo (la corrección P7 existe; la prueba 28 mostró un caso residual).
3. Montar y programar el **LED blanco** y asignarle un pin.
4. Implementar el semáforo flotante y su sincronización con los LED.
5. Probar físicamente cada estado, incluidos amarillo, rojo y blanco, con un protocolo supervisado.

---
Anterior: [Etapa 9](../09-aplicacion-monitoreo/README.md) · Siguiente: [Pruebas y resultados](../11-pruebas-y-resultados/README.md)
