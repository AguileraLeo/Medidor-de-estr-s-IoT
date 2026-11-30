# Etapa 9 · Aplicación de monitoreo

Archivos: [`dashboard/app_monitoreo.py`](../../dashboard/app_monitoreo.py), `app_monitoreo.html` y `app_monitoreo.css`. Documentación técnica original: [`dashboard/LEEME_APP_MONITOREO.md`](../../dashboard/LEEME_APP_MONITOREO.md).

La aplicación **reutiliza sin modificarlos** la comunicación validada (`puente_serial_vivo.py`) y el programa del ESP32 (`prueba_dashboard_vivo.py`).

## 1. Flujo de uso

```
Participantes ──► Prueba inicial (60 s) ──► Monitoreo continuo ──► Historial
 crear o elegir    verificación de señal,     gráficos de BPM y       sesiones guardadas
 un perfil         sincronización y            temperatura, sin        por participante
                   criterio de "apto"          límite de tiempo
```

COM3 no se abre hasta pulsar **"Conectar ESP32"**.

## 2. Participantes

- Perfil local: `id` aleatorio (`p_` + 12 hexadecimales), nombre, fecha de creación y resultado de la verificación.
- Nombres normalizados; se rechazan duplicados, nombres vacíos o demasiado largos.
- Los datos se guardan en `registros_participantes/`, que **no se publica** en el repositorio (ver [`registros_participantes/LEEME.md`](../../registros_participantes/LEEME.md)).

## 3. Prueba inicial de 60 segundos

Sirve para comprobar que la señal de esa persona es suficiente **antes** de monitorear.

**Criterio de "apto"** (propuesta vigente):
- ≥ 9 de 12 paneles con BPM válido (75 %);
- ≥ 90 % de las líneas con temperatura válida;
- ≥ 90 % de las líneas esperadas recibidas.

El conteo manual de 30 s es informativo y no bloquea el resultado. La prueba inicial **no** se guarda como sesión: solo queda la verificación en el perfil, y solo si fue apta.

## 4. Verificación previa de la señal

- La pantalla de preparación muestra **SIN SEÑAL / SEÑAL DÉBIL / SEÑAL VÁLIDA**, la variación del último panel y "Paneles válidos seguidos: n/2".
- El botón **"Iniciar prueba"** solo se habilita con **2 paneles de BPM válidos consecutivos** (sin un corte > 7,5 s) y el último con ≤ 6,5 s de antigüedad.

## 5. Sincronización temporal

1. Al pulsar "Iniciar prueba" se espera el **próximo panel** del ESP32 (máx. 5 s): "Sincronizando con el sensor…".
2. Con ese panel empieza una cuenta regresiva de 5 s ("PREPÁRATE").
3. El panel siguiente resume la preparación: **no se cuenta** y marca t = 0.
4. Se cuentan los **12 paneles siguientes**; la prueba termina al llegar el panel 12 (60 s).

## 6. Tolerancia a movimientos leves (29-11)

Motivo: dos intentos reales (13:27 y 13:28) se detuvieron por **un solo panel inválido** antes de medir (variación 1404 y 1460, bajo 1500).

- Un panel inválido **nunca detiene** la prueba: aparece "ESTABILIZA EL DEDO", el cronómetro y los pitidos siguen, y el panel queda como **dato ausente** (`bpm: null`). No se inventan valores.
- Antes de medir, la prueba solo se detiene por errores reales de **comunicación serial**, de **secuencia de paneles** o de **sincronización temporal**.
- El resultado separa 4 causas: **señal fisiológica** (cuenta para el 9/12), **comunicación serial**, **secuencia** y **tiempo**. Las dos últimas marcan el resultado como NO VÁLIDO.

## 7. Monitoreo continuo

| Requisito definido | Implementación | Verificación |
|---|---|---|
| Sin duración máxima | La sesión no tiene límite de tiempo | SIMULACIÓN |
| Solo termina cuando lo indica el usuario | Botón "Finalizar monitoreo". También se guarda si se cierra la aplicación (Ctrl+C o `/api/apagar`) | SIMULACIÓN |
| La pérdida de señal no cierra la sesión | Los paneles inválidos se guardan como `bpm: null` con su calidad | SIMULACIÓN |
| Recuperación automática | Al volver la señal o los datos, la serie continúa y se registra "Conexión recuperada" | SIMULACIÓN |
| No se inventan mediciones | Sin datos no se agregan puntos; las lecturas inválidas quedan como `null` | SIMULACIÓN |
| El historial conserva los intervalos sin datos válidos | Huecos y eventos ("Pérdida de conexión…") quedan en el archivo de la sesión | SIMULACIÓN |

Para **iniciar** un monitoreo hace falta un perfil verificado, el ESP32 enviando datos, una temperatura válida y un BPM válido de ≤ 6,5 s.

## 8. Gráficos e historial local

- Gráficos de BPM (un punto cada 5 s) y temperatura (uno por segundo) desde 00:00.
- Historial por participante con duración, resumen y marca de "interrumpida" si corresponde.
- Formato de cada sesión (`registros_participantes/sesiones/<participante>/<sesión>.json`): `bpm: [[t_s, bpm|null, calidad], …]`, `temp: [[t_s, °C|null], …]`, `eventos`, `resumen`. Una hora ocupa unos 70 KB.
- Se usan archivos JSON administrados por Python y no el almacenamiento del navegador (limitado a unos 5 MB y borrable).

## 9. Guardado progresivo y recuperación de sesiones

- Cada archivo se escribe de forma **atómica** (archivo temporal y luego reemplazo).
- La sesión en curso se respalda cada **30 s** en `*.parcial.json`.
- Si la aplicación se cierra de golpe, al reabrirla la sesión se recupera marcada como **"interrumpida"**.
- Si se recarga la página durante un monitoreo, la interfaz recupera la sesión en curso.

## 10. Estados de conexión

| Estado | Condición |
|---|---|
| ESP32 no conectado | No se pulsó "Conectar ESP32" |
| Conectado / recibiendo | Llegan líneas VIVO |
| Pérdida de conexión | > 3 s sin datos (`HUECO_S = 3`) |
| Conexión recuperada | Vuelven a llegar datos |

La aplicación se niega a mezclar datos reales con simulados: cada carpeta guarda su `origen`.

## 11. Cierre seguro

Ctrl+C en la terminal (o `/api/apagar`): guarda la sesión en curso y detiene el programa del ESP32 con Ctrl+C **sin reiniciarlo**. El bloque `finally` deja los LED en `000`.

## 12. Implementado frente a verificado

| Función | Estado |
|---|---|
| Interfaz, API, perfiles, prueba inicial, monitoreo, historial, borrado, recuperación tras cierre brusco | ✅ **SIMULACIÓN en el PC**: 44/44 comprobaciones de la API; recorrido completo en Chrome sin interfaz, sin errores de consola |
| Tolerancia a movimientos leves | ✅ **SIMULACIÓN**: 6 escenarios OK (12, 11, 10 y 8 válidos, corte de comunicación, error de secuencia). Evidencia: [`2026-11-29_1345_tolerancia_movimiento_simulacion.txt`](../evidencias/2026-11-29_1345_tolerancia_movimiento_simulacion.txt) |
| Conexión con el ESP32 desde el botón de la aplicación | ✅ **PRUEBA FÍSICA** (29-11, 12:53 y 13:23) |
| Prueba inicial con el ESP32 | ⚠️ **PRUEBA FÍSICA** 29-11 12:55: 0/12 por señal débil (variación 676–1032). 13:27 y 13:28: detenidas antes de medir (motivo de la corrección del punto 6) |
| Prueba inicial con la tolerancia corregida | ⏳ **Pendiente** de prueba física |
| Monitoreo continuo con el ESP32 (sesiones largas) | ⏳ **Pendiente** de prueba física |

---
Anterior: [Etapa 8](../08-dashboard-y-comunicacion/README.md) · Siguiente: [Etapa 10 · Sistema de alertas](../10-sistema-alertas/README.md)
