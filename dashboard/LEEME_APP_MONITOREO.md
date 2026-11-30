# Aplicación de monitoreo (FASE 2) — 29-11-2026

**Estado:** programada y probada **en el PC en MODO SIMULACIÓN**. La prueba física con el ESP32 está **PENDIENTE** de la autorización del participante.
No se modificó ningún archivo protegido ni ninguno de los archivos validados el 29-11 a las 01:14.

## Archivos nuevos

| Archivo | Qué es |
|---|---|
| `app_monitoreo.py` | Servidor local en Python. **Importa** `puente_serial_vivo.py` (comunicación validada) y ejecuta `prueba_dashboard_vivo.py` sin cambios en el ESP32. |
| `app_monitoreo.html` | Interfaz: participantes → prueba inicial → monitoreo → historial. |
| `app_monitoreo.css` | Copia de los estilos de `index_esp32_vivo.html` (mismo diseño). |

## Arquitectura

```
ESP32 (prueba_dashboard_vivo.py, 1 línea VIVO/s, LED 000)
  └─ COM3 (raw REPL) ─► app_monitoreo.py ── reutiliza puente_serial_vivo.py
                          ├─ HTTP local 127.0.0.1:8765 (API JSON + eventos SSE)
                          ├─ registros_participantes/   (perfiles y sesiones)
                          └─ documentacion/evidencias/AAAA-MM-DD_hhmm_app_monitoreo.txt (registro técnico, sin nombres)
```

El servidor registra las series y la interfaz solo las muestra. Si se recarga la página durante un monitoreo, la interfaz recupera la sesión en curso.

## Almacenamiento

Se usan **archivos JSON locales administrados por Python**, no el almacenamiento del navegador:

- Una sesión de 1 h ocupa unos 70 KB (3600 puntos de temperatura y 720 de BPM).
- El almacenamiento del navegador tiene un límite de unos 5 MB, depende del navegador y se pierde al borrar los datos del sitio.

```
registros_participantes/participantes.json
  {"version":1, "origen":"esp32", "participantes":[{"id":"p_<12 hex>", "nombre":"…", "creado":"…",
    "verificacion": null | {"apto":true, "fecha":"…", "bpm_validos":11, "paneles":12, "bpm_prom":…, "temp_min":…, "temp_max":…, "manual":{…}}}]}
registros_participantes/sesiones/<id participante>/<id sesión>.json
  {"id":"s_AAAAMMDD_hhmmss_<hex>", "participante_id":…, "origen":"esp32", "inicio":…, "fin":…, "duracion_s":…,
   "bpm":[[t_s, bpm|null, calidad], …]  (uno cada 5 s),  "temp":[[t_s, °C|null], …]  (uno por segundo),
   "eventos":[[t_s, "Pérdida de conexión…"], …], "resumen":{…}, "interrumpida": true (solo si la app se cerró de golpe)}
```

- **Escritura:** cada archivo se escribe de forma atómica (archivo temporal y luego reemplazo).
- **Respaldo:** la sesión en curso se respalda cada 30 s en `*.parcial.json`. Si la app se cierra de golpe, al volver a abrirla la sesión queda guardada y marcada como "interrumpida".
- **Datos reales y simulados:** cada carpeta guarda su `origen`. La app se niega a mezclar datos reales con simulados. El modo simulación no acepta la carpeta real.
- **Prueba inicial:** **no** se guarda como sesión. Solo se guarda `verificacion` en el perfil y únicamente si fue apta.

## Criterio "señal suficiente" (PROPUESTA para el equipo)

La prueba inicial es apta si se cumplen las tres condiciones:
- ≥ 75 % de los paneles con BPM válido (9 de 12).
- ≥ 90 % de las líneas con temperatura válida.
- Llegó ≥ 90 % de las líneas esperadas.

Las constantes están al inicio de `app_monitoreo.py`. El conteo manual es informativo y no bloquea el resultado.

Para iniciar un monitoreo hace falta:
- un perfil verificado;
- el ESP32 enviando datos;
- una temperatura válida;
- un BPM válido de hace ≤ 6,5 s.

## Uso

```
cd medidor-estres-iot/medidor-estres-iot/dashboard
python app_monitoreo.py
```

1. Se abre `http://127.0.0.1:8765/`. **COM3 no se usa** hasta pulsar **"Conectar ESP32 (COM3)"**.
2. Crear o seleccionar un participante → prueba inicial (instrucciones → **"Autorizo: comenzar la prueba"** → preparación de 5 s → 00/60 con conteo de 30 s y pitidos → resultados y conteo manual).
3. **"Iniciar monitoreo continuo"** → gráficos de BPM y temperatura desde 00:00, sin límite de tiempo → **"Finalizar monitoreo"** → historial.
4. Para cerrar: **Ctrl+C** en la terminal. Esto guarda la sesión en curso y detiene el ESP32 con Ctrl+C, sin reiniciarlo (el `finally` deja los LED en 0).

Pruebas en el PC, sin ESP32:

```
python app_monitoreo.py --simulacion --datos CARPETA_DE_PRUEBA --duracion-prueba 15
```

## Pruebas lógicas (29-11-2026, modo simulación, carpeta temporal)

- **API:** 44/44 comprobaciones.
  - **Perfiles:** nombres normalizados, duplicados, vacíos o largos rechazados, Origin ajeno rechazado.
  - **Prueba inicial:** apta, no apta sin dedo, conteo manual, y la prueba no queda en el historial.
  - **Monitoreo:** exige lecturas actuales; la pérdida y la recuperación de conexión quedan registradas; hay huecos sin datos inventados; las series empiezan en 0.
  - **Historial:** aislamiento entre participantes e IDs maliciosos rechazados.
  - **Borrado:** bloqueado con una sesión activa, con texto incorrecto rechazado, y no borra el registro técnico.
- **Cierre brusco:** proceso detenido a la fuerza a mitad de un monitoreo. La sesión se recuperó como "interrumpida", con 29,6 s y un resumen completo.
- **Interfaz en Chrome headless:** recorrido completo con clics (crear → prueba → resultados → monitoreo → corte → recarga → finalizar → historial → borrar todo). 0 errores de consola y sin desborde a 390 px.

**No probado:** con el ESP32 real (sesiones largas, conexión desde el botón de la app).

## Verificación de señal antes de la prueba inicial (29-11-2026, autorizado por el equipo)

- La pantalla de preparación muestra **SIN SEÑAL / SEÑAL DÉBIL / SEÑAL VÁLIDA**, la variación del último panel
  (con el mínimo del ESP32, 1500, solo como referencia) y "Paneles válidos seguidos: n/2".
- "Iniciar prueba (autorizo)" se habilita solo con **2 paneles de BPM válidos consecutivos** (np seguido, sin corte
  > 7,5 s) y el último con <= 6,5 s. El servidor vuelve a comprobarlo al terminar la cuenta de 5 s.
- Durante la prueba se registran (sin inventar valores ni reiniciar el tiempo): pérdida/recuperación de señal de
  pulso y pérdida (> 3 s sin datos)/recuperación de conexión. Aparecen en pantalla, en los resultados y en el registro.
- El resultado informa cuántos segundos previos al inicio incluye el primer panel (desfase; no cambia el conteo).
- No cambia UMBRAL, RANGO_MINIMO ni el algoritmo: solo se leen bpm, cal y var que ya envía el ESP32.
- Simulación: escenarios nuevos `sin_latidos` e `inestable`. Respaldo previo: respaldo/2026-11-29_pre_verificacion_senal/.

## Sincronización de la prueba inicial con los paneles del ESP32 (29-11-2026, autorizado por el equipo)

- Al presionar "Iniciar prueba (autorizo)" la pantalla muestra **Sincronizando con el sensor…** hasta que llega el próximo
  panel del ESP32 (máx. 5 s). Con ese panel empieza la cuenta regresiva de 5 s.
- El panel siguiente resume exactamente la preparación: **no se cuenta** y marca t = 0 de la medición.
- Se cuentan solo los 12 paneles siguientes (np+1 … np+12), todos con datos posteriores al inicio; la prueba termina
  al llegar el panel 12 (60 s). Cronómetro y avisos sonoros sin cambios.
- Si la señal deja de ser válida o se pierde un panel antes de medir, la prueba se detiene sin resultados y se explica.
- Si durante la medición falta un panel, se repite o llega > 1,5 s fuera de su tiempo, los resultados se marcan
  **NO VÁLIDOS (sincronización perdida)** y no se muestran como resultados.
- Respaldo previo: respaldo/2026-11-29_pre_sincronizacion/.

## Tolerancia a movimientos leves (29-11-2026, autorizado por el equipo)

- Se mantiene: 2 paneles válidos seguidos para habilitar "Iniciar prueba"; criterio final 9/12 BPM, 90 % temperatura, 90 % datos.
- Un panel inválido (señal débil/inestable) NUNCA detiene la prueba: aviso "ESTABILIZA EL DEDO", cronómetro y pitidos siguen,
  y durante la medición el panel queda como dato ausente (bpm null, sin inventar valores).
- Antes de medir solo se detiene por errores reales: comunicación serial (líneas perdidas según el contador n del ESP32 o
  sin datos > 3 s), secuencia de paneles (número inesperado) o sincronización temporal (panel fuera de 5 s ± 1,5 s).
- Resultado con 4 categorías: señal fisiológica (cuenta para 9/12), comunicación serial (paneles perdidos por corte +
  criterio de recepción), secuencia y tiempo (estas dos marcan los resultados como NO VÁLIDOS).
- Simulación: plan por panel {np: debil|inestable|corte|repetido|salto}; en "corte" el ESP32 simulado sigue contando.
- Respaldo previo: respaldo/2026-11-29_pre_tolerancia_movimiento/.
