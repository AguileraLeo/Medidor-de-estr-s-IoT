# Ejecución del dashboard y de la aplicación

Antes: cierra cualquier programa que use el puerto COM (mpremote, Thonny, monitores serie). Solo un programa puede usarlo a la vez.

## 1. Aplicación de monitoreo (recomendada)

```
cd dashboard
python app_monitoreo.py
```

1. Se abre `http://127.0.0.1:8765/` en el navegador.
2. Pulsa **"Conectar ESP32"**. Hasta entonces no se usa el puerto COM.
3. Sigue el [flujo de uso](funcionamiento.md).
4. Para cerrar: **Ctrl+C** en la terminal. Esto guarda la sesión en curso y detiene el programa del ESP32 sin reiniciarlo.

Opciones: `--puerto COM5` (otro puerto), `--http 8766` (otro puerto web), `--no-navegador`.

### Sin ESP32 (modo simulación)

```
python app_monitoreo.py --simulacion --datos C:\temp\datos_simulados --duracion-prueba 15
```

Los datos son **simulados**, se guardan en otra carpeta y quedan marcados como simulación. La aplicación no permite usar la carpeta de datos reales en este modo.

## 2. Dashboard en vivo (sin participantes)

```
cd dashboard
python puente_serial_vivo.py                          # uso normal; Ctrl+C para terminar
python puente_serial_vivo.py --prueba --conteo        # prueba supervisada de 60 s con conteo manual
python puente_serial_vivo.py --reproducir ARCHIVO.txt # repite un registro guardado, sin ESP32
```

Abre `http://127.0.0.1:8765/`.

## 3. Dashboard de la versión del 25-11 (antecedente)

```
cd dashboard
python puente_serial.py
```

Usa `mpremote` y el programa `prueba_integracion_dashboard.py`. Se conserva como versión anterior.

## 4. Dónde quedan los datos

| Qué | Dónde | ¿Se publica? |
|---|---|---|
| Perfiles y sesiones | `registros_participantes/` | **No** (excluido por `.gitignore`) |
| Registro técnico de cada ejecución | `documentacion/evidencias/AAAA-MM-DD_hhmm_*.txt` | **No** automáticamente (excluido por `.gitignore`); si se quiere publicar uno, hay que anonimizarlo primero |

Siguiente: [Funcionamiento](funcionamiento.md).
