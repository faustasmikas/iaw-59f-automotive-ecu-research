"""Generate offline fuel-divisor and spark projections from the checked 1812 BIN."""
import argparse
from bisect import bisect_right
import csv
import io
import json
import random
import struct
from xml.etree import ElementTree as ET

from make import HERE, buf, data
from replay import case, replay, s, w
from ve import ECT, IAT, REF, MAP_BINS, RPM_BINS

OUT = HERE.parent / 'speeduino'
STOICH10 = 147  # Example TunerStudio mass AFR, stored here in tenths
FUEL, SPARK = 0x46BA0, 0x4440C
HEADING = 'MAP kPa / RPM'


def confirm():
    """Check code locations, selector values, corrections and VE1 axis order."""
    for off, pattern in {
        0x18C9C: 'f3f65446 2d14',
        0x18CCA: 'e6fc0c44 f2fdc4df f2fec8df e6ff1800 da030c96',
        0x18D78: 'e6fc0c44 f2fdc4df f2fec8df e6ff1800 da030c96',
        0x19246: 'e6fcf648 f2fdc4df f2fed8df e6ff1800 da030c96',
        0x1E6A8: 'f2fcc0d2 e6fd8002 da031c94 f0d4 e059',
        0x3D924: 'da04c22f f6f474e1 da04061e',
        0x3DCCC: 'f3f261d9 4922 3d09 f3f48e70 2d06 e6fce803 f6fcb6e0',
        0x3DCE6: 'f3f261d9 47f20800 3d06 f2f8ce76 f6f8b6e0',
        0x3DD04: 'f2f8c4df e6fca06b f0d8 f2fe86e0 e6ff1800 da032097',
        0x3DE50: 'f2f874e1 f078 f2fdfc75',
        0x3DE88: 'f2fcc6db e00d e6fe127a e00f da03649a',
        0x3F086: 'f2f8b6e0 ea00a831',
    }.items():
        assert buf.startswith(bytes.fromhex(pattern), off), hex(off)
    assert buf[0x44654] == 0 and buf[0x4708E] == 1 and w(0x476CE) == 1000
    assert (w(0x4A2A0), w(0x4A2A2)) == (6500,6530)
    assert (IAT,ECT,REF) == (40,90,1010)
    assert w(0x46DE0) == 120 and ECT+40 >= w(0x46DE0)
    for off,axis,t in ((0x448F6,'air',IAT),(0x44A76,'water',ECT)):
        j = data[axis].index(t+40)
        assert struct.unpack_from('<12h',buf,off+24*j) == (0,)*12
    assert not any(buf[0x44BFC:0x44C5C])
    ve = ET.parse(HERE.parent/'Speeduino_59F_VE1_16x16.table').find('{*}table')
    for axis, name in [(RPM_BINS, 'xAxis'),(MAP_BINS,'yAxis')]:
        assert tuple(map(int, ve.find('{*}'+name).text.split())) == axis


def check_interp(values, x, y):
    """Independent two-stage integer interpolation in the same fractional units."""
    col,fx = divmod(x,256)
    row,fy = divmod(y,256)
    def mix(a,b,f):
        return (a*(256-f)+b*f)//256
    def line(i):
        base = 12*i
        return mix(values[base+col],values[base+min(11,col+1)],fx)
    return mix(line(row),line(min(23,row+1)),fy)


def lookups(x,y):
    # The replay uses the actual signed and unsigned 2D routines in the reference.
    fuel = replay(0x35720,FUEL-0x40000,x,y,24)
    spark = s(replay(0x3560C,SPARK-0x40000,x,y,24))
    assert fuel == check_interp(data['fuel'],x,y)
    assert spark == check_interp(data['spark'],x,y)
    return fuel,spark


def point(n,kpa):
    load,x,y = case(n,kpa*10,IAT,ECT,REF)
    d,adv = lookups(x,y)
    assert 810 <= d <= 1000 and -70 <= adv <= 510
    if load >= 9000:
        assert x == 11*256
    return (load,x,y,d,adv)


def advance(raw):
    # Nearest degree. A half degree rounds away from zero, including signed cells.
    return (1 if raw >= 0 else -1)*((abs(raw)+5)//10)


def afr10(divisor, st):
    """Tenths of AFR for a stoich setting expressed in tenths, nearest, ties up."""
    return (divisor*st+500)//1000


def csv_rows(rows):
    stream = io.StringIO()
    csv.writer(stream,lineterminator='\n').writerows(rows)
    return stream.getvalue()


def ts_table(rows, ignition=False):
    """User-facing values, not the firmware's internal biased ignition bytes."""
    doc = ET.Element('tableData',xmlns='http://www.EFIAnalytics.com/:table')
    ET.SubElement(doc,'bibliography',author='IAW 59F research', company='1812 provisional projection')
    ET.SubElement(doc,'versionInfo',fileFormat='1.0')
    t = ET.SubElement(doc,'table',cols='16',rows='16')
    def lines(items):
        return '\n'+''.join('      '+str(x)+'\n' for x in items)+'    '
    ET.SubElement(t,'xAxis',cols='16',name='rpm').text = lines(RPM_BINS)
    ET.SubElement(t,'yAxis',rows='16',name='ignLoad' if ignition else 'fuelLoad').text = lines(MAP_BINS)
    ET.SubElement(t,'zValues',cols='16',rows='16').text = lines(' '.join(row) for row in rows)
    ET.indent(doc,space='  ')
    xml = '<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n'+ET.tostring(doc,encoding='unicode')+'\n'
    decoded = ET.fromstring(xml).find('{*}table')
    assert decoded.find('{*}yAxis').get('name') == ('ignLoad' if ignition else 'fuelLoad')
    assert [r.split() for r in decoded.find('{*}zValues').text.strip().splitlines()] == rows
    return xml


def resampling_error(native, projected):
    """Estimate the effect of output quantization and geometric grid spacing."""
    def weights(axis, pos):
        i = min(len(axis)-2, bisect_right(axis,pos)-1)
        f = (pos-axis[i])/(axis[i+1]-axis[i])
        return ((axis[i],1-f),(axis[i+1],f))

    # Integer AFR storage is common to the lambda and AFR display modes.
    for name,source,stored in (
        ('Lambda',lambda r:r[3]/1000,lambda r:afr10(r[3],STOICH10)/STOICH10),
        ('Spark',lambda r:r[4]/10,lambda r:advance(r[4])),
    ):
        errors = []
        for (n,p),point_data in native.items():
            if RPM_BINS[0]<=n<=RPM_BINS[-1] and MAP_BINS[0]<=p<=MAP_BINS[-1]:
                interpolated = sum(w1*w2*stored(projected[x,y])
                                   for x,w1 in weights(RPM_BINS,n) for y,w2 in weights(MAP_BINS,p))
                expected = source(point_data)
                errors.append((abs(expected-interpolated),n,p,expected,interpolated))
        assert len(errors)==253
        worst,n,p,old,new = max(errors)
        mean = sum(item[0] for item in errors)/len(errors)
        print(f'{name} mean absolute difference {mean:.5f}, worst {worst:.5f} '
              f'at {n} RPM and {p} kPa ({old:.5f} to {new:.5f}).')


def build():
    confirm()
    for i in range(24):
        for j in range(12):
            idx = i*12+j
            assert lookups(j*256,i*256)==(data['fuel'][idx],data['spark'][idx])
    rng = random.Random(1812)
    for _ in range(4000):
        lookups(rng.randint(0,11*256),rng.randint(0,23*256))
    native = {(n,p//10):point(n,p//10) for n in data['rpm'] for p in data['map']}
    projected = {(n,p):point(n,p) for n in RPM_BINS for p in MAP_BINS}
    assert len(native)==288 and len(projected)==256
    resampling_error(native,projected)
    assert projected[3000,100] == (9276,2816,2816,913,157)
    assert projected[3000,30][-2:] == (1000,387)
    assert projected[700,100][-2:] == (1000,-42)
    assert projected[6600,100][-2:] == (810,340)
    assert sum(row[0]>9000 for row in projected.values()) == 4
    assert sum(row[3]==1000 for row in projected.values()) == 196
    assert sum(row[3]==1000 and kpa>=80 for (_,kpa),row in projected.items()) == 44
    result = {}
    for filename,func in [('lambda_estimate',lambda d,a:f'{d/1000:.3f}'),
                          ('base_spark_deg',lambda d,a:f'{a/10:.1f}')]:
        rows = [['RPM / MAP kPa',*[p//10 for p in data['map']]]]
        for n in data['rpm']:
            rows.append([n,*[func(*native[n,p//10][-2:]) for p in data['map']]])
        result[f'59F_1812_{filename}_24x12.csv'] = csv_rows(rows)

    st_label = f'{STOICH10/10:.1f}'.replace('.','_')
    for kind,func in [('lambda_estimate',lambda d,a:f'{d/1000:.3f}'),
                      ('AFR_stoich_'+st_label,lambda d,a:f'{afr10(d,STOICH10)/10:.1f}'),
                      ('ignition_base',lambda d,a:f'{advance(a):.1f}')]:
        z = [[func(*projected[n,p][-2:]) for n in RPM_BINS] for p in MAP_BINS]
        csv_grid = [[HEADING,*RPM_BINS]]+[[p,*row] for p,row in reversed(list(zip(MAP_BINS,z)))]
        stem = 'Speeduino_59F_'+kind
        result[stem+'.csv'] = csv_rows(csv_grid)
        spark = kind=='ignition_base'
        lower,upper = (-40,70) if spark else ((0,2) if kind=='lambda_estimate' else (7,25.5))
        assert all(lower<=float(v)<=upper for row in z for v in row)
        result[stem+'.table'] = ts_table(z,spark)
        assert [r[1:] for r in list(csv.reader(io.StringIO(result[stem+'.csv'])))[:0:-1]] == z

    audit = [['rpm','MAP_kPa','IAT_C','ECT_C','pressure_ref_kPa','DBCA','load_index_Q8','rpm_index_Q8',
              'load_above_9000','fuel_divisor','lambda_if_1000_is_stoich','example_stoich_AFR','TS_AFR',
              'lambda_after_AFR_rounding','spark_counts','base_deg_assumed','TS_deg','above_6500_threshold']]
    for (n,p),(l,x,y,d,a) in projected.items():
        afr = afr10(d,STOICH10)
        audit.append([n,p,IAT,ECT,REF//10,l,x,y,int(l>9000),d,f'{d/1000:.3f}',f'{STOICH10/10:.1f}',
                      f'{afr/10:.1f}',f'{afr/STOICH10:.5f}',a,f'{a/10:.1f}',advance(a),int(n>6500)])
    result['Speeduino_59F_cell_audit.csv'] = csv_rows(audit)
    page = (HERE/'targets.template').read_text(encoding='utf-8')
    payload = {'rpm':RPM_BINS,'map':MAP_BINS,'st':STOICH10,
               'points':[[projected[n,p] for n in RPM_BINS] for p in MAP_BINS]}
    result['59F_Speeduino_targets.html'] = page.replace('/*TABLES*/',json.dumps(payload,separators=(',',':')))
    print('Both lookups verified at 288 source cells, 4000 additional coordinates, 288 MAP samples and 256 Speeduino points.')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    check = parser.parse_args().check
    if not check:
        OUT.mkdir(exist_ok=True)
    for name,content in build().items():
        path = OUT/name
        if check:
            if path.read_bytes()!=content.encode('utf-8'):
                raise SystemExit('Rebuild '+name)
        else:
            path.write_bytes(content.encode('utf-8'))
