"""Python 3 with unicorn 2.1.4. Run python check_vss.py path_to_stock_file.bin"""
import sys,hashlib
from pathlib import Path
from unicorn import Uc, UC_ARCH_M68K, UC_MODE_BIG_ENDIAN, UC_HOOK_CODE
from unicorn.m68k_const import *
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
def b(a,v):emu.mem_write(a,bytes([v]))
def by(a):return rd(a,1)
def l(a,v):emu.mem_write(a,v.to_bytes(4,'big'))
def base():
 emu.mem_write(0x40000,bytes(0x10000))
 put(UC_M68K_REG_A5,0x40022)
 b(0x450b0,1)
emu.mem_map(0xfff000,0x1000)
def receive(raw,flag=0):
 wr(0x4fe04,5)
 emu.mem_write(0xfff156,raw.to_bytes(2,'big')+bytes([flag,7,0,0,0,0]))
 execute(0x1252e,0x12624)
 assert (rd(0x4513e),by(0x45140),by(0x45141))==(raw,flag>>7,7)
base()
print('CAN ID, DLC',hex(rd(0x3c4b2)),by(0x3c4b4))
receive(500,128)
n=0
for raw in range(2501):
 receive(raw)
 for period in (0,1234,20000):
  b(0x4525c,1)
  l(0x452e2,period)
  execute(0xea4a,0xea5c)
  execute(0xf3ee,0xf5ca)
  assert (rd(0x45242),by(0x4525c))==(raw//10,int(raw>=40))
  n+=1
 if raw in (0,39,40,500,753):print('raw',raw,rd(0x45242),by(0x4525c))
print('PASSED conversion, moving flag and independence from pulse period',n)
emu.ctl_remove_cache(0xf3ee,0xf64e)
def signed(a):return int.from_bytes(emu.mem_read(a,2),'big',signed=True)
for temp in (0,2,3,130):
 for moving in (0,1):
  wr(0x4558e,temp);b(0x4525c,moving);execute(0x0865a,0x08686)
  assert (signed(0x4554c),signed(0x4554e))==((2000,-110) if moving and temp>=3 else (5888,-300))
  print('idle',temp,moving,signed(0x4554c),signed(0x4554e))
base()
for kmh,t,rpm,state,dt in [(0,90,3000,1024,2001),(9,90,3000,1024,2001),(10,90,3000,1024,2001),(0,90,3000,0,2001),(0,40,3000,1024,2001),(0,90,2000,1024,2001),(0,90,4000,1024,2001),(0,90,3000,1024,1999),(0,90,3000,1024,2000),(211,90,3000,0,10000)]:
 wr(0x4fe04,kmh); wr(0x45166,t+40);wr(0x4523c,rpm);wr(0x45640,state);l(0x45460,dt);l(0x452d4,0);b(0x45287,0);b(0x45286,0);execute(0x1009c,0x101c6)
 assert by(0x45287)==(1 if kmh>210 else 2 if t>40 and 2000<rpm<4000 and state==1024 and kmh<10 and dt>=2000 else 0)
 print('plausibility',kmh,t,rpm,state,dt,by(0x45286),by(0x45287))
for mode in ['received','zero','invalid','0xE5 timed out','all timed out','all silent from reset']:
 base()
 b(0x453da,1)
 if mode!='all silent from reset':receive(0 if mode=='zero' else 500,128 if mode=='invalid' else 0)
 silent=mode.startswith('all')
 l(0x45460,4000);l(0x45652,4000);l(0x4510a,0 if silent else 4000)
 for i in range(7):
  p=0x3c412+80*i
  l(rd(p+14,4),0 if silent or (mode=='0xE5 timed out' and i==2) else 4000)
 prev=None
 for j in range(15):
  execute(0x12626,0x12724)
  execute(0xf3ee,0xf64c)
  out=(rd(0x4513e),by(0x45140),by(0x4514e),rd(0x45242),by(0x4525c),by(0x45265))
  if out!=prev:print(mode,j+1,out)
  prev=out
 assert out=={'received':(500,0,0,50,1,0),'zero':(0,0,0,0,0,0),'invalid':(500,1,0,50,1,3),'0xE5 timed out':(0,1,0,0,0,3),'all timed out':(500,0,4,50,1,4),'all silent from reset':(0,0,4,0,0,4)}[mode]
# These control-flow tests stop before the 2-D table lookup or take its
# exact grid index. M68020 lacks CPU32 TBL, so supply just the exact cell.
from unicorn import UC_HOOK_CODE
def grid(u,pc,size,user):
 x=reg(UC_M68K_REG_D0)&0xffff
 assert x%256==0
 p=reg(UC_M68K_REG_A0)+2*(x>>8)
 assert 0x3dcd4<=p<=0x3dd2c
 put(UC_M68K_REG_D0,rd(p))
 put(UC_M68K_REG_PC,pc+4)
emu.hook_add(UC_HOOK_CODE,grid,begin=0xba54,end=0xba54)
base()
for moving,other in ((0,0),(0,1),(1,0),(1,1)):
 b(0x4525c,moving);b(0x45261,other)
 execute(0xfdae,0xfdc8)
 mode=by(0x4525d)
 assert mode==(1 if moving and not other else 2)
 put(UC_M68K_REG_D2,0)
 execute(0x2362a,0x23644)
 curve=reg(UC_M68K_REG_A3)
 assert curve==(0x38b92 if mode==1 else 0x38d42)
 for coolant in (-30,-20,-10,0,10,20,50,80,100):
  wr(0x4fe04,coolant+40)
  execute(0x7b0c,0x7b3c)
  execute(0xa190,0xa1a4)
  adds=[]
  for ratio in range(6):
   wr(0x4fe04,ratio)
   execute(0x7b58,0x7b70)
   execute(0x9cac,0x9cde)
   adds.append(rd(0x455d0))
  assert adds==([0,200,50,50,50,50] if mode==1 and coolant>=80 else [0]*6)
  if coolant==80:print('moving, other, mode, spark curve, 80 C idle term by class',moving,other,mode,hex(curve),adds)
print('Passed all mode checks and 216 exact-grid idle cases')
