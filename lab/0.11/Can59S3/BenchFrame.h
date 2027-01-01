// Pulse capture for an isolated, repeatedly transmitting ECU. All times in us.
// The RMT receiver stops on a long plateau. Only accept standard data frames
// with verified stuff bits, CRC and delimiter. Never deduce an ACK from silence.
#pragma once
#include <stdint.h>
struct BenchFrame {
  uint8_t bits[156], payload[8], dlc;
  unsigned size=0, id=0;
  bool ack=false;
  bool pulse(bool level, unsigned us, unsigned period) {
    if (size==0 && level) return true; // wait for falling SOF
    unsigned n=(us+period/2)/period;
    if (!n || size+n>sizeof bits || (n<7 && (us*10+period*4<n*period*10 || us*10>n*period*10+period*4))) return false;
    while(n--) bits[size++]=level;
    return true;
  }
  bool decode(bool endedHigh) {
    // At an idle timeout the last (recessive) plateau can be missing or
    // shortened in the RMT buffer. Pad only after a hardware idle timeout.
    if (!endedHigh || size<32 || bits[0]) return false;
    unsigned measured=size;
    while(size<sizeof bits && size<measured+10) bits[size++]=1;
    unsigned prev=2, run=0, pos=0, wanted=19, crc=0;
    uint8_t v[98]={};
    for(unsigned i=0;i<wanted;i++) {
      if(pos>=size) return false;
      unsigned b=v[i]=bits[pos++];
      run=b==prev?run+1:1;
      prev=b;
      if(run==5) {
        if(pos>=size || bits[pos]==b) return false;
        prev=bits[pos++]; run=1;
      }
      if(i==18) {
        if(v[12] || v[13] || v[14]) return false;
        dlc=(v[15]<<3)|(v[16]<<2)|(v[17]<<1)|v[18];
        if(dlc>8) return false;
        wanted=19+8*dlc+15;
      }
      // CRC-15/CAN including the received CRC has zero residue.
      unsigned fb=(crc>>14)^b;
      crc=((crc<<1)&0x7fff)^(fb?0x4599:0);
    }
    if(crc || pos>measured+4 || pos+2>size || !bits[pos++]) return false;
    ack=!bits[pos++];
    if(ack) {
      if(pos>measured || pos+8>size) return false;
      for(int i=0;i<8;i++) if(!bits[pos++]) return false;
    }
    for(unsigned i=1;i<=11;i++) id=(id<<1)|v[i];
    for(unsigned i=0;i<dlc;i++) {
      unsigned x=0;
      for(unsigned j=0;j<8;j++) x=(x<<1)|v[19+i*8+j];
      payload[i]=x;
    }
    return true;
  }
};
