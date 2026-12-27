from maps import *
def write(file,rows):
 with open(out/(file+'.csv'),'w',newline='',encoding='utf-8-sig') as f:
  wr=csv.DictWriter(f,fieldnames=rows[0]);wr.writeheader();wr.writerows(rows)
out=Path('HW023');out.mkdir(exist_ok=True)
cover=collections.defaultdict(set)
def mark(p,n,why):
 for i in range(p,p+n):cover[i].add(why)
for p,(n,v) in axes.items():
 if p.startswith('3'):mark(hx(p),2*n,'axis_'+p)
mark(0x3c10e,10,'bins_Y')
mark(0x3c118,8,'bins_X')
for r in rawtables:mark(hx(r['data']),(1 if r['z']=='u8' else 2)*r['rows']*r['cols'],'table_'+r['data'])
refs=collections.defaultdict(list);ind=collections.defaultdict(list);ov=[]
for a,s in D.items():
 if not 0x4064<=a<0x2a052:continue
 for m in re.finditer(r'\bF(3[89A-F][A-F\d]{3})\b|\b0x(3[89a-f][a-f\d]{3})\b|%a5@\(ffffffffffff(....),',s):
  p=hx(m[1] or m[2] or m[3])+(0x30022 if m[3] else 0)
  op=s.split()[0];width=0 if op in ['pea','lea'] else {'b':1,'w':2,'l':4}.get(op[-1],0)
  if m[3] or not width:
   ind[p].append((a,s));continue
  refs[p,width].append((a,s))
if __name__=='__main__':
 print('overlap',set(tuple(sorted(b)) for b in cover.values() if len(b)>1))
 print('direct overlaps',[(h(p),n,h(ls[0][0])) for (p,n),ls in refs.items() if p in cover][:60])
 print('indirect',[(h(p),h(ls[0][0])) for p,ls in sorted(ind.items()) if p not in cover][:90])
 for (p,n),ls in refs.items():mark(p,n,'direct')
 print('numbers',len(refs),len(ind))
 st=0
 for i in range(0x38000,0x3f290):
  if i not in cover:
   if not st:st=i
  elif st:
   if i-st>=38:print(h(st),i-st, *w(st,6))
   st=0
