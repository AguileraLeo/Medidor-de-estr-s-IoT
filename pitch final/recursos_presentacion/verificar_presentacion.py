"""Chrome DevTools checks using Python standard library; no packages or hardware."""
from pathlib import Path
import base64, hashlib, json, os, socket, struct, subprocess, tempfile, time
import urllib.request, urllib.parse

BASE=Path(__file__).resolve().parent.parent
OUT=BASE/'recursos_presentacion/verificacion'
OUT.mkdir(exist_ok=True)

class CDP:
    def __init__(self,url):
        u=urllib.parse.urlparse(url);self.sock=socket.create_connection((u.hostname,u.port),timeout=25)
        key=base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall((f'GET {u.path} HTTP/1.1\r\nHost: {u.netloc}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n').encode())
        r=b''
        while b'\r\n\r\n' not in r:r+=self.sock.recv(4096)
        h,self.buffer=r.split(b'\r\n\r\n',1)
        assert h.startswith(b'HTTP/1.1 101 '),h
        assert base64.b64encode(hashlib.sha1((key+'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode()).digest()) in h
        self.id=0;self.events=[]
    def read(self,n):
        while len(self.buffer)<n:
            p=self.sock.recv(max(65536,n-len(self.buffer)))
            if not p:raise ConnectionError('WebSocket closed')
            self.buffer+=p
        p,self.buffer=self.buffer[:n],self.buffer[n:];return p
    def send(self,p,op=1):
        if isinstance(p,str):p=p.encode()
        n=len(p);m=os.urandom(4)
        h=bytes([128|op,128|n]) if n<126 else (bytes([128|op,254])+struct.pack('!H',n) if n<65536 else bytes([128|op,255])+struct.pack('!Q',n))
        self.sock.sendall(h+m+bytes(c^m[i%4] for i,c in enumerate(p)))
    def recv(self):
        result=b''
        while True:
            a,b=self.read(2);op=a&15;n=b&127
            if n==126:n=struct.unpack('!H',self.read(2))[0]
            elif n==127:n=struct.unpack('!Q',self.read(8))[0]
            m=self.read(4) if b&128 else None;p=self.read(n)
            if m:p=bytes(c^m[i%4] for i,c in enumerate(p))
            if op==9:self.send(p,10);continue
            if op==8:raise ConnectionError('WebSocket closed')
            result+=p
            if a&128:return json.loads(result.decode())
    def call(self,method,params=None):
        self.id+=1;rid=self.id;self.send(json.dumps({'id':rid,'method':method,'params':params or {}}))
        while True:
            r=self.recv()
            if r.get('id')==rid:
                if 'error' in r:raise RuntimeError(r['error'])
                return r.get('result',{})
            self.events.append(r)
    def evaluate(self,exp):
        r=self.call('Runtime.evaluate',{'expression':exp,'returnByValue':True,'awaitPromise':True})
        if 'exceptionDetails' in r:raise RuntimeError(r['exceptionDetails'])
        return r['result'].get('value')
    def key(self,k):
        keys={'ArrowRight':39,'ArrowLeft':37,'Escape':27,'End':35,'Home':36,'Tab':9,'Enter':13,' ':32}
        p={'key':k,'windowsVirtualKeyCode':keys.get(k,ord(k.upper()) if len(k)==1 else 0)}
        for t in ['keyDown','keyUp']:self.call('Input.dispatchKeyEvent',{'type':t,**p})
    def screenshot(self,name):
        r=self.call('Page.captureScreenshot',{'format':'png','captureBeyondViewport':False})
        (OUT/name).write_bytes(base64.b64decode(r['data']))

checks=[]
def check(name,ok,detail=None):
    checks.append({'name':name,'ok':bool(ok),'detail':detail});print(('OK ' if ok else 'FAIL ')+name,flush=True)

with tempfile.TemporaryDirectory(prefix='medidor_presentacion_cdp_') as profile:
    proc=subprocess.Popen([r'C:\Program Files\Google\Chrome\Application\chrome.exe','--headless','--disable-gpu','--no-first-run','--no-default-browser-check','--remote-debugging-port=0','--remote-debugging-address=127.0.0.1',f'--user-data-dir={profile}','about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        p=Path(profile)/'DevToolsActivePort'
        for _ in range(100):
            if p.exists():break
            time.sleep(.1)
        port=int(p.read_text().splitlines()[0])
        req=urllib.request.Request(f'http://127.0.0.1:{port}/json/new',method='PUT')
        c=CDP(json.load(urllib.request.urlopen(req))['webSocketDebuggerUrl'])
        for m in ['Page.enable','Runtime.enable','Network.enable']:c.call(m)
        c.call('Network.setBlockedURLs',{'urls':['http://*','https://*']})
        def viewport(w,h):
            c.call('Emulation.setDeviceMetricsOverride',{'width':w,'height':h,'deviceScaleFactor':1,'mobile':False})
        viewport(1920,1080);c.call('Page.navigate',{'url':(BASE/'presentacion.html').as_uri()})
        for _ in range(80):
            try:
                if c.evaluate('typeof DATA!=="undefined" && document.querySelectorAll(".slide").length===19'):break
            except RuntimeError:pass
            time.sleep(.1)
        c.evaluate('Promise.all(Array.from(document.images).map(i=>i.decode().catch(()=>{})))')
        c.call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'reduce'}]})
        check('19 slides and 14 populated scripts',c.evaluate('slides.length===19 && DATA.slides.slice(0,14).every(s=>s.notes.speech.length>1)'))
        check('Full team names on cover',c.evaluate('["Alfredo San Juan","Leonardo Aguilera","Matías Mcintire","Roberto Villouta"].every(n=>document.querySelector(".team").textContent.includes(n))'))
        check('Slide footers and criterion badges removed',c.evaluate('document.querySelectorAll(".slide-footer,.rubric,#speaker").length===0'))
        check('USB decision explains missing power component',c.evaluate('["d04","d10"].every(id=>document.getElementById(id).textContent.includes("profesor no contaba con una pieza de alimentación para el ESP32"))'))
        check('Images embedded and decoded',c.evaluate('Array.from(document.querySelectorAll("img[data-asset]")).every(i=>i.src.startsWith("data:")&&i.naturalWidth>0)'))
        check('Chart has accessible table',c.evaluate('document.querySelector("#measureDialog table").rows.length===4'));check('Script duration 760 seconds',c.evaluate('DATA.slides.reduce((n,s)=>n+s.secs,0)===760'))
        issues=[]
        for i in range(19):
            c.evaluate(f'go({i},{{focus:false}})')
            r=c.evaluate('''(()=>{const s=slides[current],c=s.querySelector('.slide-content'),r=s.getBoundingClientRect(),limit=r.bottom-parseFloat(getComputedStyle(s).paddingBottom)*r.height/s.offsetHeight;return {id:s.id,overflow:s.scrollHeight>s.clientHeight+2,contentOverflow:c.scrollHeight>c.clientHeight+3,overlap:[...c.children].some(e=>e.getBoundingClientRect().bottom>limit+2),wide:s.scrollWidth>s.clientWidth+2}})()''')
            if any(r[k] for k in ['overflow','contentOverflow','overlap','wide']):issues.append(r)
            c.screenshot(c.evaluate('slides[current].id')+'.png')
        check('Desktop no clipped content',not issues,issues)
        c.evaluate('go(0,{focus:false})');c.key('ArrowRight');check('Arrow and hash navigation',c.evaluate('current===1&&location.hash==="#d02"'))
        c.key('End');check('End reaches D14',c.evaluate('current===13'))
        c.key('Home');c.key('n');check('Script opens with presenter text',c.evaluate('$("notesDialog").open&&$("noteBody").textContent.includes("Buenos días")'))
        c.key('ArrowRight');check('Notes follow navigation',c.evaluate('current===1&&$("notesTitle").textContent.includes("D02")'))
        c.key('Escape');check('Escape closes dialog',c.evaluate('!$("notesDialog").open'))
        c.key('i');check('Index has all sections',c.evaluate('$("indexDialog").open&&$("slideIndex").children.length===19'))
        c.evaluate('document.querySelectorAll(".index-item")[16].click()');check('Index reaches historical record',c.evaluate('current===16&&!$("indexDialog").open'))
        c.evaluate('$("recNext").click()');check('Historical values selectable',c.evaluate('record===1&&$("recordDetail").textContent.includes("68")'))
        c.evaluate('document.querySelectorAll("[data-record]")[1].focus()');c.key('ArrowRight');check('Chart keyboard navigation',c.evaluate('record===2&&document.activeElement.dataset.record==="2"'))
        c.evaluate('document.querySelector("[data-image=estabiliza]").click()');check('Zoom labels simulation',c.evaluate('$("imageDialog").open&&$("imageCaption").textContent.includes("Simulación")'))
        c.key('Escape');c.evaluate('go(0)');c.key('t');time.sleep(1.2);c.key('t');check('Clock starts and pauses',c.evaluate('elapsed>=1&&!clockRunning'),c.evaluate('({elapsed,clockRunning,active:document.activeElement.tagName})'))
        c.key('r');check('Clock resets without navigation',c.evaluate('elapsed===0&&current===0'))
        c.key('p');check('Presentation mode makes controls inert',c.evaluate('document.querySelector(".toolbar").inert'))
        c.key('Escape');check('Escape restores controls',c.evaluate('!document.querySelector(".toolbar").inert'))
        check('Reduced motion disables animation',c.evaluate('getComputedStyle(slides[current]).animationName==="none"'))
        for w,h,name in [(375,812,'mobile'),(844,390,'landscape'),(768,1024,'tablet')]:
            viewport(w,h);c.evaluate('size()');problems=[]
            for i in range(19):
                c.evaluate(f'go({i},{{focus:false}})')
                if c.evaluate('document.documentElement.scrollWidth>innerWidth+2'):problems.append(i+1)
            check(name+' no horizontal overflow',not problems,problems)
            c.evaluate('go(6,{focus:false})');c.screenshot(name+'_d07.png')
        viewport(1920,1080);c.evaluate('go(0,{focus:false});size()')
        pdf=c.call('Page.printToPDF',{'printBackground':True,'preferCSSPageSize':True,'displayHeaderFooter':False})
        (BASE/'presentacion_respaldo.pdf').write_bytes(base64.b64decode(pdf['data']))
        errors=[e for e in c.events if e.get('method')=='Runtime.exceptionThrown']
        requests=[e['params']['request']['url'] for e in c.events if e.get('method')=='Network.requestWillBeSent' and e['params']['request']['url'].startswith(('http://','https://'))]
        check('No runtime exceptions',not errors,errors);check('No external requests',not requests,requests)
        (OUT/'resultado.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf-8')
        failed=[x['name'] for x in checks if not x['ok']];print('FAILED: '+json.dumps(failed),flush=True)
        if failed:raise SystemExit(1)
    finally:
        proc.terminate()
        try:proc.wait(timeout=8)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()
