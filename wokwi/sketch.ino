/*
 * ==========================================================================
 *  MEDIDOR DE ESTRÉS IoT CON MQTT — ESP32 (simulación Wokwi)
 * ==========================================================================
 *  Arquitectura (Informe §1.2):
 *    Percepción  : MAX30102* (HR, SpO₂, HRV), GSR*, DS18B20, MPU6050
 *    Control     : ESP32 — calibración, índice de estrés, histéresis 75/65 %
 *    Comunicación: Wi-Fi + MQTT (JSON)
 *    Aplicación  : Node-RED (flows.json, fuera de Wokwi)
 *
 *  (*) No existen en Wokwi → se simulan con potenciómetros
 *      (ver simulated_sensors.h). DS18B20 y MPU6050 SÍ son modelos de Wokwi.
 *
 *  Diseño de tiempo real:
 *    - Núcleo 1 (loop): lazo de control LOCAL. Lee sensores, calcula el índice,
 *      gestiona estados, LED y buzzer. NUNCA espera a la red.
 *    - Núcleo 0 (tarea "net"): Wi-Fi + MQTT con reconexión automática.
 *      Si la red cae, el lazo local sigue funcionando (Informe §2.1).
 *
 *  AVISO: índice de estrés EXPERIMENTAL / ORIENTATIVO. No es diagnóstico médico.
 * ==========================================================================
 */
#include <WiFi.h>
#include <PubSubClient.h>
#include <Wire.h>
#include <OneWire.h>
#include <DallasTemperature.h>

#include "stress_logic.h"
#include "simulated_sensors.h"

// ----------------------------- CONFIGURACIÓN ------------------------------
#define WIFI_SSID      "Wokwi-GUEST"        // red abierta de Wokwi
#define WIFI_PASS      ""
#define WIFI_CHANNEL   6                     // acelera la conexión en Wokwi

#define MQTT_HOST      "broker.hivemq.com"  // alternativa: "test.mosquitto.org"
#define MQTT_PORT      1883
#define DEVICE_ID      "esp32-01"
// ¡Cambie TOPIC_BASE por algo único! El broker es público y compartido.
#define TOPIC_BASE     "medidor-estres-iot/" DEVICE_ID
#define TOPIC_DATOS    TOPIC_BASE "/datos"    // JSON cada 1 s
#define TOPIC_ESTADO   TOPIC_BASE "/estado"   // "online"/"offline" (retenido + LWT)
#define TOPIC_ALERTA   TOPIC_BASE "/alerta"   // evento al cambiar de estado
#define TOPIC_CMD      TOPIC_BASE "/cmd"      // comando "recalibrar" desde Node-RED

const uint32_t SAMPLE_PERIOD_MS    = 1000;  // 1 muestra por segundo
const uint16_t CALIBRATION_SAMPLES = 20;    // 20 muestras válidas (~35-40 s en total con la
                                            // estabilización). El informe sugiere "minutos";
                                            // se acorta para la demostración.

// ------------------------------- PINES ------------------------------------
const int PIN_POT_HR    = 34;  // MAX30102 simulado: frecuencia cardíaca
const int PIN_POT_SPO2  = 35;  // MAX30102 simulado: SpO₂
const int PIN_POT_GSR   = 32;  // Sensor GSR simulado: conductancia
const int PIN_DS18B20   = 4;   // 1-Wire temperatura
const int PIN_SDA       = 21;  // MPU6050
const int PIN_SCL       = 22;
const int PIN_LED_RED   = 25;  // ALERTA
const int PIN_LED_GREEN = 26;  // NORMAL (parpadea = calibrando)
const int PIN_LED_BLUE  = 33;  // RED: fijo = MQTT OK, parpadeo = conectando, apagado = sin red
const int PIN_BUZZER    = 23;
const int PIN_NET_SW    = 27;  // Interruptor: izquierda = red habilitada, derecha = corte simulado
const int PIN_BTN_CAL   = 14;  // Pulsador: recalibrar

// ------------------------------ OBJETOS -----------------------------------
OneWire oneWire(PIN_DS18B20);
DallasTemperature ds18b20(&oneWire);
WiFiClient wifiClient;
PubSubClient mqtt(wifiClient);

stress::Calibrator   calibrator(CALIBRATION_SAMPLES);
stress::Baseline     baseline;
stress::Ema          ema;
stress::StateMachine fsm;
sim::HrvSimulator    hrvSim;

// Instantánea que el lazo local entrega a la tarea de red
struct Snapshot {
  uint32_t uptimeS;
  stress::State state;
  uint8_t calProgress;
  float hr, spo2, rmssd, gsr, temp;
  float index, rawIndex;
  stress::Components comp;
  bool motion, tempOk, mpuOk;
};
QueueHandle_t snapQueue;

enum NetStatus : uint8_t { NET_DISABLED = 0, NET_WIFI_CONNECTING, NET_MQTT_CONNECTING, NET_ONLINE };
volatile NetStatus netStatus = NET_WIFI_CONNECTING;
volatile bool netEnabled = true;          // lo fija el lazo local según el interruptor
volatile bool recalRequested = false;     // botón físico o comando MQTT
volatile uint32_t offlineSamples = 0;     // muestras generadas sin conexión MQTT

// Estado de sensores
bool  mpuPresent = false;
bool  tempPresent = false;
float lastTemp = 33.0f;
float lastIndex = 0.0f;

// ======================= MPU6050 (lectura directa I²C) =====================
const uint8_t MPU_ADDR = 0x68;

bool mpuBegin() {
  Wire.begin(PIN_SDA, PIN_SCL);
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(0x75);                              // WHO_AM_I
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom((int)MPU_ADDR, 1) != 1) return false;
  uint8_t who = Wire.read();
  if (who != 0x68) return false;
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(0x6B); Wire.write(0x00);            // PWR_MGMT_1: despertar
  return Wire.endTransmission() == 0;
}

// Detecta movimiento: |a| se aleja de 1 g o hay rotación apreciable.
bool mpuMotion(float* aMagG) {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(0x3B);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom((int)MPU_ADDR, 14) != 14) return false;
  int16_t raw[7];
  for (int i = 0; i < 7; ++i) raw[i] = (int16_t)((Wire.read() << 8) | Wire.read());
  float ax = raw[0] / 16384.0f, ay = raw[1] / 16384.0f, az = raw[2] / 16384.0f; // ±2 g
  float gx = raw[4] / 131.0f,   gy = raw[5] / 131.0f,   gz = raw[6] / 131.0f;   // ±250 °/s
  float a = sqrtf(ax * ax + ay * ay + az * az);
  float g = sqrtf(gx * gx + gy * gy + gz * gz);
  if (aMagG) *aMagG = a;
  return fabsf(a - 1.0f) > 0.35f || g > 60.0f;
}

// ============================ INDICADORES ==================================
void updateIndicators() {
  uint32_t now = millis();
  stress::State s = fsm.state();

  // LED verde: fijo en NORMAL, parpadeo 2 Hz en CALIBRANDO
  bool green = (s == stress::State::NORMAL) ||
               (s == stress::State::CALIBRATING && (now / 250) % 2 == 0);
  digitalWrite(PIN_LED_GREEN, green);

  // LED rojo + buzzer: sólo en ALERTA (buzzer intermitente 250 ms / 750 ms)
  static bool buzzing = false;
  if (s == stress::State::ALERT) {
    digitalWrite(PIN_LED_RED, HIGH);
    bool on = (now % 1000) < 250;
    if (on && !buzzing)  { tone(PIN_BUZZER, 2000); buzzing = true; }
    if (!on && buzzing)  { noTone(PIN_BUZZER);     buzzing = false; }
  } else {
    digitalWrite(PIN_LED_RED, LOW);
    if (buzzing) { noTone(PIN_BUZZER); buzzing = false; }
  }

  // LED azul: estado de la conectividad
  NetStatus ns = netStatus;
  bool blue = (ns == NET_ONLINE) ||
              ((ns == NET_WIFI_CONNECTING || ns == NET_MQTT_CONNECTING) && (now / 500) % 2 == 0);
  digitalWrite(PIN_LED_BLUE, blue);
}

void beep(int ms) { tone(PIN_BUZZER, 1500); delay(ms); noTone(PIN_BUZZER); }

// ============================ CALIBRACIÓN ==================================
void startCalibration() {
  calibrator.reset();
  ema.reset();
  hrvSim.reset();
  fsm.startCalibration();
  lastIndex = 0;
  Serial.println();
  Serial.println(F("=================================================================="));
  Serial.printf ("[CALIBRACION] Iniciando: estabilizacion (%d latidos) + %u muestras de 1 s (~35-40 s).\n"
                 "              Mantenga al usuario en REPOSO y sin moverse.\n",
                 (int)sim::HrvSimulator::N, (unsigned)CALIBRATION_SAMPLES);
  Serial.println(F("=================================================================="));
}

// ========================= LAZO DE CONTROL LOCAL ===========================
void controlStep() {
  static uint32_t t0 = millis();
  uint32_t uptime = (millis() - t0) / 1000;

  // ---- 1. Adquisición -----------------------------------------------------
  float hr   = sim::adcToHr(analogRead(PIN_POT_HR));      // SIMULADO
  float spo2 = sim::adcToSpo2(analogRead(PIN_POT_SPO2));  // SIMULADO
  float gsr  = sim::adcToGsr(analogRead(PIN_POT_GSR));    // SIMULADO
  hrvSim.step(hr, SAMPLE_PERIOD_MS / 1000.0f);
  float rmssd = hrvSim.rmssd();                           // SIMULADO (RR sintéticos)

  bool tempOk = false;
  if (tempPresent) {
    float t = ds18b20.getTempCByIndex(0);                 // conversión pedida en el ciclo anterior
    if (t != DEVICE_DISCONNECTED_C && t > -50 && t < 125) { lastTemp = t; tempOk = true; }
    ds18b20.requestTemperatures();                        // no bloqueante
  }
  float temp = lastTemp;

  float aMag = 1.0f;
  bool motion = mpuPresent ? mpuMotion(&aMag) : false;

  stress::Inputs in{hr, rmssd, gsr, temp};
  stress::Components comp;
  float raw = 0;

  // ---- 2. Máquina de estados ---------------------------------------------
  if (fsm.state() == stress::State::CALIBRATING) {
    // Se descartan muestras con movimiento y los primeros 20 latidos (ventana RMSSD incompleta)
    if (!motion && hrvSim.beats() >= sim::HrvSimulator::N) calibrator.add(in);
    if (calibrator.done()) {
      baseline = calibrator.result();
      fsm.finishCalibration();
      raw = stress::rawIndex(in, baseline, &comp);
      lastIndex = ema.update(raw);
      Serial.println(F("------------------------------------------------------------------"));
      Serial.printf("[CALIBRACION] Completada. Linea base: HR=%.0f lpm  RMSSD=%.0f ms  GSR=%.1f uS  T=%.1f C%s\n",
                    baseline.hr, baseline.rmssd, baseline.gsr, baseline.temp,
                    baseline.clamped ? "  (acotada a rango de reposo)" : "");
      Serial.println(F("[ESTADO] -> NORMAL. Monitoreo activo. Umbrales: ALERTA > 75 %, salida < 65 %"));
      Serial.println(F("------------------------------------------------------------------"));
      beep(80);
    }
  } else {
    raw = stress::rawIndex(in, baseline, &comp);
    // Filtrado por movimiento (Informe §1.2, MPU6050): si hay artefacto de
    // movimiento la muestra se descarta y se mantiene el índice anterior.
    if (!motion) lastIndex = ema.update(raw);

    stress::State prev = fsm.state();
    if (fsm.update(lastIndex)) {
      if (fsm.state() == stress::State::ALERT)
        Serial.printf("\n>>> ALERTA ACTIVADA: indice %.1f %% > %.0f %% -> LED rojo + buzzer ON\n\n",
                      lastIndex, stress::ALERT_ON_PCT);
      else if (prev == stress::State::ALERT)
        Serial.printf("\n<<< ALERTA DESACTIVADA: indice %.1f %% < %.0f %% -> estado NORMAL\n\n",
                      lastIndex, stress::ALERT_OFF_PCT);
    } else if (fsm.state() == stress::State::ALERT && lastIndex <= stress::ALERT_ON_PCT) {
      Serial.println(F("    (histeresis: indice entre 65 y 75 %, la alerta se mantiene)"));
    }
  }

  // ---- 3. Monitor serie ---------------------------------------------------
  static const char* netTxt[] = {"RED DESHABILITADA", "conectando Wi-Fi", "conectando MQTT", "MQTT OK"};
  NetStatus ns = netStatus;
  if (fsm.state() == stress::State::CALIBRATING) {
    Serial.printf("[CALIBRANDO %3u%%] t=%3lus HR=%3.0f* SpO2=%3.0f%%* RMSSD=%3.0fms* GSR=%4.1fuS* T=%4.1fC%s%s | %s\n",
                  calibrator.progressPct(), (unsigned long)uptime, hr, spo2, rmssd, gsr, temp,
                  tempOk ? "" : "(!)", motion ? " MOV(descartada)" : "", netTxt[ns]);
  } else {
    Serial.printf("[%-6s] t=%3lus HR=%3.0f* SpO2=%3.0f%%* RMSSD=%3.0fms* GSR=%4.1fuS* T=%4.1fC%s | "
                  "IDX=%5.1f%% (bruto %5.1f: gsr%.2f hr%.2f hrv%.2f t%.2f)%s | %s%s\n",
                  stress::stateName(fsm.state()), (unsigned long)uptime, hr, spo2, rmssd, gsr, temp,
                  tempOk ? "" : "(!)", lastIndex, raw, comp.gsr, comp.hr, comp.hrv, comp.temp,
                  motion ? " MOV" : "", netTxt[ns],
                  ns == NET_ONLINE ? "" : "  [lazo local autonomo]");
  }
  if (spo2 < 90.0f) Serial.println(F("    [AVISO] SpO2 < 90 % (dato simulado) - verificar sensor/usuario"));

  // ---- 4. Entregar instantánea a la tarea de red (sin bloquear) -----------
  Snapshot s;
  s.uptimeS = uptime; s.state = fsm.state(); s.calProgress = calibrator.progressPct();
  s.hr = hr; s.spo2 = spo2; s.rmssd = rmssd; s.gsr = gsr; s.temp = temp;
  s.index = lastIndex; s.rawIndex = raw; s.comp = comp;
  s.motion = motion; s.tempOk = tempOk; s.mpuOk = mpuPresent;
  xQueueOverwrite(snapQueue, &s);
}

// ============================ TAREA DE RED =================================
void onMqttMessage(char* topic, byte* payload, unsigned int len) {
  String msg;
  for (unsigned int i = 0; i < len; ++i) msg += (char)payload[i];
  msg.trim();
  Serial.printf("[MQTT] Comando recibido en %s: %s\n", topic, msg.c_str());
  if (msg.equalsIgnoreCase("recalibrar")) recalRequested = true;
}

bool publishSnapshot(const Snapshot& s, uint32_t pendingOffline) {
  char json[600];
  snprintf(json, sizeof(json),
    "{\"dispositivo\":\"%s\",\"uptime_s\":%lu,\"estado\":\"%s\",\"calibracion_pct\":%u,"
    "\"hr_lpm\":%.0f,\"spo2_pct\":%.1f,\"hrv_rmssd_ms\":%.1f,\"gsr_us\":%.2f,\"temp_c\":%.2f,"
    "\"indice_estres\":%.1f,\"indice_bruto\":%.1f,"
    "\"componentes\":{\"gsr\":%.2f,\"hr\":%.2f,\"hrv\":%.2f,\"temp\":%.2f},"
    "\"alerta\":%s,\"movimiento\":%s,\"temp_sensor_ok\":%s,\"mpu_ok\":%s,"
    "\"muestras_offline\":%lu,\"simulado\":[\"hr\",\"spo2\",\"hrv\",\"gsr\"],"
    "\"umbrales\":{\"on\":%.0f,\"off\":%.0f},\"aviso\":\"estimacion experimental, no diagnostico\"}",
    DEVICE_ID, (unsigned long)s.uptimeS, stress::stateName(s.state), s.calProgress,
    s.hr, s.spo2, s.rmssd, s.gsr, s.temp, s.index, s.rawIndex,
    s.comp.gsr, s.comp.hr, s.comp.hrv, s.comp.temp,
    s.state == stress::State::ALERT ? "true" : "false",
    s.motion ? "true" : "false", s.tempOk ? "true" : "false", s.mpuOk ? "true" : "false",
    (unsigned long)pendingOffline, stress::ALERT_ON_PCT, stress::ALERT_OFF_PCT);
  return mqtt.publish(TOPIC_DATOS, json);
}

void netTask(void*) {
  uint32_t lastWifiTry = 0, lastMqttTry = 0;
  bool wifiStarted = false;
  stress::State lastPublishedState = stress::State::CALIBRATING;
  bool firstAfterConnect = true;
  uint32_t reconnections = 0;

  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  mqtt.setCallback(onMqttMessage);
  mqtt.setBufferSize(768);
  mqtt.setKeepAlive(10);        // el broker detecta la caída en ~15 s y publica el LWT
  mqtt.setSocketTimeout(3);

  for (;;) {
    uint32_t now = millis();
    Snapshot s;
    bool haveSnap = xQueueReceive(snapQueue, &s, 0) == pdTRUE;

    // --- Corte de red simulado con el interruptor -------------------------
    if (!netEnabled) {
      if (wifiStarted) {
        // Se apaga la radio SIN enviar DISCONNECT MQTT: así se comporta como
        // una caída real y el broker publicará el "último testamento" (LWT).
        WiFi.disconnect(true);
        WiFi.mode(WIFI_OFF);
        wifiStarted = false;
        Serial.println(F("[RED] Wi-Fi APAGADO (corte simulado). El lazo local sigue operando."));
      }
      netStatus = NET_DISABLED;
      if (haveSnap) offlineSamples++;
      vTaskDelay(pdMS_TO_TICKS(100));
      continue;
    }

    // --- Wi-Fi --------------------------------------------------------------
    if (WiFi.status() != WL_CONNECTED) {
      netStatus = NET_WIFI_CONNECTING;
      if (haveSnap) offlineSamples++;
      if (!wifiStarted || now - lastWifiTry > 10000) {
        lastWifiTry = now;
        Serial.printf("[RED] Conectando a Wi-Fi \"%s\"...\n", WIFI_SSID);
        WiFi.mode(WIFI_STA);
        WiFi.begin(WIFI_SSID, WIFI_PASS, WIFI_CHANNEL);
        wifiStarted = true;
      }
      vTaskDelay(pdMS_TO_TICKS(100));
      continue;
    }

    // --- MQTT ---------------------------------------------------------------
    if (!mqtt.connected()) {
      netStatus = NET_MQTT_CONNECTING;
      if (haveSnap) offlineSamples++;
      if (now - lastMqttTry > 3000) {
        lastMqttTry = now;
        char clientId[40];
        snprintf(clientId, sizeof(clientId), "medidor-%s-%04X", DEVICE_ID, (unsigned)(esp_random() & 0xFFFF));
        Serial.printf("[RED] Wi-Fi OK (IP %s). Conectando a MQTT %s:%d...\n",
                      WiFi.localIP().toString().c_str(), MQTT_HOST, MQTT_PORT);
        if (mqtt.connect(clientId, TOPIC_ESTADO, 1, true, "offline")) {
          mqtt.publish(TOPIC_ESTADO, "online", true);
          mqtt.subscribe(TOPIC_CMD);
          Serial.printf("[MQTT] Conectado (reconexiones: %lu). Publicando en %s\n",
                        (unsigned long)reconnections, TOPIC_DATOS);
          reconnections++;
          firstAfterConnect = true;
        } else {
          Serial.printf("[MQTT] Fallo de conexion (rc=%d). Reintento en 3 s.\n", mqtt.state());
        }
      }
      vTaskDelay(pdMS_TO_TICKS(100));
      continue;
    }

    // --- Conectado: publicar --------------------------------------------------
    netStatus = NET_ONLINE;
    mqtt.loop();
    if (haveSnap) {
      uint32_t pending = offlineSamples;
      if (publishSnapshot(s, pending)) {
        if (firstAfterConnect && pending > 0)
          Serial.printf(reconnections > 1
                          ? "[MQTT] Transmision reanudada. Muestras generadas sin conexion: %lu\n"
                          : "[MQTT] Primera transmision. Muestras previas a la conexion: %lu\n",
                        (unsigned long)pending);
        offlineSamples = 0;
        firstAfterConnect = false;
      }
      if (s.state != lastPublishedState) {
        char ev[160];
        snprintf(ev, sizeof(ev), "{\"evento\":\"%s\",\"desde\":\"%s\",\"indice_estres\":%.1f,\"uptime_s\":%lu}",
                 stress::stateName(s.state), stress::stateName(lastPublishedState), s.index,
                 (unsigned long)s.uptimeS);
        mqtt.publish(TOPIC_ALERTA, ev);
        lastPublishedState = s.state;
      }
    }
    vTaskDelay(pdMS_TO_TICKS(20));
  }
}

// ================================ SETUP ====================================
void setup() {
  Serial.begin(115200);
  delay(200);
  Serial.println();
  Serial.println(F("##################################################################"));
  Serial.println(F("#        MEDIDOR DE ESTRES IoT con MQTT  -  ESP32 / Wokwi         #"));
  Serial.println(F("#  Indice EXPERIMENTAL / ORIENTATIVO - NO es diagnostico medico   #"));
  Serial.println(F("#  (*) = dato SIMULADO con potenciometro (MAX30102/GSR no existen #"));
  Serial.println(F("#        en Wokwi). DS18B20 y MPU6050 = modelos de sensor Wokwi.  #"));
  Serial.println(F("##################################################################"));

  pinMode(PIN_LED_RED, OUTPUT);
  pinMode(PIN_LED_GREEN, OUTPUT);
  pinMode(PIN_LED_BLUE, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);
  pinMode(PIN_NET_SW, INPUT_PULLUP);
  pinMode(PIN_BTN_CAL, INPUT_PULLUP);
  analogReadResolution(12);

  // Prueba de indicadores al encender
  digitalWrite(PIN_LED_RED, HIGH); digitalWrite(PIN_LED_GREEN, HIGH); digitalWrite(PIN_LED_BLUE, HIGH);
  beep(120);
  delay(300);
  digitalWrite(PIN_LED_RED, LOW); digitalWrite(PIN_LED_GREEN, LOW); digitalWrite(PIN_LED_BLUE, LOW);

  // DS18B20
  ds18b20.begin();
  tempPresent = ds18b20.getDeviceCount() > 0;
  if (tempPresent) {
    ds18b20.setResolution(12);
    ds18b20.setWaitForConversion(false);
    ds18b20.requestTemperatures();
  }
  Serial.printf("[INIT] DS18B20 (GPIO%d): %s\n", PIN_DS18B20, tempPresent ? "OK" : "NO DETECTADO (se usa 33 C)");

  // MPU6050 (opcional)
  mpuPresent = mpuBegin();
  Serial.printf("[INIT] MPU6050 (I2C 0x68): %s\n", mpuPresent ? "OK - filtro de movimiento activo" : "no detectado (opcional)");
  Serial.printf("[INIT] Interruptor de red: %s\n",
                digitalRead(PIN_NET_SW) == LOW ? "red HABILITADA" : "red DESHABILITADA (corte simulado)");
  Serial.printf("[INIT] MQTT: %s:%d  topico base: %s\n", MQTT_HOST, MQTT_PORT, TOPIC_BASE);

  hrvSim = sim::HrvSimulator(esp_random());
  snapQueue = xQueueCreate(1, sizeof(Snapshot));
  netEnabled = digitalRead(PIN_NET_SW) == LOW;
  xTaskCreatePinnedToCore(netTask, "net", 8192, nullptr, 1, nullptr, 0);

  startCalibration();
}

// ================================= LOOP ====================================
void loop() {
  static uint32_t lastSample = 0;
  static bool lastBtn = HIGH;
  static uint32_t btnTime = 0;
  static bool lastSw = digitalRead(PIN_NET_SW);

  // Interruptor de red (izquierda = LOW = habilitada)
  bool sw = digitalRead(PIN_NET_SW);
  if (sw != lastSw) {
    lastSw = sw;
    netEnabled = (sw == LOW);
    Serial.printf("\n[RED] Interruptor -> %s\n\n", netEnabled ? "red HABILITADA (reconectando)" : "CORTE DE RED simulado");
  }

  // Botón de recalibración (flanco de bajada con antirrebote)
  bool btn = digitalRead(PIN_BTN_CAL);
  if (btn != lastBtn && millis() - btnTime > 50) {
    btnTime = millis();
    lastBtn = btn;
    if (btn == LOW) recalRequested = true;
  }
  if (recalRequested) {
    recalRequested = false;
    startCalibration();
  }

  if (millis() - lastSample >= SAMPLE_PERIOD_MS) {
    lastSample += SAMPLE_PERIOD_MS;
    if (millis() - lastSample > SAMPLE_PERIOD_MS) lastSample = millis();  // evita ráfagas
    controlStep();
  }

  updateIndicators();
  delay(10);
}
