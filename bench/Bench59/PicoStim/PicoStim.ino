// Raspberry Pi Pico (RP2040), Earle Philhower Arduino-Pico core.
// Logic outputs ONLY. Simulated wheel for bench testing, not a Fiat profile.
#include <Arduino.h>
#include <Wire.h>
#include <hardware/pio.h>
#include <hardware/clocks.h>
#include <atomic>

constexpr uint basePin = 2;  // GPIO2 marker, GPIO3 crank, GPIO4 cam, GPIO5 spare
constexpr int firstTooth = 0; // 0.5 degree ticks AFTER cyl 1 TDC, modulo 720. Calibrate!
constexpr bool useDac = false;  // read README before enabling
constexpr int address = 0x60;
uint32_t pattern[180];   // 720 crank degrees, 8 half-degree steps per word
std::atomic<bool> ready(false);
uint machine;
uint entry;
uint32_t stallBit;
int currentRpm=0;

bool cam(int t) {
  // Replace with measured cam-high windows within 0..1439 half-degree ticks.
  return false; // no simulated cam until configured
}
void setup1() {
  while (!ready.load()) tight_loop_contents();
}
void loop1() {
  // Feed one complete 720 degree cycle. Hardware sets timing.
  for (uint32_t word : pattern) pio_sm_put_blocking(pio0,machine,word);
}
void setup() {
  Serial.begin(115200);
  Serial.setTimeout(100);
  if (useDac) {
    Wire.setSDA(0); Wire.setSCL(1); Wire.begin();
  }
  for(int t=0;t<1440;t++){
    int phase=(t+720-firstTooth)%720;
    bool tooth=(phase<58*12 && phase%12<6); // example 60-2, 50% duty
    uint32_t bits=(t<4 ? 1u:0u) | (tooth?2u:0u) | (cam(t)?4u:0u);
    pattern[t/8] |= bits << (4*(t%8));
  }
  machine=pio_claim_unused_sm(pio0,true);
  stallBit=1u << (PIO_FDEBUG_TXSTALL_LSB+machine);
  const uint16_t code=uint16_t(pio_encode_out(pio_pins,4) | pio_encode_delay(3));
  const pio_program_t prog={&code,1,-1,0};
  entry=pio_add_program(pio0,&prog);
  for(uint i=0;i<4;i++) pio_gpio_init(pio0,basePin+i);
  auto c=pio_get_default_sm_config();
  sm_config_set_out_pins(&c,basePin,4);
  sm_config_set_out_shift(&c,true,true,32);
  sm_config_set_fifo_join(&c,PIO_FIFO_JOIN_TX);
  sm_config_set_wrap(&c,entry,entry);
  pio_sm_init(pio0,machine,entry,&c);
  pio_sm_set_consecutive_pindirs(pio0,machine,basePin,4,true);
  ready.store(true);
}
void loop() {
  if(!Serial.available())return;
  String s=Serial.readStringUntil('\n'); s.trim();
  int v;
  if(s=="?"){
    Serial.printf("rpm %d stall %u\n",currentRpm,unsigned((pio0->fdebug & stallBit)!=0));
    return;
  }
  if(s=="STOP"){
    pio_sm_set_enabled(pio0,machine,false);
    pio_sm_set_pins_with_mask(pio0,machine,0,15u<<basePin);
    Serial.println("Stopped. DAC unchanged. Reset Pico before restart.");
    currentRpm=-1;return;
  }
  if(currentRpm<0)return;
  char extra;
  if(sscanf(s.c_str(),"R %d %c",&v,&extra)==1 && v>=100 && v<=7200){
    // 12 ticks/s per rpm, 4 PIO clocks per tick.
    pio_sm_set_clkdiv(pio0,machine,float(clock_get_hz(clk_sys))/(48.0f*v));
    if(!currentRpm){
      while(!pio_sm_is_tx_fifo_full(pio0,machine))tight_loop_contents();
      pio0->fdebug=stallBit;
      pio_sm_set_enabled(pio0,machine,true);
    }
    currentRpm=v;
    Serial.println("OK"); return;
  }
  char ch;
  if(useDac && sscanf(s.c_str(),"%c %d %c",&ch,&v,&extra)==2 &&
      (ch=='A'||ch=='B') && v>=0 && v<=4095){
    // MCP4728 volatile multi-write, VDD reference, normal mode, immediate update.
    Wire.beginTransmission(address);
    Wire.write(uint8_t(0x40 | ((ch-'A')<<1)));
    Wire.write(uint8_t(v>>8)); Wire.write(uint8_t(v));
    Serial.println(Wire.endTransmission()==0 ? "DAC ACK":"DAC ERROR");return;
  }
  Serial.println("R 100..7200 | ? | STOP | A/B 0..4095 if DAC enabled");
}
