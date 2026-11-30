# Guía de instalación del entorno

Entorno usado en el desarrollo: **Windows 11**, **Python 3.13** y MicroPython **v1.29.0** en el ESP32.

## 1. Python

1. Instalar Python 3.13 desde <https://www.python.org/> (marcar "Add Python to PATH").
2. Comprobar: `python --version`.
3. Si hay varias versiones instaladas, se puede usar el lanzador: `py -3.13`. Durante el desarrollo, la versión por defecto del PC no tenía `pyserial`; la 3.13 sí.

## 2. Dependencias de Python

Desde la carpeta del repositorio:

```
python -m pip install -r requirements.txt
```

| Paquete | Para qué |
|---|---|
| `pyserial` | Conexión con el ESP32 por raw REPL (`puente_serial_vivo.py`, `app_monitoreo.py`, `ventana_prueba.py`) |
| `mpremote` | Ejecutar programas en el ESP32 desde la terminal y usar el puente antiguo (`puente_serial.py`) |
| `esptool` | Grabar el firmware de MicroPython |

`tkinter` y `winsound` vienen con Python para Windows. `winsound` solo existe en Windows, así que las herramientas con pitidos no funcionan tal cual en otros sistemas.

## 3. Controlador USB

La placa usa un conversor **CP2102** (Silicon Labs). Si Windows no muestra un puerto COM al conectarla, hay que instalar el controlador "CP210x USB to UART Bridge" del fabricante.

Para ver el puerto: Administrador de dispositivos → Puertos (COM y LPT). En las pruebas fue **COM3**; en otro PC puede ser otro número. Todas las herramientas aceptan `--puerto COMx`.

## 4. Navegador

Cualquier navegador moderno (las pruebas se hicieron con Chrome). La aplicación se abre en `http://127.0.0.1:8765/`.

## 5. Opcional

- **VS Code** como editor.
- **Wokwi** (en línea) para la simulación: <https://wokwi.com/projects/477330863911824385>.
- **Node-RED** solo para el flujo de la simulación (`node-red/flows.json`).

Siguiente: [Montaje](montaje.md) → [Configuración del ESP32](configuracion-esp32.md).
