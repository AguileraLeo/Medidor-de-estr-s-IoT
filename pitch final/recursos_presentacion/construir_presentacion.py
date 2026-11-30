"""Build the offline presentation from repository evidence and the approved script."""
from pathlib import Path
import base64
import html
import json
import re

HERE = Path(__file__).resolve().parent
PITCH = HERE.parent
ROOT = PITCH.parent

ASSET_FILES = {
    'logo': 'pitch final/logo-TEC-UCT.png',
    'montaje': 'hardware/fotos-montaje/2026-11-16_esp32_pulse_sensor_protoboard.jpg',
    'detalle': 'hardware/fotos-montaje/2026-11-16_esp32_pulse_sensor_detalle.jpg',
    'temp': 'hardware/fotos-montaje/2026-11-16_ds18b20_sonda.jpg',
    'pitch': 'pitch final/recursos_plan/pitch_anterior_03_objetivos.png',
    'antes': 'pitch final/recursos_plan/pitch_anterior_04_arquitectura.png',
    'wokwi': 'wokwi/img/circuito_wokwi_con_numeros.png',
    'histeresis': 'wokwi/img/grafico_histeresis_calculado.png',
    'estabiliza': 'documentacion/evidencias/2026-11-29_tolerancia_capturas/9_medicion_estabiliza.png',
    'resultado': 'documentacion/evidencias/2026-11-29_tolerancia_capturas/11_resultado.png',
}
assets = {}
for key, rel in ASSET_FILES.items():
    path = ROOT / rel
    mime = 'image/jpeg' if path.suffix == '.jpg' else 'image/png'
    assets[key] = f'data:{mime};base64,' + base64.b64encode(path.read_bytes()).decode('ascii')

script = (PITCH / 'GUION_PRESENTACION_CUATRO_PERSONAS.md').read_text(encoding='utf-8')
notes = {}
for match in re.finditer(r'^## D(\d{2})\. ([^\n]+)\n(.*?)(?=^## |\Z)', script, re.M | re.S):
    n, title, body = match.groups()
    paragraphs, actions, buff = [], [], []
    for line in body.splitlines():
        if line.startswith('>'):
            value = line[1:].strip()
            if value:
                buff.append(value)
            elif buff:
                paragraphs.append(' '.join(buff)); buff = []
        else:
            if buff:
                paragraphs.append(' '.join(buff)); buff = []
            if line.startswith('['):
                actions.append(line.strip('[]'))
            if line.startswith('### '):
                paragraphs.append('[' + line[4:] + ']')
    if buff:
        paragraphs.append(' '.join(buff))
    notes[f'd{n}'] = {'speech': paragraphs, 'actions': actions}

record_path = ROOT / 'documentacion/evidencias/2026-11-29_0113_dashboard_vivo.txt'
panels = []
for line in record_path.read_text(encoding='utf-8').splitlines():
    m = re.search(r'VIVO:(\{.*\})', line)
    if m:
        d = json.loads(m.group(1))
        if d.get('pn') == 1:
            panels.append({'panel': d['np'], 'bpm': d['bpm'], 'temp': d['tc'], 'var': d['var'], 'n': d['n'], 'clock': line[:12]})
assert len(panels) == 12

def esc(s): return html.escape(str(s), quote=True)
def tag(text, kind=''): return f'<span class="tag {kind}">{text}</span>'
def photo(key, alt, caption, cls=''):
    return f'<figure class="photo {cls}"><button class="image-open" data-image="{key}" data-caption="{esc(caption)}" aria-label="Ampliar: {esc(alt)}"><img data-asset="{key}" alt="{esc(alt)}" width="1200" height="1600"><span class="expand-mark" aria-hidden="true">↗</span></button><figcaption>{caption}</figcaption></figure>'
def metric(value, label, sub='', cls=''):
    return f'<div class="metric {cls}"><strong>{value}</strong><span>{label}</span><small>{sub}</small></div>'
def step(num,title,text,cls=''):
    return f'<div class="step {cls}"><span class="step-num">{num}</span><h3>{title}</h3><p>{text}</p></div>'
def table(headers, rows, cls=''):
    return '<div class="table-wrap"><table class="'+cls+'"><thead><tr>'+''.join('<th scope="col">'+x+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(('<th scope="row">'+x+'</th>') if i==0 else '<td>'+x+'</td>' for i,x in enumerate(row))+'</tr>' for row in rows)+'</tbody></table></div>'

slides = []
PEOPLE = {'Alfredo': 'Alfredo San Juan', 'Leonardo': 'Leonardo Aguilera',
          'Matias': 'Matías Mcintire', 'Roberto': 'Roberto Villouta'}

def add(id, title, person, secs, chapter, body, source, cls='', lead='', criteria='', evidence=''):
    person = PEOPLE.get(person, person)
    body = body.replace('Leonardo <span>·</span> Matias <span>·</span> Roberto <span>·</span> Alfredo',
                        '<span>Alfredo San Juan</span><span>Leonardo Aguilera</span><span>Matías Mcintire</span><span>Roberto Villouta</span>')
    body = body.replace('Leonardo · Matias · Roberto · Alfredo',
                        'Alfredo San Juan · Leonardo Aguilera<br>Matías Mcintire · Roberto Villouta')
    body = body.replace('Matias opera el computador.', 'Matías Mcintire opera el computador.')
    body = body.replace('Leonardo explica y manipula el sensor.', 'Leonardo Aguilera explica y manipula el sensor.')
    if id == 'd04':
        body = body.replace('<p>MicroPython · USB · archivos JSON locales</p>',
                            '<p>El profesor no contaba con una pieza de alimentación para el ESP32. Se usó USB para alimentación y datos.</p>')
        evidence += ' El equipo aclaró el 30-11 que se eligió USB en lugar de Wi-Fi porque el profesor no contaba con una pieza de alimentación para el ESP32. No se especificó el tipo de pieza.'
    if id == 'd10':
        body = body.replace('Prioridad<br>de integración', 'Alimentación<br>y comunicación')
        body = body.replace('Verificar y guardar datos reales.', 'El profesor no contaba con una pieza de alimentación para el ESP32.')
        body = body.replace('Priorizar USB y aplicación local.', 'Usar USB para alimentar y comunicar el ESP32.')
        evidence = evidence.replace('No está documentado que una falla de Wi-Fi haya obligado a usar USB.',
                                    'Según aclaración del equipo del 30-11, se optó por USB porque el profesor no contaba con una pieza de alimentación para el ESP32; no se especificó el tipo de pieza.')
    slides.append(dict(id=id,title=title,person=person,secs=secs,chapter=chapter,body=body,source=source,cls=cls,lead=lead,criteria=criteria,evidence=evidence))

add('d01','Medidor de<br><em>Estrés IoT.</em>','Matias',25,'Presentación final',
    '<div class="cover-copy"><span class="overline">Del diseño simulado al prototipo físico</span><p class="cover-deck">Adquisición de pulso y temperatura.<br>Resultados reales. Objetivos por completar.</p><div class="team">Leonardo <span>·</span> Matias <span>·</span> Roberto <span>·</span> Alfredo</div><div class="cover-status">'+tag('Prototipo académico')+tag('ESP32 · MicroPython')+'</div><p class="small">TINF1121 · Programación Robótica<br>Profesor: Félix Rodrigo Vilches Acuña</p></div>'+photo('detalle','ESP32 conectado al Pulse Sensor sobre protoboard','Hardware real · montaje inicial del 16-11-2026','cover-photo')+'<div class="cover-bottom"><img data-asset="logo" class="institution" alt="TEC-UCT, Instituto Tecnológico, Universidad Católica de Temuco" width="1200" height="409"><span>Revisión de evidencias · 30 noviembre 2026<br>Prototipo experimental; no diagnostica estrés.</span></div>',
    'Fuente: montaje físico y bitácora del proyecto.', 'cover', criteria='C9',evidence='La foto muestra el montaje inicial, anterior a la reorganización del 28-11. No representa un producto de muñeca terminado.')

add('d02','¿Qué prometimos<br><em>resolver?</em>','Matias',40,'01 / El compromiso',
    '<div class="split wide-left"><div><p class="question">¿Cómo avisar a tiempo,<br>de forma continua y<br><em>sin depender de Internet?</em></p><div class="promise-line"><span>Medir</span><span>Decidir</span><span>Avisar</span><span>Supervisar</span></div></div><div>'+photo('pitch','Captura del pitch anterior con los compromisos de sensores, índice y alerta','Pitch anterior · propuesta inicial','landscape')+'<p class="aside-note">Dispositivo de muñeca, reposo personal y alerta local.</p></div></div>',
    'Fuente: pitch anterior, diapositivas 2–4 y 7–10.',criteria='C5 · C9',evidence='La imagen del pitch documenta la promesa, no el estado actual. El índice 0–100 %, las señales adicionales y la autonomía pertenecen al diseño simulado.')

add('d03','Dos sensores.<br><em>Una base física.</em>','Matias',45,'02 / El prototipo',
    '<div class="hardware-grid">'+photo('montaje','ESP32 y Pulse Sensor en el primer montaje','Montaje inicial · 16-11-2026')+'<div class="hardware-spec"><div class="spec"><span class="overline">Pulso · GPIO 34</span><h3>Pulse Sensor</h3><p>BPM con el dedo en reposo.<br>Señal óptica analógica.</p></div><div class="spec"><span class="overline">Temperatura · GPIO 27</span><h3>DS18B20</h3><p>Temperatura de contacto.<br>Pull-up de 2,2 kΩ.</p></div><div class="inline-status">'+tag('LED probados por separado','amber')+'<p>GPIO 18 / 19 / 21 · 330 Ω<br>Apagados en la aplicación vigente.</p></div></div>'+photo('temp','Sonda metálica DS18B20 utilizada en el proyecto','Sonda de contacto · no temperatura central')+'</div>',
    'Fuentes: documentación de montaje, temperatura y LED; registros del 28-11.',criteria='C1',evidence='La temperatura se comprobó funcionalmente, no frente a un termómetro de referencia. HW-103: sin conductancia válida. Las fotografías no muestran el montaje final con dos protoboards.')

add('d04','El recorrido que<br><em>sí comprobamos.</em>','Leonardo',55,'03 / Arquitectura final',
    '<div class="architecture"><div class="arch-node"><span>01 · ADQUISICIÓN</span><h3>Sensores</h3><p>Pulse Sensor<br>DS18B20</p></div><b class="connector">ADC<br>1-Wire →</b><div class="arch-node accent"><span>02 · VALIDACIÓN</span><h3>ESP32</h3><p>MicroPython<br>BPM y temperatura</p></div><b class="connector">USB<br>→</b><div class="arch-node"><span>03 · APLICACIÓN</span><h3>PC / Python</h3><p>Recepción y calidad<br>Perfiles y sesiones</p></div><b class="connector">HTTP<br>SSE →</b><div class="arch-node"><span>04 · PRESENTACIÓN</span><h3>Navegador</h3><p>Dashboard local<br>Gráficos e historial</p></div></div><div class="arch-bottom"><div><span class="overline">Antes / simulación</span><p>Arduino C++ · Wi-Fi · MQTT · Node-RED</p></div><div><span class="overline">Ahora / prototipo físico</span><p>MicroPython · USB · archivos JSON locales</p></div></div><div class="callout amber"><strong>Pendiente para la pauta</strong><span>MQTT → Mosquitto → Node-RED del servidor de la sala.</span></div>',
    'Fuente: documentacion/13-arquitectura; programa prueba_dashboard_vivo.py.',criteria='C3 · C4',evidence='El diagrama muestra la versión física actual. Los LED se ensayaron con un programa separado. No se dispone de evidencia de una integración MQTT física con el servidor de la sala.')

code = '''if rango < RANGO_MINIMO:
    reiniciar_latidos()
    return "Sin lectura válida (variación " + str(int(rango)) + ")", "", None

# BPM: resultado del cálculo validado
bpm = 60000 // mediana
return str(bpm) + " BPM", detalle, bpm'''
add('d05','Validar la señal<br><em>antes de interpretarla.</em>','Leonardo',65,'04 / Ciclo y código',
    '<div class="cycle">'+step('01','Sensar','Pulso cada 20 ms.<br>Temperatura cada 2 s.')+step('02','Decidir','Amplitud, intervalos,<br>regularidad y recencia.')+step('03','Actuar','LED ensayados aparte.<br>Integración pendiente.','pending')+step('04','Reportar','JSON VIVO cada 1 s.<br>BPM nuevo cada 5 s.')+'</div><div class="code-split"><div><span class="overline">Extractos reales · calcular_bpm()</span><pre><code>'+esc(code)+'</code></pre></div><div class="code-insight"><strong>null</strong><p>Si la lectura es inválida,<br>el BPM queda ausente.</p><span>Decisión de calidad de lectura.<br>La clasificación de estrés está pendiente.</span></div></div>',
    'Fuente: prueba_dashboard_vivo.py · extractos no consecutivos; controles intermedios omitidos.',criteria='C2',evidence='El fragmento procede de calcular_bpm. Entre el control de amplitud y el cálculo se comprueban nuevos intervalos, cantidad y regularidad. La actuación no está integrada en esta versión. La línea base óptica adaptativa no es la línea base personal de estrés.')

add('d06','Contacto. Pérdida.<br><em>Recuperación.</em>','Leonardo',140,'05 / Demostración',
    '<div class="demo-header">'+tag('Protocolo de demostración')+tag('Versión USB / local')+'<a class="action solid" href="http://127.0.0.1:8765/" target="_blank" rel="noopener">Abrir dashboard local <span aria-hidden="true">↗</span></a></div><div class="demo-steps">'+step('01','Contacto válido','Dedo preparado y quieto.<br>Observar BPM y temperatura.')+step('02','Retirar el dedo','Esperar la siguiente evaluación.<br>BPM ausente si es inválido.')+step('03','Recuperar','Reunir nuevos intervalos.<br>La recuperación puede tardar.')+'</div><div class="demo-bottom"><div class="big-duration">2:20 <span>tiempo previsto</span></div><p>Leonardo explica y manipula el sensor.<br>Matias opera el computador.</p><button class="action" data-go="a03">Ver registro físico de respaldo →</button></div><div class="callout"><strong>Señal ≠ comunicación</strong><span>Puede perderse el pulso y continuar la recepción de temperatura.</span></div>',
    'Demostración fuera de la presentación; no se muestran datos simulados como telemetría.',criteria='C1 · C2 · C3',evidence='Abrir el dashboard solo muestra la aplicación si está iniciada; la presentación no abre COM3 ni inicia el ESP32. Preparar la señal antes de esta lámina. Si falla: máximo 20 s de comprobación y pasar al registro de respaldo, identificado como histórico. No retirar el USB. MQTT y actuación integrada siguen pendientes.')

def bars():
    rows=[]
    for label,manual,measured in [('29',62,59.25),('30',58,54.67),('31',60,57.25)]:
        rows.append(f'<div class="bar-group"><span class="trial-label">Prueba {label}</span><div class="bar-line"><span class="series-name">Manual</span><div class="bar-track"><i class="bar manual" style="--value:{manual/70*100}%"></i></div><b>{manual}</b></div><div class="bar-line"><span class="series-name">Prototipo</span><div class="bar-track"><i class="bar sensor" style="--value:{measured/70*100}%"></i></div><b>{str(measured).replace(".",",")}</b></div></div>')
    return '<div class="chart-block"><div class="bars" role="img" aria-label="Comparación en BPM: prueba 29 manual 62, prototipo 59,25; prueba 30 manual 58, prototipo 54,67; prueba 31 manual 60, prototipo 57,25. Escala común desde cero hasta 70 BPM."><div class="chart-heading"><span>CONTEO MANUAL / PROTOTIPO</span><span>0–70 BPM</span></div>'+''.join(rows)+'</div><button class="action data-table-button" data-dialog="measureDialog">Ver tabla de mediciones</button></div>'
add('d07','Buen acuerdo.<br><em>Lecturas aún discontinuas.</em>','Roberto',60,'06 / Resultados medidos',
    '<div class="results-grid">'+bars()+'<div class="results-metrics">'+metric('−2,94','BPM de diferencia media','Tres tomas frente a conteo manual.')+metric('11 / 15','ventanas válidas','4 descartadas por calidad de señal.')+'</div></div><div class="evidence-strip"><div><strong>61 / 61</strong><span>líneas recibidas</span></div><div><strong>12 / 12</strong><span>paneles BPM válidos</span></div><div><strong>61 / 61</strong><span>coincidencias de pantalla</span></div><p>Otra prueba física:<br>dashboard en vivo · 29-11.</p></div><p class="boundary">Una persona · dedo en reposo · referencia manual · no validación clínica</p>',
    'Fuentes: informe pruebas 29–31 (25-11) y registro 2026-11-29_0113_dashboard_vivo.txt.',criteria='C1 · C5',evidence='Los resultados de exactitud corresponden al 25-11, no al ensayo del dashboard del 29-11. Diferencias −2,75 / −3,33 / −2,75 BPM. Criterio del proyecto: diferencia de hasta 5 BPM. Disponibilidad: 4/5, 3/5 y 4/5. No equivale a 95 % de precisión.',cls='results')

add('d08','Objetivos: sensores<br><em>y uso en muñeca.</em>','Roberto',40,'07 / Promesa y resultado',
    table(['Compromiso','Resultado físico','Evidencia / límite'],[
        ['Pulso real',tag('Comprobado en ensayo'),'Dedo en reposo · pruebas 29–31.'],
        ['Temperatura',tag('Función comprobada'),'Contacto de la sonda; no temperatura central.'],
        ['SpO₂ · GSR · HRV · movimiento',tag('No logrado en físico','amber'),'SpO₂ fuera del reemplazo; GSR sin lectura válida.<br>HRV y movimiento sin validación física.'],
        ['Muñeca y uso continuo',tag('Parcial','amber'),'Tres ensayos de muñeca: 0/12 cada uno.<br>Sesiones prolongadas de la app pendientes.']
    ])+'<div class="matrix-note"><span>Lo que podemos defender</span><strong>Pulso y temperatura en condiciones controladas.</strong></div>',
    'Fuentes: historial de pruebas, registros de muñeca del 28-11 y control con dedo 19:20.',criteria='C5',evidence='No generalizar los ensayos de una persona a uso diario. El control con dedo dio 12/12. La conductancia se ensayó con resistencias, sin electrodos sobre el cuerpo.')

add('d09','Objetivos: decisión,<br><em>alertas y supervisión.</em>','Roberto',40,'08 / Promesa y resultado',
    table(['Compromiso','Estado','Qué se comprobó'],[
        ['Reposo personal · índice · EMA',tag('Solo simulación','blue'),'La prueba inicial de la app verifica señal; no calibra estrés.'],
        ['LED + buzzer · histéresis 75/65',tag('Solo simulación del índice','blue'),'LED físicos probados aparte; sin alerta personal integrada.'],
        ['Autonomía ante caída de red',tag('Sin validar en físico','amber'),'La alerta local autónoma existe en la simulación.'],
        ['MQTT · Node-RED · estados · recalibrar',tag('Pendiente en físico','amber'),'USB local probado; servidor de sala y funciones remotas pendientes.']
    ])+'<div class="callout"><strong>Logro añadido</strong><span>Perfiles e historial local: implementados y probados principalmente en simulación.</span></div>',
    'Fuentes: Wokwi, documentación de alertas y aplicación de monitoreo.',criteria='C5',evidence='La simulación de octubre no equivale a validar el índice con señales humanas. La app tiene 44/44 comprobaciones de API informadas en simulación; la prueba inicial corregida y el monitoreo largo con hardware siguen pendientes.')

add('d10','Tres problemas.<br><em>Tres decisiones de alcance.</em>','Roberto',65,'09 / Qué cambió y por qué',
    '<div class="decision-grid"><article><span class="decision-n">01</span><h3>Disponibilidad<br>de componentes</h3><dl><dt>Problema</dt><dd>MAX30102 no llegó dentro del plazo.</dd><dt>Decisión</dt><dd>Usar Pulse Sensor.</dd><dt>Consecuencia</dt><dd>Pulso analógico real; SpO₂ fuera del alcance.</dd></dl></article><article><span class="decision-n">02</span><h3>Contacto<br>y calidad de señal</h3><dl><dt>Problema</dt><dd>Dobles conteos, ruido y señal débil.</dd><dt>Decisión</dt><dd>Umbral 400, filtros y latidos recientes.</dd><dt>Consecuencia</dt><dd>Mejora parcial; ventanas ausentes y transición pendiente.</dd></dl></article><article><span class="decision-n">03</span><h3>Prioridad<br>de integración</h3><dl><dt>Problema</dt><dd>Verificar y guardar datos reales.</dd><dt>Decisión</dt><dd>Priorizar USB y aplicación local.</dd><dt>Consecuencia</dt><dd>Trazabilidad local; MQTT quedó pendiente.</dd></dl></article></div><div class="timeline"><span>Octubre <b>Simulación</b></span><span>12–17 nov <b>Sensores reales</b></span><span>25–29 nov <b>Dashboard y aplicación</b></span></div>',
    'Fuentes: bitácora de conversación, historial de pulso y documentación de comunicación.',criteria='C6',evidence='La causa logística de MAX30102 se atribuye a la bitácora de conversación. No está documentado que una falla de Wi-Fi haya obligado a usar USB. El ruido regular aún puede pasar el filtro y P7 dejó un caso residual.')

add('d11','Automatizar aporta<br><em>registro y continuidad.</em>','Alfredo',60,'10 / Valoración de la solución',
    '<div class="alternatives"><article><span class="overline">Alternativa 01</span><h3>Conteo<br>manual</h3><p>Referencia puntual.<br>Pocos recursos.</p><div class="alt-limit">Sin serie ni historial automático.</div></article><article class="selected"><span class="overline">Resultado construido</span><h3>Adquisición<br>local</h3><p>Lecturas repetidas.<br>Calidad, eventos y registros.</p><div class="alt-limit">Condiciones controladas y PC por USB.</div></article><article><span class="overline">Integración pendiente</span><h3>Supervisión<br>por red</h3><p>Panel compartido.<br>Reporte a la sala.</p><div class="alt-limit">Requiere red, MQTT y Node-RED ensayados.</div></article></div><div class="statement">Resuelve parte de la medición y el registro.<br><em>La alerta cotidiana de estrés aún no está demostrada.</em></div>',
    'Valoración del equipo a partir de resultados y requisitos; no comparación clínica o comercial.',criteria='C7',evidence='Esta comparación evalúa alternativas ahora; no afirma que las tres hayan sido estudiadas en el pitch. La red permitiría supervisión compartida si se integra y valida.')

add('d12','Primero, calidad.<br><em>Después, interpretación.</em>','Alfredo',60,'11 / Aprendizajes',
    '<div class="learning-grid"><div><span class="overline">Técnica</span><h3>Un número necesita<br>una señal defendible.</h3><ul class="clean-list"><li>Validar antes de mostrar BPM.</li><li>Separar muestreo, cálculo y envío.</li><li>Guardar huecos sin inventar valores.</li></ul></div><div><span class="overline">Equipo</span><h3>Una función necesita<br>una prueba rastreable.</h3><ul class="clean-list"><li>Ensayar componentes y conservar versiones.</li><li>Coordinar conteos con cronómetro.</li><li>Revisar la pauta durante el desarrollo.</li></ul></div></div><div class="callout amber"><strong>La integración también se evalúa</strong><span>Un dashboard local útil no reemplaza el reporte MQTT exigido.</span></div>',
    'Fuentes: bitácoras, procedimiento de pruebas, errores y soluciones.',criteria='C8',evidence='Ejemplos concretos: temperatura sin bloqueo, mesa firme, P7 para latidos recientes, pitidos y ventana visual para coordinar conteo. La captura de ESTABILIZA EL DEDO del repositorio corresponde a simulación; disponible en el anexo de pruebas.')

add('d13','Continuar en<br><em>el orden correcto.</em>','Alfredo',40,'12 / Proyecciones priorizadas',
    '<div class="roadmap"><article><span class="priority">P0</span><div><span class="overline">Cerrar la entrega</span><h3>Ciclo integrado y supervisión</h3><p>Salida física + MQTT + Node-RED de la sala.</p><small>Cierre: ensayo de contacto, pérdida y recuperación registrado.</small></div></article><article><span class="priority">P1</span><div><span class="overline">Ganar fiabilidad</span><h3>Señal y monitoreo prolongado</h3><p>Prueba inicial corregida, recuperación y falsos positivos.</p><small>Cierre: sesión física larga y revisión de datos ausentes.</small></div></article><article><span class="priority">P2</span><div><span class="overline">Retomar el objetivo original</span><h3>Línea base y alertas personales</h3><p>Después: muñeca, conductancia y autonomía.</p><small>Cierre: criterios definidos y cada función validada por separado.</small></div></article></div>',
    'Fuente: limitaciones y pendientes del proyecto; pauta final del curso.',criteria='C8',evidence='No se asignan fechas ni se promete validez clínica. La conductancia requiere primero diagnóstico de GPIO 33 y evaluación eléctrica antes de uso sobre piel. La recuperación tras reinicio y main.py definitivo también siguen pendientes.')

add('d14','Una base construida.<br><em>Un alcance claro.</em>','Alfredo',25,'13 / Conclusión',
    '<div class="closing"><p class="closing-result">Pulso y temperatura con ESP32,<br>respaldados por pruebas.</p><p class="closing-limit">El objetivo de estrés y el uso en muñeca<br>siguen incompletos.</p><div class="closing-rule"></div><p class="closing-next">El siguiente avance: integrar el ciclo<br>y mejorar su repetibilidad.</p><div class="closing-team"><span>Leonardo · Matias · Roberto · Alfredo</span><strong>Preguntas <span aria-hidden="true">↗</span></strong><button class="action" data-dialog="indexDialog">Abrir anexos y evidencias</button></div></div>',
    'Medidor de Estrés IoT · TINF1121 · proyecto académico experimental.',cls='conclusion',criteria='C5 · C9',evidence='La conclusión distingue el prototipo medido de los objetivos originales. Reservar 5 minutos para preguntas y abrir los anexos según la consulta.')

# Appendices are outside the timed 14-slide main sequence.
add('a01','Lo simulado y<br><em>lo construido.</em>','Equipo',0,'Anexo 01 / Pitch y simulación',
    '<div class="appendix-images">'+photo('wokwi','Circuito de Wokwi con entradas simuladas','Simulación de octubre · no cableado físico actual','landscape')+photo('histeresis','Curva calculada de histéresis del índice simulado','Curva calculada · no medición fisiológica','landscape')+'</div><p class="boundary">Calibración personal, índice, EMA e histéresis 75/65: solo simulación.</p>',
    'Fuentes: wokwi/README.md, stress_logic.h y figuras originales.',evidence='Pesos de diseño: GSR 35 %, HR 25 %, HRV 25 %, temperatura 15 %. Las pruebas automáticas originales citadas no están en el repositorio. El flujo Node-RED fue reconstruido.')

add('a02','Pines, filtros<br><em>y programas vigentes.</em>','Equipo',0,'Anexo 02 / Hardware y código',
    '<div class="split">'+table(['Componente','Conexión actual'],[['Pulse Sensor','GPIO 34 · ADC1 · 3V3 / GND'],['DS18B20','GPIO 27 · 2,2 kΩ entre DATA y 3V3'],['LED verde / amarillo / rojo','GPIO 18 / 19 / 21 · 330 Ω cada uno'],['GPIO 33 / HW-103','ADC saturado · diagnóstico pendiente']])+'<div class="filter-list"><div><b>400 / 1500</b><span>Umbral de latido / amplitud mínima</span></div><div><b>±25 %</b><span>Regularidad; como máximo un irregular</span></div><div><b>4 intervalos / 3 nuevos</b><span>Cantidad mínima / corrección P7</span></div><div><b>P8 experimental</b><span>Mediana alternativa no adoptada</span></div></div></div><div class="callout amber"><strong>main.py es una prueba de arranque</strong><span>La app ejecuta prueba_dashboard_vivo.py desde el PC; los LED quedan en 000.</span></div>',
    'Fuentes: firmware en esp32-micropython/pruebas; documentación de arquitectura.',evidence='No ejecutar prueba_leds.py antiguo: ocupa GPIO 27, usado por temperatura. La aplicación usa puente_serial_vivo.py. La regla demostrativa de LED por rangos de BPM está en otro programa, no integra la app.')

add('a03','Un registro físico,<br><em>panel por panel.</em>','Equipo',0,'Anexo 03 / Evidencia registrada',
    '<div class="record-top">'+tag('Registro físico · 29-11-2026')+tag('Datos históricos · no en vivo','blue')+'</div><div class="record-layout"><div><div id="recordChart" class="record-chart"></div><div class="record-controls"><button class="action" id="recPrev" aria-label="Panel anterior">←</button><span id="recPosition">Panel 1 / 12</span><button class="action" id="recNext" aria-label="Panel siguiente">→</button></div></div><div id="recordDetail" class="record-detail" aria-live="polite" aria-atomic="true"></div></div><div class="record-links"><button class="action" data-image="estabiliza" data-caption="Simulación en PC del 29-11: prueba abreviada de 20 s. No es una medición física.">Captura de tolerancia · simulación ↗</button><button class="action" data-image="resultado" data-caption="Simulación en PC: resultado insuficiente de 2/4 paneles. No es una prueba física ni el protocolo de 60 s.">Resultado de tolerancia · simulación ↗</button><button class="action" data-go="d07">Volver a resultados</button></div>',
    'Fuente incrustada: 2026-11-29_0113_dashboard_vivo.txt · 12 paneles originales.',evidence='Valores extraídos automáticamente de líneas VIVO con pn=1 del registro físico. Seleccionar un panel muestra su BPM, temperatura, variación y secuencia originales. Este visor no conecta con hardware ni genera datos nuevos. Tolerancia simulada: 6 escenarios; captura visual abreviada 2/4.')

add('a04','Reporte requerido.<br><em>Integración pendiente.</em>','Equipo',0,'Anexo 04 / MQTT y Node-RED',
    '<div class="target-flow">'+step('01','ESP32','Lecturas validadas<br>MicroPython')+'<span aria-hidden="true">→</span>'+step('02','Mosquitto','Broker del curso<br>Publicación MQTT')+'<span aria-hidden="true">→</span>'+step('03','Node-RED','Servidor de la sala<br>Dashboard del grupo')+'</div><div class="callout amber"><strong>Arquitectura objetivo; no evidencia de implementación</strong><span>La versión física documentada utiliza USB y un dashboard local.</span></div><div class="split report-info"><p><b>Para cerrar el requisito</b><br>Ensayar adquisición, decisión, salida física y reporte de la misma ejecución.</p><p><b>Qué debe conservarse</b><br>Calidad, secuencia, antigüedad y datos ausentes. Sin índice o sensores ficticios.</p></div>',
    'Fuente: pauta oficial, diapositivas 4–5 y criterios 1–3.',evidence='node-red/flows.json apunta a HiveMQ y fue reconstruido para la simulación. No demuestra conexión del prototipo físico al servidor de la sala. La alternativa con PC intermediario requiere comprobar su aceptación y mostrarlo en el diagrama.')

add('a05','Fuentes y<br><em>trazabilidad.</em>','Equipo',0,'Anexo 05 / Referencias',
    '<div class="sources-grid"><div><span class="overline">Criterios y narrativa</span><ul><li>Presentacion_Rubrica_Final_TINF1121.pptx</li><li>PLAN_PRESENTACION_FINAL.md</li><li>GUION_PRESENTACION_CUATRO_PERSONAS.md</li><li>Bitácoras del proyecto, 29 y 30-11</li></ul><span class="overline">Código de la versión física</span><ul><li>esp32-micropython/pruebas/prueba_dashboard_vivo.py</li><li>dashboard/puente_serial_vivo.py</li><li>dashboard/app_monitoreo.py</li></ul></div><div><span class="overline">Pruebas y evidencia</span><ul><li>documentacion/11-pruebas-y-resultados/</li><li>Informe comparativo de pruebas 29–31</li><li>2026-11-29_0113_dashboard_vivo.txt</li><li>2026-11-28_1929_integracion_sensores_leds_2.txt</li><li>2026-11-29_1345_tolerancia_movimiento_simulacion.txt</li></ul><p class="small">Fotografías y capturas del repositorio. Datos publicados anonimizados. No se incorporan perfiles de participantes.</p></div></div><p class="boundary">Estado documentado hasta el 29-11 · elaboración de la presentación: 30-11-2026.</p>',
    'Repositorio revisado: 3bf308b. Fuentes resumidas disponibles en las notas de cada diapositiva.',evidence='Los commits se publicaron juntos el 29-11; las fechas de trabajo se reconstruyen con documentos y registros. Las pruebas anteriores al 25-11 no tienen archivos de salida originales. Parte del código y documentación tuvo apoyo de IA; la evidencia física corresponde a los ensayos del equipo.')

for slide in slides:
    slide['notes'] = notes.get(slide['id'], {'speech': [], 'actions': ['Anexo para preguntas. Consultar evidencia y explicar el alcance de los resultados.']})

sections=[]
for i,s in enumerate(slides):
    sections.append(f'''<section id="{s['id']}" class="slide {s['cls']}" aria-labelledby="heading-{s['id']}" {'hidden' if i else ''}>
<header class="slide-header"><span class="overline">{s['chapter']}</span></header>
<h{'1' if i==0 else '2'} id="heading-{s['id']}" tabindex="-1">{s['title']}</h{'1' if i==0 else '2'}>
<div class="slide-content">{s['body']}</div></section>''')

template=(HERE/'plantilla.html').read_text(encoding='utf-8')
data=json.dumps({'slides':[{k:v for k,v in s.items() if k!='body'} for s in slides],'assets':assets,'panels':panels},ensure_ascii=False).replace('</','<\\/')
result=template.replace('<!-- SECTIONS -->','\n'.join(sections)).replace('/* PRESENTATION_DATA */',data)
target=PITCH/'presentacion.html'
target.write_text(result,encoding='utf-8')
print(f'Created {target.name}: {len(slides)} slides, {len(panels)} original panels, {target.stat().st_size:,} bytes')
