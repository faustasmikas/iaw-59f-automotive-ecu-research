from lookup import *
from layout import *
alias={0xe086:0x4a622,0xe088:0x4a652,0xd1fa:0x44e5a}
axis_ram={m:next(iter(v)) for m,v in byaxis.items() if len(v)==1}
axis_ram.update(alias)
def regname(r):return 'R'+str(r)
def provenance(p,r,cap=45):
 # Track register moves through straight-line code. ABI after calls limits tracing of volatile registers.
 for j in reversed(before(p,cap)):
  op,b=d[j:j+2]
  hi,lo=b>>4,b&15
  if op==0xdb: return ('entry',r,j)
  if op==0xda:
   if r==4 and ref(j)==loc:
    a,n,_,_=locs[j]
    return ('axis',a+0x40000-2*(n+1) if a<0xb300 else a,j)
   if r not in [6,7,8,9]:return ('call',ref(j),j)
   continue
  if op in [0x9c,0xfa,0xcb,0xfb]:return ('branch',r,j)
  if op==0xf0 and hi==r:
   r=lo;continue
  if op==0xf2 and hi==15 and lo==r:
   return ('ram',word(j+2),j)
  if op in [0xe6,0xe0] and lo==r:
   return ('imm',imm(j)[1],j)
  if op in [0x98,0xa8] and hi==r:return ('stack' if lo==0 else 'ind',lo,j)
  if op==0xd4 and hi==r:return ('frame',word(j+2),j)
  if op in [0xc0,0xd0] and lo==r:return ('expand',hi,j)
  if op in [0xc2,0xd2] and lo==r:return ('expand',word(j+2),j)
  if (op in [0,8,0x10,0x18,0x20,0x28,0x30,0x38,0x50,0x58,0x60,0x68,0x70,0x78] and hi==r or op in [0x02,0x06,0x12,0x16,0x22,0x26,0x32,0x36,0x52,0x56,0x62,0x66,0x72,0x76,0x5c,0x7c,0xbc,0xac] and lo==r):
   return ('expr',op,j)
 return ('?',r,p)
def axis_guess(p,r):
 s,v,j=provenance(p,r)
 return v if s=='axis' else axis_ram.get(v) if s=='ram' else None
def axname(p,r):
 s,v,j=provenance(p,r)
 a=axis_guess(p,r)
 return hx(a) if a else s+f'{v:X}'
def assessment(M):
 T={t:a for a,t in M.items()}
 results=Counter()
 for t,rr in sorted(tables.items()):
  a=T.get(t)
  for p,ty,w in rr:
   for s in ('xy' if w else 'x'):
    exp=M.get(axis(a,s)) if a else None
    r=13 if s=='x' else 14
    found=axis_guess(p,r)
    status='unknown' if not found else 'match' if exp==found else 'conflict'
    results[status]+=1
    if status!='match':print(hx(t),hx(p),s,hx(exp),axname(p,r),d[p-14:p].hex(' ',2),title(a)[:31])
 print(results)
if __name__=='__main__':assessment(mkmap())
