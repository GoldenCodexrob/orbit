#include "MeMegaPi.h"
#include <Wire.h>
#include <Adafruit_ADS1X15.h>
#include <Adafruit_VL53L0X.h>

// =============================================================================
// 🤖 ORBIT V5.2 — GIRO RELATIVO SIN ERRORES DE WRAP-AROUND + TOF NO BLOQUEANTE
// =============================================================================

// ==========================================
// CONFIGURACIÓN DE HARDWARE
// ==========================================
const int xshut_L = 22;
const int xshut_R = 28;
const int xshut_F = 26;
const int xshut_B = 24;

const int pinRele = A5;
const int pinReleLuces = A4;
const int pinReleVentilador = 35;

Adafruit_VL53L0X loxL, loxR, loxF, loxB;
MeGyro gyro;
Adafruit_ADS1115 ads;

const int M3_RPWM = 7;  const int M3_LPWM = 8;
const int M4_RPWM = 6;  const int M4_LPWM = 9;

// ==========================================
// PARÁMETROS DE CONTROL Y GIROSCOPIO
// ==========================================
float alpha = 0.25;
float filteredAngleZ = 0.0;
float Kp = 1.5;
float Kd = 0.6;

float targetAngle = 0.0;
float lastError = 0.0;
float deadzone = 2.0;
float correction = 0.0;

char estadoMovimiento = 'X';
int velocidadActual = 0;

// ✅ VARIABLES PARA GIRO INCREMENTAL CONTINUO (SOPORTA 90°, 180°, 360° Y ±180°)
float ultimoAngleZRaw = 0.0;
float gradosGiradosAcumulados = 0.0;
float gradosGiroObjetivo = 0.0;
unsigned long tiempoInicioGiro = 0;
const unsigned long TIMEOUT_GIRO_MS = 45000;

// Trim Factor calibrado para 2 drivers + 4 motores
// Nota: si el giro de 90° es simétrico en ambos lados, empieza en 1.00 - 1.09
const float TRIM_FACTOR = 1.09;

// Calibración Offset Gyro
float gyroOffsetZ = 0.0;
const int CALIBRATION_SAMPLES = 100;

// Divisor voltaje batería
const float R1 = 100000.0;
const float R2 = 50000.0;
const float FACTOR_DIVISOR = (R1 + R2) / R2;

unsigned long lastTime = 0;

// ==========================================
// SEGURIDAD Y WATCHDOG
// ==========================================
unsigned long lastCommandTime = 0;
const unsigned long SAFETY_TIMEOUT_MS = 1200;

// Gestión inteligente de relé sin clics mecánicos ni delays innecesarios
const unsigned long RELE_IDLE_TIMEOUT_MS = 5000;
unsigned long tiempoInicioReposo = 0;
bool releEnergizado = false;

// ==========================================
// VENTILADOR EN SEGUNDO PLANO
// ==========================================
const unsigned long FAN_INTERVAL_OFF_MS = 60000;
const unsigned long FAN_DURATION_ON_MS  = 60000;
unsigned long lastFanToggleTime = 0;
bool fanEncendido = false;
bool fanAutoHabilitado = true;

// ==========================================
// TOF: UMBRALES Y VALIDACIÓN TEMPORAL
// ==========================================
const uint16_t TOF_FRONT_THRESHOLD_MM = 100; // 10 cm (antes 200 mm)
const uint16_t TOF_BACK_THRESHOLD_MM  = 100;
const uint16_t TOF_SIDE_THRESHOLD_MM  = 450;
const uint16_t TOF_MIN_VALID_MM       = 25;
const unsigned long TOF_COOLDOWN_MS   = 750;
unsigned long lastTofReactionTime = 0;
bool autoToFActivo = false;

// Retroceso reactivo
bool retrocediendoPorToF = false;
unsigned long tiempoInicioRetroceso = 0;
const unsigned long MAX_TIEMPO_RETROCESO_MS = 2500;

// Pausa de seguridad no bloqueante post-detección
unsigned long safetyPauseStartTime = 0;
const unsigned long SAFETY_PAUSE_MS = 120;
bool inSafetyPause = false;

// Validación temporal cruzada (2 lecturas consecutivas)
uint16_t prev_distF = 0xFFFF;
uint16_t prev_distB = 0xFFFF;
uint16_t prev_distL = 0xFFFF;
uint16_t prev_distR = 0xFFFF;
const uint8_t CONFIRMATION_COUNT = 2;
uint8_t obstacleConfirmCount = 0;

// ==========================================
// ROUND-ROBIN OPTIMIZADO
// ==========================================
uint16_t cache_distL = 0xFFFF;
uint16_t cache_distR = 0xFFFF;
uint16_t cache_distF = 0xFFFF;
uint16_t cache_distB = 0xFFFF;
float cache_v1 = 0.0;
float cache_v2 = 0.0;
float cache_v3 = 0.0;
float cache_gyroX = 0.0;

int currentTurn = 0;
unsigned long lastTurnTime = 0;
const unsigned long TIMING_BUDGET_US = 15000;
const unsigned long TURN_INTERVAL_MS_NORMAL = 16;
const unsigned long TURN_INTERVAL_MS_DYNAMIC = 28;

// ==========================================
// PROTOCOLOS BINARIO + ASCII
// ==========================================
#define CMD_MOVE       0x01
#define CMD_PID        0x02
#define CMD_ANGLE      0x03
#define CMD_STOP       0x04
#define CMD_REQ_TELEM  0x05
#define CMD_FAN        0x06
#define CMD_HEARTBEAT  0x07
#define CMD_LIGHTS     0x08

#define TELEM_HEADER1  0xAA
#define TELEM_HEADER2  0x55

struct Telemetria {
    float z;
    float cor;
    float x;
    float v1;
    float v2;
    float v3;
    uint16_t distL;
    uint16_t distR;
    uint16_t distF;
    uint16_t distB;
};

String asciiBuffer = "";
bool adsDisponible = false;

void initToF(Adafruit_VL53L0X &sensor, int pin, byte addr, const char* name);
void executeMovement(float dt);
void iniciarGiro(float grados, int vel = 250);
void detener();
void cambiarEstado(char nuevoEstado);
void procesarComandoBinario(uint8_t cmd);
void procesarComandoASCII(String cmd);
void evaluarReaccionesToF();
void enviarTelemetriaBinaria();
float obtenerVoltaje(int canal);
void moverMotorDireccion(int rpwm, int lpwm, int velocidad, bool adelante);
void gestionarVentiladorBackground(unsigned long ahora);
float normalizarAngulo(float angulo);

// ==========================================
// SETUP
// ==========================================
void setup() {
    pinMode(pinRele, OUTPUT);
    pinMode(pinReleLuces, OUTPUT);
    pinMode(pinReleVentilador, OUTPUT);

    pinMode(xshut_L, OUTPUT);
    pinMode(xshut_R, OUTPUT);
    pinMode(xshut_F, OUTPUT);
    pinMode(xshut_B, OUTPUT);

    pinMode(M3_RPWM, OUTPUT); pinMode(M3_LPWM, OUTPUT);
    pinMode(M4_RPWM, OUTPUT); pinMode(M4_LPWM, OUTPUT);

    detener();
    digitalWrite(pinRele, LOW);
    digitalWrite(pinReleLuces, LOW);
    digitalWrite(pinReleVentilador, LOW);
    fanEncendido = false;
    lastFanToggleTime = millis();

    Serial.begin(115200);
    delay(300);

    // Inicialización secuencial ToF
    digitalWrite(xshut_L, LOW); digitalWrite(xshut_R, LOW);
    digitalWrite(xshut_F, LOW); digitalWrite(xshut_B, LOW);
    delay(100);

    initToF(loxL, xshut_L, 0x30, "ToF L");
    initToF(loxR, xshut_R, 0x31, "ToF R");
    initToF(loxF, xshut_F, 0x32, "ToF F");
    initToF(loxB, xshut_B, 0x33, "ToF B");

    // Calibración Giroscopio (escala nativa de MeGyro sin sobrescribir 0x1B)
    Serial.println(F("Calibrando Giroscopio... Mantén QUIETO"));
    gyro.begin();
    delay(500);

    float sumZ = 0.0;
    for (int i = 0; i < CALIBRATION_SAMPLES; i++) {
        gyro.update();
        sumZ += gyro.getAngleZ();
        delay(10);
    }
    gyroOffsetZ = sumZ / CALIBRATION_SAMPLES;
    gyro.update();
    ultimoAngleZRaw = gyro.getAngleZ();
    gradosGiradosAcumulados = 0.0;
    filteredAngleZ = 0.0;
    cache_gyroX = gyro.getAngleX();
    Serial.print(F("Offset Z: ")); Serial.println(gyroOffsetZ, 4);

    adsDisponible = ads.begin();
    if (adsDisponible) {
        ads.setGain(GAIN_ONE);
    }

    lastTime = millis();
    lastCommandTime = millis();
    lastTurnTime = millis();
    lastTofReactionTime = millis();

    Serial.println(F("🚀 ORBIT V5.2 LISTO (ToF espera 'OK ToF')"));
}

void initToF(Adafruit_VL53L0X &sensor, int pin, byte addr, const char* name) {
    digitalWrite(pin, HIGH);
    delay(20);
    if (sensor.begin(addr)) {
        sensor.setMeasurementTimingBudgetMicroSeconds(TIMING_BUDGET_US);
        sensor.startRangeContinuous();
        Serial.print(name); Serial.println(F(": OK"));
    } else {
        Serial.print(name); Serial.println(F(": FAIL"));
        digitalWrite(pin, LOW);
    }
}

// ==========================================
// LOOP PRINCIPAL
// ==========================================
void loop() {
    unsigned long currentTime = millis();
    float dt = (currentTime - lastTime) / 1000.0;
    if (dt <= 0.001) dt = 0.001;

    gestionarVentiladorBackground(currentTime);

    // Comandos Serial (Binario + ASCII)
    if (Serial.available() > 0) {
        uint8_t peekByte = Serial.peek();
        if (peekByte >= 0x01 && peekByte <= 0x08) {
            uint8_t cmdByte = Serial.read();
            lastCommandTime = currentTime;
            procesarComandoBinario(cmdByte);
        } else {
            char c = (char)Serial.read();
            if (c == '\n' || c == '\r') {
                if (asciiBuffer.length() > 0) {
                    lastCommandTime = currentTime;
                    procesarComandoASCII(asciiBuffer);
                    asciiBuffer = "";
                }
            } else {
                if (asciiBuffer.length() < 64) asciiBuffer += c;
                else asciiBuffer = "";
            }
        }
    }

    // Watchdog
    if ((currentTime - lastCommandTime > SAFETY_TIMEOUT_MS) &&
        (estadoMovimiento != 'X') &&
        (estadoMovimiento != 'G') &&
        (!retrocediendoPorToF)) {
        detener();
        cambiarEstado('X');
    }

    // Apagar relé solo tras 5 segundos de inactividad total continua
    if (estadoMovimiento == 'X' && releEnergizado && (currentTime - tiempoInicioReposo > RELE_IDLE_TIMEOUT_MS)) {
        digitalWrite(pinRele, LOW);
        releEnergizado = false;
    }

    // Round-Robin optimizado (evita lecturas bloqueantes de ADS1115 durante el giro 'G')
    unsigned long currentInterval = (estadoMovimiento == 'G' || inSafetyPause) ?
                                     TURN_INTERVAL_MS_DYNAMIC : TURN_INTERVAL_MS_NORMAL;

    if (currentTime - lastTurnTime >= currentInterval) {
        lastTurnTime = currentTime;
        switch (currentTurn) {
            case 0: if (loxL.isRangeComplete()) { uint16_t val = loxL.readRange(); if (val > 10 && val <= 2000) cache_distL = val; } break;
            case 1: if (loxR.isRangeComplete()) { uint16_t val = loxR.readRange(); if (val > 10 && val <= 2000) cache_distR = val; } break;
            case 2: if (loxF.isRangeComplete()) { uint16_t val = loxF.readRange(); if (val > 10 && val <= 2000) cache_distF = val; } break;
            case 3: if (loxB.isRangeComplete()) { uint16_t val = loxB.readRange(); if (val > 10 && val <= 2000) cache_distB = val; } break;
            case 4: if (adsDisponible && estadoMovimiento != 'G') cache_v1 = obtenerVoltaje(0); break;
            case 5: if (adsDisponible && estadoMovimiento != 'G') cache_v2 = obtenerVoltaje(1); break;
            case 6: if (adsDisponible && estadoMovimiento != 'G') cache_v3 = obtenerVoltaje(2); break;
            case 7: cache_gyroX = gyro.getAngleX(); break;
        }
        currentTurn++;
        if (currentTurn > 7) currentTurn = 0;
    }

    // Control Loop 10ms
    if (currentTime - lastTime >= 10) {
        lastTime = currentTime;

        // ✅ LECTURA ÚNICA DEL GYRO + INTEGRACIÓN INCREMENTAL CONTINUA
        gyro.update();
        float angleZActual = gyro.getAngleZ();

        float deltaGiro = normalizarAngulo(angleZActual - ultimoAngleZRaw);
        ultimoAngleZRaw = angleZActual;

        if (estadoMovimiento == 'G') {
            gradosGiradosAcumulados += deltaGiro;
        }

        // ✅ FILTRO PASO BAJO SEGURO ANTE CRUCES POR ±180°
        float rawAngleZ = normalizarAngulo(angleZActual - gyroOffsetZ);
        float diffFilt = normalizarAngulo(rawAngleZ - filteredAngleZ);
        filteredAngleZ = normalizarAngulo(filteredAngleZ + (alpha * diffFilt));

        evaluarReaccionesToF();

        if (estadoMovimiento == 'X') return;
        executeMovement(dt);
    }
}

// ==========================================
// REACCIONES TOF NO BLOQUEANTES CON VALIDACIÓN
// ==========================================
void evaluarReaccionesToF() {
    if (!autoToFActivo) return;

    // Si el robot ya está ejecutando un giro ('G', 'L', 'R'), NO interrumpir con evasiones laterales
    if (estadoMovimiento == 'G' || estadoMovimiento == 'L' || estadoMovimiento == 'R') {
        retrocediendoPorToF = false;
        return;
    }

    if (inSafetyPause) {
        if (millis() - safetyPauseStartTime < SAFETY_PAUSE_MS) return;
        inSafetyPause = false;
    }

    if (estadoMovimiento == 'G') {
        retrocediendoPorToF = false;
        return;
    }

    unsigned long ahora = millis();

    bool obstaculoF = (cache_distF != 0xFFFF && cache_distF >= TOF_MIN_VALID_MM &&
                       cache_distF <= TOF_FRONT_THRESHOLD_MM &&
                       prev_distF != 0xFFFF && abs((int)cache_distF - (int)prev_distF) < 50);
    bool obstaculoB = (cache_distB != 0xFFFF && cache_distB >= TOF_MIN_VALID_MM &&
                       cache_distB <= TOF_BACK_THRESHOLD_MM &&
                       prev_distB != 0xFFFF && abs((int)cache_distB - (int)prev_distB) < 50);
    bool obstaculoR = (cache_distR != 0xFFFF && cache_distR >= TOF_MIN_VALID_MM &&
                       cache_distR <= TOF_SIDE_THRESHOLD_MM &&
                       prev_distR != 0xFFFF && abs((int)cache_distR - (int)prev_distR) < 50);
    bool obstaculoL = (cache_distL != 0xFFFF && cache_distL >= TOF_MIN_VALID_MM &&
                       cache_distL <= TOF_SIDE_THRESHOLD_MM &&
                       prev_distL != 0xFFFF && abs((int)cache_distL - (int)prev_distL) < 50);

    if (obstaculoF || obstaculoB || obstaculoR || obstaculoL) {
        obstacleConfirmCount++;
    } else {
        obstacleConfirmCount = 0;
    }

    prev_distF = cache_distF;
    prev_distB = cache_distB;
    prev_distL = cache_distL;
    prev_distR = cache_distR;

    if (obstacleConfirmCount < CONFIRMATION_COUNT) return;
    obstacleConfirmCount = 0;

    if (retrocediendoPorToF) {
        lastCommandTime = ahora;
        if (obstaculoB) {
            detener(); cambiarEstado('X'); retrocediendoPorToF = false;
            lastTofReactionTime = ahora;
            Serial.println(F("🛑 [ToF] Pared trasera -> ALTO TOTAL"));
            return;
        }
        if (cache_distF > (TOF_FRONT_THRESHOLD_MM + 20) || cache_distF == 0xFFFF) {
            detener(); cambiarEstado('X'); retrocediendoPorToF = false;
            lastTofReactionTime = ahora;
            Serial.println(F("✅ [ToF] Frente despejado -> DETENIDO"));
            return;
        }
        if (ahora - tiempoInicioRetroceso > 3000) {
            detener(); cambiarEstado('X'); retrocediendoPorToF = false;
            lastTofReactionTime = ahora;
            Serial.println(F("⏱️ [ToF] Timeout retroceso"));
            return;
        }
        return;
    }

    if (ahora - lastTofReactionTime < TOF_COOLDOWN_MS) return;

    if (obstaculoF) {
        detener(); cambiarEstado('X');
        inSafetyPause = true;
        safetyPauseStartTime = millis();

        velocidadActual = 220;
        targetAngle = filteredAngleZ;
        lastError = 0.0;
        cambiarEstado('S');
        retrocediendoPorToF = true;
        tiempoInicioRetroceso = millis();
        lastCommandTime = millis();
        lastTofReactionTime = millis();
        Serial.print(F("🔙 [ToF FRENTE] Obstáculo a "));
        Serial.print(cache_distF);
        Serial.print(F(" mm (umbral "));
        Serial.print(TOF_FRONT_THRESHOLD_MM);
        Serial.println(F(" mm) -> Retroceso iniciado"));
        return;
    }

    if (obstaculoR) {
        if (estadoMovimiento != 'X') { detener(); cambiarEstado('X'); }
        inSafetyPause = true;
        safetyPauseStartTime = millis();
        lastTofReactionTime = ahora;
        Serial.print(F("👉 [ToF DERECHA] Obstáculo a "));
        Serial.print(cache_distR);
        Serial.print(F(" mm (umbral "));
        Serial.print(TOF_SIDE_THRESHOLD_MM);
        Serial.println(F(" mm) -> Giro evasivo +90°"));
        iniciarGiro(90.0, 250);
        return;
    }

    if (obstaculoL) {
        if (estadoMovimiento != 'X') { detener(); cambiarEstado('X'); }
        inSafetyPause = true;
        safetyPauseStartTime = millis();
        lastTofReactionTime = ahora;
        Serial.print(F("👈 [ToF IZQUIERDA] Obstáculo a "));
        Serial.print(cache_distL);
        Serial.print(F(" mm (umbral "));
        Serial.print(TOF_SIDE_THRESHOLD_MM);
        Serial.println(F(" mm) -> Giro evasivo -90°"));
        iniciarGiro(-90.0, 250);
        return;
    }

    if (obstaculoB) {
        detener();
        cambiarEstado('X');
        inSafetyPause = true;
        safetyPauseStartTime = millis();
        lastTofReactionTime = ahora;
        Serial.print(F("🛑 [ToF ATRÁS] Obstáculo a "));
        Serial.print(cache_distB);
        Serial.print(F(" mm (umbral "));
        Serial.print(TOF_BACK_THRESHOLD_MM);
        Serial.println(F(" mm) -> ALTO TOTAL"));
        return;
    }
}

// ==========================================
// CONTROL DE MOVIMIENTO CON GIRO INCREMENTAL
// ==========================================
void iniciarGiro(float grados, int vel) {
    velocidadActual = constrain(vel, 175, 255);
    gyro.update();
    ultimoAngleZRaw = gyro.getAngleZ();
    gradosGiradosAcumulados = 0.0;
    gradosGiroObjetivo = grados;
    tiempoInicioGiro = millis();
    cambiarEstado('G');
}

void executeMovement(float dt) {
    if (estadoMovimiento == 'W' || estadoMovimiento == 'S') {
        float error = normalizarAngulo(targetAngle - filteredAngleZ);
        correction = 0.0;
        if (abs(error) > deadzone) {
            float derivative = (error - lastError) / dt;
            correction = (Kp * error) + (Kd * derivative);
            float maxCorr = velocidadActual * 0.4;
            correction = constrain(correction, -maxCorr, maxCorr);
        }
        lastError = error;

        int speedLeft = 0, speedRight = 0;
        bool esAdelante = (estadoMovimiento == 'S');

        if (esAdelante) {
            speedLeft  = constrain(velocidadActual + correction, 0, 255);
            speedRight = constrain(velocidadActual - correction, 0, 255);
        } else {
            speedLeft  = constrain(velocidadActual - correction, 0, 255);
            speedRight = constrain(velocidadActual + correction, 0, 255);
        }
        if (speedLeft == 0 && velocidadActual > 0) speedLeft = 10;
        if (speedRight == 0 && velocidadActual > 0) speedRight = 10;

        moverMotorDireccion(M3_RPWM, M3_LPWM, speedLeft, esAdelante);
        moverMotorDireccion(M4_RPWM, M4_LPWM, speedRight, esAdelante);
    }
    else if (estadoMovimiento == 'L') {
        moverMotorDireccion(M3_RPWM, M3_LPWM, velocidadActual, false);
        moverMotorDireccion(M4_RPWM, M4_LPWM, velocidadActual, true);
    }
    else if (estadoMovimiento == 'R') {
        moverMotorDireccion(M3_RPWM, M3_LPWM, velocidadActual, true);
        moverMotorDireccion(M4_RPWM, M4_LPWM, velocidadActual, false);
    }
    else if (estadoMovimiento == 'G') {
        // Timeout de seguridad para evitar giro infinito
        if (millis() - tiempoInicioGiro > TIMEOUT_GIRO_MS) {
            detener();
            targetAngle = filteredAngleZ;
            cambiarEstado('X');
            Serial.println(F("WARN:TIMEOUT_GIRO"));
            return;
        }

        float errorRestante = abs(gradosGiroObjetivo) - abs(gradosGiradosAcumulados);

        if (errorRestante > 0.0) {
            bool girarDerecha = (gradosGiroObjetivo > 0);
            
            // Suavizado proporcional dinámico cerca del objetivo para giro fluido
            int velEfectiva = velocidadActual;
            if (errorRestante < 30.0) {
                velEfectiva = map((int)errorRestante, 0, 30, 160, velocidadActual);
            }

            if (girarDerecha) {
                int sL = constrain((int)(velEfectiva * TRIM_FACTOR), 0, 255);
                moverMotorDireccion(M3_RPWM, M3_LPWM, sL, true);
                moverMotorDireccion(M4_RPWM, M4_LPWM, velEfectiva, false);
            } else {
                moverMotorDireccion(M3_RPWM, M3_LPWM, velEfectiva, false);
                int sR = constrain((int)(velEfectiva * TRIM_FACTOR), 0, 255);
                moverMotorDireccion(M4_RPWM, M4_LPWM, sR, true);
            }
        } else {
            detener();
            targetAngle = filteredAngleZ;
            cambiarEstado('X');
            lastTofReactionTime = millis();
            Serial.println(F("ACK:GIRO_COMPLETADO"));
        }
    }
}

// ==========================================
// PARSERS DE COMANDOS
// ==========================================
void procesarComandoBinario(uint8_t cmd) {
    switch (cmd) {
        case CMD_MOVE: {
            unsigned long t0 = millis();
            while (Serial.available() < 2 && millis() - t0 < 50) {}
            if (Serial.available() < 2) return;
            char sentido = Serial.read();
            uint8_t vel = Serial.read();
            velocidadActual = constrain(vel, 0, 255);
            if (sentido == 'W' || sentido == 'S') {
                gyro.update();
                float rawZ = normalizarAngulo(gyro.getAngleZ() - gyroOffsetZ);
                filteredAngleZ = rawZ;
                targetAngle = rawZ;
                lastError = 0.0;
                cambiarEstado(sentido);
            } else if (sentido == 'L' || sentido == 'R' || sentido == 'X') {
                cambiarEstado(sentido);
            }
            break;
        }
        case CMD_PID: {
            unsigned long t0 = millis();
            while (Serial.available() < 8 && millis() - t0 < 50) {}
            if (Serial.available() < 8) return;
            float kp, kd;
            Serial.readBytes((uint8_t*)&kp, 4);
            Serial.readBytes((uint8_t*)&kd, 4);
            Kp = kp; Kd = kd;
            break;
        }
        case CMD_ANGLE: {
            unsigned long t0 = millis();
            while (Serial.available() < 5 && millis() - t0 < 50) {}
            if (Serial.available() < 5) return;
            float grados;
            uint8_t vel;
            Serial.readBytes((uint8_t*)&grados, 4);
            vel = Serial.read();
            iniciarGiro(grados, vel);
            break;
        }
        case CMD_STOP: detener(); cambiarEstado('X'); break;
        case CMD_FAN: {
            unsigned long t0 = millis();
            while (Serial.available() < 1 && millis() - t0 < 50) {}
            if (Serial.available() > 0) {
                uint8_t estado = Serial.read();
                digitalWrite(pinReleVentilador, estado ? HIGH : LOW);
                fanEncendido = (estado != 0);
                lastFanToggleTime = millis();
            }
            break;
        }
        case CMD_LIGHTS: {
            unsigned long t0 = millis();
            while (Serial.available() < 1 && millis() - t0 < 50) {}
            if (Serial.available() > 0) {
                uint8_t estado = Serial.read();
                digitalWrite(pinReleLuces, estado ? HIGH : LOW);
            }
            break;
        }
        case CMD_REQ_TELEM: enviarTelemetriaBinaria(); break;
        case CMD_HEARTBEAT: break;
    }
}

void procesarComandoASCII(String cmd) {
    cmd.trim();
    if (cmd.length() == 0) return;

    if (cmd.startsWith("MOVE,")) {
        int fc = cmd.indexOf(',');
        int sc = cmd.indexOf(',', fc + 1);
        if (fc != -1 && sc != -1) {
            char sentido = cmd.charAt(fc + 1);
            int vel = cmd.substring(sc + 1).toInt();
            velocidadActual = constrain(vel, 0, 255);
            if (sentido == 'W' || sentido == 'S') {
                gyro.update();
                float rawZ = normalizarAngulo(gyro.getAngleZ() - gyroOffsetZ);
                filteredAngleZ = rawZ;
                targetAngle = rawZ;
                lastError = 0.0;
                cambiarEstado(sentido);
            } else if (sentido == 'L' || sentido == 'R' || sentido == 'X') {
                cambiarEstado(sentido);
            }
        }
    }
    else if (cmd.startsWith("ANGLE,")) {
        int fc = cmd.indexOf(',');
        int sc = cmd.indexOf(',', fc + 1);
        if (fc != -1 && sc != -1) {
            float grados = cmd.substring(fc + 1, sc).toFloat();
            int vel = cmd.substring(sc + 1).toInt();
            iniciarGiro(grados, vel);
        }
    }
    else if (cmd == "STOP" || cmd == "MOVE,X,0") { detener(); cambiarEstado('X'); }
    else if (cmd == "LIGHTS,ON") digitalWrite(pinReleLuces, HIGH);
    else if (cmd == "LIGHTS,OFF") digitalWrite(pinReleLuces, LOW);
    else if (cmd == "FAN,ON") { digitalWrite(pinReleVentilador, HIGH); fanEncendido = true; lastFanToggleTime = millis(); Serial.println(F("ACK:FAN_ON")); }
    else if (cmd == "FAN,OFF") { digitalWrite(pinReleVentilador, LOW); fanEncendido = false; lastFanToggleTime = millis(); Serial.println(F("ACK:FAN_OFF")); }
    else if (cmd == "FAN,AUTO,ON") { fanAutoHabilitado = true; lastFanToggleTime = millis(); Serial.println(F("ACK:FAN_AUTO_ON")); }
    else if (cmd == "FAN,AUTO,OFF") { fanAutoHabilitado = false; digitalWrite(pinReleVentilador, LOW); fanEncendido = false; Serial.println(F("ACK:FAN_AUTO_OFF")); }
    else if (cmd.equalsIgnoreCase("OK ToF") || cmd == "AUTO_TOF,ON" || cmd == "OK_TOF") { 
        autoToFActivo = true; 
        lastTofReactionTime = millis(); 
        Serial.println(F("ACK:OK_TOF"));
        Serial.print(F("📊 [ToF Estado] F=")); Serial.print(cache_distF);
        Serial.print(F("mm | B=")); Serial.print(cache_distB);
        Serial.print(F("mm | L=")); Serial.print(cache_distL);
        Serial.print(F("mm | R=")); Serial.print(cache_distR);
        Serial.print(F("mm | Estado=")); Serial.print(estadoMovimiento);
        Serial.println(F(" | AutoToF=ACTIVO"));
    }
    else if (cmd.equalsIgnoreCase("STOP ToF") || cmd == "AUTO_TOF,OFF" || cmd == "STOP_TOF") { autoToFActivo = false; retrocediendoPorToF = false; detener(); Serial.println(F("ACK:STOP_TOF")); }
    else if (cmd == "TOF,READ" || cmd == "TOF_STATUS") {
        Serial.print(F("📊 [ToF Lecturas] F=")); Serial.print(cache_distF);
        Serial.print(F("mm | B=")); Serial.print(cache_distB);
        Serial.print(F("mm | L=")); Serial.print(cache_distL);
        Serial.print(F("mm | R=")); Serial.print(cache_distR);
        Serial.print(F("mm | Estado=")); Serial.print(estadoMovimiento);
        Serial.print(F(" | AutoToF=")); Serial.println(autoToFActivo ? F("ACTIVO") : F("PAUSADO"));
    }
}

// ==========================================
// TELEMETRÍA
// ==========================================
void enviarTelemetriaBinaria() {
    Telemetria t;
    t.z = filteredAngleZ;
    t.cor = correction;
    t.x = cache_gyroX;
    t.v1 = cache_v1;
    t.v2 = cache_v2;
    t.v3 = cache_v3;
    t.distL = cache_distL;
    t.distR = cache_distR;
    t.distF = cache_distF;
    t.distB = cache_distB;
    Serial.write(TELEM_HEADER1);
    Serial.write(TELEM_HEADER2);
    Serial.write((uint8_t*)&t, sizeof(t));
}

// ==========================================
// UTILIDADES
// ==========================================
float normalizarAngulo(float angulo) {
    while (angulo > 180.0) angulo -= 360.0;
    while (angulo < -180.0) angulo += 360.0;
    return angulo;
}

void cambiarEstado(char nuevoEstado) {
    if (estadoMovimiento == nuevoEstado) return;
    detener();
    estadoMovimiento = nuevoEstado;
    if (estadoMovimiento != 'S') retrocediendoPorToF = false;
    
    if (estadoMovimiento != 'X') {
        if (!releEnergizado) {
            digitalWrite(pinRele, HIGH);
            releEnergizado = true;
            delay(25); // Breve estabilización inicial una sola vez
        }
    } else {
        tiempoInicioReposo = millis();
    }
}

float obtenerVoltaje(int canal) {
    int16_t adc = ads.readADC_SingleEnded(canal);
    return ((adc * 0.000125F) * FACTOR_DIVISOR) * 1.02;
}

void moverMotorDireccion(int rpwm, int lpwm, int velocidad, bool adelante) {
    if (adelante) { analogWrite(rpwm, velocidad); analogWrite(lpwm, 0); }
    else { analogWrite(rpwm, 0); analogWrite(lpwm, velocidad); }
}

void detener() {
    analogWrite(M3_RPWM, 0); analogWrite(M3_LPWM, 0);
    analogWrite(M4_RPWM, 0); analogWrite(M4_LPWM, 0);
}

void gestionarVentiladorBackground(unsigned long ahora) {
    if (!fanAutoHabilitado) return;
    if (fanEncendido) {
        if (ahora - lastFanToggleTime >= FAN_DURATION_ON_MS) {
            digitalWrite(pinReleVentilador, LOW);
            fanEncendido = false;
            lastFanToggleTime = ahora;
            Serial.println(F("❄️ [FAN BG] Ventilador APAGADO"));
        }
    } else {
        if (ahora - lastFanToggleTime >= FAN_INTERVAL_OFF_MS) {
            digitalWrite(pinReleVentilador, HIGH);
            fanEncendido = true;
            lastFanToggleTime = ahora;
            Serial.println(F("💨 [FAN BG] Ventilador ENCENDIDO"));
        }
    }
}
