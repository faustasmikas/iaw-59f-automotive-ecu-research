from pathlib import Path
import csv,struct,re,itertools,collections,hashlib,sys,math,json
from collections import defaultdict, Counter
import os
base=Path(os.environ['IAW_REFERENCE_ROOT'])
rel=base/'HW303_1812'
ev=rel/'Evidence'
def readcsv(p):return list(csv.DictReader(open(p,encoding='utf-8-sig',newline='')))
def savecsv(p,rows,keys=None):
 rows=list(rows)
 with open(p,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=keys or rows[0].keys());w.writeheader();w.writerows(rows)
def sha(b):return hashlib.sha256(b).hexdigest()
root=base/'IAW_Flash_BIN'
files={p.name.split('_')[1]:p for p in sorted((root/'59F/304KiB').glob('*HW303*.bin'))}
manifest={x['bin_path']:x for x in readcsv(root/'manifest.csv')}
def trusted(p):
 buf=p.read_bytes()
 assert sha(buf)==manifest[p.relative_to(root).as_posix()]['sha256']
 return buf
bs={k:trusted(p) for k,p in files.items()}
d=bs['M3']
assert all(len(b)==0x4c000 and b[:0x43f80]==d[:0x43f80] for b in bs.values())
assert sha(d)=='7b8161b0187d2e5478d73c1e828f3677dce9b3cd03c3bd4e0851fe7d98b1f983'
orig=trusted(next((root/'Earlier_uploads').glob('*IAW59F*')))
assert sha(orig)=='6a179092fa7844303f0c9ee012203fc7e147af6b4ffe667acb7f55e27a97af4b'
def hx(a):return f'{a:05X}' if a is not None else ''
def hs(nums):return ' '.join(map(hx,nums))
def word(i,b=d):return b[i]|b[i+1]<<8
def words(off,n,b=d,sgn=False):
 return struct.unpack_from('<'+str(n)+('h' if sgn else 'H'),b,off)
def flip(b,step):return b''.join(b[i:i+step][::-1] for i in range(0,len(b),step))
def findall(p,b=d,start=0x44000,end=0x4b300,align=2):
 if isinstance(p,str):p=bytes.fromhex(p)
 i=b.find(p,start,end)
 while i!=-1:
  if i%align==0:yield i
  i=b.find(p,i+1,end)
def chits(p):return list(findall(p,d,0x14000,0x40b36))
def show(i,n=0x40,b=d):
 for j in range(i,i+n,16):print(hx(j),b[j:j+16].hex(' ',2))
def conv(r):return {'u8':'B','s8':'b','s16':'h','u16':'H','u32':'I','s32':'i'}[r['format']]
def unpack(r,addr,b=d,order='<'):return struct.unpack_from(order+str(r['n'])+conv(r),b,addr)
meta={int(r['offset'],16):r for r in readcsv(base/'HW023_v2/Parameters.csv')}
units={int(r['offset'],16):r for r in readcsv(base/'HW023_v2/Evidence/Conversions.csv')}
norm=bytearray(flip(orig,2))
for a,r in sorted(meta.items()):
 step=int(r['format'][1:])//8
 sz=int(r['bytes'])
 rp=orig[a:a+sz]
 assert sha(rp)==r['sha256']
 raw=flip(rp,step)
 norm[a:a+sz]=raw
 r.update(a=a,step=step,sz=sz,n=sz//step,end=a+sz,raw=raw,cat=int(r['category'][:2]))
 r['old']=unpack(r,a,orig,'>')
 r['uniq']=len(set(r['old']))
norm=bytes(norm)
def title(a):return meta.get(a,{}).get('parameter','?')
def region(l,h):return [r for a,r in sorted(meta.items()) if l<=a<h]
def axis(a,sig):
 val=meta[a][sig+'_ref']
 return int(val,16) if re.fullmatch('3[0-9A-F]{4}',val) else None
if __name__=='__main__':print('Read',len(meta),len(units),len(bs))
