"""Verify the two stationary 59F Lab 0.10 CAN + KKL captures. Offline only.

With no arguments, use the public extracts. --originals additionally checks
two private Lab CSVs against these extracts. No serial access or ECU commands.
"""
import argparse
from collections import Counter
import csv
from itertools import groupby, pairwise
from pathlib import Path
from statistics import median
from struct import unpack_from

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'bench/can/lab010'
FIELDS = 'pc_us,source,kind,s3_rel_us,seq,gap,rejects,id_hex,dlc,data_hex,pid,tx_hex,rx_hex'.split(',')
PAYLOADS = {'0x0DD': '00140000000000', '0x701': '0056'}
# Whitelist only the observed standard diagnostic exchanges, with no identity data.
READINGS = {'00':'BE3EB811', '03':'0100', '04':'00', '06':'80', '07':'80',
            '0B':'0C', '0C':'0000', '0D':'00', '0E':'80', '14':'0080', '15':'0080'}
REFUSED = {'05','0F','11'}


def check_obd(kind, pid, tx, rx):
    if kind == 'deadline':
        assert pid == '15' and not tx and not rx
        return
    assert tx[:3] == bytes([0xc0 + len(tx)-4, 0x33, 0xf1])
    assert rx[:3] == bytes([0x80 + len(rx)-4, 0xf1, 0x10])
    for wire in (tx,rx):
        assert sum(wire[:-1]) % 256 == wire[-1]
    if kind == 'start':
        assert not pid and tx[3:-1].hex() == '81' and rx[3:-1].hex() == 'c1e98f'
        return
    assert tx[3:-1].hex().upper() == '01'+pid
    if kind == 'refused':
        assert pid in REFUSED and rx[3:-1] == bytes.fromhex('7F0122')
    else:
        assert kind == ('mask' if pid == '00' else 'sample')
        assert rx[3:-1].hex().upper() == '41'+pid+READINGS[pid]


def extract(path, mode):
    """Allowlisted numeric timing, two frame types and checked KKL bytes only."""
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    assert rows[0]['detail'].startswith('59F Lab 0.10 | ') and rows[0]['detail'].endswith('| '+mode)
    assert rows[-1]['detail'] == {'focus':'Time limit | records 25861 | invalid lines 0 | gaps 3884',
                                  'all':'Time limit | records 25751 | invalid lines 0 | gaps 0'}[mode]
    boot = {x['detail'] for x in rows if x['source']=='S3'}
    assert len(boot)==1 and next(iter(boot)).endswith(' PULSE 50 kbit/s')
    anchor = next(int(x['esp_us']) for x in rows if x['source']=='CAN' and
                  (mode=='all' or int(x['seq_gap'])>0))
    out = []
    for x in rows:
        src, kind = x['source'], x['kind']
        row = dict.fromkeys(FIELDS,'')
        row.update(pc_us=str(int(x['elapsed_us'])), source=src, kind=kind)
        if src in ('S3','CAN'):
            row.update(s3_rel_us=str(int(x['esp_us'])-anchor),seq=str(int(x['seq'])),gap=str(int(x['seq_gap'])))
            if src=='S3':
                assert kind=='heartbeat' and x['missed']==x['overrun']=='0'
                row.update(rejects=str(int(x['issues'])))
            else:
                ident=x['can_id_hex']
                assert x['format']=='S' and kind=='no_ack' and x['data_hex']==PAYLOADS[ident]
                assert int(x['dlc'])*2==len(PAYLOADS[ident])
                row.update(id_hex=ident,dlc=str(int(x['dlc'])),data_hex=PAYLOADS[ident])
        elif src=='OBD':
            tx=rx=b''
            if x['trace']:
                sent,received=x['trace'].split(' | RX  ')
                assert sent.startswith('TX  ')
                tx=bytes.fromhex(sent[4:])
                echoed=bytes.fromhex(received)
                assert echoed.startswith(tx)
                rx=echoed[len(tx):]
                if kind=='unavailable':
                    kind='refused'
            else:
                assert kind=='unavailable' and x['detail']=='context deadline exceeded'
                kind='deadline'
            check_obd(kind,x['pid_hex'],tx,rx)
            row.update(kind=kind,pid=x['pid_hex'],tx_hex=tx.hex().upper(),rx_hex=rx.hex().upper())
        else:
            assert src=='LAB' and kind in ('start','stop')
        out.append(row)
    return out


def refs():
    files=sorted((ROOT/'firmware/59F/304KiB').glob('*HW303_1812*.bin'))
    assert len(files)==4
    for f in files:
        d=f.read_bytes()
        for slot, pos, ident, size in [(2,0x4ADFE,0xDD,7),(3,0x4AE38,0x701,2)]:
            obj=unpack_from('<BBIBBBB',d,0x4B116+10*(slot-1))
            assert obj==(slot,slot,ident,1,0,size,0)
            assert unpack_from('<HH',d,pos)==(ident,size)
    old=(ROOT/'firmware/Earlier_uploads/IAW59F_M3_HW023_3804-ML4_46820323.bin').read_bytes()
    assert unpack_from('>HB',old,0x3C232)==(0x701,2)
    print('Four 1812 HW303 images and the HW023 3804 reference agree on 0x701 / DLC 2.')


def intervals(run):
    return [int(b['s3_rel_us'])-int(a['s3_rel_us']) for a,b in pairwise(run)]


def verify(mode,rows):
    focus=mode=='focus'
    assert rows[0]['kind']=='start' and rows[-1]['kind']=='stop'
    assert 60_000_000 <= int(rows[-1]['pc_us']) < 60_200_000
    serial=[x for x in rows if x['source'] in ('CAN','S3')]
    assert serial[0]['source']=='S3' and min(intervals(serial))>=0
    for x,y in pairwise(serial):
        assert int(y['seq'])-int(x['seq'])-int(y['source']=='CAN')==int(y['gap'])>=0
    jumps=[(int(x['seq']),int(x['gap'])) for x in serial if int(x['gap'])]
    assert jumps==([(3902,3884)] if focus else [])
    prefix=[x for x in serial if int(x['s3_rel_us'])<0]
    assert Counter(x['source'] for x in prefix)==({'CAN':17,'S3':72} if focus else {'S3':1})
    if focus:
        assert len({x['pc_us'] for x in prefix[:72]})==1
        assert int(prefix[71]['s3_rel_us'])-int(prefix[0]['s3_rel_us'])==35_500_000
        assert prefix[-1]['pc_us']==serial[len(prefix)]['pc_us'] and int(prefix[-1]['s3_rel_us'])==-9_035_058
    all_can=[x for x in serial if x['source']=='CAN']
    for x in all_can:
        assert x['kind']=='no_ack' and x['data_hex']==PAYLOADS[x['id_hex']]
        assert int(x['dlc'])*2==len(x['data_hex'])
    can=[x for x in all_can if int(x['s3_rel_us'])>=0]
    assert [int(x['seq']) for x in can]==list(range(3902,29746) if focus else range(90438,116189))
    assert int(can[0]['s3_rel_us'])==0 and int(can[-1]['s3_rel_us'])==(60007465 if focus else 59788151)
    counts=Counter(x['id_hex'] for x in can)
    assert counts==({'0x0DD':18914,'0x701':6930} if focus else {'0x0DD':18851,'0x701':6900})
    runs=[(k,list(v)) for k,v in groupby(can,lambda x:x['id_hex'])]
    assert runs[0][0]==runs[-1][0]=='0x0DD'
    groups=[g for k,g in runs if k=='0x701']
    assert all(len(g)==30 for g in groups)
    periods=intervals([g[0] for g in groups])
    assert (min(periods),median(periods),max(periods))==((260026,260055,260090) if focus else (260027,260056,260090))
    dd=[g for k,g in runs[1:-1] if k=='0x0DD']
    assert Counter(map(len,dd))==({82:228,80:1,81:1} if focus else {82:229})
    for series,expected in [(groups,1620),(dd,2540)]:
        assert median(t for g in series for t in intervals(g))==expected
    h=[int(x['rejects']) for x in serial if x['source']=='S3' and int(x['seq'])>0]
    assert len(h)==120 and all(a<=b for a,b in pairwise(h))
    assert (h[0],h[-1])==((48,341) if focus else (1039,1317))
    obd=[x for x in rows if x['source']=='OBD']
    assert all(int(can[0]['pc_us'])<=int(x['pc_us'])<=int(can[-1]['pc_us']) for x in obd)
    for x in obd:
        check_obd(x['kind'],x['pid'],bytes.fromhex(x['tx_hex']),bytes.fromhex(x['rx_hex']))
    accepted=Counter(x['pid'] for x in obd if x['kind']=='sample')
    assert accepted==({'0C':60,'0D':59} if focus else {k:41 if k in ('15','06','07') else 42 for k in READINGS if k!='00'})
    assert [x['pid'] for x in obd if x['kind']=='refused']==(['05'] if focus else ['11','05','0F'])
    assert [x['pid'] for x in obd if x['kind']=='deadline']==([] if focus else ['15'])
    assert sum(x['kind']=='mask' for x in obd)==sum(x['kind']=='start' for x in obd)==1
    print(mode, len(all_can),'total,',len(can),'continuous,',len(groups),'0x701 bursts,',
          median(periods),'us median cycle,',sum(accepted.values()),'samples,',h[-1]-h[0],'rejected bursts between heartbeats')
    return can


def chart(records):
    """Align the plots at the first full 0x701 group in each run, never by USB timestamps."""
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MultipleLocator
    ink, gray = '#123348', '#486476'
    colors = {'0x0DD':'#00796B', '0x701':'#B55015'}
    fig, axes = plt.subplots(3, 1, figsize=(11.6, 6.9), gridspec_kw={'height_ratios':[1,1,1.35]})
    fig.subplots_adjust(left=.095, right=.965, top=.8, bottom=.14, hspace=1.03)
    fig.text(.063,.93,'59F Lab   /   Two CAN IDs repeat without an ACK',size=20,color=ink,weight='bold')
    fig.text(.063,.878,'B29 divider   ·   ESP32-S3 pulse decoder   ·   50 kbit/s   ·   Each vertical mark is a recorded attempt',size=12,color=gray)
    for ax in axes:
        for edge in ax.spines.values():
            edge.set_visible(False)
        ax.tick_params(length=0, pad=5, colors=gray, labelsize=10)
        ax.set_axisbelow(True)
        ax.grid(axis='x', color='#dfe6e9')
    period = axes[-1]
    for i, (name, rows) in enumerate(zip(['A   Focused OBD polling','B   All supported OBD channels'],records)):
        starts = [int(next(g)['s3_rel_us']) for k,g in groupby(rows,lambda x:x['id_hex']) if k=='0x701']
        ax=axes[i]
        ax.set_title(name, loc='left',size=12,weight='bold',color=ink,pad=10)
        ax.set_title('ms from first full 0x701 group',loc='right',size=10,color=gray,pad=10)
        ax.set_xlim(-5,585)
        ax.xaxis.set_major_locator(MultipleLocator(50))
        ax.set_ylim(-.48,1.48)
        ax.set_yticks([1,0],labels=['0x701','0x0DD'])
        for y,key in enumerate(['0x0DD','0x701']):
            t = [(int(r['s3_rel_us'])-starts[0])/1000 for r in rows if r['id_hex']==key]
            ax.vlines([s for s in t if 0<=s<585],y-.35,y+.35,color=colors[key],lw=1.1)
            ax.get_yticklabels()[1-y].set_color(colors[key])
        elapsed = [(t-starts[0])/1e6 for t in starts[:-1]]
        periods = [(b-a)/1000 for a,b in pairwise(starts)]
        period.scatter(elapsed,periods,s=11,alpha=.72,linewidths=0,marker=['o','^'][i],color=['#465BB2','#16806F'][i],label=['A · Focus','B · All'][i])
    period.set_xlim(0,60)
    period.set_title('Time between 0x701 group starts (ms)',loc='left',color=ink,weight='bold',size=12,pad=10)
    period.set_yticks([260.03,260.06,260.09])
    period.ticklabel_format(axis='y',style='plain',useOffset=False)
    period.legend(loc='lower right',bbox_to_anchor=(1,1),ncol=2,frameon=False)
    period.set_xlabel('Elapsed S3 time (seconds)',labelpad=7,color=gray)
    fig.text(.064,.025,'USB startup backlog excluded. These intervals describe the isolated bench only.',size=10,color=gray)
    fig.savefig(OUT/'bursts.png',dpi=138)


def main():
    if not __debug__:
        raise SystemExit('Run without -O')
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--originals',type=Path,nargs=2,metavar=('FOCUS','ALL'))
    ap.add_argument('--plot', action='store_true', help='Rebuild the figure with matplotlib')
    args=ap.parse_args()
    records=[]
    refs()
    for i,mode in enumerate(('focus','all')):
        with (OUT/(mode+'.csv')).open(newline='') as f:
            rows=list(csv.DictReader(f))
        records.append(verify(mode,rows))
        if args.originals:
            assert extract(args.originals[i],mode)==rows
            print('Checked original, including cable echo and KWP frame checksums.')


    if args.plot:
        chart(records)


if __name__=='__main__':
    main()
