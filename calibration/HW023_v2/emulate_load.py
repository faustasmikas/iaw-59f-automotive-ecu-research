"""Optional independent check. Requires unicorn 2.1.4 and the unmodified Fiat file.
Executes only short arithmetic sections, with exact-grid CPU32 TBLUW substituted.
"""
import sys,hashlib,struct
from pathlib import Path
from unicorn import Uc, UC_ARCH_M68K, UC_MODE_BIG_ENDIAN, UC_HOOK_CODE
from unicorn.m68k_const import *
from load_model import compute, P,N,A,W
rom=Path(sys.argv[1]).read_bytes()
if hashlib.sha256(rom).hexdigest()!='6a179092fa7844303f0c9ee012203fc7e147af6b4ffe667acb7f55e27a97af4b':sys.exit("Wrong input file")
emu=Uc(UC_ARCH_M68K,UC_MODE_BIG_ENDIAN)
emu.ctl_set_cpu_model(UC_CPU_M68K_M68020)
emu.mem_map(0,0x50000)
emu.mem_write(0,rom)
emu.reg_write(UC_M68K_REG_A5,0x40022)
reg=emu.reg_read
put=emu.reg_write
def rd(p,n=2):return int.from_bytes(emu.mem_read(p,n),'big')
def wr(p,x):emu.mem_write(p,x.to_bytes(2,'big'))
def execute(start,stop):
    put(UC_M68K_REG_A7,0x4fe00)
    try:emu.emu_start(start,stop,count=2600)
    except Exception as e:raise RuntimeError('execution failed at '+hex(reg(UC_M68K_REG_PC))) from e
    if reg(UC_M68K_REG_PC)!=stop:raise ValueError(('execution bound',hex(reg(UC_M68K_REG_PC))))
def tbl(u,pc,size,user):
    index=reg(UC_M68K_REG_D0)&0xffff
    if index&255:raise ValueError('Non-grid index')
    p=reg(UC_M68K_REG_A0)+2*(index>>8)
    put(UC_M68K_REG_D0,rd(p))
    put(UC_M68K_REG_PC,pc+4)
for addr in (0xb9ce,0xba06):
    emu.hook_add(UC_HOOK_CODE,tbl,begin=addr,end=addr)
def trial(p,n,t,c,b):
    for ram,val in [(0x45170,p),(0x4523c,n),(0x45160,t),(0x45166,c),(0x4516e,b)]:wr(ram,val)
    # Enter the original breakpoint search routines with the respective samples.
    for value,entry,stop in [(p,0x7aa6,0x7ad6),(n,0x7a1a,0x7a70),(t,0x7ad8,0x7af0),(c,0x7b0c,0x7b3c)]:
        wr(0x4fe04,value)
        execute(entry,stop)
    execute(0x10456,0x10496)
    put(UC_M68K_REG_A1,0x4516e)
    put(UC_M68K_REG_A3,0xba96)
    execute(0x11062,0x11198)
    execute(0x26ba0,0x26be4)
    predicted=compute(p,n,t,c,b)
    for k,ram in [('load_4518C',0x4518c),('coordinate_4560A',0x4560a),('scaled_45188',0x45188),('rate_4519C',0x4519c),('pid04_byte',0x44701)]:
        got=rd(ram,1 if k=='pid04_byte' else 2)
        if got!=predicted[k]:raise ValueError((p,n,t,c,b,k,got,predicted[k]))
if __name__=='__main__':
    count=0
    for t,c,b in [(t,c,1010) for t in A for c in W]+[(0,10,600),(150,150,1036),(80,120,1013)]:
        for n in N:
            for p in P:
                trial(p,n,t,c,b)
                count+=1
    print('PASS',count,'stock grid cases, five RAM results per case. Unicorn M68020 executes the ROM segments with CPU32 TBLUW at exact breakpoints supplied by the script.')
