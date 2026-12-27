from utils import *
func={0xb984:'A',0xb9c6:'U',0xb9d4:'S',0xb9e2:'M',0xba30:'N',0xb8c4:'B',0xb908:'m',0xb946:'n'}
L=list(D)
calls={}; ali={};ps=set(); bad=[]
for i,a in enumerate(L):
 s=D[a]; m=re.match('moveal #(\\d+),(%a.)$',s)
 if m: ali[m[2]]=(int(m[1]),a)
 elif re.search(',(%a.)$',s):ali.pop(s[-3:],None)
 if s=='rts':ali={}
 if not s.startswith('jsr '):continue
 tg=s[4:];t,at=(int(tg,16),a) if tg.startswith('0x') else ali.get(tg[:3],(0,0))
 if t not in func:continue
 k=func[t]; args=[]
 for b in L[i-1:i-19:-1]:
  q=D[b]
  if q.startswith(('jsr','rts','bsr')):break
  if q.startswith('pea '):args.append((b,q[4:]))
  if q.endswith(',%sp@-') and not q.startswith('movem'):args.append((b,q.split(' ',1)[1][:-6]))
  if len(args)=={'A':3,'M':4,'N':4,'U':2,'S':2}.get(k,5):break
 ps.update(j for j,_ in args)
 fmtargs=' '.join(x for _,x in args);calls[a]=(k,args,at)
 if __name__=='__main__':print('%05X'%a,k,fmtargs,'|',D[L[i+1]],'*' if at!=a else '')
if __name__=='__main__':
 print('unused')
 for i,a in enumerate(L):
  if D[a].startswith('pea F3') and a not in ps:print('%05X'%a,D[a],D[L[i+1]],D[L[i+2]])
