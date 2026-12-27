"""Optional code checks with both the stock Fiat file and the ST4s file.
Run with two positional paths. CPU32 word table reads use exact points only.
"""
import sys,hashlib
from pathlib import Path
from emulate_load import emu,execute,rd,wr,reg,put,tbl,UC_HOOK_CODE
from unicorn.m68k_const import *
from verify import MOTO,check
from load_model import locator
m=Path(sys.argv[2]).read_bytes()
check(hashlib.sha256(m).hexdigest()==MOTO,'wrong ST4s image')
check(m[0x8854:0x894e]==emu.mem_read(0xb984,250),'different lookup helper')
emu.mem_write(0,m)
emu.reg_write(UC_M68K_REG_A5,0x44934)
for pc in [0x889e,0x88d6,0x8924]:emu.hook_add(UC_HOOK_CODE,tbl,begin=pc,end=pc)
throttle=[rd(0x39d70+2*i)for i in range(20)]
for i in range(20):
    wr(0x44caa,rd(0x3a18a+2*i))
    put(UC_M68K_REG_A1,0x44caa)
    put(UC_M68K_REG_A2,0x44c6e)
    put(UC_M68K_REG_A3,0x44cae)
    execute(0xad32,0xad9a)
    value=rd(0x3a1b2+2*i)
    check(rd(0x44c6e)==value and rd(0x44d74)==locator(throttle,value),'ST4s throttle',i)
print('PASS ST4s 20 ADC to throttle point conversions and main throttle coordinate generation.')
emu.ctl_remove_cache(0x5ca2,0x5cbe)
for j in range(32):
    wr(0x4fe04,rd(0x39d98+j*2))
    execute(0x5cbe,0x5cd8)
    for i,x in enumerate(throttle):
        wr(0x4fe04,x)
        execute(0x5ca2,0x5cbc)
        k=2*(j*20+i)
        execute(0x4328,0x434a)
        check(reg(UC_M68K_REG_D4)&65535==rd(0x38028+k),'ST4s fuel',j,i)
        execute(0x109aa,0x109d0)
        check(reg(UC_M68K_REG_D2)&65535==rd(0x3c2ec+k),'ST4s spark',j,i)
print('PASS ST4s 640 direct fuel and spark cell pairs on the throttle and speed coordinates.')
for i in range(16):
    wr(0x4fe04,rd(0x39dd8+2*i))
    execute(0x5cda,0x5cf4)
    execute(0x10bea,0x10c0e)
    check(all(rd(0x449d2+2*j)==rd(0x3c2a8+2*i) for j in range(4)),'ST4s voltage',i)
    wr(0x4fe04,rd(0x39e4c+2*i))
    execute(0x5d4a,0x5d64)
    execute(0x609a,0x60b2)
    check(rd(0x44d2a)==rd(0x39ed0+2*i),'ST4s temperature',i)
print('PASS ST4s voltage curve 3C2A8 and temperature curve 39ED0, 16 points each.')
for s in [0,1]:
    for speed in [0,9000,9999,10000,10001,10199,10200,10201,11000]:
        put(UC_M68K_REG_A2,0x44cd8)
        wr(0x44cd8,speed)
        emu.mem_write(0x44ce2,bytes([s]))
        execute(0xa3e0,0xa40a)
        check(rd(0x44ce2,1)==int(speed>=10000 if s else speed>10200),'ST4s speed',s,speed)
print('PASS ST4s speed flag across 18 input and prior-state combinations.')
