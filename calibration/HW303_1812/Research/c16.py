from common import *
def sint(v):return v-256 if v>=128 else v
def oplen(op):return 4 if op&15 in (2,3,4,5,6,7,10) else 2
def cpu24(v):
 if v<0x4000:return -1
 return v-0x4000
def local(p,v):return cpu24(((p+0x4000)&0xff0000)+v)
def far(p):return cpu24(d[p+1]*65536+word(p+2))
def ref(p):
 op,v=d[p:p+2]
 if op in [0xfa,0xda]:return far(p)
 if op in [0xea,0xca]:return local(p,word(p+2))
 if (op&15)==13 or op==0xbb:return p+2+2*sint(v)
 if op in (0x8a,0x9a,0xaa,0xba):return p+4+2*sint(d[p+2])
 return None
def nexts(p):
 op,v=d[p:p+2]
 end=p+oplen(op)
 to=ref(p)
 if to!=None:yield to
 if op in [0xfb,0xdb,0xcb,0xeb,0xfa,0x0d] or (op in (0x9c,0xea) and v>>4==0):return
 yield end
def valid(p):return p%2==0 and 0x14004<=p<0x40b36
def follow(roots):
 Q=list(roots);seen=set();inv=defaultdict(set)
 while Q:
  p=Q.pop()
  if p in seen or not valid(p): continue
  seen.add(p)
  for nxt in nexts(p):
   inv[nxt].add(p)
   if nxt not in seen:Q.append(nxt)
 return seen,inv
def roots():
 yield 0x14004
 for j in range(0,0x200,4):
  if d[j] in (0xfa,0xda):yield far(j)
def direct_calls():
 for j in range(0x14044,0x40b36,2):
  if d[j]==0xda and valid(far(j)):yield far(j)
def stat(seen,inv):
 print('code',len(seen),'bytes',sum(oplen(d[i]) for i in seen),'%.1f%%'%(sum(oplen(d[i]) for i in seen)/(0x40b36-0x14044)*100),'odd/out of program',len([i for i in inv if not valid(i)]))
 overlaps=[i for i in sorted(seen) if i+2 in seen and oplen(d[i])==4]
 print('overlap',len(overlaps),Counter(f'{d[i]:02x}' for i in overlaps).most_common(10),'00/ff',len([p for p in seen if word(p) in (0,65535)]))
 for i in overlaps[:6]:print(hx(i),hs(inv[i]),hs(inv[i+2]),d[i-8:i+12].hex(' ',2))
 print('bad',[(hx(z),hs(inv[z])) for z in inv if not valid(z)][:6])
if __name__=='__main__':
 for seeds in [list(roots()),list(roots())+list(direct_calls())]:
  seen,inv=follow(seeds);stat(seen,inv)
def gaps(seen):
 last=0x14044
 for p in sorted(seen):
  if p<last:continue
  if p>last:yield last,p
  last=p+oplen(d[p])
 if last<0x40b36:yield last,0x40b36
def missing(seen):
 print(Counter(d[i-2:i].hex() for i,e in gaps(seen)).most_common(10),'gaps',len(list(gaps(seen))))
 for i,e in sorted(gaps(seen),key=lambda v:v[0]-v[1])[:20]:
  print(hx(i),e-i,d[i-4:i+12].hex(' ',2),d[e-8:e+4].hex(' ',2))
def decode():
 yield 0x14004
 for i,end in [(0x14046,0x141b2),(0x1421c,0x40b36)]:
  while i<end:
   yield i
   i+=oplen(d[i])
ops=list(decode())
ins=set(ops)
index={a:i for i,a in enumerate(ops)}
allcalls=defaultdict(list)
direct=defaultdict(list)
ptr=defaultdict(list)
idxref=defaultdict(list)
ext=set()
other=defaultdict(list)
for i,p in enumerate(ops):
 op,b=d[p:p+2]
 if op in [0xd7,0xdc,0xd1] and op!=0xd1:ext.update(ops[i+1:i+2+((b>>4)&3)])
 if op in [0xda,0xca,0xbb]:allcalls[ref(p)].append(p)
 if oplen(op)!=4 or p in ext:continue
 a=word(p+2)
 if not (0x4020<=a<0xb300):continue
 a+=0x40000
 if (op<=0x73 and (op&15) in (2,3)) or op in [0xf2,0xf3,0xc2,0xd2,0x82,0x92,0xa2,0xb2]:direct[a].append(p)
 elif op in (0xD4,0xF4):idxref[a].append(p)
 elif op==0xe6 and b>=0xf0:ptr[a].append(p)
 else:other[op].append(p)
def width(p):return 1 if d[p]%2 or d[p] in [0xc2,0xd2,0xf4] else 2
if __name__=='__main__':
 assert all(ref(p) is None or ref(p) in ins for p in ops)
 for t in (direct,ptr,idxref):print(len(t),Counter(f'{d[p]:02x}' for v in t.values() for p in v), 'unaligned',sum(a%2 and width(p)==2 for a,v in t.items() for p in v))
 print('misc',Counter({f'{k:02x}':len(v) for k,v in other.items()}))
 print('lookup',[(hx(k),len(v)) for k,v in sorted(allcalls.items()) if 0x35500<=k<=0x35810])
 print('startup',len(ops))
