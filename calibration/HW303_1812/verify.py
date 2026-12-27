"""Offline cross-check for the supplied definitions and optional reference BINs. No third-party libraries."""
import sys,csv,hashlib,xml.etree.ElementTree as ET
from pathlib import Path
from decimal import Decimal
from collections import Counter
ROOT=Path(__file__).resolve().parent
def read(p):
 with (ROOT/p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def sha(b):return hashlib.sha256(b).hexdigest()
def need(v,msg):
 if not v:raise ValueError(msg)
def num(x):return int(x,0)
def convert(v,eq):
 if eq=='X':return Decimal(v)
 if eq=='X-40':return Decimal(v)-40
 need(eq.startswith('X/') and eq[2:].isdigit(),'Unsupported formula '+eq)
 return Decimal(v)/int(eq[2:])
def decode(b,a,n,w,sg,le):
 return [int.from_bytes(b[j:j+w],'little' if le else 'big',signed=sg)for j in range(a,a+n*w,w)]
def cells(s):return [int(x) for x in s.split('|')]
def digest(v):
 return hashlib.sha256(v).hexdigest()
def fields(b):
 def f(i,n):return b[i:i+n].decode('ascii','replace').strip(' \0')
 return ' / '.join((f(0x43fb8,15),f(0x43fc8,6),f(0x43f96,10),f(0x43fa4,8)))
def verify_one(path,mode,pars,values,images):
 tree=ET.parse(path);root=tree.getroot();head=root.find('XDFHEADER')
 need(root.tag=='XDFFORMAT' and root.get('version')=='1.60','XDF version')
 need(num(head.find('BASEOFFSET').get('offset'))==0,'Unexpected base')
 region=head.find('REGION')
 need(num(region.get('size'))==0x4c000 and num(region.get('startaddress'))==0,'Unexpected region')
 need(head.find('DEFAULTS').get('lsbfirst')=='1','Unexpected byte order default')
 cats={num(n.get('index'))+1:n.get('name')for n in head.findall('CATEGORY')}
 need(len(cats)==len(set(r['category']for r in pars.values())),'Category count')
 objs=[n for n in root if n.tag!='XDFHEADER']
 need(all(n.tag in ('XDFTABLE','XDFCONSTANT')for n in objs),'Unexpected XDF element')
 byid={num(n.get('uniqueid')):n for n in objs}
 need(len(byid)==len(objs)==len(pars) and min(byid)>0,'Duplicate or missing ID')
 lookup={num(r['uid']):r['offset'] for r in pars.values()}
 need(byid.keys()==lookup.keys(),'Missing parameter ID')
 used=set();counts=Counter();seen=set();titles=set()
 for uid,o in byid.items():
  k=lookup[uid];r=pars[k];address=int(k,16)
  need(k not in seen,'Duplicate at '+k);seen.add(k)
  name=o.findtext('title')
  need(name and name not in titles and name.endswith('['+k+']') and o.findtext('description'),k+' title or description')
  titles.add(name)
  need(cats[num(o.find('CATEGORYMEM').get('category'))]==r['category'],k+' category')
  table=o.tag=='XDFTABLE'
  need(table==(r['kind']!='Scalar'),k+' object kind')
  counts['tables' if table else 'scalars']+=1
  target=o.find("XDFAXIS[@id='z']") if table else o
  e=target.find('EMBEDDEDDATA')
  flags=num(e.get('mmedtypeflags'));bits=num(e.get('mmedelementsizebits'));w=bits//8
  sg=bool(flags&1);le=bool(flags&2)
  a=num(e.get('mmedaddress'))
  need(num(e.get('mmedmajorstridebits'))==num(e.get('mmedminorstridebits'))==0,k+' stride')
  need(a==address and 0x44026<=a<0x4c000,k+' invalid address')
  need((a<0x4aa69 or a in (0x4ad56,0x4b1ac,0x4b21c)),k+' outside reviewed region')
  need(flags in (0,1,2,3) and bits in (8,16,32) and (bits==8 or le),k+' byte order')
  need(('s' if sg else 'u')+str(bits)==r['format'],k+' type')
  ny=num(e.get('mmedrowcount','1'));nx=num(e.get('mmedcolcount','1'))
  need((ny,nx)==(int(r['rows']),int(r['columns'])) and nx*ny*w==int(r['bytes']),k+' dimensions')
  n=nx*ny;end=a+n*w;span=set(range(a,end))
  need(end<=0x4c000 and end-1==int(r['last_byte'],16) and not span & used,k+' overlap or length')
  need(not (w>1 and a%2),k+' unaligned word')
  used.update(span);counts['cells']+=n
  eq=target.find('MATH').get('equation')
  need(eq==(r['equation'] if mode=='scaled' else 'X'),k+' math')
  need(target.findtext('units')==(r['z_unit']if mode=='scaled'else r['raw_unit']),k+' Z unit')
  need(target.find('MATH/VAR').get('id')=='X',k+' variable')
  dp=int(target.findtext('decimalpl'))
  need(0<=dp<=6 and int(target.findtext('outputtype'))==(1 if dp else 2),k+' display')
  if eq!='X':counts['conversions']+=1
  if table:
   need(len(o.findall('XDFAXIS'))==3,k+' axis count')
   for s,nlab in (('x',nx),('y',ny)):
    ax=o.find("XDFAXIS[@id='"+s+"']")
    need(ax is not None and int(ax.findtext('indexcount'))==nlab,k+' '+s+' length')
    info=ax.find('embedinfo');labels=ax.findall('LABEL');ref=r[s+'_ref']
    if mode!='fixed' and ref.startswith('4'):
     need(info is not None and info.get('type')=='3' and not labels,k+' '+s+' link')
     idx=num(info.get('linkobjid'))
     need(lookup[idx]==ref and pars[ref]['kind']=='Breakpoint' and int(pars[ref]['rows'])==nlab,k+' '+s+' target')
     need(r[s+'_labels']==values[ref]['M3'],k+' '+s+' target values')
     counts['links']+=1
    else:
     need(info is None and len(labels)==nlab and [int(l.get('index'))for l in labels]==list(range(nlab)),k+' '+s+' labels')
     need('|'.join(l.get('value') for l in labels)==r[s+'_labels'],k+' '+s+' static text')
   low=-(2**(bits-1)) if sg else 0;high=(1<<(bits-int(sg)))-1
   need(Decimal(target.findtext('min'))==convert(low,eq) and Decimal(target.findtext('max'))==convert(high,eq),k+' display range')
  for m in ['M3','M2','M5','M7']:
   expect=cells(values[k][m])
   need(len(expect)==n,k+' reference cell count')
   if m=='M3':
    raw=b''.join(z.to_bytes(w,'little',signed=sg)for z in expect)
    need(sha(raw)==r['sha256'] and min(expect)==int(r['raw_min']) and max(expect)==int(r['raw_max']),k+' stored values')
   if m in images:
    got=decode(images[m],a,n,w,sg,le)
    need(got==expect,k+' '+m+' bytes do not match')
    counts['binary_cells']+=n
   if r['kind']=='Breakpoint':need(all(x<y for x,y in zip(expect,expect[1:])),k+' '+m+' order')
   if eq!='X':
    for v in expect:
     y=round(convert(v,eq),dp)
     z=y+40 if eq=='X-40' else y*int(eq[2:])
     need(abs(z-v)<Decimal('0.5'),k+' precision')
  if r['kind']=='Breakpoint':counts['axes']+=1
 need(used==set(i for r in pars.values() for i in range(int(r['offset'],16),int(r['last_byte'],16)+1)),'Coverage mismatch')
 counts['bytes']=len(used)
 print(mode,dict(counts))
 return counts
def validate(images):
 pars={r['offset']:r for r in read('Parameters.csv')}
 vals={r['offset']:r for r in read('Evidence/Variants.csv')}
 need(pars.keys()==vals.keys(),'Object list mismatch')
 for mode,path in [('raw',next(ROOT.glob('*.xdf'))),('scaled',next((ROOT/'Alternatives').glob('*_scaled.xdf'))),('fixed',next((ROOT/'Alternatives').glob('*_fixed.xdf')))]:
  verify_one(path,mode,pars,vals,images)
 for k,spot in {'4A2A0':6500,'4A2A2':6530,'4A2A4':50,'4A310':6600,'4440C':120,'46BA0':1000,'497E2':13000}.items():need(cells(vals[k]['M3'])[0]==spot,'Spot check '+k)
 need(cells(vals['4A622']['M3'])[-1]==6600 and cells(vals['4A5FA']['M3'])[-1]==9000,'Main axes')
 need(cells(vals['465FE']['M3'])[cells(vals['4A732']['M3']).index(120)]==820,'80 C base idle')
 need(cells(vals['4931C']['M3'])[cells(vals['4A6A2']['M3']).index(140)]==1425,'14 V dwell')
 need(min(cells(vals['4440C']['M3']))==-70 and cells(vals['46882']['M3'])[-1]==-6130,'Signed cells')
 need(cells(vals['4A2A2']['M5'])==[6500],'M5 threshold')
 need(all(cells(v['M5'])==cells(v['M7']) for v in vals.values()),'M5 versus M7')
 trace=read('Evidence/Axis_links.csv')
 linked={(k,s.upper(),r[s+'_ref'])for k,r in pars.items()for s in 'xy' if r[s+'_ref'].startswith('4')}
 need(linked=={(r['table'],r['dimension'],r['axis'])for r in trace if r['display']=='Primary' and r['axis'].startswith('4')},'Trace vs link mismatch')
 pids={r['PID']:r for r in read('Evidence/Diagnostic_units.csv')}
 links=read('Evidence/Unit_evidence.csv')
 need(len(pids)==6 and len(links)==100 and len({r['offset'] for r in links})==82,'Unit evidence coverage')
 for r in links:
  obj=pars[r['offset']]
  need(pids[r['PID']]['ram']==r['ram'] and obj['equation']==r['scale'] and obj['z_unit']==r['unit'],'Unit evidence '+r['offset'])
 tests=read('Evidence/Upper_endpoint.csv')
 need(len(tests)==796,'Endpoint record count')
 for r in tests:
  v=cells(vals[r['axis']][r['model']])
  need(int(r['points'])==len(v) and v[-1]==int(r['last'])<=int(r['input']) and int(r['result_hex'],16)==256*(len(v)-1) and int(r['zero_based_index'])==len(v)-1 and r['fraction_byte']=='0','Endpoint data '+r['axis'])
 for b in images.values():
  def word(x):return int.from_bytes(b[x:x+2],'little')
  for pid,r in pids.items():
   t=0x7dc+2*int(pid,16)
   need(t==int(r['dispatch'],16) and word(t)+0x1c000==int(r['handler'],16),'Diagnostic dispatch '+pid)
   p=int(r['load'],16)
   need(b[p]==0xf2 and word(p+2)==int(r['ram'],16),'Diagnostic source '+pid)
   c=(p+4 if pid!='0E' else 0x1e6c6)
   need(b[c]==0xda and b[c+1]*65536+word(c+2)-0x4000==int(r['encoder'],16),'Diagnostic encoder '+pid)
  for r in links:
   if not r['reason'].startswith('Consecutive word'):continue
   p,q=[int(v,16) for v in r['sites'].split()]
   need(q==p+4 and b[p]==0xf2 and b[q]==0x42 and b[p+1]==b[q+1] and {word(p+2),word(q+2)}=={int(r['ram'],16),int(r['offset'],16)-0x40000},'Comparison '+r['offset'])
  need(b[0x35532:0x3554c].hex()=='f04ef01c281248d99d04a004adfbe004db00404e3d025c84db00','Upper exit bytes')
  for r in read('Evidence/Operand_sites.csv'):
   pc=int(r['site'],16)
   need(b[pc:pc+4]==bytes.fromhex(r['instruction']),r['site']+' operand instruction')
   need(0x40000+int.from_bytes(b[pc+2:pc+4],'little')==int(r['target'],16),'Operand displacement')
  for r in read('Evidence/Lookup_calls.csv'):
   pc=int(r['site'],16);cmd=b[pc:pc+4]
   need(cmd[0]==218 and cmd[1]*65536+int.from_bytes(cmd[2:4],'little')-0x4000==int(r['helper'],16),'Lookup call '+r['site'])
   need(b[pc-18:pc+4]==bytes.fromhex(r['lookup_bytes']),'Call setup')
  for r in read('Evidence/Learned_defaults.csv'):
   need(sha(b[int(r['file_default'],16):int(r['last_byte'],16)+1])==r['sha256'],'RAM initializer')
  for r in read('Evidence/Diagnostic_indices.csv'):
   need(b[int(r['list1'],16):int(r['list1'],16)+2]==b[int(r['list2'],16):int(r['list2'],16)+2],'Diagnostic records')
 print('Checks passed for the definitions and catalog.' if not images else 'Reference byte checks passed for '+', '.join(images)+'.')
 print('These tests do not establish live ECU behavior or checksum validity.')
def main(paths):
 sources=read('Evidence/Sources.csv')[:4]
 refs={r['sha256']:r['model'][-2:] for r in sources}
 images={}
 for arg in paths:
  p=Path(arg);b=p.read_bytes()
  print(p.name,'size',len(b),'SHA-256',sha(b))
  need(len(b)==0x4c000,'Wrong length. Expected 311296 bytes. Do not truncate or pad a read.')
  print('ID fields',fields(b))
  if sha(b) not in refs:
   print('Shared 1812 program region match',sha(b[0x14000:0x43f80])==sources[0]['application_sha256'])
   raise ValueError('Unrecognized image. No XDF compatibility established, including 1808-0MZ.')
  m=refs[sha(b)];images[m]=b
  print('Exact M3 study target.' if m=='M3' else 'Comparison reference only, '+m+'.')
 validate(images)
if __name__=='__main__':
 try:main(sys.argv[1:])
 except (ValueError,OSError,ET.ParseError,StopIteration,KeyError,AttributeError) as e:
  print('Check stopped.',e,file=sys.stderr);sys.exit(2)
