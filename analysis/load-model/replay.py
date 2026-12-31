# Execute the relevant signed and unsigned interpolation functions and locator on the 1812 file.
from make import *
import subprocess,random
def w(a):return buf[a]+256*buf[a+1]
def s(x):return x if x<32768 else x-65536
def replay(pc,*args,mem=None):
 r=[0]*16;r[12:12+len(args)]=args
 prod=c=0
 if mem is None:mem={}
 def load(a):
  if a==0xfe0e:return prod&65535
  if a==0xfe0c:return (prod>>16)&65535
  return mem[a] if a>0xc000 else w(0x40000+a)
 def byte(i):return (r[i//2]>>(8*(i%2)))&255
 for loop in range(430):
  op,z=buf[pc:pc+2];a,b=divmod(z,16);q=w(pc+2);n=pc+(4 if (op&15) in (2,3,4,5,6,7,10) else 2)
  if op==0xdb:return r[4]
  if op==0xf0:r[a]=r[b]
  elif op==0xf1:
   j=a//2;off=8*(a%2);r[j]=(r[j]&~(255<<off)) | (byte(b)<<off)
  elif op in (0x88,0x98,0xd1): pass # stack register preservation is local to each helper
  elif op==0xf2:r[b]=load(q)
  elif op==0xf6:mem[q]=r[b]
  elif op==0xe6:r[b]=q
  elif op==0xe0:r[b]=a
  elif op==0xa8:r[a]=load(r[b])
  elif op==0x48:cmp=r[a]-(load(r[b-8]) if b>=8 else b)
  elif op==0x40:cmp=r[a]-r[b]
  elif op==0x46:cmp=r[b]-q
  elif op==0xa0:cmp=r[b]-a;r[b]=(r[b]-1)&65535
  elif op in (0x9d,0xad,0x3d,0x2d,0xfd):
   if {0x9d:cmp>=0,0xad:cmp>0,0x3d:cmp!=0,0x2d:cmp==0,0xfd:cmp<=0}[op]:n+=2*(z if z<128 else z-256)
  elif op==0x5c:r[b]=(r[b]<<a)&65535
  elif op==0x7c:r[b]>>=a
  elif op==0x66:r[b]&=q;cmp=r[b]
  # Signed 1D (0x3556E) and 2D (0x3560C) interpolation. The high word of the difference
  # is sign-extended by register bit tests before the partial products.
  elif op==0x9a and (0x3556e<=pc<0x355c8 or 0x3560c<=pc<0x35720) and z>=0xf0 and buf[pc+3]==0xf0:
   if not (r[b]&0x8000):n+=2*(buf[pc+2] if buf[pc+2]<128 else buf[pc+2]-256)
  elif op==0xea and (0x3556e<=pc<0x355c8 or 0x3560c<=pc<0x35720) and z==0:n=0x30000+q-0x4000
  elif op==0x0b and pc==0x35708:prod=(s(r[a])*s(r[b]))&0xffffffff
  elif op==0x1b:prod=r[a]*r[b]
  elif op==0x7b:prod=prod//r[b]
  elif op in (0x00,0x08,0x18,0x02,0x20,0x22,0x28,0x30):
   dst=b if op&2 else a
   val=load(q) if op&2 else b if op&8 else r[b]
   if op&16:val+=c
   res=r[dst]+(-val if op&32 else val)
   c=int(res>65535 or res<0);r[dst]=res&65535
  elif op==0x81:r[a]=(-r[a])&65535
  elif op==0xda:
   target=(z<<16)+q-0x4000
   if target==0x35720:r[4]=replay(target,*r[12:])
   elif target==0x35804:r[4]=min(65535,r[12]*r[13]//r[14])
   elif target==0x35430:r[4]=min(65535,max(0,r[12]+s(r[13])))
   else:raise RuntimeError(hex(target))
  else:raise RuntimeError((hex(pc),hex(op)))
  if pc==0x2f59e:return mem[0xdbca]
  pc=n
 raise RuntimeError('No return')
def coordinate(k,num):
 a,n=items[k]
 return replay(0x35532,a+2*n-0x40000,num,n-1)
def case(n,p,i,t,f):
 xp=coordinate('map',p);y=coordinate('rpm',n)
 ig=replay(0x355c8,0x9c62,coordinate('air',i+40))
 cg=replay(0x35720,0x9c82,xp,coordinate('water',t+40),24)
 v=replay(0x2f4ba,mem={0xdbac:f,0xdbae:p,0xdfd2:xp,0xdfc8:y,0xdc1c:ig,0xdb9e:i+40,0xdc2e:cg,0xdbca:0})
 return v,coordinate('load',v),y
if __name__=='__main__':
 rng=random.Random(310)
 cases=[(n,m,20,90,1010)for n in data['rpm']for m in data['map']]
 for _ in range(3000):cases.append(tuple(rng.randint(*pair)for pair in [(650,7000),(100,1050),(-40,110),(-30,110),(600,1036)]))
 js='const D='+json.dumps(data)+';\n'+(HERE/'calc.js').read_text()+'\nconsole.log(JSON.stringify(JSON.parse(require("fs").readFileSync(0)).map(a=>{let t=model(...a);return [t.load,t.x.i*256+t.x.f,t.y.i*256+t.y.f]})));'
 need=json.loads(subprocess.check_output(['node','-e',js],input=json.dumps(cases).encode()))
 for info,out in zip(cases,need):
  real=case(*info)
  assert list(real)==out,(info,real,out)
 print('1812 unsigned locator, interpolation and load path replay passed',len(cases))
