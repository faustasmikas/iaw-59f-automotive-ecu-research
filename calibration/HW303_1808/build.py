"""Rebuild the FGTech 320 KiB research definition from this repository."""
import argparse
import csv
import io
import json
import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from layout import DATA, REFERENCE, OLD, HERE, compare, values, word
from verify import NAME, SHA, STEM, sha

DESC = {
    '4931C':'Base coil charging time by battery voltage. The 14 V point is 1750 counts on this spare and 1425 on 1812. The time scale and the actual coils need verification.',
    '489F4':'Candidate idle speed limit in the oxygen activity test. The comparison uses 800 on this spare and 850 on 1812.',
    '4866C':'Candidate diagnostic inclusion flags. The pointer loads a 42-byte region. Several flags differ from 1812. Individual assignments need confirmation.',
    '4A622':'24 engine speed breakpoints from 650 through 6600 RPM. The 1808 coordinate is stored at DFCC and copied to E08A for the fuel calculation.',
    '4A5FA':'Calculated load. The 1808 spark and fuel lookups use the result stored at DFC8. The physical units are unresolved.',
    '4A6A2':'Battery voltage in tenths of a volt in the reference model. The 1808 coordinate at DFD4 feeds pulse and dwell lookups.',
    '483D6':'Pressure difference. The two 1808 pulse corrections share this coordinate. The 1812 measured path suggests 0.1 kPa per count.',
    '48406':'Voltage addition to a nonzero pulse. The 14 V point is 143 counts. Verify the timer scale before applying any time conversion.',
    '48426':'Signed pressure correction after the multipliers and before the pulse limits. The time scale is unverified.',
    '485D2':'Multiplier in the pulse calculation, divided by 1000. All 16 points are unity. The two durations are added separately.',
    '4A2A0':'Primary speed boundary. The 1808 state logic reads this threshold at 0x33E22 and compares the speed word at DC6E with the saved value.',
    '4A2A2':'Secondary speed boundary. The 1808 state logic reads this threshold at 0x33E2A. Separate from the overspeed diagnostic threshold.',
}
TYPES = dict(read='Direct load or comparison',locator='Axis locator',curve='Curve lookup',
             grid='Grid lookup',pointer='Pointer operand',index='Indexed read',operand='Operand')


def hx(n):
    return f'{n:05X}'


def csv_file(rows):
    out=io.StringIO()
    w=csv.writer(out,lineterminator='\n')
    w.writerows(rows)
    return out.getvalue().encode('utf-8-sig')


def catalog():
    rows,evidence=compare()
    data=[]
    lookup={}
    sheet=[['1812_file','1808_file','kind','parameter','evidence','1808_sites','bytes','different_cells','cells','x_1808','y_1808']]
    for old in rows:
        key=old['offset']
        if key not in evidence:
            sheet.append([key,'',old['kind'],old['parameter'],'omitted','','','','','',''])
            continue
        addr,typ,sites=evidence[key]
        for pc in sites:
            if typ in ('curve','grid'):
                expected={'curve':(0x9136,0x90DC),'grid':(0x92A6,0x9192)}[typ]
                assert word(pc+2)==expected[old['format']=='s16']
        r={k:old[k] for k in ('category','parameter','format','kind','rows','columns','raw_unit',
            'z_unit','equation','role_basis','x_signal','y_signal','x_labels','y_labels')}
        for dim in 'xy':
            ref=old[dim+'_ref']
            r[dim+'_ref']=hx(evidence[ref][0]) if ref.startswith('4') else ref
        n=int(old['bytes'])
        r.update(offset=hx(addr),last_byte=hx(addr+n-1),from1812=key,access=TYPES[typ],
                 trace_pcs=' '.join(map(hx,sites)),uses=[],rows=int(old['rows']),columns=int(old['columns']))
        r['M3']=values(r,DATA,addr)
        r['1812']=values(r,REFERENCE,int(key,16))
        r['variant_differences']=sum(x!=y for x,y in zip(r['M3'],r['1812']))
        assert n==len(r['M3'])*int(r['format'][1:])//8
        r['unit_basis']='1812 study. '+old['unit_basis']
        note=old['description']
        if re.search(r'0x[0-9A-Fa-f]{4,}|\b[A-F][A-F0-9]{3}\b|\bM[2357]\b',note):
            note='1812 reference only (including any addresses). '+note
        r['description']=DESC.get(key,note)
        data.append(r)
        lookup[old['uid']]=r
        sheet.append([key,r['offset'],r['kind'],r['parameter'],r['access'],r['trace_pcs'],n,
                      r['variant_differences'],len(r['M3']),r['x_ref'],r['y_ref']])
    db={r['offset']:r for r in data}
    assert len(lookup)==len(db)==len(data)==1403
    for r in data:
        for dim in 'xy':
            k=r[dim+'_ref']
            if k.startswith('4'):
                assert len(db[k]['M3'])==r['columns' if dim=='x' else 'rows']
                db[k]['uses'].append(r['offset'])
    for k in ['4D6CC','4D6EC']:
        if '4D70C' not in db[k]['uses']:
            db[k]['uses'].append('4D70C')
    assert [r['offset'] for r in data if r['variant_differences']]==['4C64C','4C9D2','4D2FA']
    return data,lookup,csv_file(sheet)


def xdf(lookup):
    root=ET.parse(next(OLD.glob('IAW59F*MZ.xdf'))).getroot()
    h=root.find('XDFHEADER')
    h.find('fileversion').text='0.1'
    h.find('deftitle').text='Fiat 1.2 8V | IAW 59F.M3 HW303 1808-0MZ | FGTech 320 KiB | raw'
    h.find('description').text=('Spare 55181132. Unmodified 320 KiB FGTech export, SHA-256 '+SHA+
        '. AI-assisted research only. 1812 functions and units are provisional. No checksum correction or write validation.')
    h.find('REGION').attrib.update(size='0x50000',desc='320 KiB Marelli 59F M3 1808-0MZ')
    for el in list(root):
        if el is h:
            continue
        uid=el.get('uniqueid')
        if uid not in lookup:
            root.remove(el)
            continue
        r=lookup[uid]
        el.find('title').text=r['parameter']+' ['+r['offset']+']'
        desc='Provisional 1808 definition. '+r['description']+' '+r['access']+' at 0x'+r['trace_pcs'].split()[0]+'.'
        for s in 'xy':
            ref=r[s+'_ref']
            if ref.startswith('4'):
                desc+=' '+s.upper()+' axis 0x'+ref+'.'
        el.find('description').text=desc
        obj=el if el.tag=='XDFCONSTANT' else el.find("XDFAXIS[@id='z']")
        meta=obj.find('EMBEDDEDDATA')
        assert int(meta.get('mmedaddress'),16)==int(r['from1812'],16)
        meta.set('mmedaddress','0x'+r['offset'])
    for el in root.findall('.//embedinfo'):
        assert el.get('linkobjid') in lookup
    ET.indent(root,space='  ')
    return ET.tostring(root, encoding='ISO-8859-1', xml_declaration=True)+b'\n'


def outputs():
    data,lookup,sheet=catalog()
    js=json.dumps(data,ensure_ascii=True,separators=(',',':')).replace('</','<\\/')
    html=(HERE/'explorer.template').read_text(encoding='utf-8')
    html=html.replace('/*ROWS*/',js).replace('/*SHA*/',json.dumps(SHA))
    return {'Explorer.html':html.encode(),STEM+'.xdf':xdf(lookup),'Crosswalk.csv':sheet}


def write_or_check(path,content,check):
    if check:
        if path.read_bytes()!=content:
            raise ValueError(f'Stale file {path.name}')
    else:
        path.write_bytes(content)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    parser.add_argument('--package',action='store_true')
    args=parser.parse_args()
    if not __debug__:
        raise RuntimeError('Assertions required')
    files=outputs()
    for name,content in files.items():
        write_or_check(HERE/name,content,args.check)
    if args.package:
        top=HERE.parent.parent
        target=top/'downloads'/(STEM+'_research.zip')
        files.update({NAME:DATA,'README.md':(HERE/'README.md').read_bytes(),
                      'verify.py':(HERE/'verify.py').read_bytes()})
        files['SHA256SUMS.txt']=''.join(f'{sha(files[n])}  {n}\n' for n in sorted(files)).encode()
        entries={STEM+'/'+n:b for n,b in files.items()}
        if not args.check:
            with ZipFile(target,'w') as archive:
                for n,b in entries.items():
                    entry=ZipInfo(n)
                    entry.external_attr=0o100644<<16
                    archive.writestr(entry,b,compress_type=ZIP_DEFLATED,compresslevel=9)
        with ZipFile(target) as archive:
            assert len(archive.namelist())==len(entries)
            assert all(archive.read(n)==b for n,b in entries.items())
        print(sha(target.read_bytes()),target.name)
    print('Checked 1808 data, 1403 definition entries and 1441 comparison rows.')


if __name__=='__main__':
    main()
