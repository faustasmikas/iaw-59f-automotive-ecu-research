"""Replay the three paired Hantek captures. Use --plot to regenerate the graph."""
import argparse
import csv
from itertools import groupby
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'analysis/can'))
from scope import frame, scan

HERE = ROOT / 'bench/can'
REPORT = (0xdd, bytes.fromhex("00 14 00 00 00 00 00"), False)


def pair(number):
    with (HERE/f'test{number}.csv').open() as f:
        rows = list(csv.reader(f))
    assert rows.pop(0) == ['sample', 'B20_CH2_V', 'B29_CH1_V']
    assert [int(r[0]) for r in rows] == list(range(1875 if number == 2 else 2000))
    return [[float(r[k]) for r in rows] for k in (1, 2)]


def compile_replay(tmp):
    # Compile the actual sketch decoder against a host pulse feeder.
    source, exe = tmp/'check.cpp', tmp/'replay'
    source.write_text(r'''
#include "BenchFrame.h"
#include <cstdio>
int main() {
  BenchFrame f;
  unsigned level,us;
  while(scanf("%u%u",&level,&us)==2)
    if(!f.pulse(level,us,20)) return 1;
  if(!f.decode(true)) return 1;
  printf("%03X %u %u ", f.id,unsigned(f.dlc),unsigned(f.ack));
  for(unsigned j=0;j<f.dlc;j++)printf("%02X",f.payload[j]);
}
''')
    subprocess.run(['g++', '-std=c++17', '-Wall', '-Wextra', '-Werror', '-I',
                    ROOT/'lab/0.10/Can59S3', source, '-o', exe], check=True)
    return exe


def replay(exe, levels, spb):
    pulses = [(k, 20*len(list(g))//spb) for k,g in groupby(levels)]
    # An idle timeout may omit the last high plateau.
    assert pulses[-1][0] == 1
    text = ''.join(f'{k} {n}\n' for k,n in pulses[:-1])
    return subprocess.run([exe], input=text, capture_output=True, text=True)


def check(exe):
    diffs = {}
    for i in [1,2,3]:
        a,b = pair(i)
        diff = diffs[i] = [y-x for x,y in zip(a,b)]
        medians = [round(median(v for v,d in zip(w,diff) if (d>0)==high),4)
                   for high in [True,False] for w in [a,b]]
        print('Test',i,'medians V, 20/29 recessive then dominant',medians)
        if i == 2:
            continue
        spb = 2 if i==1 else 8
        starts = [k for k in range(15*spb,len(diff)) if diff[k]<0 and min(diff[k-15*spb:k])>0]
        assert starts == ([516,1532] if i==3 else list(range(150,2000,254)))
        for wire,threshold,rising in [(a,2.4,True),(b,2.4,False),(diff,0,False)]:
            if i==3:
                assert list(scan(wire,8,threshold,rising))==[(516,*REPORT)]
            bits = [int((v>threshold)!=rising) for v in wire]
            for start in starts[:-1]:
                part = bits[start:start+127*spb]
                stream = part[spb//2::spb]
                assert frame(iter(stream))==REPORT
                assert stream[100:102] == [1,1]
                if exe:
                    r = replay(exe,part,spb)
                    assert r.returncode==0 and r.stdout=='0DD 7 0 00140000000000'
                    bad = part.copy()
                    bad[8*spb:9*spb] = [1-bad[8*spb]]*spb
                    assert replay(exe,bad,spb).returncode==1
                    ack = part.copy()
                    ack[101*spb:102*spb] = [0]*spb
                    assert replay(exe,ack,spb).stdout=='0DD 7 1 00140000000000'
    # Test 2 is below one sample/bit. Check only for consistency with a
    # repeated template. Fit a single phase per file, never individual bits.
    ref = [int(v>0) for v in diffs[3][516:1532]]
    for i,step in [(1,4),(2,32/3),(3,1)]:
        data = [(round(j*step),int(x>0)) for j,x in enumerate(diffs[i]) if abs(x)>2]
        phases = [p for p in range(len(ref)) if all(ref[(p+j)%len(ref)]==x for j,x in data)]
        assert phases and len(data)==(1844 if i==2 else 2000)
        print('Template',i,len(data),'stable samples agree, first matching phase',phases[0])
    print('Test 3 verified, test 1 corroborates 7 repeats. ID 0x0DD DLC 7 no ACK.')


def plot():
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MultipleLocator
    a,b=pair(3)
    x=[(i-516)*2.5 for i in range(len(a))]
    fig,axes=plt.subplots(3,1,figsize=(11.6,6.6),gridspec_kw={'height_ratios':[1.15,1,1]})
    fig.subplots_adjust(left=.07,right=.972,top=.81,bottom=.092,hspace=.74)
    fig.text(.07,.93,'59F bench CAN   /   0x0DD repeats without an ACK',color='#103744',fontsize=20,weight='bold')
    fig.text(.07,.875,'Hantek 1008C   ·   Test 3   ·   2,000 paired samples   ·   500 µs/div   ·   10 divisions assumed',color='#405963',fontsize=12)
    for ax,(lo,hi,step,title) in zip(axes,[
        (-1290,3707,500,'One attempt starts at 0 µs and the next at 2,540 µs'),
        (-40,360,20,'Start of frame   /   pin 20 rises and pin 29 falls'),
        (1920,2200,20,'ACK slot   /   both lines remain recessive at 2,020–2,040 µs')]):
        for volts,label,color in [(a,'B20  /  CH2','#00796a'),(b,'B29  /  CH1','#be530b')]:
            ax.step(x,volts,where='post',label=label,color=color,linewidth=1.5)
        ax.set_xlim(lo,hi);ax.set_ylim(-.35,5.4)
        ax.set_yticks([0,2.5,5]);ax.set_ylabel('V',rotation=0,labelpad=13)
        ax.set_title(title,loc='left',size=11,color='#163641',weight='bold',pad=10)
        ax.xaxis.set_major_locator(MultipleLocator(step))
        ax.tick_params(labelsize=9,colors='#405963',length=0,pad=5)
        ax.grid(axis='x',color='#dfe6e6')
        for side in ax.spines.values(): side.set_visible(False)
    axes[0].legend(loc='lower right',bbox_to_anchor=(1,1),ncol=2,frameon=False)
    axes[1].axvspan(0,20,color='#d1eeec')
    axes[2].axvspan(2020,2040,color='#ffe0b9')
    axes[2].set_xlabel('Time from the first complete start of frame (µs)',labelpad=9)
    fig.savefig(HERE/'pins.png',dpi=150)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plot',action='store_true')
    parser.add_argument('--cpp',action='store_true',help='Also test the Arduino C++ decoder on the host')
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as d:
        check(compile_replay(Path(d)) if args.cpp else None)
    if args.plot:
        plot()
