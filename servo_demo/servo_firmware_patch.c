/* USER CODE BEGIN Header */
/**
  ******************************************************************************
  * @file           : main.c
  * @brief          : STM32F446RE Master Closed-Loop Servo Motion Controller
  *                   Controls Leadshine ELD2-RS7020B via Modbus RTU (USART1 @ 115200 8N2)
  *                   PC Communication via USB-VCP (USART2 @ 115200 8N1)
  *                   Slave Address: 0x03
  ******************************************************************************
  */
/* USER CODE END Header */
/* Includes ------------------------------------------------------------------*/
#include "main.h"

/* Private includes ----------------------------------------------------------*/
/* USER CODE BEGIN Includes */
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
/* USER CODE END Includes */

/* Private typedef -----------------------------------------------------------*/
/* USER CODE BEGIN PTD */
typedef enum {
    MODE_IDLE = 0,
    MODE_P2P,
    MODE_CONTINUOUS
} MotionMode_t;
/* USER CODE END PTD */

/* Private define ------------------------------------------------------------*/
/* USER CODE BEGIN PD */
#define MODBUS_SLAVE_ADDR       0x03     /* Leadshine Drive Slave Address is 0x03 */
#define MODBUS_POLY             0xA001
#define CMD_BUFFER_SIZE         64
#define ENC_RX_BUF_SIZE         16       /* 9-byte Modbus response + margin */
#define CTRL_PERIOD_MS          20       /* 50 Hz Master Control Loop (20 ms) */
#define TELEMETRY_PERIOD_MS     50       /* 20 Hz Telemetry to PC (50 ms) */
#define CPR_DEFAULT             10000.0f /* 10,000 counts per revolution */
/* USER CODE END PD */

/* Private macro -------------------------------------------------------------*/
/* USER CODE BEGIN PM */
/* USER CODE END PM */

/* Private variables ---------------------------------------------------------*/
UART_HandleTypeDef huart1;
UART_HandleTypeDef huart2;
DMA_HandleTypeDef hdma_usart1_rx;
DMA_HandleTypeDef hdma_usart1_tx;

/* USER CODE BEGIN PV */
/* Motion State */
static volatile MotionMode_t g_mode              = MODE_IDLE;
static volatile int32_t      g_actual_counts     = 0;
static volatile int32_t      g_target_counts     = 0;
static volatile int32_t      g_p2p_final_target  = 0;
static float                 g_cont_target_float = 0.0f;
static float                 g_target_vel_rpm    = 0.0f;
static int16_t               g_max_rpm           = 1500;
static uint16_t              current_acc         = 200;
static uint16_t              current_dec         = 200;
static float                 g_p2p_dir           = 1.0f;

/* PID + Feedforward Gains */
static float g_kp           = 2.5f;
static float g_ki           = 0.25f;
static float g_kd           = 0.01f;
static float g_integral_err = 0.0f;
static float g_last_err     = 0.0f;
static const float CTRL_DT  = 0.020f; /* 20 ms */

/* PC Link USART2 RX Buffer */
static uint8_t  uart2_rx_byte = 0;
static char     uart2_rx_buf[CMD_BUFFER_SIZE];
static uint8_t  uart2_rx_idx  = 0;
static char     cmd_pending[CMD_BUFFER_SIZE];
static volatile bool cmd_ready = false;

/* Modbus DMA Buffer & Bus State */
static uint8_t  enc_rx_buffer[ENC_RX_BUF_SIZE];
static uint8_t  enc_req_frame[8];
static volatile uint8_t encoder_bus_busy = 0;
static volatile bool    g_enc_new_data   = false;
static uint32_t last_enc_poll_tick       = 0;
/* USER CODE END PV */

/* Private function prototypes -----------------------------------------------*/
void SystemClock_Config(void);
static void MX_GPIO_Init(void);
static void MX_DMA_Init(void);
static void MX_USART2_UART_Init(void);
static void MX_USART1_UART_Init(void);
/* USER CODE BEGIN PFP */
static uint16_t modbus_crc(const uint8_t *data, uint16_t length);
static void     append_crc(uint8_t *frame, uint16_t len);
static void     modbus_send_motor(uint8_t *frame, uint16_t len);
static void     Leadshine_Enable(void);
static void     Leadshine_Send_Start(int16_t vel);
static void     Leadshine_Send_Stop(void);
static void     Leadshine_Send_VelOnly(int16_t vel);
static void     Poll_Encoder_DMA(void);
static void     Execute_PID_Step(void);
static void     PC_Print(const char *msg);
static void     Process_PC_Command(char *cmd);
/* USER CODE END PFP */

/* Private user code ---------------------------------------------------------*/
/* USER CODE BEGIN 0 */

/* Standard Modbus CRC-16 */
static uint16_t modbus_crc(const uint8_t *data, uint16_t length)
{
    uint16_t crc = 0xFFFF;
    for (uint16_t i = 0; i < length; i++) {
        crc ^= data[i];
        for (uint8_t j = 0; j < 8; j++) {
            if (crc & 0x0001) crc = (crc >> 1) ^ MODBUS_POLY;
            else              crc >>= 1;
        }
    }
    return crc;
}

static void append_crc(uint8_t *frame, uint16_t len)
{
    uint16_t crc = modbus_crc(frame, len);
    frame[len]     = (uint8_t)(crc & 0xFF);
    frame[len + 1] = (uint8_t)(crc >> 8);
}

static void modbus_send_motor(uint8_t *frame, uint16_t len)
{
    encoder_bus_busy = 1;
    HAL_UART_Transmit(&huart1, frame, len, 50);
    HAL_Delay(5); /* Modbus inter-frame gap */
    encoder_bus_busy = 0;
}

/* Enable Leadshine Servo (Forced Enable / Servo-ON: Pr4.05 = 0x0083) */
static void Leadshine_Enable(void)
{
    uint8_t frame[8];
    uint8_t en[] = {MODBUS_SLAVE_ADDR, 0x06, 0x04, 0x05, 0x00, 0x83};
    memcpy(frame, en, 6);
    append_crc(frame, 6);
    modbus_send_motor(frame, 8);
}

/* Enable & Arm Leadshine Motor with velocity profile */
static void Leadshine_Send_Start(int16_t vel)
{
    uint8_t frame[8];
    uint8_t en[]    = {MODBUS_SLAVE_ADDR, 0x06, 0x04, 0x05, 0x00, 0x83}; /* Motor Enable / Servo-ON */
    uint8_t mode[]  = {MODBUS_SLAVE_ADDR, 0x06, 0x62, 0x00, 0x00, 0x02}; /* Velocity Mode */
    uint8_t vel_f[] = {MODBUS_SLAVE_ADDR, 0x06, 0x62, 0x03,
                       (uint8_t)((uint16_t)vel >> 8),
                       (uint8_t)((uint16_t)vel & 0xFF)};
    uint8_t acc[]   = {MODBUS_SLAVE_ADDR, 0x06, 0x62, 0x04,
                       (uint8_t)(current_acc >> 8),
                       (uint8_t)(current_acc & 0xFF)};
    uint8_t dec[]   = {MODBUS_SLAVE_ADDR, 0x06, 0x62, 0x05,
                       (uint8_t)(current_dec >> 8),
                       (uint8_t)(current_dec & 0xFF)};
    uint8_t start[] = {MODBUS_SLAVE_ADDR, 0x06, 0x60, 0x02, 0x00, 0x10}; /* Arm / Run */

    uint8_t *cmds[] = {en, mode, vel_f, acc, dec, start};

    for (int i = 0; i < 6; i++) {
        memcpy(frame, cmds[i], 6);
        append_crc(frame, 6);
        modbus_send_motor(frame, 8);
    }
}

/* Stop Leadshine Motor */
static void __attribute__((unused)) Leadshine_Send_Stop(void)
{
    uint8_t frame[8];
    uint8_t stop[] = {MODBUS_SLAVE_ADDR, 0x06, 0x60, 0x02, 0x00, 0x40};
    memcpy(frame, stop, 6);
    append_crc(frame, 6);
    modbus_send_motor(frame, 8);
}

/* Fast Velocity Update: writes only 0x6203 */
static void Leadshine_Send_VelOnly(int16_t vel)
{
    uint8_t frame[8];
    uint8_t vel_f[] = {MODBUS_SLAVE_ADDR, 0x06, 0x62, 0x03,
                       (uint8_t)((uint16_t)vel >> 8),
                       (uint8_t)((uint16_t)vel & 0xFF)};
    memcpy(frame, vel_f, 6);
    append_crc(frame, 6);
    modbus_send_motor(frame, 8);
}

/* Trigger non-blocking encoder read request (FC03 to 0x602C) */
static void Poll_Encoder_DMA(void)
{
    uint32_t now = HAL_GetTick();

    /* Safety watchdog: auto-release bus if slave took >50ms or failed */
    if (encoder_bus_busy && (now - last_enc_poll_tick >= 50)) {
        encoder_bus_busy = 0;
        HAL_UARTEx_ReceiveToIdle_DMA(&huart1, enc_rx_buffer, ENC_RX_BUF_SIZE);
        __HAL_DMA_DISABLE_IT(&hdma_usart1_rx, DMA_IT_HT);
    }

    if (!encoder_bus_busy) {
        encoder_bus_busy = 1;
        last_enc_poll_tick = now;
        HAL_UART_Transmit(&huart1, enc_req_frame, 8, 10);
    }
}

/* Execute PID + Velocity Feedforward calculation and dispatch velocity command */
static void Execute_PID_Step(void)
{
    if (g_mode == MODE_IDLE) {
        return;
    }

    /* Single-Shot (P2P) Mode: Deterministic deceleration to destination */
    if (g_mode == MODE_P2P) {
        int32_t rem = g_p2p_final_target - g_actual_counts;
        int32_t dist = (rem >= 0) ? rem : -rem;

        /* Target Reached or destination crossed: STOP IMMEDIATELY */
        if (dist <= 30 || (g_p2p_dir > 0 && rem <= 0) || (g_p2p_dir < 0 && rem >= 0)) {
            Leadshine_Send_VelOnly(0);
            g_mode          = MODE_IDLE;
            g_target_counts = g_p2p_final_target;
            g_integral_err  = 0.0f;
            PC_Print("OK: P2P COMPLETE\r\n");
            return;
        }

        /* Proportional deceleration zone: within 3500 counts (~126 deg) */
        const float DECEL_ZONE = 3500.0f;
        float v_cmd = g_target_vel_rpm;

        if ((float)dist < DECEL_ZONE) {
            v_cmd = g_target_vel_rpm * ((float)dist / DECEL_ZONE);
            if (v_cmd < 15.0f) v_cmd = 15.0f; /* Creep floor to ensure arrival */
        }

        float total_rpm = g_p2p_dir * v_cmd;

        /* Saturation Clamp */
        if (total_rpm > (float)g_max_rpm)  total_rpm = (float)g_max_rpm;
        if (total_rpm < -(float)g_max_rpm) total_rpm = -(float)g_max_rpm;

        /* Send live velocity to drive */
        Leadshine_Send_VelOnly((int16_t)total_rpm);
        return;
    }

    /* Continuous Mode: ramp target position forward at fixed velocity */
    if (g_mode == MODE_CONTINUOUS) {
        float counts_per_tick = (g_target_vel_rpm * CPR_DEFAULT / 60.0f) * CTRL_DT;
        g_cont_target_float += counts_per_tick;
        g_target_counts = (int32_t)g_cont_target_float;
        float feedforward_rpm = g_target_vel_rpm;

        /* Error Calculation */
        float error = (float)(g_target_counts - g_actual_counts);

        /* Integral with Anti-Windup */
        g_integral_err += error * CTRL_DT;
        if (g_integral_err > 300.0f)  g_integral_err = 300.0f;
        if (g_integral_err < -300.0f) g_integral_err = -300.0f;

        /* Derivative */
        float derivative = (error - g_last_err) / CTRL_DT;
        g_last_err = error;

        /* PID + Feedforward velocity output */
        float pid_rpm = (g_kp * (error / 100.0f)) + (g_ki * (g_integral_err / 100.0f)) + (g_kd * derivative);
        float total_rpm = pid_rpm + feedforward_rpm;

        /* Saturation Clamp */
        if (total_rpm > (float)g_max_rpm)  total_rpm = (float)g_max_rpm;
        if (total_rpm < -(float)g_max_rpm) total_rpm = -(float)g_max_rpm;

        /* Send live velocity to drive (maintains holding torque) */
        Leadshine_Send_VelOnly((int16_t)total_rpm);
    }
}

/* Send text response to PC / PuTTY */
static void PC_Print(const char *msg)
{
    HAL_UART_Transmit(&huart2, (uint8_t *)msg, strlen(msg), 20);
}

/* Parse PC / PuTTY Commands */
static void Process_PC_Command(char *cmd)
{
    /* Trim leading whitespace */
    while (*cmd && isspace((unsigned char)*cmd)) cmd++;

    /* Trim trailing whitespace */
    int clen = strlen(cmd);
    while (clen > 0 && isspace((unsigned char)cmd[clen - 1])) {
        cmd[--clen] = '\0';
    }

    if (clen == 0) return;

    /* Single-Shot move: SET_P2P:<counts>:<max_rpm> */
    if (strncmp(cmd, "SET_P2P:", 8) == 0) {
        char *p_counts = strtok(cmd + 8, ":");
        char *p_rpm    = strtok(NULL, ":");
        if (p_counts) {
            int32_t final_target = atol(p_counts);
            int r = 500;
            if (p_rpm) {
                int parsed_r = atoi(p_rpm);
                if (parsed_r > 0 && parsed_r <= 3000) r = parsed_r;
            }
            g_max_rpm = (int16_t)r;

            int32_t diff = final_target - g_actual_counts;
            int32_t dist = (diff >= 0) ? diff : -diff;
            if (dist <= 30) {
                g_target_counts = final_target;
                Leadshine_Send_VelOnly(0);
                g_mode = MODE_IDLE;
                PC_Print("OK: P2P COMPLETE\r\n");
                return;
            }

            g_p2p_final_target  = final_target;
            g_target_counts     = final_target;
            g_p2p_dir           = (diff > 0) ? 1.0f : -1.0f;
            g_target_vel_rpm    = (float)r;
            g_integral_err      = 0.0f;
            g_last_err          = 0.0f;
            g_mode              = MODE_P2P;

            /* Always ensure motor is enabled with holding torque and start */
            Leadshine_Enable();
            Leadshine_Send_Start((int16_t)(g_p2p_dir * (float)r));
            PC_Print("OK: P2P MOVE STARTED\r\n");
        }
    }
    /* Continuous tracking move: SET_CONT:<rpm> */
    else if (strncmp(cmd, "SET_CONT:", 9) == 0) {
        float vel = (float)atof(cmd + 9);
        if (vel >= -3000.0f && vel <= 3000.0f) {
            g_target_vel_rpm    = vel;
            g_cont_target_float = (float)g_actual_counts;
            g_target_counts     = g_actual_counts;
            g_max_rpm           = 3000;
            g_integral_err      = 0.0f;
            g_last_err          = 0.0f;
            g_mode              = MODE_CONTINUOUS;

            Leadshine_Enable();
            Leadshine_Send_Start((int16_t)vel);
            PC_Print("OK: CONTINUOUS TRACKING STARTED\r\n");
        }
    }
    /* Update Control / PID parameters: SET_PID:<kp>:<ki>:<kd> */
    else if (strncmp(cmd, "SET_PID:", 8) == 0) {
        char *p_kp = strtok(cmd + 8, ":");
        char *p_ki = strtok(NULL, ":");
        char *p_kd = strtok(NULL, ":");
        if (p_kp && p_ki && p_kd) {
            float kp = (float)atof(p_kp);
            float ki = (float)atof(p_ki);
            float kd = (float)atof(p_kd);
            if (kp >= 0.0f && kp <= 50.0f && ki >= 0.0f && ki <= 20.0f && kd >= 0.0f && kd <= 10.0f) {
                g_kp = kp;
                g_ki = ki;
                g_kd = kd;
                g_integral_err = 0.0f;
                char ack[80];
                snprintf(ack, sizeof(ack), "OK: PID UPDATED Kp=%.2f Ki=%.2f Kd=%.3f\r\n", g_kp, g_ki, g_kd);
                PC_Print(ack);
            } else {
                PC_Print("ERR: PID GAINS OUT OF RANGE\r\n");
            }
        }
    }
    /* Query PID parameters */
    else if (strcmp(cmd, "GET_PID") == 0) {
        char resp[80];
        snprintf(resp, sizeof(resp), "OK: PID Kp=%.2f Ki=%.2f Kd=%.3f\r\n", g_kp, g_ki, g_kd);
        PC_Print(resp);
    }
    /* Simple PuTTY START command: START:<rpm> */
    else if (strncmp(cmd, "START:", 6) == 0) {
        float vel = (float)atof(cmd + 6);
        g_target_vel_rpm    = vel;
        g_cont_target_float = (float)g_actual_counts;
        g_target_counts     = g_actual_counts;
        g_max_rpm           = 3000;
        g_mode              = MODE_CONTINUOUS;
        Leadshine_Enable();
        Leadshine_Send_Start((int16_t)vel);
        PC_Print("OK: MOTOR STARTED\r\n");
    }
    /* Simple PuTTY START */
    else if (strcmp(cmd, "START") == 0) {
        g_target_vel_rpm    = 300.0f;
        g_cont_target_float = (float)g_actual_counts;
        g_target_counts     = g_actual_counts;
        g_max_rpm           = 3000;
        g_mode              = MODE_CONTINUOUS;
        Leadshine_Enable();
        Leadshine_Send_Start(300);
        PC_Print("OK: MOTOR STARTED @ 300 RPM\r\n");
    }
    /* STOP command (preserves holding torque) */
    else if (strcmp(cmd, "STOP") == 0) {
        g_mode = MODE_IDLE;
        g_target_counts     = g_actual_counts;
        g_cont_target_float = (float)g_actual_counts;
        g_integral_err      = 0.0f;
        Leadshine_Send_VelOnly(0);
        PC_Print("OK: MOTOR STOPPED (HOLDING TORQUE ACTIVE)\r\n");
    }
    /* Explicit ENABLE command */
    else if (strcmp(cmd, "ENABLE") == 0) {
        Leadshine_Enable();
        PC_Print("OK: MOTOR ENABLED (Pr4.05 = 0x0083)\r\n");
    }
    /* Instant Hardware Sanity Test */
    else if (strcmp(cmd, "TEST") == 0) {
        PC_Print("RUNNING MOTOR SANITY TEST (300 RPM for 2s)...\r\n");
        Leadshine_Enable();
        Leadshine_Send_Start(300);
        HAL_Delay(2000);
        Leadshine_Send_VelOnly(0);
        PC_Print("TEST COMPLETE (HOLDING TORQUE ACTIVE)\r\n");
    }
    else {
        char err[64];
        snprintf(err, sizeof(err), "ERR: UNKNOWN COMMAND '%s'\r\n", cmd);
        PC_Print(err);
    }
}

/* USART1 DMA+Idle Callback: Modbus Encoder Response */
void HAL_UARTEx_RxEventCallback(UART_HandleTypeDef *huart, uint16_t Size)
{
    if (huart->Instance == USART1) {
        if (Size == 9) {
            uint16_t rx_crc  = ((uint16_t)enc_rx_buffer[8] << 8) | enc_rx_buffer[7];
            uint16_t calc_crc = modbus_crc(enc_rx_buffer, 7);
            if (rx_crc == calc_crc && enc_rx_buffer[0] == MODBUS_SLAVE_ADDR && enc_rx_buffer[1] == 0x03) {
                uint16_t hi = ((uint16_t)enc_rx_buffer[3] << 8) | enc_rx_buffer[4];
                uint16_t lo = ((uint16_t)enc_rx_buffer[5] << 8) | enc_rx_buffer[6];
                g_actual_counts = (int32_t)(((uint32_t)hi << 16) | lo);
                g_enc_new_data = true; /* Flag for main thread control loop */
            }
        }
        /* Re-arm DMA and release bus */
        HAL_UARTEx_ReceiveToIdle_DMA(&huart1, enc_rx_buffer, ENC_RX_BUF_SIZE);
        __HAL_DMA_DISABLE_IT(&hdma_usart1_rx, DMA_IT_HT);
        encoder_bus_busy = 0;
    }
}

/* USART2 RX Byte Interrupt Callback (PC Link) */
void HAL_UART_RxCpltCallback(UART_HandleTypeDef *huart)
{
    if (huart->Instance == USART2) {
        if (uart2_rx_byte == '\n' || uart2_rx_byte == '\r') {
            if (uart2_rx_idx > 0) {
                uart2_rx_buf[uart2_rx_idx] = '\0';
                strncpy(cmd_pending, uart2_rx_buf, CMD_BUFFER_SIZE - 1);
                cmd_pending[CMD_BUFFER_SIZE - 1] = '\0';
                cmd_ready = true;
                uart2_rx_idx = 0;
            }
        } else if (uart2_rx_byte == 8 || uart2_rx_byte == 127) { /* Backspace */
            if (uart2_rx_idx > 0) {
                uart2_rx_idx--;
            }
        } else if (uart2_rx_idx < CMD_BUFFER_SIZE - 1) {
            uart2_rx_buf[uart2_rx_idx++] = (char)uart2_rx_byte;
        }
        HAL_UART_Receive_IT(&huart2, &uart2_rx_byte, 1);
    }
}

/* Error recovery */
void HAL_UART_ErrorCallback(UART_HandleTypeDef *huart)
{
    if (huart->Instance == USART1) {
        __HAL_UART_CLEAR_OREFLAG(huart);
        __HAL_UART_CLEAR_NEFLAG(huart);
        __HAL_UART_CLEAR_FEFLAG(huart);
        HAL_UARTEx_ReceiveToIdle_DMA(&huart1, enc_rx_buffer, ENC_RX_BUF_SIZE);
        __HAL_DMA_DISABLE_IT(&hdma_usart1_rx, DMA_IT_HT);
        encoder_bus_busy = 0;
    }
    else if (huart->Instance == USART2) {
        __HAL_UART_CLEAR_OREFLAG(huart);
        __HAL_UART_CLEAR_NEFLAG(huart);
        __HAL_UART_CLEAR_FEFLAG(huart);
        __HAL_UART_CLEAR_PEFLAG(huart);
        HAL_UART_Receive_IT(&huart2, &uart2_rx_byte, 1);
    }
}

/* USER CODE END 0 */

/**
  * @brief  The application entry point.
  * @retval int
  */
int main(void)
{
  /* USER CODE BEGIN 1 */

  /* USER CODE END 1 */

  /* MCU Configuration--------------------------------------------------------*/

  /* Reset of all peripherals, Initializes the Flash interface and the Systick. */
  HAL_Init();

  /* USER CODE BEGIN Init */

  /* USER CODE END Init */

  /* Configure the system clock */
  SystemClock_Config();

  /* USER CODE BEGIN SysInit */

  /* USER CODE END SysInit */

  /* Initialize all configured peripherals */
  MX_GPIO_Init();
  MX_DMA_Init();
  MX_USART2_UART_Init();
  MX_USART1_UART_Init();

  /* USER CODE BEGIN 2 */
  /* Build static encoder request frame (FC03, Read 2 regs from 0x602C for Slave MODBUS_SLAVE_ADDR) */
  {
      uint8_t base[6] = {MODBUS_SLAVE_ADDR, 0x03, 0x60, 0x2C, 0x00, 0x02};
      memcpy(enc_req_frame, base, 6);
      append_crc(enc_req_frame, 6);
  }

  /* Arm USART1 DMA listener for encoder Modbus responses */
  HAL_UARTEx_ReceiveToIdle_DMA(&huart1, enc_rx_buffer, ENC_RX_BUF_SIZE);
  __HAL_DMA_DISABLE_IT(&hdma_usart1_rx, DMA_IT_HT);

  /* Arm USART2 interrupt reception for PC commands */
  HAL_UART_Receive_IT(&huart2, &uart2_rx_byte, 1);

  uint32_t last_ctrl_tick      = HAL_GetTick();
  uint32_t last_telemetry_tick = HAL_GetTick();

  /* Automatically enable motor on boot (Pr4.05 = 0x0083) */
  Leadshine_Enable();

  PC_Print("\r\n=========================================\r\n");
  PC_Print("STM32 MASTER SERVO CONTROLLER READY (Slave 0x03)\r\n");
  PC_Print("Type START, STOP, ENABLE, or TEST to control motor\r\n");
  PC_Print("=========================================\r\n");
  /* USER CODE END 2 */

  /* Infinite loop */
  /* USER CODE BEGIN WHILE */
  while (1)
  {
    /* USER CODE END WHILE */

    /* USER CODE BEGIN 3 */
    /* Process incoming PC commands */
    if (cmd_ready) {
        cmd_ready = false;
        Process_PC_Command(cmd_pending);
    }

    /* Execute PID step safely in main loop context when fresh encoder data arrives */
    if (g_enc_new_data) {
        g_enc_new_data = false;
        if (g_mode != MODE_IDLE) {
            Execute_PID_Step();
        }
    }

    uint32_t now = HAL_GetTick();

    /* 50 Hz Master Control Loop (every 20 ms) -> triggers encoder poll */
    if (now - last_ctrl_tick >= CTRL_PERIOD_MS) {
        last_ctrl_tick = now;
        Poll_Encoder_DMA();
    }

    /* 20 Hz Telemetry to PC / PuTTY (every 50 ms) */
    if (now - last_telemetry_tick >= TELEMETRY_PERIOD_MS) {
        last_telemetry_tick = now;
        char tx[48];
        int len = snprintf(tx, sizeof(tx), "E:%ld\r\nT:%ld\r\n", (long)g_actual_counts, (long)g_target_counts);
        HAL_UART_Transmit(&huart2, (uint8_t *)tx, len, 10);
    }
  }
  /* USER CODE END 3 */
}

/**
  * @brief System Clock Configuration
  * @retval None
  */
void SystemClock_Config(void)
{
  RCC_OscInitTypeDef RCC_OscInitStruct = {0};
  RCC_ClkInitTypeDef RCC_ClkInitStruct = {0};

  /** Configure the main internal regulator output voltage
  */
  __HAL_RCC_PWR_CLK_ENABLE();
  __HAL_PWR_VOLTAGESCALING_CONFIG(PWR_REGULATOR_VOLTAGE_SCALE3);

  /** Initializes the RCC Oscillators according to the specified parameters
  * in the RCC_OscInitTypeDef structure.
  */
  RCC_OscInitStruct.OscillatorType = RCC_OSCILLATORTYPE_HSI;
  RCC_OscInitStruct.HSIState = RCC_HSI_ON;
  RCC_OscInitStruct.HSICalibrationValue = RCC_HSICALIBRATION_DEFAULT;
  RCC_OscInitStruct.PLL.PLLState = RCC_PLL_ON;
  RCC_OscInitStruct.PLL.PLLSource = RCC_PLLSOURCE_HSI;
  RCC_OscInitStruct.PLL.PLLM = 16;
  RCC_OscInitStruct.PLL.PLLN = 336;
  RCC_OscInitStruct.PLL.PLLP = RCC_PLLP_DIV4;
  RCC_OscInitStruct.PLL.PLLQ = 2;
  RCC_OscInitStruct.PLL.PLLR = 2;
  if (HAL_RCC_OscConfig(&RCC_OscInitStruct) != HAL_OK)
  {
    Error_Handler();
  }

  /** Initializes the CPU, AHB and APB buses clocks
  */
  RCC_ClkInitStruct.ClockType = RCC_CLOCKTYPE_HCLK|RCC_CLOCKTYPE_SYSCLK
                              |RCC_CLOCKTYPE_PCLK1|RCC_CLOCKTYPE_PCLK2;
  RCC_ClkInitStruct.SYSCLKSource = RCC_SYSCLKSOURCE_PLLCLK;
  RCC_ClkInitStruct.AHBCLKDivider = RCC_SYSCLK_DIV1;
  RCC_ClkInitStruct.APB1CLKDivider = RCC_HCLK_DIV2;
  RCC_ClkInitStruct.APB2CLKDivider = RCC_HCLK_DIV1;

  if (HAL_RCC_ClockConfig(&RCC_ClkInitStruct, FLASH_LATENCY_2) != HAL_OK)
  {
    Error_Handler();
  }
}

/**
  * @brief USART1 Initialization Function (Leadshine Modbus RTU — 115200 8N2)
  * @param None
  * @retval None
  */
static void MX_USART1_UART_Init(void)
{

  /* USER CODE BEGIN USART1_Init 0 */

  /* USER CODE END USART1_Init 0 */

  /* USER CODE BEGIN USART1_Init 1 */

  /* USER CODE END USART1_Init 1 */
  huart1.Instance = USART1;
  huart1.Init.BaudRate = 115200;
  huart1.Init.WordLength = UART_WORDLENGTH_8B;
  huart1.Init.StopBits = UART_STOPBITS_2; /* Modbus RTU 8N2 */
  huart1.Init.Parity = UART_PARITY_NONE;
  huart1.Init.Mode = UART_MODE_TX_RX;
  huart1.Init.HwFlowCtl = UART_HWCONTROL_NONE;
  huart1.Init.OverSampling = UART_OVERSAMPLING_16;
  if (HAL_UART_Init(&huart1) != HAL_OK)
  {
    Error_Handler();
  }
  /* USER CODE BEGIN USART1_Init 2 */

  /* USER CODE END USART1_Init 2 */

}

/**
  * @brief USART2 Initialization Function (PC USB-VCP Link — 115200 8N1)
  * @param None
  * @retval None
  */
static void MX_USART2_UART_Init(void)
{

  /* USER CODE BEGIN USART2_Init 0 */

  /* USER CODE END USART2_Init 0 */

  /* USER CODE BEGIN USART2_Init 1 */

  /* USER CODE END USART2_Init 1 */
  huart2.Instance = USART2;
  huart2.Init.BaudRate = 115200;
  huart2.Init.WordLength = UART_WORDLENGTH_8B;
  huart2.Init.StopBits = UART_STOPBITS_1;
  huart2.Init.Parity = UART_PARITY_NONE;
  huart2.Init.Mode = UART_MODE_TX_RX;
  huart2.Init.HwFlowCtl = UART_HWCONTROL_NONE;
  huart2.Init.OverSampling = UART_OVERSAMPLING_16;
  if (HAL_UART_Init(&huart2) != HAL_OK)
  {
    Error_Handler();
  }
  /* USER CODE BEGIN USART2_Init 2 */

  /* USER CODE END USART2_Init 2 */

}

/**
  * Enable DMA controller clock
  */
static void MX_DMA_Init(void)
{

  /* DMA controller clock enable */
  __HAL_RCC_DMA2_CLK_ENABLE();

  /* DMA interrupt init */
  /* DMA2_Stream2_IRQn interrupt configuration */
  HAL_NVIC_SetPriority(DMA2_Stream2_IRQn, 0, 0);
  HAL_NVIC_EnableIRQ(DMA2_Stream2_IRQn);
  /* DMA2_Stream7_IRQn interrupt configuration */
  HAL_NVIC_SetPriority(DMA2_Stream7_IRQn, 0, 0);
  HAL_NVIC_EnableIRQ(DMA2_Stream7_IRQn);

}

/**
  * @brief GPIO Initialization Function
  * @param None
  * @retval None
  */
static void MX_GPIO_Init(void)
{
  GPIO_InitTypeDef GPIO_InitStruct = {0};
  /* USER CODE BEGIN MX_GPIO_Init_1 */

  /* USER CODE END MX_GPIO_Init_1 */

  /* GPIO Ports Clock Enable */
  __HAL_RCC_GPIOC_CLK_ENABLE();
  __HAL_RCC_GPIOH_CLK_ENABLE();
  __HAL_RCC_GPIOA_CLK_ENABLE();
  __HAL_RCC_GPIOB_CLK_ENABLE();

  /*Configure GPIO pin Output Level */
  HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_RESET);

  /*Configure GPIO pin : B1_Pin */
  GPIO_InitStruct.Pin = B1_Pin;
  GPIO_InitStruct.Mode = GPIO_MODE_IT_FALLING;
  GPIO_InitStruct.Pull = GPIO_NOPULL;
  HAL_GPIO_Init(B1_GPIO_Port, &GPIO_InitStruct);

  /*Configure GPIO pin : LD2_Pin */
  GPIO_InitStruct.Pin = LD2_Pin;
  GPIO_InitStruct.Mode = GPIO_MODE_OUTPUT_PP;
  GPIO_InitStruct.Pull = GPIO_NOPULL;
  GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_LOW;
  HAL_GPIO_Init(LD2_GPIO_Port, &GPIO_InitStruct);

  /* USER CODE BEGIN MX_GPIO_Init_2 */

  /* USER CODE END MX_GPIO_Init_2 */
}

/* USER CODE BEGIN 4 */

/* USER CODE END 4 */

/**
  * @brief  This function is executed in case of error occurrence.
  * @retval None
  */
void Error_Handler(void)
{
  /* USER CODE BEGIN Error_Handler_Debug */
  __disable_irq();
  while (1)
  {
  }
  /* USER CODE END Error_Handler_Debug */
}

#ifdef USE_FULL_ASSERT
/**
  * @brief  Reports the name of the source file and the source line number
  *         where the assert_param error has occurred.
  * @param  file: pointer to the source file name
  * @param  line: assert_param error line source number
  * @retval None
  */
void assert_failed(uint8_t *file, uint32_t line)
{
  /* USER CODE BEGIN 6 */
  /* USER CODE END 6 */
}
#endif /* USE_FULL_ASSERT */
