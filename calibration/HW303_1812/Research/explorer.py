from common import *
def write():
 catalog=readcsv(rel/'Parameters.csv')
 comp=readcsv(ev/'Variants.csv')
 defs={r['offset']:r for r in catalog}
 for v in comp:
  r=defs[v['offset']]
  for f in ('M2','M3','M5','M7','HW023'):
   r[f]=[int(i)for i in v[f].split('|')if i!='']
  for f in ('raw_min','raw_max','uid','sha256','bytes'):r.pop(f)
  for s in 'xy':
   if r[s+'_ref'].startswith('4'):r.pop(s+'_labels')
  r['columns']=int(r['columns']);r['rows']=int(r['rows'])
  r['uses']=[]
 for r in catalog:
  for s in 'xy':
   if r[s+'_ref'].startswith('4'):defs[r[s+'_ref']]['uses'].append(r['offset'])
 for key in ['496EE','4970E']:defs[key]['uses'].append('4972E')
 sigs={x['sha256']:x['model'][-2:] for x in readcsv(ev/'Sources.csv')[:4]}
 app=readcsv(ev/'Sources.csv')[0]['application_sha256']
 def js(v):return json.dumps(v,separators=(',',':'),ensure_ascii=True).replace('</','<\\/')
 html=Path(__file__).with_name('explorer.template').read_text(encoding='utf-8').replace('/*ROWS*/',js(catalog)).replace('/*SIGS*/',js(sigs)).replace('/*APP*/',js(app))
 (rel/'Explorer.html').write_bytes(html.encode('utf-8'))
if __name__=='__main__':write()
