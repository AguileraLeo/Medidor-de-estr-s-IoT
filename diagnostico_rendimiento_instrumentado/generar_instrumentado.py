"""generar_instrumentado.py - Crea firmware_instrumentado_exp.py a partir del firmware experimental A2 SIN modificarlo.
Cada cambio es un reemplazo exacto que debe aparecer UNA sola vez (si no, se detiene). Así la diferencia es auditable.
Uso: python generar_instrumentado.py
"""
import os, hashlib, sys

sys.stdout.reconfigure(encoding="utf-8")
AQUI = os.path.dirname(os.path.abspath(__file__))
ORIG = os.path.join(AQUI, "..", "esp32-micropython", "pruebas", "prueba_alertas_leds_exp.py")
DEST = os.path.join(AQUI, "firmware_instrumentado_exp.py")
HASH_A2 = "525786ddfd353cb5d635b030ff5a174ae0b011904e56562aa25a28f6b73e46f4"

crudo = open(ORIG, "rb").read()
assert hashlib.sha256(crudo).hexdigest() == HASH_A2, "el firmware A2 no es el esperado"
src = crudo.decode("utf-8")
assert "\r\n" not in src


def cambiar(viejo, nuevo):
    global src
    n = src.count(viejo)
    assert n == 1, f"se esperaba 1 aparición y hay {n}: {viejo[:60]!r}"
    src = src.replace(viejo, nuevo)


# 0) Cabecera
src = ("# DIAGNÓSTICO (30-11-2026): COPIA INSTRUMENTADA de prueba_alertas_leds_exp.py (A2). NO es el firmware de uso.\n"
       "# Solo AGREGA mediciones de tiempo (time.ticks_us) acumuladas en memoria y un reporte al final (líneas INSTR...),\n"
       "# impreso DESPUÉS de apagar los 4 LED y de la línea FIN. Las líneas VIVO, P7, estados, LED, comandos y watchdog\n"
       "# no cambian. Generada por diagnostico_rendimiento_instrumentado/generar_instrumentado.py. No cargar sin autorización.\n") + src

# 1) Módulo gc (solo se usa al final) + bloque de contadores
cambiar("import select                  # NUEVO: revisar si llegó un comando sin esperar\n",
        "import select                  # NUEVO: revisar si llegó un comando sin esperar\n"
        "import gc                      # INSTR: solo para informar la memoria libre AL FINAL (no fuerza recolecciones)\n"
        "\n"
        "# ======== INSTRUMENTACIÓN (diagnóstico) ========\n"
        "# Contadores en memoria por modo: índice 0 = ESPERA, 1 = MONITOREO. Cada contador: [llamadas, total_us, max_us].\n"
        "# Nada se imprime durante la adquisición. Las tareas que corren en CADA vuelta (comandos, watchdog, vuelta, pausa)\n"
        "# se miden solo 1 de cada INSTR_CADA vueltas para no agregar costo; las demás, en cada ejecución.\n"
        "_m = 0\n"
        "INSTR_CADA = 16\n"
        "_k = 0\n"
        "_t_sleep = None\n"
        "_fin = \"DESCONOCIDO\"\n"
        "\n"
        "\n"
        "def _c():\n"
        "    return [[0, 0, 0], [0, 0, 0]]\n"
        "\n"
        "\n"
        "def _ac(c, d):\n"
        "    x = c[_m]\n"
        "    x[0] += 1\n"
        "    x[1] += d\n"
        "    if d > x[2]:\n"
        "        x[2] = d\n"
        "\n"
        "\n"
        "I_ADC = _c(); I_P7 = _c(); I_CMD_LEER = _c(); I_WD = _c(); I_VUELTA = _c(); I_SLEEP = _c()\n"
        "I_CMD_PROC = _c(); I_HB = _c(); I_LED = _c(); I_JSON = _c(); I_PRINT = _c()\n"
        "I_TEMP_CONV = _c(); I_TEMP_LEER = _c(); I_TEMP_SCAN = _c()\n"
        "I_BPM = _c(); I_ARMAR = _c(); I_EVAL = _c(); I_PANEL = _c()\n"
        "I_EVAL_ESTADO = {}             # estado tras evaluar -> [llamadas, total_us, max_us]\n"
        "I_TRANS = [0, 0]               # [cambios de estado, us de esas evaluaciones]\n"
        "VUELTAS = [0, 0]\n"
        "LINEAS = [0, 0]\n"
        "BYTES = [0, 0]                 # caracteres + 2 (\\r\\n); Ñ/Á/É ocupan 1 byte más cada uno\n"
        "HUECOS_LIM = (20, 21, 25, 30, 40, 50, 60, 74)   # separación entre muestras (ms): <=20, 21, 22-25 ... >74\n"
        "HUECOS = [[0] * 9, [0] * 9]\n"
        "PANEL_I = [[0, 0, 99999, 0, 0, 99999, 0, 0], [0, 0, 99999, 0, 0, 99999, 0, 0]]  # n, suma mu5, min, max, max pa5, dur min, dur max, suma dur\n"
        "EVENTOS = []                   # cambios de modo (máx. 30)\n"
        "I_TEMP_OK = False\n"
        "# ======== FIN INSTRUMENTACIÓN (definiciones) ========\n")

# 2) ADC y P7 dentro de leer_pulso (mismas instrucciones; solo se toman 3 marcas de tiempo)
cambiar("    ventana[contador % 4] = sensor_pulso.read_u16()\n",
        "    _a = time.ticks_us()                 # INSTR\n"
        "    ventana[contador % 4] = sensor_pulso.read_u16()\n"
        "    _b = time.ticks_us()                 # INSTR\n")
cambiar("    if en_latido and diferencia < UMBRAL / 2:\n        en_latido = False\n",
        "    if en_latido and diferencia < UMBRAL / 2:\n        en_latido = False\n"
        "    _e = time.ticks_us()                 # INSTR: ADC = _b-_a ; P7 (suavizado, base, latidos) = _e-_b\n"
        "    _x = I_ADC[_m]; _d = time.ticks_diff(_b, _a); _x[0] += 1; _x[1] += _d\n"
        "    if _d > _x[2]:\n"
        "        _x[2] = _d\n"
        "    _x = I_P7[_m]; _d = time.ticks_diff(_e, _b); _x[0] += 1; _x[1] += _d\n"
        "    if _d > _x[2]:\n"
        "        _x[2] = _d\n")

# 3) JSON y escritura serial (misma línea, mismo texto)
cambiar('    print("VIVO:" + json.dumps(d))\n',
        '    _j0 = time.ticks_us()                # INSTR\n'
        '    _txt = "VIVO:" + json.dumps(d)\n'
        '    _j1 = time.ticks_us()                # INSTR\n'
        '    print(_txt)\n'
        '    _j2 = time.ticks_us()                # INSTR\n'
        '    _ac(I_JSON, time.ticks_diff(_j1, _j0))\n'
        '    _ac(I_PRINT, time.ticks_diff(_j2, _j1))\n'
        '    LINEAS[_m] += 1\n'
        '    BYTES[_m] += len(_txt) + 2\n')

# 4) Envolturas (comandos, LED, DS18B20) y reporte final, antes del programa principal
cambiar("# ---------------- Programa principal ----------------\n",
        "# ======== INSTRUMENTACIÓN: envolturas (no cambian lo que hacen las funciones) ========\n"
        "_procesar_original = procesar_comando\n"
        "\n"
        "\n"
        "def procesar_comando(texto):\n"
        "    global _m\n"
        "    a = time.ticks_us()\n"
        "    _procesar_original(texto)\n"
        "    d = time.ticks_diff(time.ticks_us(), a)\n"
        "    if texto == \"#H\":\n"
        "        _ac(I_HB, d)\n"
        "    else:\n"
        "        _ac(I_CMD_PROC, d)            # incluye aplicar_leds() (también medido aparte en I_LED)\n"
        "    nuevo = 1 if evaluador.modo == \"MONITOREO\" else 0\n"
        "    if nuevo != _m:\n"
        "        if len(EVENTOS) < 30:\n"
        "            EVENTOS.append([time.ticks_ms(), \"comando\", _m, nuevo])\n"
        "        _m = nuevo\n"
        "\n"
        "\n"
        "_aplicar_original = aplicar_leds\n"
        "\n"
        "\n"
        "def aplicar_leds():\n"
        "    a = time.ticks_us()\n"
        "    _aplicar_original()               # 4 escrituras GPIO por llamada (3 o 4 en 0 y, si corresponde, 1 en 1)\n"
        "    _ac(I_LED, time.ticks_diff(time.ticks_us(), a))\n"
        "\n"
        "\n"
        "def _envolver(cont, f):\n"
        "    def g(*args):\n"
        "        a = time.ticks_us()\n"
        "        try:\n"
        "            return f(*args)\n"
        "        finally:\n"
        "            _ac(cont, time.ticks_diff(time.ticks_us(), a))\n"
        "    return g\n"
        "\n"
        "\n"
        "try:                                  # Si el objeto no admite la envoltura, la temperatura queda sin medir\n"
        "    sensor_temp.convert_temp = _envolver(I_TEMP_CONV, sensor_temp.convert_temp)\n"
        "    sensor_temp.read_temp = _envolver(I_TEMP_LEER, sensor_temp.read_temp)\n"
        "    sensor_temp.scan = _envolver(I_TEMP_SCAN, sensor_temp.scan)\n"
        "    I_TEMP_OK = True\n"
        "except Exception:\n"
        "    I_TEMP_OK = False\n"
        "\n"
        "\n"
        "def _registrar_panel(dur, mu5, pa5, es_antes, p0, p1, p2, p3):\n"
        "    _ac(I_BPM, time.ticks_diff(p1, p0))\n"
        "    _ac(I_ARMAR, time.ticks_diff(p2, p1))\n"
        "    d = time.ticks_diff(p3, p2)\n"
        "    _ac(I_EVAL, d)\n"
        "    clave = str(evaluador.estado) if evaluador.modo == \"MONITOREO\" else \"ESPERA\"\n"
        "    x = I_EVAL_ESTADO.get(clave)\n"
        "    if x is None:\n"
        "        x = [0, 0, 0]\n"
        "        I_EVAL_ESTADO[clave] = x\n"
        "    x[0] += 1; x[1] += d\n"
        "    if d > x[2]:\n"
        "        x[2] = d\n"
        "    if evaluador.estado != es_antes:\n"
        "        I_TRANS[0] += 1; I_TRANS[1] += d\n"
        "    p = PANEL_I[_m]\n"
        "    p[0] += 1; p[1] += mu5\n"
        "    if mu5 < p[2]:\n"
        "        p[2] = mu5\n"
        "    if mu5 > p[3]:\n"
        "        p[3] = mu5\n"
        "    if pa5 > p[4]:\n"
        "        p[4] = pa5\n"
        "    if dur is not None:\n"
        "        if dur < p[5]:\n"
        "            p[5] = dur\n"
        "        if dur > p[6]:\n"
        "            p[6] = dur\n"
        "        p[7] += dur\n"
        "\n"
        "\n"
        "def _reportar(motivo):\n"
        "    \"\"\"Se llama al final, con los 4 LED ya apagados. Calibra aquí el costo de medir (no durante la adquisición).\"\"\"\n"
        "    a = time.ticks_us()\n"
        "    for _ in range(200):\n"
        "        pass\n"
        "    vacio = time.ticks_diff(time.ticks_us(), a)\n"
        "    a = time.ticks_us()\n"
        "    for _ in range(200):\n"
        "        time.ticks_us()\n"
        "    t_ticks = (time.ticks_diff(time.ticks_us(), a) - vacio) / 200\n"
        "    x = _c()\n"
        "    a = time.ticks_us()\n"
        "    for _ in range(200):\n"
        "        _ac(x, 5)\n"
        "    t_ac = (time.ticks_diff(time.ticks_us(), a) - vacio) / 200\n"
        "    try:\n"
        "        libre = gc.mem_free()\n"
        "    except Exception:\n"
        "        libre = None\n"
        "    print(\"INSTR_INICIO \" + json.dumps({\"v\": 1, \"fin\": motivo, \"leds_al_reportar\": estado_leds() + str(led_blanco.value()),\n"
        "                                        \"cada\": INSTR_CADA, \"temp_medida\": I_TEMP_OK, \"us_ticks\": t_ticks, \"us_acumular\": t_ac,\n"
        "                                        \"mem_libre\": libre, \"lineas\": secuencia, \"paneles\": paneles}))\n"
        "    for nombre, c in ((\"adc\", I_ADC), (\"p7\", I_P7), (\"cmd_leer\", I_CMD_LEER), (\"watchdog\", I_WD),\n"
        "                      (\"vuelta\", I_VUELTA), (\"pausa_sleep\", I_SLEEP), (\"cmd_proc\", I_CMD_PROC), (\"heartbeat\", I_HB),\n"
        "                      (\"led\", I_LED), (\"json\", I_JSON), (\"print\", I_PRINT), (\"temp_conv\", I_TEMP_CONV),\n"
        "                      (\"temp_leer\", I_TEMP_LEER), (\"temp_scan\", I_TEMP_SCAN), (\"bpm\", I_BPM), (\"armar\", I_ARMAR),\n"
        "                      (\"eval\", I_EVAL), (\"panel\", I_PANEL)):\n"
        "        print(\"INSTR \" + json.dumps({\"k\": nombre, \"e\": c[0], \"m\": c[1]}))\n"
        "    print(\"INSTR \" + json.dumps({\"k\": \"eval_estado\", \"v\": I_EVAL_ESTADO, \"trans\": I_TRANS}))\n"
        "    print(\"INSTR \" + json.dumps({\"k\": \"huecos\", \"lim\": HUECOS_LIM, \"e\": HUECOS[0], \"m\": HUECOS[1]}))\n"
        "    print(\"INSTR \" + json.dumps({\"k\": \"paneles\", \"campos\": \"n,suma_mu5,min_mu5,max_mu5,max_pa5,dur_min,dur_max,suma_dur\",\n"
        "                                 \"e\": PANEL_I[0], \"m\": PANEL_I[1]}))\n"
        "    print(\"INSTR \" + json.dumps({\"k\": \"totales\", \"vueltas\": VUELTAS, \"lineas\": LINEAS, \"bytes\": BYTES,\n"
        "                                 \"mc\": comandos_ok, \"mx\": comandos_error, \"ht\": evaluador.cortes_pc,\n"
        "                                 \"hp\": None if evaluador.ultimo_pc is None else time.ticks_diff(time.ticks_ms(), evaluador.ultimo_pc),\n"
        "                                 \"tok\": temp_ok, \"terr\": temp_errores, \"eventos\": EVENTOS}))\n"
        "    print(\"INSTR_FIN\")\n"
        "# ======== FIN INSTRUMENTACIÓN (envolturas) ========\n"
        "\n"
        "# ---------------- Programa principal ----------------\n")

# 5) Ciclo principal: contador de vueltas, medición 1 de cada 16 vueltas, pausa real de sleep_ms(1)
cambiar("        ahora = time.ticks_ms()\n\n        # Tarea 1: pulso",
        "        ahora = time.ticks_ms()\n"
        "        if _t_sleep is not None:             # INSTR: duración real de sleep_ms(1) de la vuelta medida anterior\n"
        "            _ac(I_SLEEP, time.ticks_diff(time.ticks_us(), _t_sleep))\n"
        "            _t_sleep = None\n"
        "        VUELTAS[_m] += 1                     # INSTR\n"
        "        _k += 1                              # INSTR\n"
        "        _med = _k >= INSTR_CADA              # INSTR: esta vuelta se mide completa\n"
        "        if _med:\n"
        "            _k = 0\n"
        "            _v0 = time.ticks_us()\n"
        "\n        # Tarea 1: pulso")
cambiar("            pausa = time.ticks_diff(ahora, ultima_muestra)\n",
        "            pausa = time.ticks_diff(ahora, ultima_muestra)\n"
        "            _h = HUECOS[_m]                  # INSTR: histograma de separación entre muestras\n"
        "            if pausa <= 20:\n                _h[0] += 1\n"
        "            elif pausa <= 21:\n                _h[1] += 1\n"
        "            elif pausa <= 25:\n                _h[2] += 1\n"
        "            elif pausa <= 30:\n                _h[3] += 1\n"
        "            elif pausa <= 40:\n                _h[4] += 1\n"
        "            elif pausa <= 50:\n                _h[5] += 1\n"
        "            elif pausa <= 60:\n                _h[6] += 1\n"
        "            elif pausa <= 74:\n                _h[7] += 1\n"
        "            else:\n                _h[8] += 1\n")
cambiar("        leer_comandos()\n"
        "        if evaluador.revisar_pc(ahora):     # NUEVA: sin heartbeat del PC -> estado seguro (LED apagados)\n"
        "            aplicar_leds()\n",
        "        if _med:                             # INSTR: 1 de cada 16 vueltas se miden comandos y watchdog\n"
        "            _c1 = time.ticks_us()\n"
        "            leer_comandos()\n"
        "            _c2 = time.ticks_us()\n"
        "            _seguro = evaluador.revisar_pc(ahora)\n"
        "            _c3 = time.ticks_us()\n"
        "            _ac(I_CMD_LEER, time.ticks_diff(_c2, _c1))\n"
        "            _ac(I_WD, time.ticks_diff(_c3, _c2))\n"
        "        else:\n"
        "            leer_comandos()\n"
        "            _seguro = evaluador.revisar_pc(ahora)\n"
        "        if _seguro:     # NUEVA: sin heartbeat del PC -> estado seguro (LED apagados)\n"
        "            aplicar_leds()\n"
        "            if len(EVENTOS) < 30:            # INSTR\n"
        "                EVENTOS.append([time.ticks_ms(), \"sin_pc\", _m, 0])\n"
        "            _m = 0                           # INSTR\n")
cambiar("            ultimo_informe = ahora\n"
        "            texto_bpm, detalle, bpm = calcular_bpm()\n"
        "            panel = armar_panel(ahora, texto_bpm, detalle, bpm)\n"
        "            paneles += 1\n"
        "            momento_panel = ahora\n"
        "            evaluador.nuevo_panel(bpm, ahora)    # NUEVO: estado con el panel recién calculado\n"
        "            aplicar_leds()                      # NUEVO: LED del estado (solo en MONITOREO)\n"
        "            muestras = 0\n"
        "            pausa_maxima = 0\n"
        "            enviar(ahora, True)\n",
        "            _p0 = time.ticks_us()                                                     # INSTR\n"
        "            _dur = None if momento_panel is None else time.ticks_diff(ahora, momento_panel)  # INSTR\n"
        "            ultimo_informe = ahora\n"
        "            texto_bpm, detalle, bpm = calcular_bpm()\n"
        "            _p1 = time.ticks_us()                                                     # INSTR\n"
        "            panel = armar_panel(ahora, texto_bpm, detalle, bpm)\n"
        "            _p2 = time.ticks_us()                                                     # INSTR\n"
        "            paneles += 1\n"
        "            momento_panel = ahora\n"
        "            _es_antes = evaluador.estado                                              # INSTR\n"
        "            evaluador.nuevo_panel(bpm, ahora)    # NUEVO: estado con el panel recién calculado\n"
        "            _p3 = time.ticks_us()                                                     # INSTR\n"
        "            aplicar_leds()                      # NUEVO: LED del estado (solo en MONITOREO)\n"
        "            _registrar_panel(_dur, muestras, pausa_maxima, _es_antes, _p0, _p1, _p2, _p3)   # INSTR\n"
        "            muestras = 0\n"
        "            pausa_maxima = 0\n"
        "            enviar(ahora, True)\n"
        "            _ac(I_PANEL, time.ticks_diff(time.ticks_us(), _p0))                       # INSTR: panel completo\n")
cambiar("        time.sleep_ms(1)               # Pausa mínima para no saturar el procesador\n",
        "        if _med:                             # INSTR: trabajo de la vuelta medida (sin la pausa)\n"
        "            _t_sleep = time.ticks_us()\n"
        "            _ac(I_VUELTA, time.ticks_diff(_t_sleep, _v0))\n"
        "        time.sleep_ms(1)               # Pausa mínima para no saturar el procesador\n")

# 6) Final: se distingue Ctrl+C de una excepción; el reporte va DESPUÉS de apagar los LED y de FIN
cambiar('except KeyboardInterrupt:\n    print("Alertas LED detenido por el usuario")\n',
        'except KeyboardInterrupt:\n    _fin = "CTRL_C"                    # INSTR: finalización controlada (Ctrl+C del PC)\n'
        '    print("Alertas LED detenido por el usuario")\n'
        'except Exception as _excepcion:       # INSTR: se registra el tipo y se vuelve a lanzar igual que antes\n'
        '    _fin = "EXCEPCION " + type(_excepcion).__name__\n'
        '    raise\n')
cambiar('    print("LED apagados. GPIO 18/19/21/22 =", estado_leds() + str(led_blanco.value()))\n',
        '    print("LED apagados. GPIO 18/19/21/22 =", estado_leds() + str(led_blanco.value()))\n'
        '    try:                               # INSTR: reporte al final; los LED ya están apagados\n'
        '        _reportar(_fin)\n'
        '    except BaseException as _e2:       # Un fallo (o un 2.º Ctrl+C) del reporte no afecta el apagado ya hecho\n'
        '        print("INSTR_INCOMPLETO " + type(_e2).__name__)\n')

open(DEST, "w", encoding="utf-8", newline="").write(src)
print("creado", DEST, "sha256", hashlib.sha256(src.encode()).hexdigest())
