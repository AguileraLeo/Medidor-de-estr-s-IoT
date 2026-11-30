# Dashboard con datos reales del ESP32 (Fase 6)

**Fecha:** 25-11-2026. **Estado:** programado y probado **en el PC, sin ESP32**. La prueba con la placa está **PENDIENTE** y necesita autorización del equipo.

## Archivos

| Archivo | Qué es |
|---|---|
| `original/` | Copia **sin cambios** de `Downloads/dashboard.rar` (`index.html`, `xp.html`, `prompt.md`, `images.jpg`). CRC verificados contra el `.rar`. No se edita. |
| `index_esp32.html` | El mismo dashboard (mismo diseño, mismos temas), adaptado: datos reales, conexión del ESP32 y semáforo. Sin `Math.random`. |
| `puente_serial.py` | Programa del PC: ejecuta el script en el ESP32 con mpremote, lee la salida y la envía al dashboard. Solo biblioteca estándar. |
| `../esp32-micropython/pruebas/prueba_integracion_dashboard.py` | Copia de `prueba_integracion.py` + línea `DATOS:{json}` + corrección P7. |

## Cómo funciona

```
ESP32 (GPIO 34 + GPIO 27)
  └─ prueba_integracion_dashboard.py imprime el panel y "DATOS:{...}" cada 5 s
        │ USB, COM3 (mpremote run)
        ▼
PC: puente_serial.py ──► http://127.0.0.1:8765/  (dashboard)
                      └► /eventos (Server-Sent Events) y /estado (JSON)
                      └► documentacion/evidencias/AAAA-MM-DD_hhmm_dashboard_esp32.txt
```

## Cómo usarlo (cuando se autorice la prueba física)

1. Cerrar cualquier programa que use COM3 (terminal de mpremote, Pymakr, monitor serie).
2. En una terminal:
   ```
   cd medidor-estres-iot/medidor-estres-iot/dashboard
   python puente_serial.py
   ```
3. Abrir `http://127.0.0.1:8765/` en el navegador. **No** abrir `index_esp32.html` con doble clic: así no recibe datos.
4. Detener con **Ctrl+C** en la terminal.

Opciones: `--puerto COM4` y `--http 8766`. Con `--reproducir archivo.txt` se reproduce una salida guardada **sin ESP32**. En ese caso el dashboard lo dice ("REPRODUCCIÓN").

## Formato de la línea DATOS

```
DATOS:{"t_ms": 20000, "bpm": null, "bpm_texto": "Sin latidos recientes", "temp_c": 21.8,
       "estado_sensores": "AVISO", "problemas": ["Pulso: ..."], "muestras": 247,
       "pausa_max_ms": 40, "intervalos": [743, 682, 703, 751, 803, 1216]}
```
`bpm` y `temp_c` son `null` cuando no hay un valor válido. El dashboard **nunca** completa un valor que falte.

## Semáforo

| Color | Cuándo |
|---|---|
| **Gris** | Sin puente · ESP32 sin datos por más de 12 s · fallo de sensor · sin BPM válido · **criterios no definidos** |
| Verde / amarillo / rojo | Solo cuando el equipo complete `CRITERIOS_SEMAFORO` al inicio del `<script>` de `index_esp32.html` |

```js
const CRITERIOS_SEMAFORO = {
  linea_base_bpm: null,                 // BPM en reposo
  amarillo_desde_bpm_sobre_base: null,  // diferencia desde la que se pasa a amarillo
  rojo_desde_bpm_sobre_base: null       // diferencia desde la que se pasa a rojo
};
```

**Hoy los tres valores son `null`, así que el semáforo siempre queda en gris.** Los números los decide el equipo. Es un indicador **experimental**, no un diagnóstico. La temperatura se muestra, pero no entra en el semáforo hasta que el equipo lo decida.

## Sudoración SIMULADA (demostración en pantalla)

**Agregado el 28-11-2026 con autorización del equipo.** El respaldo previo está en `respaldo/index_esp32_2026-11-28_antes_sudoracion_simulada.html` (SHA-256 `0a5d452100d52107034d7b7c0c213788729aa9171ed55c4bf0265597363d9867`, idéntico al archivo anterior).

**No es una medición.** El HW-103 sigue saturado y no mide sudoración.

| Elemento | Qué hace |
|---|---|
| Tarjeta "SUDORACIÓN SIMULADA · DEMO" | Reemplaza a "Tercer sensor". Muestra el valor como "% · FICTICIO" en violeta cursiva, con fondo rayado y la etiqueta **SIMULADO · DEMO** |
| `SIM_SUDOR` | Variable local del navegador. Parte en **20 %** y se limita a 0–100 %. Al recargar la página vuelve a 20 % |
| Botón **+10 % (simulado)** | Suma 10 %. Se desactiva al llegar a 100 % |
| Botón **Restablecer 20 %** | Vuelve al 20 % |
| Semáforo DEMO (3 luces pequeñas) | **< 40 %** verde · **40–69 %** amarillo · **≥ 70 %** rojo. Los umbrales son solo demostrativos. Dice "Solo en pantalla. No controla los LEDs físicos." |
| Actividad reciente | Cada cambio de color DEMO aparece como "**[SIMULADO]** Demo sudoración: …" con el ícono **S**. Las alertas reales usan **!** |

**Aislamiento:** el código, marcado con el comentario "Añadido 28-11-2026", no lee ni escribe `ultimoDato`, `historial`, `CRITERIOS_SEMAFORO` ni `evaluarSemaforo()`. No hace peticiones de red: no usa `/marca` y no queda en la evidencia. El semáforo real (BPM) y la tarjeta "Estado del dispositivo" **no cambian**. La simulación funciona aunque el ESP32 no esté conectado.


### Pruebas del 28-11 (en el PC, sin ESP32 ni COM3)

| Prueba | Resultado |
|---|---|
| Respaldo | SHA-256 del respaldo = archivo anterior (`cmp` sin diferencias) |
| Diff contra el respaldo | Solo cambian las 6 líneas previstas (tarjeta "Tercer sensor" y nota al pie); el resto son agregados |
| `node --check` del JavaScript | OK |
| Chrome headless + puente `--reproducir` (salida de las 01:28 del 25-11) | 15/16 OK: valor inicial 20 % verde; secuencia 30→100 con cambios en 40 y 70; tope 100 y botón desactivado; restablecer; eventos [SIMULADO] con ícono S; rótulos visibles; **0 peticiones de red** por los clics; datos reales idénticos antes y después de 10 clics; sin desborde a 390 px. La única "falla": dos 404 (`images.jpg` y `favicon.ico`) que **ya existían**, porque el puente no sirve la imagen de fondo |
| Antes vs. después con la misma reproducción con BPM válido (tramo de la prueba 29) mientras se pulsaba la simulación | 17 estados de pulso, temperatura, semáforo real, sensores y gráfico **idénticos** (BPM 56, 61, 56, 65, 60, 58; temperatura 21,9 → 27,8 °C) |
| Archivos no tocados | `main.py`, `puente_serial.py`, programas de `pruebas/` y los 11 archivos de `documentacion/evidencias/`: SHA-256 sin cambios |

**Limitación:** la lista "Actividad reciente" guarda 5 eventos. Muchos cambios DEMO seguidos pueden desplazar un evento real antiguo de la lista. El estado real no se pierde, porque sigue visible en sus tarjetas.

## Corrección P7 (BPM atrasado)

Nueva constante `MIN_NUEVOS = 3`: el BPM solo se muestra si en esos 5 s llegaron al menos 3 intervalos nuevos. Si no, el panel dice "Sin latidos recientes" (estado AVISO).

- Comprobado en el PC con los intervalos de la prueba 25: el panel de la transición ya no da 79 BPM, y el panel con dedo sigue dando 80 BPM.
- **No validado con la placa.**
- Riesgo: con un pulso muy lento (≈ 40–45 BPM), un latido no detectado puede dejar solo 2 intervalos nuevos y descartar ese panel.

## Pruebas hechas (25-11, solo en el PC)

| Prueba | Resultado |
|---|---|
| Copia del original | CRC de los 4 archivos iguales a los del `.rar` |
| Sintaxis | `py_compile` del puente y del script ESP32; `node --check` del JavaScript |
| Lógica del script ESP32 con módulos simulados | P7 corregido; los casos con dedo, sin dedo e inestable dan lo esperado; la línea DATOS es JSON válido |
| Puente en modo `--reproducir` con los paneles de la prueba 25 | `/`, `/estado` y `/eventos` responden; una ruta no permitida da 404 |
| JavaScript del dashboard con un DOM simulado | Criterios null → siempre gris. Con criterios **solo de prueba** → verde, amarillo y rojo; gris sin BPM, con fallo de sensor o sin conexión |

**No se probó** en un navegador real (la extensión de Chrome no estaba conectada) ni con el ESP32.

## Pendientes

1. Prueba física autorizada: 60 s con dedo y luego sin dedo, comparando el dashboard con la terminal.
2. Revisar que la línea DATOS (~250 caracteres más cada 5 s) no suba la pausa máxima del muestreo (hoy 23–50 ms) ni baje de 240 muestras cada 5 s.
3. Revisión visual del dashboard en el navegador.
4. Definir la línea base y los criterios del semáforo.
5. Tercer sensor: pendiente. Por ahora la tarjeta muestra la sudoración **SIMULADA** (ver arriba).
6. LEDs físicos (GPIO 18/19/21): primero el montaje y la revisión visual; la integración irá después, en una copia experimental y con una nueva autorización.
