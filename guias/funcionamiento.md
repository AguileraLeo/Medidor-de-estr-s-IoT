# Funcionamiento y uso del monitoreo

> Prototipo académico experimental. **No es un dispositivo médico** y sus lecturas no deben usarse para tomar decisiones de salud.

## 1. Qué mide

| Señal | Sensor | Frecuencia | Notas |
|---|---|---|---|
| Frecuencia cardíaca (BPM) | Pulse Sensor en el **dedo** | Un valor cada 5 s | `null` si la señal no es válida |
| Temperatura de contacto | DS18B20 | Cada segundo (medición cada 2 s) | No es la temperatura corporal central |

## 2. Paso a paso

1. **Prepara la postura:** sentado, antebrazo y sensor sobre una mesa firme, dedo apoyado suavemente.
2. **Conecta:** abre la aplicación y pulsa "Conectar ESP32".
3. **Participante:** crea o elige un perfil.
4. **Prueba inicial (60 s):**
   - Espera a que la pantalla diga **SEÑAL VÁLIDA** con 2 paneles seguidos; entonces se habilita "Iniciar prueba".
   - Tras pulsarlo, la aplicación se sincroniza con el sensor y cuenta 5 s de preparación.
   - Durante los 60 s mantén el dedo quieto. Si aparece **"ESTABILIZA EL DEDO"**, acomódalo suavemente: la prueba sigue.
   - Opcional: cuenta tus latidos durante los 30 s indicados y escríbelos al final.
   - Resultado **apto** si hay ≥ 9/12 BPM válidos, ≥ 90 % de temperatura válida y ≥ 90 % de datos recibidos.
5. **Monitoreo continuo:** con el perfil verificado, pulsa "Iniciar monitoreo continuo". No tiene límite de tiempo. Si se pierde la señal o la conexión, la sesión sigue y el hueco queda registrado.
6. **Finalizar:** pulsa "Finalizar monitoreo". La sesión queda en el historial.
7. **Historial:** revisa las sesiones del participante, con sus gráficos y eventos.

## 3. Cómo leer la pantalla

| Indicador | Significado |
|---|---|
| SEÑAL VÁLIDA | El último panel tuvo un BPM válido |
| SEÑAL DÉBIL (variación N) | La onda del pulso es pequeña (< 1500): acomoda el dedo |
| INESTABLE | Latidos irregulares: mantén quieto el dedo |
| CALCULANDO | Aún no hay suficientes latidos (≥ 5 seguidos) |
| Sin datos / Sin conexión | No llegan datos del ESP32 desde hace 3 s; se ocultan los valores |
| "—" | No hay un valor válido; el sistema no inventa uno |

## 4. Qué no hace todavía

- No calcula estrés ni muestra alertas verde/amarillo/rojo respecto de tu reposo.
- No enciende los LED durante el monitoreo.
- No mide sudoración (la tarjeta de sudoración del dashboard es **simulada**).

Ver [limitaciones y pendientes](../documentacion/14-limitaciones-y-pendientes/README.md).
