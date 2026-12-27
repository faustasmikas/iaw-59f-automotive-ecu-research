import re,collections,struct,os
rom=open('rom','rb').read()
def w(a,n=1,kind='H'): return struct.unpack_from('>'+kind*n,rom,a)
def fmt(m):
 a=base+int(m[1]);return 'R%05X'%a if a>=0x40000 else 'F%05X'%a
D={}
for l in open('asm'):
 m=re.match(r'\s*([0-9a-f]+):\s*(.*)',l)
 if not m:continue
 a=int(m[1],16)
 if a>=0x38000:break
 base=0x44154 if a<0x4064 else 0x40022 if a<0x30000 else 0x50000
 D[a]=re.sub(r'%a5@\((-?\d+)\)',fmt,m[2])
def show(lo,hi):
 for a,s in D.items():
  if lo<=a<=hi:print('%05X'%a,s)
if __name__=='__main__':
 for a,s in D.items():print('%05X'%a,s)
