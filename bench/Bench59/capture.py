"""Stepped capture for dummy-load bench only. Configure the Pico and verify by scope first."""
import argparse,csv,subprocess,time
from pathlib import Path
import serial
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('plan',type=Path)
p.add_argument('port',help='e.g. COM6 or /dev/ttyACM0')
p.add_argument('folder',type=Path,help='new folder')
p.add_argument('--settle',type=float,default=5)
p.add_argument('--seconds',type=int,default=3)
p.add_argument('--run',action='store_true',help='actually control the bench, after manual startup')
a=p.parse_args()
with a.plan.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
if not rows or a.settle<1 or a.seconds<1: p.error('empty or invalid plan')
seen=set()
for r in rows:
    rpm=int(r['rpm']); k=float(r['map_kpa'])
    if not 100<=rpm<=7200 or not 0<k<=120 or (rpm,k) in seen: p.error('invalid or duplicate point')
    if a.seconds*rpm<1440:p.error('increase --seconds for low RPM')
    seen.add((rpm,k))
    for ch in ['A','B']:
        if r[ch] and not 0<=int(r[ch])<=4095: p.error('invalid DAC code')
print(len(rows),'points, approximately',len(rows)*2*a.seconds,'MB. MAP labels are user-supplied.')
if not a.run: print('Dry run. No devices opened.'); raise SystemExit
a.folder.mkdir(parents=True,exist_ok=False)
with serial.Serial(a.port,115200,timeout=2) as port, (a.folder/'run.csv').open('w',newline='') as f:
    def cmd(s):
        port.write((s+'\n').encode())
        answer=port.readline().decode().strip()
        if answer not in ('OK','DAC ACK') and not (s=='?' and answer.startswith('rpm ') and answer.endswith(' stall 0')):
            raise RuntimeError(f'{s} -> {answer!r}. Check board, DAC and timing.')
        return answer
    writer=csv.DictWriter(f,fieldnames=['file','hz']+list(rows[0]))
    writer.writeheader()
    time.sleep(1)
    port.reset_input_buffer()
    if int(cmd('?').split()[1])<=0:raise RuntimeError('Start waveform and verify sync manually first.')
    try:
        for i,row in enumerate(rows):
            print(i,row,flush=True)
            cmd('R '+row['rpm'])
            for ch in ('B','A'):
                if row[ch]:cmd(ch+' '+row[ch])
            time.sleep(a.settle)
            cmd('?')
            name=f'cell{i:04d}.bin'
            dest=a.folder/name
            subprocess.run(['sigrok-cli','-d','fx2lafw','--config','samplerate=2000000',
                            '--samples',str(2000000*a.seconds),'-O','binary','-o',str(dest)],
                           check=True,timeout=a.seconds+20)
            if dest.stat().st_size!=2000000*a.seconds:raise ValueError('expect 8 digital channels, 1 byte/sample')
            cmd('?')
            writer.writerow(dict(row,file=name,hz=2000000)); f.flush()
    finally:
        port.write(b'STOP\n')
        print(port.readline().decode().strip())
