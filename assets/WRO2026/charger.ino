#include "MeMegaPi.h"
#include <Wire.h>
#include <Adafruit_VL53L0X.h>
#include <SoftwareSerial.h>
#include "DFRobotDFPlayerMini.h"

// ==========================================
// CONFIGURACIÓN DE HARDWARE - LEDs RGB
// ==========================================
const int LED1_R = 7;
const int LED1_G = 8;
const int LED1_B = 11;

const int LED2_R = 6;
const int LED2_G = 9;
const int LED2_B = 3;

const int LED3_R = 4;
const int LED3_G = 5;
const int LED3_B = 2;

const int rxdf = A4;
const int txdf = A5;

SoftwareSerial dfSerial(txdf, rxdf);
DFRobotDFPlayerMini myDFPlayer;
bool dfPlayerListo = false;

// ==========================================
// SENSOR VL53L0X
// ==========================================
Adafruit_VL53L0X lox = Adafruit_VL53L0X();
bool sensorOK = false;

// [FIX] Pin XSHUT del VL53L0X para reset físico
const int XSHUT_PIN = 42;

// Detección de congelamiento y fallos I2C
uint16_t ultimaDistanciaLeida = 0;
uint16_t contadorMismaDistancia = 0;
const uint16_t MAX_MISMAS_LECTURAS = 30;          // ~6s a 5 lecturas/s
uint8_t contadorFallosI2C = 0;
const uint8_t MAX_FALLOS_I2C = 5;
unsigned long ultimoIntentoReinitSensor = 0;
const unsigned long COOLDOWN_REINIT_SENSOR = 5000;

// ==========================================
// MODOS Y ESTADOS DEL SISTEMA
// ==========================================
enum ModoOperacion {
  MODO_A,
  MODO_B
};

ModoOperacion modoActual = MODO_B;

enum EstadoSistema {
  ESPERANDO_COMANDO,
  ESPERANDO_ACOPLAMIENTO,
  ACOPLADO_CARGANDO,
  CARGA_COMPLETADA
};

EstadoSistema estadoActual = ESPERANDO_COMANDO;

// ==========================================
// VARIABLES DE CONTROL
// ==========================================
unsigned long tiempoInicioCarga = 0;
const unsigned long DURACION_CARGA = 5000;
bool cargando = false;
bool ledsEncendidos = false;

// ==========================================
// MODO B - re-begin() SIN ACK (no bloqueante)
// ==========================================
const uint16_t UMBRAL_DISTANCIA_B_MM = 300;
const unsigned long DURACION_MAX_AUDIO_B = 15000;
const unsigned long COOLDOWN_AUDIO_B = 2000;
const unsigned long MARGEN_BEGIN_PLAY_MS = 300;
const unsigned long TIMEOUT_BEGIN_MS = 2000;

enum EstadoAudioB {
  AUDIO_IDLE,
  AUDIO_BEGIN_ENVIADO,
  AUDIO_REPRODUCIENDO
};

EstadoAudioB estadoAudioB = AUDIO_IDLE;
unsigned long tiempoBeginDF = 0;
unsigned long tiempoInicioAudioB = 0;
unsigned long ultimoFinAudioB = 0;
bool primerAudioReproducido = false;

unsigned long ultimoEnvioDistancia = 0;
const unsigned long INTERVALO_ENVIO_DISTANCIA = 200;

// ==========================================
// COMANDOS BLUETOOTH
// ==========================================
#define CMD_ACOPLAR 'A'
#define CMD_MODO_B  'B'
#define CMD_ESTADO  'E'

void activarModoB();
void verificarModoB();
bool iniciarDFPlayer(bool esperarACK);
void resetFisicoSensor();
bool leerSensorConRecuperacion(uint16_t &distancia);

void setup() {
  pinMode(LED1_R, OUTPUT);
  pinMode(LED1_G, OUTPUT);
  pinMode(LED1_B, OUTPUT);

  pinMode(LED2_R, OUTPUT);
  pinMode(LED2_G, OUTPUT);
  pinMode(LED2_B, OUTPUT);

  pinMode(LED3_R, OUTPUT);
  pinMode(LED3_G, OUTPUT);
  pinMode(LED3_B, OUTPUT);

  encenderLEDsRojo();
  apagarTodosLEDs();

  Serial.begin(115200);
  Serial3.begin(115200);
  dfSerial.begin(9600);

  Serial.println("=== INICIO ===");

  dfPlayerListo = iniciarDFPlayer(true);

  // [FIX] Reset físico del sensor vía XSHUT al arrancar
  pinMode(XSHUT_PIN, OUTPUT);
  digitalWrite(XSHUT_PIN, LOW);
  delay(10);
  digitalWrite(XSHUT_PIN, HIGH);
  delay(10);

  sensorOK = lox.begin(0x29);
  if (!sensorOK) {
    Serial.println("ERROR: sensor VL53L0X no detectado. El sistema sigue sin sensor.");
  } else {
    lox.setMeasurementTimingBudgetMicroSeconds(200000);
    lox.startRangeContinuous();
    Serial.println("VL53L0X inicializado correctamente (modo continuo)");
  }

  modoActual = MODO_B;
  Serial.println("Sistema iniciado en MODO B por defecto (30cm -> Pista 1)");
}

bool iniciarDFPlayer(bool esperarACK) {
  if (myDFPlayer.begin(dfSerial, esperarACK, false)) {
    myDFPlayer.volume(30);
    Serial.println(esperarACK ? "DFPlayer OK (con ACK)" : "DFPlayer OK (sin ACK)");
    return true;
  }
  Serial.println("DFPlayer no responde");
  return false;
}

// [FIX] Reset físico del sensor vía XSHUT
void resetFisicoSensor() {
  Serial.println("[SENSOR] Reset físico vía XSHUT...");
  digitalWrite(XSHUT_PIN, LOW);
  delay(10);
  digitalWrite(XSHUT_PIN, HIGH);
  delay(10);
  sensorOK = lox.begin(0x29);
  if (sensorOK) {
    lox.setMeasurementTimingBudgetMicroSeconds(200000);
    lox.startRangeContinuous();
    Serial.println("[SENSOR] Reset físico OK");
  } else {
    Serial.println("[SENSOR] Reset físico FALLÓ");
  }
  contadorMismaDistancia = 0;
  contadorFallosI2C = 0;
}

// [FIX] Lectura en modo continuo con recuperación por XSHUT
bool leerSensorConRecuperacion(uint16_t &distancia) {
  if (!sensorOK) return false;

  if (!lox.isRangeComplete()) return false;

  uint16_t d = lox.readRange();

  if (d == 8190 || d == 8191) {
    contadorFallosI2C++;
    if (contadorFallosI2C >= MAX_FALLOS_I2C) {
      unsigned long ahora = millis();
      if (ahora - ultimoIntentoReinitSensor >= COOLDOWN_REINIT_SENSOR) {
        ultimoIntentoReinitSensor = ahora;
        resetFisicoSensor();
      }
    }
    return false;
  }
  if (d < 20 || d > 2000) return false;

  contadorFallosI2C = 0;

  if (d == ultimaDistanciaLeida) {
    contadorMismaDistancia++;
    if (contadorMismaDistancia >= MAX_MISMAS_LECTURAS) {
      unsigned long ahora = millis();
      if (ahora - ultimoIntentoReinitSensor >= COOLDOWN_REINIT_SENSOR) {
        ultimoIntentoReinitSensor = ahora;
        Serial.println("[SENSOR] Lectura congelada -> reset físico");
        resetFisicoSensor();
      }
      return false;
    }
  } else {
    contadorMismaDistancia = 0;
  }

  ultimaDistanciaLeida = d;
  distancia = d;
  return true;
}

void loop() {
  if (Serial3.available() > 0) {
    char comando = Serial3.read();
    procesarComando(comando);
  }

  if (modoActual == MODO_B) {
    verificarModoB();
    return;
  }

  switch (estadoActual) {
    case ESPERANDO_ACOPLAMIENTO:
      verificarDistanciaAcoplamiento();
      break;

    case ACOPLADO_CARGANDO:
      verificarProgresoCarga();
      break;

    case CARGA_COMPLETADA:
      verificarDesacoplamiento();
      break;

    case ESPERANDO_COMANDO:
      break;
  }
}

void procesarComando(char cmd) {
  if (cmd == '\n' || cmd == '\r' || cmd == ' ') {
    return;
  }

  switch (cmd) {
    case CMD_ACOPLAR:
      modoActual = MODO_A;
      estadoAudioB = AUDIO_IDLE;
      iniciarAcoplamiento();
      break;

    case CMD_MODO_B:
      activarModoB();
      break;

    case CMD_ESTADO:
      enviarEstado();
      break;

    default:
      Serial.print("Carácter recibido (ASCII): ");
      Serial.println((int)cmd);
      Serial3.println("Comando no reconocido");
      break;
  }
}

void activarModoB() {
  modoActual = MODO_B;
  estadoActual = ESPERANDO_COMANDO;
  cargando = false;
  ledsEncendidos = false;
  estadoAudioB = AUDIO_IDLE;
  resetFisicoSensor();
  apagarTodosLEDs();
  Serial.println("Modo B activado");
  Serial3.println("modo_b_activo");
}

void verificarModoB() {
  unsigned long tiempoActual = millis();

  switch (estadoAudioB) {

    case AUDIO_BEGIN_ENVIADO:
      if (tiempoActual - tiempoBeginDF > TIMEOUT_BEGIN_MS) {
        Serial.println("Timeout en BEGIN_ENVIADO -> volviendo a IDLE");
        estadoAudioB = AUDIO_IDLE;
        ultimoFinAudioB = tiempoActual;
        break;
      }
      if (tiempoActual - tiempoBeginDF >= MARGEN_BEGIN_PLAY_MS) {
        if (dfPlayerListo) {
          myDFPlayer.play(1);
          Serial.println("play(1) enviado tras begin()");
        }
        estadoAudioB = AUDIO_REPRODUCIENDO;
        tiempoInicioAudioB = tiempoActual;
        Serial3.println("reproduciendo_grabacion_1");
      }
      break;

    case AUDIO_REPRODUCIENDO:
      if (tiempoActual - tiempoInicioAudioB >= DURACION_MAX_AUDIO_B) {
        estadoAudioB = AUDIO_IDLE;
        ultimoFinAudioB = tiempoActual;
        primerAudioReproducido = true;
        Serial.println("Fin audio Modo B (timeout)");
        Serial3.println("audio_b_fin");
      }
      break;

    case AUDIO_IDLE:
    default:
      break;
  }

  uint16_t distancia = 0;
  bool medicionValida = leerSensorConRecuperacion(distancia);

  if (medicionValida &&
      (tiempoActual - ultimoEnvioDistancia >= INTERVALO_ENVIO_DISTANCIA)) {
    Serial3.print("DIST:");
    Serial3.println(distancia);
    ultimoEnvioDistancia = tiempoActual;

    Serial.print("[MODO B] Distancia: ");
    Serial.print(distancia);
    Serial.println(" mm");
  }

  if (medicionValida &&
      estadoAudioB == AUDIO_IDLE &&
      distancia <= UMBRAL_DISTANCIA_B_MM &&
      (!primerAudioReproducido ||
       (tiempoActual - ultimoFinAudioB >= COOLDOWN_AUDIO_B))) {

    Serial.println("Re-begin() del DFPlayer antes de play (sin ACK)...");
    dfPlayerListo = iniciarDFPlayer(false);
    tiempoBeginDF = tiempoActual;
    estadoAudioB = AUDIO_BEGIN_ENVIADO;
  }
}

void iniciarAcoplamiento() {
  Serial.println("Iniciando proceso de acoplamiento...");
  estadoActual = ESPERANDO_ACOPLAMIENTO;
  apagarTodosLEDs();
  ledsEncendidos = false;
  Serial3.println("Modo acoplamiento activado");
}

void verificarDistanciaAcoplamiento() {
  uint16_t distancia;
  if (!leerSensorConRecuperacion(distancia)) return;

  unsigned long tiempoActual = millis();
  if (tiempoActual - ultimoEnvioDistancia >= INTERVALO_ENVIO_DISTANCIA) {
    Serial3.print("DIST:");
    Serial3.println(distancia);
    ultimoEnvioDistancia = tiempoActual;

    Serial.print("Distancia: ");
    Serial.print(distancia);
    Serial.println(" mm");
  }

  if (distancia >= 30 && distancia <= 50) {
    if (!ledsEncendidos) {
      Serial.println("Robot detectado! Encendiendo LEDs...");
      encenderLEDsRojo();
      ledsEncendidos = true;
      iniciarCarga();
    }
  } else {
    if (ledsEncendidos) {
      Serial.println("Robot fuera de rango. Apagando LEDs...");
      apagarTodosLEDs();
      ledsEncendidos = false;
      estadoActual = ESPERANDO_ACOPLAMIENTO;
    }
  }
}

void iniciarCarga() {
  Serial.println("¡Robot acoplado! Iniciando carga...");
  estadoActual = ACOPLADO_CARGANDO;
  tiempoInicioCarga = millis();
  cargando = true;
}

void verificarProgresoCarga() {
  uint16_t distancia;
  if (leerSensorConRecuperacion(distancia)) {
    if (distancia > 100) {
      Serial.print("Robot se alejó! Distancia: ");
      Serial.print(distancia);
      Serial.println(" mm");
      cancelarCarga();
      return;
    }
  }

  unsigned long tiempoTranscurrido = millis() - tiempoInicioCarga;

  if (tiempoTranscurrido >= DURACION_CARGA) {
    completarCarga();
  } else {
    static unsigned long ultimoReporte = 0;
    if (millis() - ultimoReporte >= 5000) {
      int porcentaje = (tiempoTranscurrido * 100) / DURACION_CARGA;
      Serial.print("Progreso de carga: ");
      Serial.print(porcentaje);
      Serial.println("%");
      ultimoReporte = millis();
    }
  }
}

void completarCarga() {
  Serial.println("¡Carga completada!");
  estadoActual = CARGA_COMPLETADA;
  cargando = false;
  encenderLEDsVerde();
  Serial3.println("cargado");
}

void verificarDesacoplamiento() {
  uint16_t distancia;
  if (!leerSensorConRecuperacion(distancia)) return;

  if (distancia > 100) {
    Serial.print("Robot desacoplado! Distancia: ");
    Serial.print(distancia);
    Serial.println(" mm");

    apagarTodosLEDs();
    ledsEncendidos = false;
    estadoActual = ESPERANDO_COMANDO;
    Serial3.println("esperando_comando");
  }
}

void cancelarCarga() {
  Serial.println("Carga cancelada - robot se alejó");
  apagarTodosLEDs();
  ledsEncendidos = false;
  cargando = false;
  estadoActual = ESPERANDO_ACOPLAMIENTO;
  Serial3.println("carga_cancelada");
}

void enviarEstado() {
  if (modoActual == MODO_B) {
    bool repro = (estadoAudioB == AUDIO_REPRODUCIENDO);
    Serial3.println(repro ? "modo_b_reproduciendo" : "modo_b_esperando");
    Serial.println(repro ? "Estado enviado: modo_b_reproduciendo"
                         : "Estado enviado: modo_b_esperando");
    return;
  }

  String respuesta;

  switch (estadoActual) {
    case ESPERANDO_COMANDO:
      respuesta = "esperando_comando";
      break;

    case ESPERANDO_ACOPLAMIENTO:
      respuesta = "esperando_acoplamiento";
      break;

    case ACOPLADO_CARGANDO:
      respuesta = "cargando";
      break;

    case CARGA_COMPLETADA:
      respuesta = "cargado";
      break;
  }

  Serial3.println(respuesta);
  Serial.print("Estado enviado: ");
  Serial.println(respuesta);
}

// ==========================================
// FUNCIONES DE CONTROL DE LEDs
// ==========================================
void encenderLEDsRojo() {
  analogWrite(LED1_R, 255);
  analogWrite(LED1_G, 0);
  analogWrite(LED1_B, 0);

  analogWrite(LED2_R, 255);
  analogWrite(LED2_G, 0);
  analogWrite(LED2_B, 0);

  analogWrite(LED3_R, 255);
  analogWrite(LED3_G, 0);
  analogWrite(LED3_B, 0);
}

void encenderLEDsVerde() {
  analogWrite(LED1_R, 0);
  analogWrite(LED1_G, 255);
  analogWrite(LED1_B, 0);

  analogWrite(LED2_R, 255);
  analogWrite(LED2_G, 255);
  analogWrite(LED2_B, 255);

  analogWrite(LED3_R, 0);
  analogWrite(LED3_G, 0);
  analogWrite(LED3_B, 255);
}

void apagarTodosLEDs() {
  analogWrite(LED1_R, 0);
  analogWrite(LED1_G, 0);
  analogWrite(LED1_B, 0);

  analogWrite(LED2_R, 0);
  analogWrite(LED2_G, 0);
  analogWrite(LED2_B, 0);

  analogWrite(LED3_R, 0);
  analogWrite(LED3_G, 0);
  analogWrite(LED3_B, 0);
}
