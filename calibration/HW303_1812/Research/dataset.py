from trace import *
def fromstr(s):return [int(x,16) for x in s.split()]
M=mkmap()
for a in fromstr('383CF 383D0 38436 39274 3A854 3A85E 3A860 3D3B0 3D48A 3D48C 3D4B3 3DCC0 3D51F'):
 M.pop(a,None)
def group(st,en,add):
 for a in range(st,en):
  if a in meta:M[a]=a+add
group(0x3924a,0x39252,0xbb84)
group(0x3d3d4,0x3d3dc,0xceaa)
group(0x3e0b9,0x3e0c0,0xc6db)
M.update({0x383ac:0x442ca,0x383db:0x4a3bc,0x3a1ba:0x483ba,0x3b2ea:0x4931a,0x3b2ec:0x4931c,0x3d3dc:0x4a3ac,0x3d3dd:0x4a286,0x3d3de:0x4a287,0x3d4ce:0x4b1ac,0x3d4f8:0x4a37e,0x3d521:0x4a3a3,0x3d522:0x4a3a4,0x3d524:0x4a3a6,0x3d530:0x4a3aa,0x3d531:0x4a3ab,0x3dcd2:0x469c0,0x3e0b7:0x4a792,0x3e390:0x4b21c})
T={t:a for a,t in M.items()}
assert len(T)==len(M)
def record(a,t):
 r=dict(meta[a],t=t)
 if a==0x3a04a:r.update(format='u16',step=2,sz=2)
 if a==0x3a1b8:r.update(format='u16',step=2,n=16,sz=32,kind='Curve',method='Interpolation',rows='1',columns='16',x_ref='392FC',x_labels='|'.join(map(str,meta[0x392fc]['old'])),x_signal='RPM minus reference',y_labels='1',parameter='Ignition speed estimate gain by RPM difference')
 if a==0x3a1ba:r['parameter']='Ignition scheduling mode selector'
 if a==0x3d530:r['parameter']='Discrete input state control'
 return r
data={t:record(a,t) for t,a in sorted(T.items())}
def owner(data):
 cover={}
 for t,r in sorted(data.items()):
  for i in range(t,t+r['sz']):
   assert i not in cover, (hx(t),hx(i),hx(cover.get(i)))
   cover[i]=t
 return cover
covered=owner(data)
if __name__=='__main__':
 print('Objects',len(data),'bytes',len(covered),Counter(r['kind'] for r in data.values()))
 for t,r in data.items():
  if r['kind']=='Scalar':
   if not any(width(p)==min(2,r['step']) for p in direct.get(t,[])) or r['step']==4 and not direct.get(t+2): print('Indirect',hx(t),r['format'],r['parameter'])
  else:
   if t in axes and axes[t][0][1]!=r['n']:print('conflict',hx(t))
   for q,typ,n in tables.get(t,[]):
    if typ!=r['format'] or n and n!=int(r['columns']):print('mismatch',hx(t),r['format'],typ,n,r['columns'])
   for dim in 'xy':
    if axis(r['a'],dim) and not M.get(axis(r['a'],dim)):print('missing',hx(t),dim)
 for k,ad in [('axis',axes),('table',tables),('fixed',direct),('indexed',idxref)]:
  lost=set(ad)-set(covered)
  print(k,len(lost),hs(sorted(lost))[:850])
