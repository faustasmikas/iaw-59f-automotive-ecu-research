"""Check all three XDFs. Optional stock HW023 and ST4s files are opened read-only."""
import argparse,csv,hashlib,struct,sys,xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parent
DIGEST='6a179092fa7844303f0c9ee012203fc7e147af6b4ffe667acb7f55e27a97af4b'
def read(p):
 with (ROOT/p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def check(b,*info):
 if not b:raise ValueError('Check failed: '+' '.join(str(t) for t in info))
def digest(raw):return hashlib.sha256(raw).hexdigest()
from decimal import Decimal
import re
MOTO='a293828eba4827f050305b50c86c8756f6d4857b0024c713894c0a4960ebb291'
def interpret(eq,v):
 x=Decimal(v)
 if eq=='X':return x
 if eq=='X-40':return x-40
 check(bool(re.fullmatch('X/[1-9][0-9]*',eq)),eq)
 return x/Decimal(eq.split('/')[1])
def evidence(cat,rom,moto,rules):
 counts=Counter()
 obj={k:bytearray() for k in cat}
 cellrows=read('Evidence/Cells.csv')
 for r in cellrows:
  a=r['object_hex'][2:];t=cat[a];i=counts[a];counts[a]+=1
  row,col=divmod(i,int(t['columns']))
  b=bytes.fromhex(r['stored_hex'][2:]);v=int(r['raw'])
  check((row,col)==(int(r['row_index_0']),int(r['col_index_0'])) and r['format']==t['format'] and r['name']==t['parameter'],a,'cell metadata')
  check(int(r['cell_hex'],16)==int(a,16)+len(obj[a]) and len(b)*8==int(t['format'][1:]),a,'cell offset')
  check(int.from_bytes(b,'big',signed=t['format'][0]=='s')==v,a,'cell value')
  for dim,j in [('x',col),('y',row)]:
   check(r[dim+'_raw']==(t[dim+'_labels'].split('|')[j]if t[dim+'_signal'] else ''),a,'point',dim)
  if a in rules:
   rule=rules[a]
   check(r['unit']==rule['unit'] and Decimal(r['converted'])==interpret(rule['equation'],v),a,'conversion')
  else:check(not r['unit'] and not r['converted'],a,'unexpected conversion')
  obj[a].extend(b)
 for a,t in cat.items():
  check(digest(obj[a])==t['sha256'] and len(obj[a])==int(t['bytes']),a,'cell data hash')
 for r in rules.values():
  a=r['offset']
  for col,q in [('raw_min','minimum'),('raw_max','maximum')]:
   check(interpret(r['equation'],cat[a][col])==Decimal(r[q]),a,q)
 print('Catalog verified against',len(cellrows),'cell records and',len(rules),'unit and identity rules.')
 groups=read('Functions.csv')
 check(Counter(t['category'] for t in cat.values())=={t['function']:int(t['objects'])for t in groups},'group summary')
 gaps=read('Evidence/Outside_XDF.csv')
 spans=sorted([(int(a,16),int(t['last_byte'],16))for a,t in cat.items()]+[(int(r['first_byte'],16),int(r['last_byte'],16)) for r in gaps])
 check(spans[0][0]==0x38000 and spans[-1][1]==0x3ef43 and all(p[1]+1==q[0]for p,q in zip(spans,spans[1:])),'survey partition')
 def sites(b,table):
  rows=read('Evidence/'+table+'.csv')
  for r in rows:
   p=int(r['pc'],16);s=bytes.fromhex(r['bytes'])
   check(s and b[p:p+len(s)]==s,r['pc'],table,'instruction bytes')
  print(table,len(rows),'instruction byte sequences matched.')
 if rom:
  sites(rom,'Fiat_sites');sites(rom,'Fiat_paths')
  for r in gaps:
   check(digest(rom[int(r['first_byte'],16):int(r['last_byte'],16)+1])==r['sha256'],'gap hash')
  for r in read('Evidence/Fixed_operands.csv'):
   p=int(r['offset'],16)
   check(rom[p:p+int(r['bytes'])]==bytes.fromhex(r['hex'][2:]),'fixed operand',r['offset'])
  for r in read('Evidence/Learned_defaults.csv'):
   p=int(r['flash'],16);n=int(r['columns'])*int(r['rows'])
   check(digest(rom[p:p+2*n])==r['sha256'] and rom[p:p+2*n]==int(r['all_initial_cells']).to_bytes(2,'big')*n,'learned default',r['flash'])
  def word(pos):return int.from_bytes(rom[pos:pos+2],'big')
  for r in read('Evidence/Diagnostic_indices.csv'):
   code=int(r['raw'],16);idx=int(r['index'])
   check(word(0x3a49a+idx*2)==word(0x3a538+idx*2)==code and r['code']=='PCBU'[code>>14]+'%04X'%(code&0x3fff),'diagnostic indices')
  pids=read('Evidence/OBD_PIDs.csv')
  mask=int.from_bytes(rom[0x3a45a:0x3a45e]+rom[0x3a460:0x3a461],'big')
  check({int(r['pid'],16)for r in pids}=={0}|{i for i in range(1,41) if mask&(1<<(40-i))},'PID masks')
  for r in pids:
   p=0x1ea62+2*int(r['pid'],16)
   check(int(r['handler'],16)==0x1ea62+struct.unpack_from('>h',rom,p)[0],'PID vector')
  for r in read('Evidence/Voltage_curves.csv'):
   k=int(r['grid_point'])-1
   check(Decimal(r['volts'])==Decimal(word(0x3dfc6+2*k))/10,'voltage')
   for a,n,u in [('3B2EC','base_dwell','ms'),('3B312','dwell_feedback','factor'),('3A1FE','injector_add','ms'),('3A3CA','pulse_gain','factor')]:
    v=word(int(a,16)+k*2)
    check(int(r[n+'_'+a+'_raw'])==v and Decimal(r[n+'_'+u])==interpret(rules[a]['equation'],v),a,'voltage curve')
  for i,r in enumerate(read('Evidence/Map_pairs.csv')):
   check(int(r['rpm'])==word(0x3df46+i//12*2) and int(r['calculated_load_raw'])==word(0x3df1e+i%12*2),'paired axes')
   for k,a in [('spark',0x38888),('divisor',0x3e3ec)]:
    check(int(r[k+'_addr'],16)==a+2*i and int(r[k+'_raw'])%65536==word(a+2*i),'paired data')
  print('Verified survey partition, fixed operands, learned defaults, DTC codes, PID vectors, voltage curves and main map pairs.')
 if moto:
  sites(moto,'Ducati_paths')
  examples=read('Evidence/Exact_block_comparison.csv')
  for r in examples:
   data=obj[r['fiat']];matches=[];pos=moto.find(data,0x38000)
   while pos>=0:
    if pos%2==0:matches.append('%05X'%pos)
    pos=moto.find(data,pos+1)
   check(r['ST4s_offsets'].split()==matches and int(r['exact_aligned_ST4s_matches'])==len(matches),'donor comparison')
  print('Rechecked',len(examples),'Fiat blocks against the even offsets in the ST4s comparison region.')
  if rom:
   check(moto[0x8854:0x894e]==rom[0xb984:0xba7e] and moto[0x3a018:0x3a01c]==rom[0x3c930:0x3c934],'shared bytes')
   print('Shared 250-byte lookup helper block and coincidental 4-byte match verified.')

def main(path=None,ducati=None):
 moto=Path(ducati).read_bytes() if ducati else None
 if moto is not None:check(digest(moto)==MOTO,'wrong ST4s binary')
 rules={r['offset']:r for r in read('Evidence/Conversions.csv')}
 rom=Path(path).read_bytes() if path else None
 if rom is not None:
  check(len(rom)==0x40000 and digest(rom)==DIGEST,'image size or digest does not match the specified HW023 file')
  print('ROM:',digest(rom),'(%d bytes)'%len(rom))
  check((sum(rom)&65535)==int.from_bytes(rom[0x3ffb8:0x3ffba],'big')==0x444c,'stock ROM sum')
  print('Stock sum of bytes modulo 65536 matches the ROM word at 0x3FFB8 (0x444C).')
 else: print('Structural checks only. Supply your original binary for ROM comparisons.')
 data=read('Parameters.csv'); cat={r['offset']:r for r in data}
 axes={r['axis']:r for r in read('Axes.csv')}
 check(len(cat)==len(data),'duplicate addresses')
 check(sum(r['source']=='v1' for r in data)==317,'v1 coverage')
 for r in data:
  check(r['trace_pcs'] and r['description'].endswith('.'),r['offset'],'description / evidence')
  for s in 'xy':
   k=r[s+'_ref']
   if k:
    check(k in axes and axes[k]['raw'].split()==r[s+'_labels'].split('|'),r['offset'],'axis labels',s)
  if r['kind']=='Breakpoint':check(int(r['rows'])==int(axes[r['offset']]['points']),r['offset'],'axis length')
 tests={}
 for variant in ['grouped','linked','units']:
  units=variant=='units';conversions=0;axisconvs=0
  path=ROOT/('HW023_3804ML4_'+variant+'.xdf')
  root=ET.parse(path).getroot()
  check(root.tag=='XDFFORMAT' and root.get('version')=='1.60','format')
  head=root.find('XDFHEADER')
  check(int(head.find('REGION').get('size'),0)==0x40000 and head.find('BASEOFFSET').get('offset')=='0','region')
  cats={int(x.get('index'),0)+1:x.get('name')for x in head.findall('CATEGORY')}
  byid={int(e.get('uniqueid'),0):e for e in root[1:]}
  check(len(byid)==len(root)-1 and 0 not in byid,'id collision')
  seen=set(); occupied=set(); category_counts=Counter(); labels=set();links=0;values={}
  for uid,el in byid.items():
   t=el.tag=='XDFTABLE'
   check(t or el.tag=='XDFCONSTANT',el.tag)
   body=el.find('XDFAXIS[@id="z"]') if t else el
   h=body.find('EMBEDDEDDATA')
   address=int(h.get('mmedaddress'),0);a='%05X'%address;r=cat[a]
   check(uid==int(r['uid'],0) and a not in seen and t==(r['kind']!='Scalar'),a,'identity')
   seen.add(a)
   title=el.findtext('title')
   check(title==r['parameter']+' ['+a+']' and title not in labels and el.findtext('description').startswith(r['description']),a,'metadata')
   labels.add(title)
   check(len(el.findall('CATEGORYMEM'))==1 and el.find('CATEGORYMEM').get('index')=='0',a,'membership')
   group=cats[int(el.find('CATEGORYMEM').get('category'))]
   check(group==r['category'],a,'category reference');category_counts[group]+=1
   nr=int(h.get('mmedrowcount',1));nc=int(h.get('mmedcolcount',1))
   check(nr==int(r['rows']) and nc==int(r['columns']),a,'dimensions')
   width=int(h.get('mmedelementsizebits'));sign=int(h.get('mmedtypeflags'),0)
   check(width in (8,16,32) and sign in (0,1) and ('su'[1-sign]+str(width))==r['format'],a,'sign / width')
   check(h.get('mmedmajorstridebits')==h.get('mmedminorstridebits')=='0',a,'stride')
   eq=rules[a]['equation'] if units and a in rules and rules[a]['equation'] not in ['X/16384','X/256'] else 'X'
   conversions+=int(eq!='X')
   check(body.find('MATH').get('equation')==eq and body.find('MATH/VAR').get('id')=='X',a,'formula')
   check(body.findtext('units')==(rules[a]['unit'] if eq!='X' else r['z_unit']),a,'unit')
   places=int(body.findtext('decimalpl'))
   check(interpret(eq,1)==round(interpret(eq,1),places),a,'precision')
   n=nr*nc;end=address+n*width//8
   check(0x38000<=address<end<=0x40000 and end-1==int(r['last_byte'],16) and end-address==int(r['bytes']),a,'bounds')
   span=range(address,end)
   check(occupied.isdisjoint(span),a,'overlap');occupied.update(span)
   if rom:
    b=rom[address:end];check(digest(b)==r['sha256'],a,'hash')
    fmt={8:'B',16:'H',32:'I'}[width]
    fmt='>'+str(n)+(fmt.lower()if sign else fmt)
    vals=struct.unpack(fmt,b);check(struct.pack(fmt,*vals)==b and min(vals)==int(r['raw_min']) and max(vals)==int(r['raw_max']),a,'encoding')
    if r['kind']=='Breakpoint':
     check(list(vals)==list(map(int,axes[a]['raw'].split())) and all(i<j for i,j in zip(vals,vals[1:])),a,'breakpoint vector')
    values[a]=vals
   if not t:continue
   check(Decimal(body.findtext('min'))<=interpret(eq,r['raw_min'])<=interpret(eq,r['raw_max'])<=Decimal(body.findtext('max')),a,'range')
   for s,npts in [('x',nc),('y',nr)]:
    dim=el.find('XDFAXIS[@id="'+s+'"]');link=dim.find('embedinfo');k=r[s+'_ref']
    sig=r[s+'_signal'];ticks=r[s+'_labels'].split('|')
    if units and k in rules and rules[k]['equation']!='X':
     axisconvs+=1
     sig=sig.split(' (')[0]+' ('+rules[k]['unit']+')'
     ticks=[str(interpret(rules[k]['equation'],v)) for v in ticks]
    check(int(dim.findtext('indexcount'))==npts and dim.findtext('units','')==sig,a,s,'axis')
    should=variant=='linked' and k in cat and cat[k]['kind']=='Breakpoint'
    check(bool(should)==(link is not None),a,s,'link mode')
    if link is not None:
     linked=byid[int(link.get('linkobjid'),0)].find('XDFAXIS[@id="z"]/EMBEDDEDDATA')
     check(link.get('type')=='3' and not dim.findall('LABEL') and int(linked.get('mmedaddress'),0)==int(k,16) and int(linked.get('mmedcolcount'))==1 and int(linked.get('mmedrowcount'))==npts,a,s,'link target')
     links+=1
    else:
     check([(int(v.get('index')),v.get('value')) for v in dim.findall('LABEL')]==list(enumerate(ticks)),a,s,'axis labels')
  check(set(cats.values())==set(category_counts) and len(cats)==len(head.findall('CATEGORY')),variant,'unused category')
  check(seen=={k for k,r in cat.items() if variant=='linked' or r['kind']!='Breakpoint'},'definition coverage')
  tests[variant]=values
  if units: print('Unit display:',conversions,'nonidentity Z equations and',axisconvs,'scaled axes.')
  print('%s: %d entries, %d groups, %d linked coordinates, %d unique bytes, no overlaps.'%(variant,len(seen),len(cats),links,len(occupied)))
 evidence(cat,rom,moto,rules)
 if rom:
  vals=tests['linked']
  check(tests['grouped']==tests['units'],'raw vs unit encoding')
  check(all(vals[k]==v for k,v in tests['grouped'].items()),'variant mismatch')
  expected={'3D3FC':6500,'3D3FE':6530,'3D46C':6600,'3D46A':0,'3D3C6':7000,'3B3F2':6500,'3CF6A':-4000,'3ED5C':-187500,'3B65E':50000,'39FF0':-2,'3DBFE':40000,'3B41A':255}
  for k,v in expected.items():check(vals[k]==(v,),k,'scalar landmark')
  check(vals['3D7C2'][-1]==750 and vals['3D7A2'][-1]==800,'idle endpoints')
  check(vals['397D4']==(600,1000,1000,900,850,800),'wide row')
  for k,bp in [('38888','3DF1E'),('3E3EC','3DF1E'),('3C92A','3DFE6'),('3CB6A','3DFE6')]:
   check(cat[k]['x_ref']==bp and cat[k]['y_ref']=='3DF46' and len(vals[k])==288,k,'load versus pressure')
  check({k for k,r in cat.items() if '3DEFE' in [r['x_ref'],r['y_ref']]}=={'3D176','3E134','3E156'},'TPS users')
  print('All listed bytes match the stock file. All three variants use identical storage for every shared entry.')
 print('PASS. This tests static data and structure only. It does not execute TunerPro or an ECU.')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('stock',nargs='?')
 p.add_argument('--ducati',help='Optional stock S09DC011 ST4s binary')
 args=p.parse_args();main(args.stock,args.ducati)
