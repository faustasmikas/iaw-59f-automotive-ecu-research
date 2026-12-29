"""Build the HW303 VE study from the checked 1812 BIN. No ECU or file editing."""
import argparse
import csv
import io
import json
import math
import struct
from xml.etree import ElementTree as ET
from bisect import bisect_right

from make import HERE, buf, data
from replay import case

OUT = HERE.parent
ROOT = OUT.parent
IAT, ECT, REF = 40, 90, 1010  # Celsius, Celsius and tenths of a kPa
CC, CYL, R = 1242, 4, 287.05
FLOW, AFR = 109.4, 14.6  # n-heptane test rate (g/min), illustrative mass ratio
P0 = 101325  # assumed normalization pressure in Pa
K = 0.025  # mg per DBC6 count. Hypothesis, NOT an established diagnostic scale.
ANCHOR = (3000, 1000)


def charge(rpm, pressure):
    load, _, _ = case(rpm, pressure, IAT, ECT, REF)
    a, b = data['coeff'][3:5]
    return load, load * a * b // 10000


def check_evidence():
    # Selected data operands and arithmetic, all addresses are FILE offsets.
    # Fingerprints identify the specific instructions used in the review.
    for offset, raw in {
        0x2F586: 'f2f7a697 f2f9a897 d110 1b79',
        0x2F5B2: 'f2fccadb f0d7 e6fe1027 da030498',
        0x2F5CC: 'f6f8c6db e6f78096 e6fc9800',
        0x2F5E0: 'f2f46adc f2feaa97',
        0x2F5F4: 'e6fa3c00',
        0x3DE56: 'f2fdfc75',
        0x3DE88: 'f2fcc6db e00d e6fe127a e00f da03649a',
        0x1B012: 'f2f84ad3 5c38 7c18',
        0x3F532: 'e6ffc003 f6ff1ae2',
        0x3FD6E: 'f2fc1ae2 7c5c f2fe40fe',
        0x3FFFA: 'f2f40ee2 f2f510e2 f0c4 5c54 5c55',
        0x3076C: 'e6f4c0e1 e6f5e400',
        0x32198: '00ee 10ff',
        0x321C8: 'e6fa6400',
        0x321DC: '7c64 bc65 5cae 704e e06a',
    }.items():
        assert buf.startswith(bytes.fromhex(raw), offset), hex(offset)
    assert struct.unpack_from('<H', buf, 0x475FC)[0] == 146
    assert struct.unpack_from('<H', buf, 0x4768C+14)[0] == 10000
    assert struct.unpack_from('<H', buf, 0x476AC+14)[0] == 1000
    assert data['coeff'][2:] == (80, 45, 310, 4)
    assert IAT == data['coeff'][2]-40
    j = data['water'].index(ECT+40)
    assert data['ect'][j*12:(j+1)*12] == (10000,)*12
    other = next((ROOT/'firmware/59F/304KiB').glob('*M1_HW304_1808-06B*.bin'))
    control = struct.unpack_from('<6H', other.read_bytes(), 0x4977E)
    assert control == (1685, 8820, 73, 46, 277, 4)
    for _, _, pivot, factor, _, _ in (data['coeff'], control):
        rho = P0 / (R * (pivot - 40 + 273.15))
        assert round(40 * rho) == factor
    # Conditional timer consistency only. The division is evaluated in real numbers.
    rpm_times_period = 15_000_000 / ((960 >> 5) * 32 / 100)
    us = (2 * 100 / 64) / rpm_times_period * 1_000_000
    assert math.isclose(us, 2)
    assert math.isclose(31250 / (1000 * 146) * (500/250) * us/1000 * (120/60) * AFR, K)
    assert abs(math.pi * 70.8**2 * 78.9 / 1000 - CC) < 1


# Separate projection to Speeduino 202501.7 VE1. Keep all samples inside the donor domain.
RPM_BINS = (700,800,900,1200,1600,1800,2200,2600,3000,3400,3800,4200,5000,5600,6200,6600)
MAP_BINS = (24,28,30,34,40,50,54,60,66,74,80,86,90,94,96,100)


def speeduino(points):
    for axis, quantum, lo, hi in [(RPM_BINS,100,min(data['rpm']),max(data['rpm'])),
                                  (MAP_BINS,2,min(data['map'])/10,max(data['map'])/10)]:
        assert len(axis) == len(set(axis)) == 16 and tuple(sorted(axis)) == axis
        assert all(lo <= n <= hi and n % quantum == 0 and n//quantum <= 255 for n in axis)
    z = []
    for kpa in MAP_BINS:
        row = []
        for rpm in RPM_BINS:
            load,scaled = charge(rpm,kpa*10)
            ideal = kpa*1000 * (CC/CYL) / (R*(IAT+273.15))
            value = math.floor(100 * scaled * K / ideal + 0.5)
            assert load > 0 and 1 <= value <= 255
            if (rpm,kpa*10) in points:
                assert value == math.floor(points[rpm,kpa*10]+0.5)
            row.append(value)
        z.append(row)
    # Calculate interpolation error on native points inside the smaller grid.
    # This is geometric bilinear interpolation, not the Speeduino fixed-point implementation.
    def bracket(axis, x):
        i = min(len(axis)-2, bisect_right(axis,x)-1)
        return i,(x-axis[i])/(axis[i+1]-axis[i])
    errors = []
    for (rpm,p),ve in points.items():
        if rpm < RPM_BINS[0] or p < 10*MAP_BINS[0]:
            continue
        i,f = bracket(RPM_BINS,rpm)
        j,g = bracket(MAP_BINS,p/10)
        value = sum(y*(z[r][i]*(1-f)+z[r][i+1]*f) for y,r in [(1-g,j),(g,j+1)])
        errors.append((abs(value-ve),rpm,p/10))
    assert len(errors)==253
    print('16x16 versus 253 in-range native VE samples. Mean absolute difference',
          round(sum(e[0] for e in errors)/len(errors),3),'points. Worst',max(errors))

    csvbuf = io.StringIO()
    w = csv.writer(csvbuf,lineterminator='\n')
    w.writerow(['MAP kPa / RPM',*RPM_BINS])
    # CSV mirrors a high-load-at-top editor. XML stores the lowest MAP row first.
    for y,row in reversed(list(zip(MAP_BINS,z))):
        w.writerow([y,*row])
    root = ET.Element('tableData',xmlns='http://www.EFIAnalytics.com/:table')
    ET.SubElement(root,'bibliography',author='IAW 59F research', company='Estimated VE only')
    ET.SubElement(root,'versionInfo',fileFormat='1.0')
    t = ET.SubElement(root,'table',cols='16',rows='16')
    def lines(items):
        return '\n' + ''.join('      '+str(x)+'\n' for x in items) + '    '
    ET.SubElement(t,'xAxis',cols='16',name='rpm').text = lines(RPM_BINS)
    ET.SubElement(t,'yAxis',rows='16',name='fuelLoad').text = lines(MAP_BINS)
    ET.SubElement(t,'zValues',cols='16',rows='16').text = lines(
        ' '.join(f'{v}.0' for v in row) for row in z)
    ET.indent(root,space='  ')
    xml = '<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n'+ET.tostring(root, encoding='unicode')+'\n'
    decoded = ET.fromstring(xml).find('{*}table')
    assert [int(x) for x in decoded.find('{*}xAxis').text.split()] == list(RPM_BINS)
    assert [int(y) for y in decoded.find('{*}yAxis').text.split()] == list(MAP_BINS)
    parsed = [[float(v) for v in row.split()] for row in decoded.find('{*}zValues').text.strip().splitlines()]
    assert parsed == z and z[-1][RPM_BINS.index(3000)] == 94
    check = list(csv.reader(io.StringIO(csvbuf.getvalue())))
    assert [list(map(int,r[1:])) for r in check[:0:-1]] == parsed
    assert [int(r[0]) for r in check[:0:-1]] == list(MAP_BINS)
    return {'Speeduino_59F_VE1_16x16.table':xml, 'Speeduino_59F_VE1_16x16.csv':csvbuf.getvalue()}


def build():
    check_evidence()
    matrix, detail = io.StringIO(), io.StringIO()
    wide = csv.writer(matrix, lineterminator='\n')
    long = csv.writer(detail, lineterminator='\n')
    wide.writerow(['Estimated VE % | RPM / MAP kPa'] + [p//10 for p in data['map']])
    long.writerow(['rpm','MAP_kPa','IAT_C','ECT_C','pressure_ref_kPa','fill_raw','DBCA','DBC6',
                   'index_3000rpm_100kPa_eq_100','assumed_mg_per_DBC6','estimated_air_mg_cylinder_cycle',
                   'ideal_air_mg_cylinder_cycle','estimated_VE_percent','estimated_air_kg_h',
                   'example_AFR','test_flow_g_min_per_injector','ideal_fuel_mg_cylinder_cycle',
                   'ideal_effective_ms_cylinder_cycle','ideal_duty_percent'])
    with (OUT/'59F_1812_load_grid.csv').open(encoding='utf-8-sig', newline='') as src:
        grid = {(int(x['rpm']),int(x['selected_MAP_kPa'])*10):int(x['estimated_load'])
                for x in csv.DictReader(src)}
    base = charge(*ANCHOR)[1] / ANCHOR[1]
    points = {}
    for i, rpm in enumerate(data['rpm']):
        row = [rpm]
        for j, p in enumerate(data['map']):
            load, scaled = charge(rpm, p)
            assert grid[rpm,p] == case(rpm,p,20,90,1010)[0]
            # At the pivot, the stock air adjustment is zero. At 90 °C coolant is unity.
            offset = REF * 100 // 1060
            base_load = max(0,p-offset) * 8897 // 1000
            assert load == base_load * data['fill'][i*12+j] // 10000
            ideal = p * 100 * (CC/CYL) / (R * (IAT+273.15))  # Pa × cc / (J/kg) = mg
            mass = scaled * K
            ve = 100 * mass / ideal
            ratio = 100 * (scaled/p) / base
            air = mass * rpm * 30 * CYL / 1e6  # four-stroke, all cylinders
            fuel = mass / AFR
            ms = fuel / (FLOW/60)
            duty = 100 * ms / (120000/rpm)
            row.append(f'{ve:.1f}')
            long.writerow([rpm,p//10,IAT,ECT,REF//10,data['fill'][i*12+j],load,scaled,
                           f'{ratio:.3f}',K,f'{mass:.3f}',f'{ideal:.3f}',f'{ve:.3f}',f'{air:.4f}',
                           AFR,FLOW,f'{fuel:.3f}',f'{ms:.4f}',f'{duty:.3f}'])
            assert math.isclose(mass, air * 1e6 / (rpm*30*CYL))
            assert math.isclose(air, duty/100 * FLOW * CYL * 60/1000 * AFR)
            assert math.isclose(ve, 100 * air / (CC*1e-6 * rpm*30 * (100*p)/(R*(IAT+273.15))))
            points[rpm,p] = ve
        wide.writerow(row)
    assert len(points) == len(grid) == 288 and charge(*ANCHOR) == (9276,12940)
    assert round(points[ANCHOR],1)==93.7 and round(points[6600,1000],1)==65.6
    assert max(points, key=points.get) == ANCHOR
    print('Verified 288 cells against the 1812 replay and stored load grid. Absolute scale conditional.')
    page = (HERE/'ve.template').read_text(encoding='utf-8')
    page = page.replace('/*DATA*/',json.dumps(data, separators=(',',':'))).replace(
        '/*MODEL*/',(HERE/'calc.js').read_text(encoding='utf-8').split('function output(')[0])
    adapted = speeduino(points)
    page = page.replace('/*SPEEDUINO*/',json.dumps(adapted))
    return {**adapted, '59F_1812_VE.csv':matrix.getvalue(), '59F_1812_VE_detail.csv':detail.getvalue(),
            '59F_HW303_VE.html':page}


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--check', action='store_true', help='compare without rebuilding')
    for_check = args.parse_args().check
    for name, content in build().items():
        path = OUT/name
        if for_check:
            if path.read_bytes() != content.encode('utf-8'):
                raise SystemExit('Rebuild '+name)
        else:
            path.write_bytes(content.encode('utf-8'))
