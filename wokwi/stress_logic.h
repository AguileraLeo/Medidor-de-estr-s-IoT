/*
 * stress_logic.h — Núcleo de cálculo del Medidor de Estrés IoT
 * ------------------------------------------------------------
 * C++ puro, SIN dependencias de Arduino: el mismo archivo se compila en el
 * ESP32 (Wokwi) y en el PC para las pruebas automáticas (test/test_logic.cpp).
 *
 * Contiene:
 *   1) Calibrador de línea base (promedio de las lecturas iniciales).
 *   2) Índice de estrés orientativo 0–100 % (fórmula documentada abajo).
 *   3) Filtro exponencial (EMA) del índice.
 *   4) Máquina de estados CALIBRANDO / NORMAL / ALERTA con histéresis 75/65 %.
 *
 * AVISO: el índice es una ESTIMACIÓN EXPERIMENTAL con fines académicos.
 *        No es un diagnóstico médico ni está validado clínicamente.
 *
 * ---------------------------- FÓRMULA ------------------------------------
 * Para cada señal se calcula una "componente" normalizada entre 0 y 1 que
 * mide cuánto se alejó la lectura actual de la línea base del usuario, en la
 * dirección asociada a activación simpática (estrés):
 *
 *   c_GSR  = clamp( (GSR  - GSR0)  / 8.0 µS          , 0, 1 )   ↑ sudoración
 *   c_HR   = clamp( (HR   - HR0)   / 40 lpm          , 0, 1 )   ↑ pulso
 *   c_HRV  = clamp( (HRV0 - HRV)   / (0.60 · HRV0)   , 0, 1 )   ↓ variabilidad (RMSSD)
 *   c_TEMP = clamp( (T0   - T)     / 2.0 °C          , 0, 1 )   ↓ temp. periférica
 *
 *   Índice_bruto = 100 · (0.35·c_GSR + 0.25·c_HR + 0.25·c_HRV + 0.15·c_TEMP)
 *   Índice       = α · Índice_bruto + (1-α) · Índice_anterior,  α = 0.35
 *
 * Supuestos (no definidos en el informe, elegidos por el equipo):
 *   - Pesos: GSR es el marcador más directo de activación simpática, por eso
 *     tiene el mayor peso; HR y HRV aportan lo mismo; la temperatura periférica
 *     es la más lenta y ruidosa, por eso pesa menos.
 *   - "Escala completa": +40 lpm, +8 µS, −60 % de RMSSD y −2 °C se consideran
 *     una respuesta de estrés máxima respecto al reposo.
 *   - SpO₂ NO entra en el índice (no es un marcador de estrés); se informa y se
 *     usa sólo como dato de seguridad.
 * -------------------------------------------------------------------------
 */
#pragma once
#include <stdint.h>
#include <math.h>

namespace stress {

// ---- Umbrales de la histéresis (Informe, sección 2.3) --------------------
constexpr float ALERT_ON_PCT  = 75.0f;   // entra en ALERTA si índice > 75 %
constexpr float ALERT_OFF_PCT = 65.0f;   // vuelve a NORMAL si índice < 65 %

// ---- Pesos y escalas de la fórmula ---------------------------------------
constexpr float W_GSR  = 0.35f;
constexpr float W_HR   = 0.25f;
constexpr float W_HRV  = 0.25f;
constexpr float W_TEMP = 0.15f;

constexpr float GSR_FULL_US   = 8.0f;   // µS sobre la base = componente 1.0
constexpr float HR_FULL_BPM   = 40.0f;  // lpm sobre la base
constexpr float HRV_FULL_FRAC = 0.60f;  // caída relativa de RMSSD
constexpr float TEMP_FULL_C   = 2.0f;   // °C bajo la base

constexpr float EMA_ALPHA = 0.35f;

// Límites fisiológicos de reposo para la línea base: si el usuario calibra
// con valores fuera de rango (p. ej. ya estresado o potenciómetro mal puesto)
// la base se acota para que el índice siga teniendo recorrido.
constexpr float BASE_HR_MIN = 50.0f,  BASE_HR_MAX = 90.0f;
constexpr float BASE_HRV_MIN = 20.0f, BASE_HRV_MAX = 120.0f;
constexpr float BASE_GSR_MIN = 0.5f,  BASE_GSR_MAX = 8.0f;
constexpr float BASE_T_MIN = 20.0f,   BASE_T_MAX = 40.0f;

inline float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }
inline float clamp01(float v) { return clampf(v, 0.0f, 1.0f); }

struct Inputs {          // una muestra fisiológica
  float hr;              // lpm
  float rmssd;           // ms (HRV)
  float gsr;             // µS
  float temp;            // °C
};

struct Baseline {
  float hr = 70, rmssd = 60, gsr = 2, temp = 33;
  bool  clamped = false; // true si algún valor se tuvo que acotar
};

struct Components { float gsr = 0, hr = 0, hrv = 0, temp = 0; };

// Índice bruto 0–100 (sin filtrar). 'out' es opcional.
inline float rawIndex(const Inputs& in, const Baseline& b, Components* out = nullptr) {
  Components c;
  c.gsr  = clamp01((in.gsr - b.gsr) / GSR_FULL_US);
  c.hr   = clamp01((in.hr  - b.hr)  / HR_FULL_BPM);
  c.hrv  = clamp01((b.rmssd - in.rmssd) / (HRV_FULL_FRAC * b.rmssd));
  c.temp = clamp01((b.temp - in.temp) / TEMP_FULL_C);
  if (out) *out = c;
  return 100.0f * (W_GSR * c.gsr + W_HR * c.hr + W_HRV * c.hrv + W_TEMP * c.temp);
}

// ---- Calibrador: promedia N muestras válidas ------------------------------
class Calibrator {
 public:
  explicit Calibrator(uint16_t samplesNeeded = 20) : needed_(samplesNeeded) {}
  void reset() { n_ = 0; sHr_ = sHrv_ = sGsr_ = sT_ = 0; }
  void add(const Inputs& in) {
    if (done()) return;
    sHr_ += in.hr; sHrv_ += in.rmssd; sGsr_ += in.gsr; sT_ += in.temp; ++n_;
  }
  bool done() const { return n_ >= needed_; }
  uint8_t progressPct() const { return (uint8_t)(100UL * n_ / needed_); }
  uint16_t needed() const { return needed_; }
  Baseline result() const {
    Baseline b;
    if (n_ == 0) return b;
    float hr = sHr_ / n_, hrv = sHrv_ / n_, gsr = sGsr_ / n_, t = sT_ / n_;
    b.hr    = clampf(hr,  BASE_HR_MIN,  BASE_HR_MAX);
    b.rmssd = clampf(hrv, BASE_HRV_MIN, BASE_HRV_MAX);
    b.gsr   = clampf(gsr, BASE_GSR_MIN, BASE_GSR_MAX);
    b.temp  = clampf(t,   BASE_T_MIN,   BASE_T_MAX);
    b.clamped = (b.hr != hr) || (b.rmssd != hrv) || (b.gsr != gsr) || (b.temp != t);
    return b;
  }
 private:
  uint16_t needed_;
  uint16_t n_ = 0;
  float sHr_ = 0, sHrv_ = 0, sGsr_ = 0, sT_ = 0;
};

// ---- Filtro exponencial ---------------------------------------------------
class Ema {
 public:
  void reset() { init_ = false; }
  float update(float x) {
    if (!init_) { y_ = x; init_ = true; }
    else        { y_ = EMA_ALPHA * x + (1.0f - EMA_ALPHA) * y_; }
    return y_;
  }
  float value() const { return y_; }
 private:
  bool init_ = false;
  float y_ = 0;
};

// ---- Máquina de estados con histéresis -----------------------------------
enum class State : uint8_t { CALIBRATING = 0, NORMAL = 1, ALERT = 2 };

inline const char* stateName(State s) {
  switch (s) {
    case State::CALIBRATING: return "CALIBRANDO";
    case State::NORMAL:      return "NORMAL";
    case State::ALERT:       return "ALERTA";
  }
  return "?";
}

class StateMachine {
 public:
  State state() const { return s_; }
  void startCalibration() { s_ = State::CALIBRATING; }
  void finishCalibration() { s_ = State::NORMAL; }
  // Devuelve true si hubo cambio de estado.
  bool update(float index) {
    State prev = s_;
    if (s_ == State::NORMAL && index > ALERT_ON_PCT)      s_ = State::ALERT;
    else if (s_ == State::ALERT && index < ALERT_OFF_PCT) s_ = State::NORMAL;
    // Entre 65 % y 75 % se conserva el estado anterior (banda de histéresis).
    return s_ != prev;
  }
 private:
  State s_ = State::CALIBRATING;
};

}  // namespace stress
