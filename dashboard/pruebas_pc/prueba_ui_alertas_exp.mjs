// prueba_ui_alertas_exp.mjs - Prueba de la INTERFAZ experimental (app_monitoreo_alertas_exp.html) en Chrome sin
// ventana, por CDP, con la aplicación en MODO SIMULACIÓN (sin ESP32 ni COM3).
// Comprueba: cuenta regresiva de 5 s con LED apagados, cronómetro continuo, sonidos (se registran los tonos),
// estado del ESP32 en pantalla, finalización con confirmación de LED apagados y ausencia de errores de consola.
// Uso: node prueba_ui_alertas_exp.mjs CARPETA_TEMPORAL CARPETA_CAPTURAS
import { spawn } from "node:child_process";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const AQUI = path.dirname(fileURLToPath(import.meta.url));
const [datos, capturas] = process.argv.slice(2);
const PY = process.env.PYTHON || "python";   // Python 3.13 con pyserial
const CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe";
const HTTP = 8795, CDP = 9333, URL_APP = `http://127.0.0.1:${HTTP}/`;
const espera = (ms) => new Promise((r) => setTimeout(r, ms));
const res = [];
const ok = (n, c, x = "") => { res.push(!!c); console.log((c ? "  OK    " : "  FALLO ") + n + (x !== "" ? "  | " + x : "")); };
const api = async (r, cuerpo) => {
  const o = cuerpo ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cuerpo) } : {};
  return (await fetch(URL_APP.slice(0, -1) + r, o)).json();
};
async function hasta(f, ms, paso = 300) { const fin = Date.now() + ms; while (Date.now() < fin) { const v = await f(); if (v) return v; await espera(paso); } return null; }

const app = spawn(PY, [path.join(AQUI, "..", "app_monitoreo_alertas_exp.py"), "--simulacion", "--datos", datos,
  "--duracion-prueba", "20", "--http", String(HTTP), "--no-navegador"], { stdio: "ignore" });
let chrome = null;
try {
  await hasta(async () => { try { return (await api("/api/estado")).ultimo; } catch { return null; } }, 20000);
  const pid = (await api("/api/participantes", { nombre: "ui alertas" })).participante.id;
  await hasta(async () => (await api("/api/estado")).senal.listo_prueba, 40000);
  await api("/api/prueba/iniciar", { participante_id: pid });
  const p = await hasta(async () => { const x = (await api("/api/prueba")).prueba; return x && x.terminada ? x : null; }, 60000);
  ok("prueba inicial apta (por API, previa a la interfaz)", p && p.resultado.apto);

  chrome = spawn(CHROME, ["--headless=new", `--remote-debugging-port=${CDP}`, `--user-data-dir=${mkdtempSync(path.join(tmpdir(), "cdp-"))}`,
    "--window-size=1280,900", "--autoplay-policy=no-user-gesture-required", "about:blank"], { stdio: "ignore" });
  const destino = await hasta(async () => { try { return (await (await fetch(`http://127.0.0.1:${CDP}/json/list`)).json()).find((t) => t.type === "page"); } catch { return null; } }, 15000);
  const ws = new WebSocket(destino.webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener("open", r));
  let id = 0; const pend = new Map(); const errores = [];
  ws.addEventListener("message", (m) => {
    const d = JSON.parse(m.data);
    if (d.id && pend.has(d.id)) { pend.get(d.id)(d.result); pend.delete(d.id); }
    if (d.method === "Runtime.exceptionThrown") errores.push(d.params.exceptionDetails.text + " " + ((d.params.exceptionDetails.exception || {}).description || "").slice(0, 300));
    if (d.method === "Runtime.consoleAPICalled" && d.params.type === "error") errores.push(JSON.stringify(d.params.args));
  });
  const cdp = (method, params = {}) => new Promise((r) => { id += 1; pend.set(id, r); ws.send(JSON.stringify({ id, method, params })); });
  const ev = async (expr) => (await cdp("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true })).result.value;
  const foto = async (nombre) => { const r = await cdp("Page.captureScreenshot", { format: "png" }); writeFileSync(path.join(capturas, nombre), Buffer.from(r.data, "base64")); };
  await cdp("Runtime.enable"); await cdp("Page.enable");
  // Registra cada tono (frecuencia, duración) sin depender de un parlante
  await cdp("Page.addScriptToEvaluateOnNewDocument", { source: `
    window.__tonos = [];
    window.AudioContext = class { constructor() { this.currentTime = 0; this.destination = {}; }
      createGain() { return { gain: { value: 0 }, connect() {} }; }
      createOscillator() { const o = { frequency: { value: 0 }, connect() {}, start() { window.__tonos.push([o.frequency.value, Date.now()]); }, stop() {} }; return o; } };` });
  await cdp("Page.navigate", { url: URL_APP });
  await hasta(() => ev(`!!document.querySelector("#lista-part .part button")`), 10000);
  await ev(`[...document.querySelectorAll("#lista-part .part")].find(f => f.textContent.includes("ui alertas")).querySelector("button").click()`);
  await hasta(() => ev(`!document.getElementById("btn-perfil-monitoreo").hidden && !document.getElementById("btn-perfil-monitoreo").disabled`), 15000);
  await ev(`window.__tonos = []; document.getElementById("btn-perfil-monitoreo").click()`);
  await espera(1300);
  const prep = await ev(`({ visible: !document.getElementById("fase-capa").hidden, titulo: document.getElementById("fase-capa-titulo").textContent,
                           numero: document.getElementById("fase-capa-numero").textContent })`);
  const durantePrep = (await api("/api/estado")).ultimo;
  ok("PREPARACIÓN: capa visible con cuenta regresiva", prep.visible && prep.titulo === "PREPÁRATE" && ["4", "3"].includes(prep.numero), JSON.stringify(prep));
  ok("PREPARACIÓN: el ESP32 sigue en ESPERA y los 4 LED apagados (los LED no señalan la cuenta)", durantePrep.md === "ESPERA" && durantePrep.leds + durantePrep.lb === "0000");
  ok("PREPARACIÓN: aún no hay sesión", (await api("/api/sesion")).sesion === null);
  await foto("ui_1_preparacion.png");
  await hasta(() => ev(`document.getElementById("fase-capa").hidden`), 8000);
  const tonosPrep = await ev(`window.__tonos.map(t => t[0])`);
  ok("SONIDOS: 5 pitidos de cuenta (600 Hz) y uno largo de inicio (990 Hz)", tonosPrep.filter((f) => f === 600).length === 5 && tonosPrep.includes(990), JSON.stringify(tonosPrep));
  ok("EJECUCIÓN: sesión iniciada al terminar la cuenta", (await api("/api/sesion")).sesion !== null, await ev(`document.getElementById("fase-capa").hidden ? "" : document.getElementById("fase-capa-titulo").textContent + ": " + document.getElementById("fase-capa-texto").textContent`));
  const d1 = await hasta(async () => { const u = (await api("/api/estado")).ultimo; return u.md === "MONITOREO" && u.es === "NORMAL" ? u : null; }, 20000);
  ok("EJECUCIÓN: ESP32 en MONITOREO con LED verde", d1 && d1.leds + d1.lb === "1000");
  const c1 = await ev(`document.getElementById("fase-crono").textContent`); await espera(3000);
  const c2 = await ev(`document.getElementById("fase-crono").textContent`);
  const barra = await ev(`({ nombre: document.getElementById("fase-nombre").textContent, esp: document.getElementById("fase-esp").textContent,
                            hb: document.getElementById("fase-hb").textContent, pos: getComputedStyle(document.getElementById("fase-barra")).position })`);
  ok("EJECUCIÓN: cronómetro visible que avanza", c1 !== c2 && /^\d\d:\d\d$/.test(c2), `${c1} -> ${c2}`);
  ok("EJECUCIÓN: barra fija con fase, estado del ESP32 y heartbeat", barra.pos === "sticky" && barra.nombre.startsWith("EN EJECUCIÓN") && barra.esp.includes("NORMAL") && barra.hb.includes("hace"), JSON.stringify(barra));
  ok("EJECUCIÓN: tarjeta del ESP32 con la luz verde encendida", await ev(`document.getElementById("esp-verde").classList.contains("on") && !document.getElementById("esp-blanca").classList.contains("on")`));
  await foto("ui_2_ejecucion.png");
  await ev(`window.__tonos = []`);
  await api("/api/simulacion", { escenario: "sin_dedo" });
  await hasta(async () => (await api("/api/estado")).ultimo.es === "SIN_SEÑAL", 20000);
  await espera(1500);
  const tonosSin = await ev(`window.__tonos.map(t => t[0])`);
  ok("SONIDOS: cambio a SIN_SEÑAL con tono grave (330 Hz)", tonosSin.includes(330), JSON.stringify(tonosSin));
  ok("EJECUCIÓN: luz blanca en pantalla con SIN_SEÑAL", await ev(`document.getElementById("esp-blanca").classList.contains("on") && document.getElementById("fase-barra").classList.contains("sin-senal")`));
  await foto("ui_3_sin_senal.png");
  await api("/api/simulacion", { escenario: "dedo" });
  await ev(`window.__tonos = []; document.getElementById("btn-finalizar").click()`);
  const fin = await hasta(() => ev(`!document.getElementById("fase-capa").hidden && document.getElementById("fase-capa-titulo").textContent === "MONITOREO FINALIZADO" ? document.getElementById("fase-capa-texto").textContent : null`), 8000);
  ok("FINALIZACIÓN: capa 'MONITOREO FINALIZADO' con duración", fin && /Duración \d\d:\d\d/.test(fin), fin);
  ok("SONIDOS: tono largo de finalización (440 Hz)", (await ev(`window.__tonos.map(t => t[0])`)).includes(440));
  const conf = await hasta(() => ev(`document.getElementById("fase-capa-texto").textContent.includes("confirmó") ? document.getElementById("fase-capa-texto").textContent : null`), 6000);
  ok("FINALIZACIÓN: la pantalla confirma lo que informa el ESP32 (ESPERA, LED 0000)", conf && conf.includes("0000"), conf);
  await foto("ui_4_finalizado.png");
  ok("sin errores de JavaScript en la consola", errores.length === 0, JSON.stringify(errores));
  ws.close();
} finally {
  try { await api("/api/apagar", {}); } catch { /* nada */ }
  if (chrome) chrome.kill();
  await espera(1500); app.kill();
}
console.log(`RESULTADO: ${res.filter(Boolean).length}/${res.length} comprobaciones OK`);
process.exit(res.every(Boolean) ? 0 : 1);
