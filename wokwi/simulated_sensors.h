/*
 * simulated_sensors.h — Sustitutos de sensores que NO existen en Wokwi
 * --------------------------------------------------------------------
 * Wokwi no incluye MAX30102 (PPG: pulso/SpO₂/HRV) ni sensor GSR. Para poder
 * demostrar la lógica se reemplazan por potenciómetros, cuyos valores ADC se
 * convierten aquí a magnitudes fisiológicas. TODO lo que sale de este archivo
 * es DATO SIMULADO y se marca así en el monitor serie y en el JSON MQTT.
 *
 * C++ puro (sin Arduino) para poder probarlo también en el PC.
 *
 * Con hardware real:
 *   - HR, SpO₂ e intervalos RR vendrían del MAX30102 (p. ej. librería
 *     SparkFun MAX3010x + detección de picos). La función de RMSSD de abajo
 *     se reutilizaría tal cual con los intervalos RR reales.
 *   - GSR vendría de un módulo Grove GSR (salida analógica) convertida a µS
 *     según la resistencia de la piel.
 */
#pragma once
#include <stdint.h>
#include <math.h>

namespace sim {

constexpr float ADC_MAX = 4095.0f;  // ESP32, 12 bits

// Rango de cada potenciómetro (mín → máx)
constexpr float HR_MIN = 40.0f,   HR_MAX = 180.0f;   // lpm
constexpr float SPO2_MIN = 85.0f, SPO2_MAX = 100.0f; // %
constexpr float GSR_MIN = 0.5f,   GSR_MAX = 20.0f;   // µS

inline float lerpAdc(int adc, float lo, float hi) {
  if (adc < 0) adc = 0;
  if (adc > 4095) adc = 4095;
  return lo + (hi - lo) * (adc / ADC_MAX);
}
inline float adcToHr(int adc)   { return lerpAdc(adc, HR_MIN, HR_MAX); }
inline float adcToSpo2(int adc) { return lerpAdc(adc, SPO2_MIN, SPO2_MAX); }
inline float adcToGsr(int adc)  { return lerpAdc(adc, GSR_MIN, GSR_MAX); }

// Inversas (útiles para pruebas y para fijar valores iniciales en diagram.json)
inline int hrToAdc(float v)   { return (int)lroundf((v - HR_MIN) / (HR_MAX - HR_MIN) * ADC_MAX); }
inline int gsrToAdc(float v)  { return (int)lroundf((v - GSR_MIN) / (GSR_MAX - GSR_MIN) * ADC_MAX); }

// ---- Generador de intervalos RR y cálculo de HRV (RMSSD) -----------------
// Modelo simplificado: a mayor frecuencia cardíaca, menor tono vagal y por
// tanto menor variabilidad latido a latido.
//   RR_medio = 60000 / HR  [ms]
//   σ(HR)    = clamp(55 − 0.9·(HR − 65), 6, 55)  [ms]
//   RR_i     = RR_medio + σ·N(0,1)
// RMSSD = sqrt( mean( (RR_i − RR_{i−1})² ) ) sobre los últimos 20 latidos.
class HrvSimulator {
 public:
  static constexpr int N = 20;

  explicit HrvSimulator(uint32_t seed = 0x1234567u) : rng_(seed ? seed : 1u) {}

  void reset() { count_ = 0; head_ = 0; beatAcc_ = 0; }

  // Avanza 'dtSeconds' de tiempo con frecuencia 'hr' y genera los latidos.
  void step(float hr, float dtSeconds) {
    if (hr < 20) hr = 20;
    beatAcc_ += hr / 60.0f * dtSeconds;
    while (beatAcc_ >= 1.0f) {
      beatAcc_ -= 1.0f;
      float sigma = 55.0f - 0.9f * (hr - 65.0f);
      if (sigma < 6.0f) sigma = 6.0f;
      if (sigma > 55.0f) sigma = 55.0f;
      float rr = 60000.0f / hr + sigma * gauss();
      push(rr);
    }
  }

  // Calcula RMSSD (ms) con los intervalos disponibles. Reutilizable con RR reales.
  // Regla de artefactos del 20 %: se descartan las diferencias sucesivas mayores
  // al 20 % del RR previo (latidos ectópicos / cambios bruscos de ritmo).
  float rmssd() const {
    if (count_ < 3) return 0.0f;
    double acc = 0; int n = 0;
    for (int i = 1; i < count_; ++i) {
      float prev = at(i - 1);
      float d = at(i) - prev;
      if (fabsf(d) > 0.20f * prev) continue;
      acc += (double)d * d; ++n;
    }
    return n ? (float)sqrt(acc / n) : 0.0f;
  }
  int beats() const { return count_; }

 private:
  float buf_[N] = {0};
  int count_ = 0, head_ = 0;  // head_ = próxima posición de escritura
  float beatAcc_ = 0;
  uint32_t rng_;

  void push(float v) {
    buf_[head_] = v; head_ = (head_ + 1) % N;
    if (count_ < N) ++count_;
  }
  // i = 0 más antiguo … count_-1 más reciente
  float at(int i) const {
    int start = (head_ - count_ + N) % N;
    return buf_[(start + i) % N];
  }
  uint32_t xorshift() { rng_ ^= rng_ << 13; rng_ ^= rng_ >> 17; rng_ ^= rng_ << 5; return rng_; }
  float uni() { return ((xorshift() >> 8) + 1.0f) / 16777217.0f; }   // (0,1)
  float gauss() {                                                     // Box–Muller
    float u1 = uni(), u2 = uni();
    return sqrtf(-2.0f * logf(u1)) * cosf(6.2831853f * u2);
  }
};

}  // namespace sim
