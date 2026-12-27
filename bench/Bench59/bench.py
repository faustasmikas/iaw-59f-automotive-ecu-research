"""One steady capture per row. Python 3.10+ and NumPy. See README.md."""
from pathlib import Path
import argparse, csv
import numpy as np

def edges(raw, bit, invert=False):
    a = (raw >> bit) & 1
    if invert:
        a ^= 1
    e = np.flatnonzero(a[1:] != a[:-1]) + 1
    return e[a[e] == 1], e[a[e] == 0]

def analyze(raw, hz, rpm, inj_low=False, coil_low=False, offset=0):
    """D0 cycle marker rises at TDC 1; D3 injector; D7 coil 1/4. Width by pulse start."""
    marker, _ = edges(raw, 0)
    if len(marker) < 11:
        raise ValueError("need >=11 D0 rises (10 complete 720 degree cycles)")
    periods = np.diff(marker)
    speeds = 120.0 * hz / periods
    if np.max(abs(speeds/rpm - 1)) > .01:
        raise ValueError("D0 wrong speed, missed edge or unsettled RPM (>1%)")
    start, stop = edges(raw, 3, inj_low)
    _, fire = edges(raw, 7, coil_low)
    if len(stop) and (not len(start) or stop[0] < start[0]):
        stop = stop[1:]
    if len(start) > len(stop) and start[-1] < marker[-1]:
        raise ValueError("truncated final injector pulse; record extra time")
    widths = (stop - start[:len(stop)]) * 1000.0 / hz
    advance, fuel, counts, single, sparks = [], [], [], [], []
    for left,right in zip(marker[:-1], marker[1:]):
        p,q = np.searchsorted(start,[left,right])
        a,b = np.searchsorted(fire,[left,right])
        w = widths[p:q]
        counts.append(len(w))
        fuel.append(float(np.sum(w)))
        single.extend(w)
        # Positive offset means actual TDC is later than the marker.
        phase = (fire[a:b]-left) * (720.0/(right-left))
        advance.extend((offset-phase+180) % 360-180)
        sparks.append(b-a)
    flags = []
    if min(counts)==0: flags.append("missing_injection")
    if min(counts)!=max(counts): flags.append("variable_pulse_count")
    if min(sparks)!=2 or max(sparks)!=2: flags.append("check_spark_count")
    if advance and (min(advance)<-45 or max(advance)>80): flags.append("check_phase")
    if advance and np.ptp(advance)>3: flags.append("spark_variation")
    if np.ptp(fuel)>max(.1,.05*np.median(fuel)): flags.append("fuel_variation")
    def med(x):
        return round(float(np.median(x)),4) if len(x) else ''
    return dict(measured_rpm=med(speeds),cycles=len(periods),
                inj_pulses_per_720=med(counts),inj_pulse_ms=med(single),
                inj_total_ms_per_720=med(fuel),spark_events=len(advance),
                advance_deg_btdc=med(advance),flags=' '.join(flags) or 'OK')

def demo(hz,rpm,kpa):
    # Arbitrary fixtures to exercise the decoder, unrelated to Fiat calibration.
    n=round(hz*120/rpm)
    x=np.zeros(n*14,dtype='u1')
    width=round((.9+.034*kpa)*hz/1000)
    angle=10+rpm/300-0.09*kpa
    for i in range(1,14):
        t=i*n
        x[t:t+100] |= 1
        x[t+n//4:t+n//4+width] |= 8
        for half in [0,1]:
            end=t+round(n*(half/2-angle/720))
            x[end-round(.002*hz):end] |= 128
    return x,angle

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest",nargs="?",type=Path)
    parser.add_argument("--demo",action="store_true")
    parser.add_argument("--out",type=Path)
    parser.add_argument("--inj-low",action="store_true")
    parser.add_argument("--coil-low",action="store_true")
    parser.add_argument("--offset",type=float,default=0,help="true TDC after D0 in degrees")
    args=parser.parse_args()
    if args.demo == bool(args.manifest): parser.error('choose --demo OR a manifest CSV')
    folder=args.out or Path('synthetic' if args.demo else 'results')
    folder.mkdir(exist_ok=True,parents=True)
    if args.demo:
        rows=[dict(file="SYNTHETIC",rpm=r,map_kpa=k,hz=2000000)
              for k in (35,55,75,95) for r in (1200,2400,3600,4800,6000,7000)]
    else:
        with args.manifest.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    if not rows: raise ValueError('empty manifest')
    cells={}
    for row in rows:
        hz,r,k=[float(row[s]) for s in ('hz','rpm','map_kpa')]
        if min(hz,r,k)<=0 or (r,k) in cells: raise ValueError('use positive values and one run per cell')
        if args.demo:
            raw,expected=demo(hz,r,k)
        else:
            raw=np.memmap(args.manifest.parent/row['file'],mode='r',dtype='u1')
        try: d=analyze(raw,hz,r,args.inj_low,args.coil_low,args.offset)
        except ValueError as e: raise ValueError(f"{row['file']}: {e}") from e
        if args.demo:
            assert d['flags']=='OK' and abs(d['advance_deg_btdc']-expected)<.03
            assert abs(d['inj_total_ms_per_720']-(.9+.034*k))<.001
        row.update(d)
        cells[r,k]=d
    with (folder/'quality.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    rpms=sorted({r for r,k in cells})
    for key in ('inj_total_ms_per_720','inj_pulse_ms','advance_deg_btdc'):
        with (folder/(key+'.csv')).open('w',newline='') as f:
            w=csv.writer(f)
            w.writerow(['MAP_kPa / RPM']+rpms)
            for k in sorted({k for r,k in cells}):
                line=[k]
                for r in rpms:
                    d=cells.get((r,k))
                    line.append(d[key] if d and d['flags']=='OK' else '')
                w.writerow(line)
    print(folder, len(rows),'points;',sum(d['flags']!='OK' for d in cells.values()),'flagged')
if __name__=='__main__': main()
