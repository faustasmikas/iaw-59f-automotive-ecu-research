// 59F Lab 0.10 | ESP32-S3 passive Classical CAN logger, Arduino ESP32 3.3.7.
// Project bench: do NOT connect the TJA1050. See CAN.md for RX circuit.
// GPIO4 accepts 3.3 V logic only, HIGH when recessive. Leave GPIO5 free.
// BENCH_PULSES 1 captures the isolated ECU even when nobody acknowledges.
// Set 0 for TWAI listen-only with a compatible receiver on a working network.
#ifndef BENCH_PULSES
#define BENCH_PULSES 1
#endif
#include "BenchFrame.h"
#include <driver/rmt_rx.h>
// Both UART0 and native USB Serial/JTAG carry the same output. No host commands.
#include <Arduino.h>
#include <HWCDC.h>
#include <driver/twai.h>
#include <esp_timer.h>
#include <esp_random.h>

#if !CONFIG_IDF_TARGET_ESP32S3 || !ARDUINO_USB_MODE
#error "Choose ESP32S3 Dev Module, USB Mode Hardware CDC and JTAG."
#endif
#if ARDUINO_USB_CDC_ON_BOOT
#define Native HWCDCSerial
#else
static HWCDC Native;
#endif

// Change and upload again only if independently measured.
#define CAN_KBIT 50
#if CAN_KBIT == 50
static const twai_timing_config_t timing = TWAI_TIMING_CONFIG_50KBITS();
#elif CAN_KBIT == 100
static const twai_timing_config_t timing = TWAI_TIMING_CONFIG_100KBITS();
#else
#error "Select 50 or 100 kbit/s."
#endif

static uint32_t bootTag;
static uint64_t countFrames;
static bool started;
static int64_t nextStatus;
static char packet[144];

// CRC-16/XMODEM covers text before '*'. Torn records are detectable on the PC.
static void publish(int n) {
  if (n <= 0 || n > int(sizeof(packet)) - 7) return;
  uint16_t crc = 0;
  for (int i = 0; i < n; i++) {
    crc ^= uint16_t(uint8_t(packet[i])) << 8;
    for (int k = 0; k < 8; k++) {
      crc = (crc << 1) ^ ((crc & 0x8000) ? 0x1021 : 0);
    }
  }
  snprintf(packet + n, 7, "*%04X\n", unsigned(crc));
  const size_t size = n + 6;
  auto bytes = reinterpret_cast<const uint8_t*>(packet);
  // Never wait on a stalled or unplugged native endpoint. Count every frame
  // before serial output so a host can detect gaps independently per port.
  if (Native && Native.availableForWrite() >= int(size)) Native.write(bytes, size);
  Serial0.write(bytes, size);
}

#if BENCH_PULSES
static rmt_channel_handle_t channel;
static rmt_receive_config_t rxConfig;
static rmt_symbol_word_t pulses[96];
static QueueHandle_t ready;
static uint32_t rejected;
static bool doneReceiving(rmt_channel_handle_t, const rmt_rx_done_event_data_t *evt, void*) {
  BaseType_t wake=pdFALSE;
  size_t n=evt->num_symbols;
  xQueueSendFromISR(ready,&n,&wake);
  return wake==pdTRUE;
}
static bool arm() {
  return rmt_receive(channel,pulses,sizeof(pulses),&rxConfig)==ESP_OK;
}
static bool beginPulseInput() {
  ready=xQueueCreate(1,sizeof(size_t));
  rmt_rx_channel_config_t cfg={};
  cfg.gpio_num=GPIO_NUM_4;
  cfg.clk_src=RMT_CLK_SRC_DEFAULT;
  cfg.resolution_hz=1000000;
  cfg.mem_block_symbols=96;
  rxConfig.signal_range_min_ns=2000;
  rxConfig.signal_range_max_ns=10000000/CAN_KBIT; // 10 bit times
  rmt_rx_event_callbacks_t cb={};
  cb.on_recv_done=doneReceiving;
  return ready && rmt_new_rx_channel(&cfg,&channel)==ESP_OK &&
    rmt_rx_register_event_callbacks(channel,&cb,nullptr)==ESP_OK &&
    rmt_enable(channel)==ESP_OK && arm();
}
#endif

void setup() {
  Serial0.setTxBufferSize(4096);
  Serial0.begin(921600);
#if !ARDUINO_USB_CDC_ON_BOOT
  Native.setTxBufferSize(4096);
  Native.begin(921600);
#endif
  Native.setTxTimeoutMs(2);
  bootTag = esp_random();
#if BENCH_PULSES
  started=beginPulseInput();
#else
  twai_general_config_t config = TWAI_GENERAL_CONFIG_DEFAULT(
      GPIO_NUM_5, GPIO_NUM_4, TWAI_MODE_LISTEN_ONLY);
  config.tx_queue_len = 0;
  config.rx_queue_len = 256;
  const twai_filter_config_t filter = TWAI_FILTER_CONFIG_ACCEPT_ALL();
  started = twai_driver_install(&config, &timing, &filter) == ESP_OK &&
            twai_start() == ESP_OK;
#endif
}

void loop() {
  int64_t now = esp_timer_get_time();
  if (now >= nextStatus) {
    twai_status_info_t s = {};
#if BENCH_PULSES
    bool ok=started;
    s.bus_error_count=rejected;
#else
    bool ok = started && twai_get_status_info(&s) == ESP_OK && s.state == TWAI_STATE_RUNNING;
#endif
    publish(snprintf(packet, sizeof(packet), "L1,S,%llu,%lld,%08X,%u,%u,%u,%u,%s,%s",
        (unsigned long long)countFrames, (long long)now, unsigned(bootTag), unsigned(CAN_KBIT),
        unsigned(s.rx_missed_count), unsigned(s.rx_overrun_count), unsigned(s.bus_error_count),
        ok ? "OK" : "FAULT", BENCH_PULSES ? "PULSE" : "TWAI"));
    nextStatus = now + 500000;
  }
  if (!started) { delay(25); return; }
  twai_message_t msg = {};
  char kind='F';
#if BENCH_PULSES
  size_t n=0;
  if(!xQueueReceive(ready,&n,pdMS_TO_TICKS(10))) return;
  now=esp_timer_get_time();
  bool idle=gpio_get_level(GPIO_NUM_4);
  rmt_symbol_word_t copy[96];
  if(n>0 && n<96) memcpy(copy,pulses,n*sizeof(*pulses));
  started=arm();
  if(n==0) return;
  if(n>=96) { rejected++; return; }
  BenchFrame b;
  bool clean=true;
  for(size_t i=0;i<n;i++) {
    auto w=copy[i];
    if(!w.duration0) break;
    clean &= b.pulse(w.level0,w.duration0,1000/CAN_KBIT);
    if(!w.duration1) break;
    clean &= b.pulse(w.level1,w.duration1,1000/CAN_KBIT);
  }
  if(!b.size) return;
  if(!clean || !b.decode(idle)) { rejected++; return; }
  kind=b.ack?'K':'A';
  msg.identifier=b.id;
  msg.data_length_code=b.dlc;
  memcpy(msg.data,b.payload,b.dlc);
#else
  esp_err_t result = twai_receive(&msg, pdMS_TO_TICKS(10));
  if (result != ESP_OK) {
    if (result != ESP_ERR_TIMEOUT) delay(10);
    return;
  }
  now = esp_timer_get_time();
#endif
  countFrames++;
  char data[17] = {};
  static const char digits[] = "0123456789ABCDEF";
  if (!msg.rtr) {
    for (unsigned i = 0; i < msg.data_length_code && i < 8; i++) {
      data[2*i] = digits[msg.data[i] >> 4];
      data[2*i+1] = digits[msg.data[i] & 15];
    }
  }
  publish(snprintf(packet, sizeof(packet), "L1,%c,%llu,%lld,%X,%c%s,%u,%s", kind,
      (unsigned long long)countFrames, (long long)now, unsigned(msg.identifier),
      msg.extd ? 'X' : 'S', msg.rtr ? "R" : "", unsigned(msg.data_length_code), data));
}
