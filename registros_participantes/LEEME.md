# registros_participantes/

`dashboard/app_monitoreo.py` guarda aquí los datos de quienes usan el medidor:

- `participantes.json`: perfiles (id, nombre, fecha de creación).
- `sesiones/<id>/<sesion>.json`: series reales de BPM y temperatura.

Son **datos personales y fisiológicos**. Por eso no se publican en el repositorio: `.gitignore` excluye todo el contenido de esta carpeta excepto este archivo. La aplicación crea los archivos automáticamente la primera vez que se ejecuta.
