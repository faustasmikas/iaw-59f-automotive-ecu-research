from c16 import *
loc=0x35532
calls={0x3556e:'s16',0x355c8:'u16',0x3560c:'s16',0x35720:'u16'}
def before(i,n=12):return ops[index[i]-n:index[i]]
def after(i,n=8):return ops[index[i]+1:index[i]+1+n]
def imm(i):
 if d[i]==0xe6 and d[i+1]>=0xf0:return d[i+1]&15,word(i+2)
 if d[i]==0xe0:return d[i+1]&15,d[i+1]>>4
 return None,None
def get_imm(i,r,n=10):
 for j in reversed(before(i,n)):
  if d[j] in [0xda,0xdb,0xcb,0xbb]:break
  k,v=imm(j)
  if k==r:return v,j
 return None,None
def see(i,n=24,z=8):return hx(i)+' '+d[i-n:i].hex(' ',2)+' | '+d[i+4:i+4+z].hex(' ',2)
locs={}
for i in allcalls[loc]:
 a,q=get_imm(i,12)
 nc,p=get_imm(i,14)
 locs[i]=[a,nc,q,p]
if __name__=='__main__':
 for i,(a,nc,q,p) in locs.items():
  if not (a and nc and 0x4000<a<0xb300): print(see(i))
  elif any(sorted(words(a+0x40000-2*(nc+1),nc+1,b))!=list(words(a+0x40000-2*(nc+1),nc+1,b)) for b in bs.values()):print('!sort',see(i))
 print('---')
 for f,typ in calls.items():
  for i in allcalls[f]:
   a,q=get_imm(i,12);st,p=get_imm(i,15)
   if not (a and 0x4000<a<0xb300 and (f<0x35600 or st)):print(hx(f),see(i))
axes=defaultdict(list)
tables=defaultdict(list)
byaxis=defaultdict(set)
for i,(a,nc,q,p) in locs.items():
 n=nc+1
 if 0x4000<=a<0xb300:
  st=a+0x40000-2*n
  axes[st].append((i,n))
  if d[i+4:i+6]==bytes.fromhex('f6f4'):byaxis[word(i+6)].add(st)
for c,t in calls.items():
 for i in allcalls[c]:
  a,q=get_imm(i,12)
  nc=get_imm(i,15)[0]//2 if c>=0x35600 else 0
  if a and 0x4000<=a<=0xb300:
   tables[a+0x40000].append((i,t,nc))
def rm(col,hd=''):
 print(hd)
 for a in sorted(col):print(hx(a),col[a])
