"""puente_serial.py - Puente entre el ESP32 (USB, COM3) y el dashboard web.

Qué hace (se ejecuta en el PC, NO en el ESP32):
  1. Lanza  mpremote connect COM3 run ../esp32-micropython/pruebas/prueba_integracion_dashboard.py
     y lee todo lo que el ESP32 imprime.
  2. Toma las líneas "DATOS:{...}" (JSON) y las reenvía al navegador en tiempo real (SSE).
  3. Sirve el dashboard en http://127.0.0.1:8765/ (solo accesible desde este PC).
  4. Guarda la salida completa en documentacion/evidencias/ como respaldo de la prueba.

Uso:
  python puente_serial.py                      # modo real: ESP32 en COM3
  python puente_serial.py --puerto COM4        # otro puerto
  python puente_serial.py --reproducir log.txt # reproduce una salida GUARDADA (sin ESP32)

En modo --reproducir todos los mensajes llevan origen = "reproduccion" y el dashboard
lo muestra con un aviso: no son mediciones en vivo.

Solo usa la biblioteca estándar de Python (no hay que instalar nada).
Detener con Ctrl+C.
"""

import argparse
import datetime
import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CARPETA = os.path.dirname(os.path.abspath(__file__))
PROYECTO = os.path.dirname(CARPETA)
SCRIPT_ESP32 = os.path.join(PROYECTO, "esp32-micropython", "pruebas", "prueba_integracion_dashboard.py")
DASHBOARD = os.path.join(CARPETA, "index_esp32.html")
EVIDENCIAS = os.path.join(PROYECTO, "documentacion", "evidencias")

DATO_VIEJO_S = 12      # Sin una línea DATOS en 12 s (más de 2 paneles de 5 s) = ESP32 sin datos


# ---------------------------------------------------------------- estado compartido
class Estado:
    """Guarda el estado del puente y reparte los mensajes a todos los navegadores conectados."""

    def __init__(self, origen, puerto):
        self.lock = threading.Lock()
        self.clientes = []                 # Una cola por navegador conectado
        self.origen = origen               # "esp32" o "reproduccion"
        self.puerto = puerto
        self.proceso_activo = False        # mpremote (o la reproducción) está corriendo
        self.ultimo_dato = None            # time.time() de la última línea DATOS
        self.ultima_linea = None           # time.time() de la última línea cualquiera
        self.ultimo_datos = None           # Último JSON recibido
        self.mensaje = "Iniciando puente"
        self.proceso = None                # Proceso de mpremote (para cerrarlo al salir)
        self.registro = None               # Archivo de evidencia (para anotar las marcas de fase)
        self.fase = None                   # Fase actual de la prueba guiada (o None)

    def resumen(self):
        ahora = time.time()
        with self.lock:
            edad = None if self.ultimo_dato is None else round(ahora - self.ultimo_dato, 1)
            if not self.proceso_activo:
                conexion = "desconectado"
            elif edad is None:
                conexion = "esperando"
            elif edad > DATO_VIEJO_S:
                conexion = "sin_datos"
            else:
                conexion = "conectado"
            return {
                "conexion": conexion,          # conectado / esperando / sin_datos / desconectado
                "origen": self.origen,
                "puerto": self.puerto,
                "edad_dato_s": edad,
                "mensaje": self.mensaje,
            }

    def emitir(self, evento, datos):
        texto = "event: " + evento + "\ndata: " + json.dumps(datos, ensure_ascii=False) + "\n\n"
        with self.lock:
            for cola in list(self.clientes):
                try:
                    cola.put_nowait(texto)
                except queue.Full:
                    pass                       # Navegador lento: se salta el mensaje

    def cambiar(self, mensaje=None, activo=None):
        with self.lock:
            if mensaje is not None:
                self.mensaje = mensaje
            if activo is not None:
                self.proceso_activo = activo
        print("[puente]", mensaje if mensaje else "")
        self.emitir("estado", self.resumen())


# ---------------------------------------------------------------- lectura de líneas
def procesar_linea(estado, linea, registro):
    """Interpreta una línea impresa por el ESP32."""
    linea = linea.rstrip("\r\n")
    if registro:
        with estado.lock:
            registro.write(datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3] + "  " + linea + "\n")
            registro.flush()
    if not linea.strip():
        return
    with estado.lock:
        estado.ultima_linea = time.time()

    if linea.startswith("DATOS:"):
        try:
            datos = json.loads(linea[len("DATOS:"):])
        except ValueError:
            print("[puente] línea DATOS ilegible (se descarta):", linea[:80])
            return
        datos["origen"] = estado.origen
        datos["fase_guiada"] = estado.fase
        datos["recibido_pc"] = datetime.datetime.now().isoformat(timespec="seconds")
        with estado.lock:
            estado.ultimo_dato = time.time()
            estado.ultimo_datos = datos
        estado.emitir("datos", datos)
        estado.emitir("estado", estado.resumen())
    else:
        print(linea)                       # El panel de texto se sigue viendo en la terminal
        # Mensajes importantes se reenvían al registro de eventos del dashboard
        claves = ("DS18B20 encontrado", "iniciada", "detenida", "Traceback", "Error", "could not")
        if any(c in linea for c in claves):
            estado.emitir("linea", {"texto": linea, "origen": estado.origen})


def calentar_mpremote(mpremote, puerto):
    """Comando corto previo: evita el error conocido 'could not enter raw repl' (16-11)."""
    try:
        r = subprocess.run([mpremote, "connect", puerto, "exec", "print('ok')"],
                           capture_output=True, text=True, timeout=20)
        return "ok" in (r.stdout or "")
    except (subprocess.TimeoutExpired, OSError):
        return False


def hilo_esp32(estado, puerto, registro, detener):
    """Ejecuta el script en el ESP32 con mpremote y lee su salida. Reintenta si se corta."""
    mpremote = shutil.which("mpremote")
    if mpremote is None:
        estado.cambiar("No se encontró mpremote en el PATH", activo=False)
        return
    if not os.path.exists(SCRIPT_ESP32):
        estado.cambiar("No existe " + SCRIPT_ESP32, activo=False)
        return

    entorno = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
    while not detener.is_set():
        estado.cambiar("Conectando con el ESP32 en " + puerto + "...", activo=False)
        if not calentar_mpremote(mpremote, puerto):
            estado.cambiar("ESP32 no responde en " + puerto + " (¿USB conectado? ¿puerto ocupado?). "
                           "Reintento en 5 s", activo=False)
            detener.wait(5)
            continue

        proceso = subprocess.Popen([mpremote, "connect", puerto, "run", SCRIPT_ESP32],
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   env=entorno, text=True, encoding="utf-8", errors="replace",
                                   bufsize=1)
        estado.proceso = proceso
        estado.cambiar("Programa en ejecución en el ESP32 (" + puerto + ")", activo=True)
        try:
            for linea in proceso.stdout:
                procesar_linea(estado, linea, registro)
                if detener.is_set():
                    break
        finally:
            if proceso.poll() is None:
                proceso.terminate()
                try:
                    proceso.wait(5)
                except subprocess.TimeoutExpired:
                    proceso.kill()
        if detener.is_set():
            break
        estado.cambiar("Se perdió la conexión con el ESP32 (código " + str(proceso.returncode) +
                       "). Reintento en 5 s", activo=False)
        detener.wait(5)
    estado.cambiar("Puente detenido", activo=False)


def hilo_reproduccion(estado, archivo, pausa_s, detener):
    """Reproduce una salida guardada. Respeta la pausa entre líneas DATOS (paneles)."""
    estado.cambiar("Reproduciendo salida guardada: " + os.path.basename(archivo), activo=True)
    with open(archivo, encoding="utf-8", errors="replace") as f:
        for linea in f:
            if detener.is_set():
                break
            # Si el archivo viene del registro del puente, quitar la hora inicial "hh:mm:ss.mmm  "
            if len(linea) > 14 and linea[2] == ":" and linea[12:14] == "  ":
                linea = linea[14:]
            procesar_linea(estado, linea, None)
            if linea.startswith("DATOS:"):
                detener.wait(pausa_s)
    estado.cambiar("Reproducción terminada", activo=False)


# ---------------------------------------------------------------- servidor web
def crear_manejador(estado):
    class Manejador(BaseHTTPRequestHandler):
        def log_message(self, formato, *args):
            pass                           # No llenar la terminal con cada petición

        def do_GET(self):
            ruta = self.path.split("?")[0]
            if ruta in ("/", "/index_esp32.html"):
                self.enviar_archivo(DASHBOARD, "text/html; charset=utf-8")
            elif ruta == "/estado":
                cuerpo = json.dumps({"estado": estado.resumen(), "ultimo": estado.ultimo_datos},
                                    ensure_ascii=False).encode("utf-8")
                self.responder(200, "application/json; charset=utf-8", cuerpo)
            elif ruta == "/eventos":
                self.flujo_eventos()
            else:
                self.responder(404, "text/plain; charset=utf-8", "No encontrado".encode("utf-8"))

        def do_POST(self):
            """/marca: el dashboard avisa el inicio de cada fase de la prueba guiada."""
            if self.path.split("?")[0] != "/marca":
                self.responder(404, "text/plain; charset=utf-8", "No encontrado".encode("utf-8"))
                return
            # Solo se aceptan peticiones del propio dashboard (mismo origen, JSON, tamaño pequeño)
            origen = self.headers.get("Origin")
            permitido = "http://" + self.headers.get("Host", "")
            largo = int(self.headers.get("Content-Length") or 0)
            if (origen and origen != permitido) or "application/json" not in (self.headers.get("Content-Type") or "") or largo > 1024:
                self.responder(403, "text/plain; charset=utf-8", "Rechazado".encode("utf-8"))
                return
            try:
                marca = json.loads(self.rfile.read(largo).decode("utf-8"))
                fase = str(marca.get("fase", ""))[:40]
                texto = str(marca.get("texto", ""))[:120]
            except (ValueError, AttributeError):
                self.responder(400, "text/plain; charset=utf-8", "JSON inválido".encode("utf-8"))
                return
            hora = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
            with estado.lock:
                estado.fase = None if fase in ("fin", "cancelada") else fase
                if estado.registro:
                    estado.registro.write(hora + "  MARCA: " + fase + " | " + texto + "\n")
                    estado.registro.flush()
            print("[puente] >>> MARCA:", fase, "|", texto)
            estado.emitir("marca", {"fase": fase, "texto": texto, "hora": hora})
            self.responder(200, "application/json; charset=utf-8", b'{"ok": true}')

        def responder(self, codigo, tipo, cuerpo):
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(cuerpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(cuerpo)

        def enviar_archivo(self, ruta, tipo):
            try:
                with open(ruta, "rb") as f:
                    self.responder(200, tipo, f.read())
            except OSError:
                self.responder(500, "text/plain; charset=utf-8", "Falta index_esp32.html".encode("utf-8"))

        def flujo_eventos(self):
            """Server-Sent Events: una conexión abierta por la que llegan los datos."""
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "keep-alive")
            self.end_headers()
            cola = queue.Queue(maxsize=200)
            with estado.lock:
                estado.clientes.append(cola)
                ultimo = estado.ultimo_datos
            try:
                inicial = "event: estado\ndata: " + json.dumps(estado.resumen(), ensure_ascii=False) + "\n\n"
                if ultimo is not None:
                    inicial += "event: datos\ndata: " + json.dumps(ultimo, ensure_ascii=False) + "\n\n"
                self.wfile.write(inicial.encode("utf-8"))
                self.wfile.flush()
                while True:
                    try:
                        texto = cola.get(timeout=2)
                    except queue.Empty:
                        # Latido cada 2 s: mantiene viva la conexión y actualiza la edad del dato
                        texto = "event: estado\ndata: " + json.dumps(estado.resumen(), ensure_ascii=False) + "\n\n"
                    self.wfile.write(texto.encode("utf-8"))
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
                pass                       # El navegador se cerró
            finally:
                with estado.lock:
                    if cola in estado.clientes:
                        estado.clientes.remove(cola)

    return Manejador


def main():
    parser = argparse.ArgumentParser(description="Puente ESP32 (USB) -> dashboard web")
    parser.add_argument("--puerto", default="COM3", help="Puerto serie del ESP32 (por defecto COM3)")
    parser.add_argument("--http", type=int, default=8765, help="Puerto web local (por defecto 8765)")
    parser.add_argument("--reproducir", metavar="ARCHIVO", help="Reproduce una salida guardada, sin ESP32")
    parser.add_argument("--pausa", type=float, default=5.0, help="Segundos entre paneles al reproducir")
    parser.add_argument("--sin-registro", action="store_true", help="No guardar la salida en evidencias/")
    args = parser.parse_args()

    origen = "reproduccion" if args.reproducir else "esp32"
    estado = Estado(origen, args.puerto if origen == "esp32" else None)
    detener = threading.Event()

    registro = None
    if origen == "esp32" and not args.sin_registro:
        os.makedirs(EVIDENCIAS, exist_ok=True)
        nombre = datetime.datetime.now().strftime("%Y-%m-%d_%H%M") + "_dashboard_esp32.txt"
        registro = open(os.path.join(EVIDENCIAS, nombre), "w", encoding="utf-8")
        estado.registro = registro
        print("[puente] Guardando la salida en", os.path.join(EVIDENCIAS, nombre))

    servidor = ThreadingHTTPServer(("127.0.0.1", args.http), crear_manejador(estado))
    servidor.daemon_threads = True
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    print("[puente] Dashboard disponible en http://127.0.0.1:" + str(args.http) + "/")

    if origen == "esp32":
        trabajo = threading.Thread(target=hilo_esp32, args=(estado, args.puerto, registro, detener), daemon=True)
    else:
        trabajo = threading.Thread(target=hilo_reproduccion,
                                   args=(estado, args.reproducir, args.pausa, detener), daemon=True)
    trabajo.start()

    try:
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\n[puente] Deteniendo...")
    finally:
        detener.set()
        if estado.proceso is not None and estado.proceso.poll() is None:
            estado.proceso.terminate()     # Cierra mpremote aunque el ESP32 no esté imprimiendo
        trabajo.join(timeout=8)
        servidor.shutdown()
        if registro:
            registro.close()


if __name__ == "__main__":
    sys.exit(main())
