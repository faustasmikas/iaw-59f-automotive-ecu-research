"""Reconcile HW303 locator, interpolation and storage references with the catalog."""
from catalog import *
# alias coordinates copied through RAM, stack slots and branch-local registers
axis_ram.update({0xdf48:0x4a732,0xdf4a:0x4a752})
copies={0xe086:'3D8EE',0xe088:'3EA04',0xd1fa:'188E2',0xdf48:'38908 38A66 3A688',0xdf4a:'3A690'}
# Explicitly reviewed flow where a linear walk is insufficient. Addresses are instruction offsets.
def manual(t,s,p):
 if t==0x44cb2 and s=='x':return 0x4a622,0x19472,'DFC8 saved in R8'
 if t==0x457e4 and s=='y':return 'SEL6',0x19bf4,'Class from D28C shifted by 8'
 if t in [0x45b74,0x45bc4] and s=='x':return 0x4a776,0x257a6,'DFE4 in stack slot +4, displaced by a push on second call'
 if t==0x45db2 and s=='x':return 0x4a652,0x26bc0,'DFCA held in R7'
 if 0x45de6<=t<=0x460fa:
  return (0x4a612,0x270d6,'DFC6 held in R7') if s=='x' else (0x461c2,0x270cc,'Speed locator result held in R6 on lookup branch')
 if t in [0x46872,0x46a64] and s=='x':return 0x465ae,0x39bec if t==0x46872 else 0x3a7ae,'Absolute error locator before sign branch'
 if 0x470b4<=t<=0x473b4 and s=='x':return 0x4a6da,0x3ea00,'DFD4 saved on user stack'
 if t==0x488ea:return (0x489ce,0x214e4,'Load result R7, separate state branches') if s=='x' else (0x489de,0x214f4,'Speed result R6, separate state branches')
 if t in [0x48a6e,0x48bee,0x48d84,0x48f18,0x49116,0x49182]:
  kind,v,j=provenance(p,13 if s=='x' else 14)
  if kind=='frame' and v in (0x12,0x24,0x16):
   bp,pc={0x12:(0x49206,0x23280),0x24:(0x491ee,0x23294),0x16:(0x49226,0x2330e)}[v]
   return bp,pc,'Saved locator in frame +%02X'%v
 if t in [0x4a8ba,0x4a914]:
  return (0x4a776,0x3ce76,'DFE4 saved in R8') if s=='x' else (0x4a752,0x3ce72,'DFDE saved in R9')
def origin(t,s,p):
 r=13 if s=='x' else 14
 k,v,j=provenance(p,r)
 a=axis_guess(p,r)
 if a==0xd250:return 0x44e5a,j,'RAM locator on rebased signed points'
 if a and k=='axis':return a,j,'Locator result in R4'
 if a and k=='ram':
  return a,j,'RAM %04X'%v+(' copied at '+copies[v] if v in copies else '')
 result=manual(t,s,p)
 assert result,(hx(t),s,hx(p),k,hx(v))
 return result
def ad(x):return hx(x) if type(x)==int else x
def collect(catalog):
 rows={int(r['offset'],16):r for r in catalog}
 links={(t,s,r[s+'_ref']) for t,r in rows.items() for s in 'xy' if r[s+'_ref'].startswith('4')}
 seen=set();evidence=[];callsites=set()
 def use(p,t,s,bp,j,note,mode='Primary'):
  k=ad(bp)
  assert j in ins and p in ins,(hx(j),hx(p))
  if mode=='Primary':
   rref=rows[t][s+'_ref']
   assert rref==k,(hx(p),hx(t),s,k,rref)
   if rref.startswith('4'):seen.add((t,s,rref))
  if isinstance(bp,int):
   assert rows[bp]['kind']=='Breakpoint'
   assert rows[bp]['rows']==rows[t]['columns' if s=='x' else 'rows']
  if d[p]==0xda:callsites.add(p)
  evidence.append(dict(table=hx(t),parameter=rows[t]['parameter'],dimension=s.upper(),axis=k,display=mode,lookup_call=hx(p),helper=hx(ref(p)) if d[p]==0xda else 'Indexed',coordinate_site=hx(j),source=note))
 for t,rr in sorted(tables.items()):
  for p,ty,w in rr:
   assert ty==rows[t]['format']
   assert not w or w==int(rows[t]['columns'])
   for s in ('xy' if w else 'x'):
    bp,j,note=origin(t,s,p)
    use(p,t,s,bp,j,note,'Alternate path' if t==0x4972e and bp!=0x496ce else 'Primary')
   if not w and int(rows[t]['rows'])>1:
    assert rows[t]['y_ref']=='SEL6'
    cl=[x for x in before(p,14) if d[x]==0xf2 and word(x+2)==0xd28c]
    assert cl
    use(p,t,'y','SEL6',cl[-1],'Discrete class times row size. Class limited to five at 1A29C.')
 for t in (0x44716,0x448c6):use(0x18e16,t,'x',0x45912,0x18e0c,'Two bases selected at 18DA4 and 18DAA')
 use(0x27a1a,0x46310,'x',0x4a752,0x27a16,'Record pointer 46308 plus 8. DFDE supplies the coordinate.')
 for t in (0x45d22,0x45d32):use(0x26654,t,'x',0x45c74,0x26640,'Same input as bank 0. Byte offset is bank index times 16.')
 for t in (0x4a48c,0x4a4ac,0x4a4cc):use(0x33e5c,t,'x',0x4a682,0x33e58,'Same input as channel 0. Byte offset is channel index times 32.')
 use(0x1480a,0x4402a,'x',0x440c8,0x14f8c,'MAP coordinate D052 rounded to an integer index at D02C')
 use(0x1480a,0x4402a,'y',0x440b8,0x14f7a,'Speed coordinate D054 rounded to an integer index at D02E')
 use(0x26bea,0x461d2,'x',0x4a652,0x26bc0,'High byte of DFCA selects an RPM band')
 use(0x341b2,0x4a52e,'x',0x4a51c,0x341ae,'Paired point and half-width, same index')
 use(0x34208,0x4a536,'x',0x4a516,0x34202,'Paired point and half-width, same index')
 assert links==seen,(links-seen,seen-links)
 allsites={p for h in calls for p in allcalls[h]}
 assert allsites-callsites==set(fromstr('1535E 15386 155C2 157B8 159E0 33F88'))
 assert len(callsites)==250 and len(allsites)==256
 return sorted(evidence,key=lambda r:(r['table'],r['lookup_call'],r['dimension']))
if __name__=='__main__':
 evidence=collect(buildrows())
 print(len(evidence),'coordinate uses',Counter(i['display']for i in evidence))
 savecsv(ev/'Axis_links.csv',evidence)
