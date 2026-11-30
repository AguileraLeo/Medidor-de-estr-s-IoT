# Solución de problemas

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| No aparece un puerto COM | Cable USB solo de carga o falta el controlador CP210x | Probar otro cable; instalar el controlador CP210x |
| `Wrong boot mode detected (0x13)` / `Connecting...` al grabar | La placa no entra sola en modo descarga | Mantener BOOT, pulsar y soltar RST/EN, soltar BOOT; mantener BOOT durante toda la grabación si se corta |
| `could not enter raw repl` | La conexión anterior quedó a medias y la placa se reinició | Ejecutar `mpremote connect COM3 exec "print('ok')"` y reintentar |
| "Access is denied" / puerto ocupado | Otro programa usa el puerto COM | Cerrar mpremote, Thonny, monitores serie u otra instancia del puente o de la aplicación |
| El dashboard muestra "Sin datos" después de mover el cable | El ESP32 se reinició y ahora ejecuta `main.py` | Cerrar el puente o la aplicación con Ctrl+C y volver a iniciarlos |
| Siempre "SEÑAL DÉBIL" (variación < 1500) | Dedo mal apoyado, demasiada presión o sensor en la muñeca | Apoyar el dedo suavemente sobre el sensor, sobre una mesa firme y sin moverlo |
| "Señal inestable" frecuente | Movimiento o presión variable | Quedarse quieto, sin hablar ni contar en voz alta |
| BPM muy altos sin motivo | Ruido regular (pendiente P3) o movimiento | Repetir la medición en reposo; desconfiar de valores aislados |
| Variación enorme y oscilación lenta (~3 s) | Causa no confirmada (contacto, presión, superficie o interferencia) | Mesa firme, revisar los cables Dupont, no tocar los cables durante la prueba |
| Temperatura que sube durante la prueba | La sonda está en contacto con la mano | Es lo esperable: el DS18B20 mide lo que toca |
| Temperatura "—" o sensores en FALLO | DS18B20 desconectado o sin pull-up | Revisar el cable amarillo en GPIO 27 y la resistencia de 2,2 kΩ a 3V3 |
| GPIO 33 siempre en 65535 | ADC saturado (problema abierto) | Medir con multímetro el punto central y el pin G33 (ver la [etapa 6](../documentacion/06-conductancia/README.md)) |
| Un LED no enciende | Polaridad invertida, falta GND o la resistencia no hace contacto | La pata larga va hacia el GPIO; revisar la continuidad |
| La aplicación no inicia el monitoreo | Falta la verificación del perfil o lecturas actuales | Hacer primero la prueba inicial y esperar un BPM válido reciente |
| La aplicación rechaza la carpeta de datos | Se intentó mezclar datos reales con simulados | Usar otra carpeta con `--datos` en modo simulación |

Más casos en [errores y soluciones](../documentacion/12-errores-y-soluciones/README.md).
