"""Reproduce the stock 59F.M3 HW023 3804-ML4 steady input load path at exact grid points.
Uses released cell data only. No ECU connection. Python 3.9 or later.
"""
from pathlib import Path
import argparse, csv
from bisect import bisect_right
ROOT=Path(__file__).resolve().parent
def read_cells():
    data={}
    with (ROOT/'Evidence/Cells.csv').open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            data.setdefault(r['object_hex'][2:],[]).append(int(r['raw']))
    return data
D=read_cells()
P,N,A,W,L=[D[a] for a in ('3DFE6','3DF46','3E026','3E056','3DF1E')]
def one(k): return D[k][0]
def locator(points,v):
    """High byte is the lower cell index. Low byte is a fraction in 256ths."""
    i=max(0,bisect_right(points,v)-1)
    if i==len(points)-1 or v<=points[0]:return i*256
    return i*256+(v-points[i])*256//(points[i+1]-points[i])
def compute(pressure=500,rpm=3000,air=60,coolant=130,ref=1010):
    """Integer inputs. Pressures in 0.1 kPa equivalent, temperatures in C + 40."""
    if not one('3C8F6')<=ref<=one('3C8F8'):raise ValueError('Reference outside stock update limits')
    j=P.index(pressure)
    i=N.index(rpm)
    k=i*len(P)+j
    temp_gain=D['3CDAA'][A.index(air)]
    cool_gain=D['3CDCA'][W.index(coolant)*len(P)+j]
    dp=max(0,pressure-ref*100//one('3C8E8'))
    base=dp*one('3C8EA')//1000
    corrected=base*D['3C92A'][k]//10000
    gain=D['3CB6A'][k]*temp_gain//1000
    step=corrected*gain//30000
    delta=(air-one('3C8EC'))*step
    if not -32767<=delta<=32767:raise ValueError('Out of model range')
    hot=max(0,min(65535,corrected-delta))
    load=min(30000,hot*cool_gain//10000)
    packed=locator(L,load)
    lo,frac=divmod(packed,256)
    hi=lo+int(frac!=0)
    scaled=load*(one('3C8EE')*one('3C8F0'))//10000
    rate=min(16000,scaled*one('3C8F2')*rpm*60//10000000)
    percent=rate*1013*100//(ref*one('3BFDE'))
    pid=min(255,255*percent//100)
    ans=dict(rpm=rpm,selected_MAP_raw=pressure,reference_raw=ref,IAT_C=air-40,coolant_C=coolant-40,
             pressure_difference=dp,base=base,pressure_corrected=corrected,temperature_slope=step,
             temperature_adjusted=hot,coolant_gain_raw=cool_gain,load_4518C=load,coordinate_4560A=packed,
             load_left=L[lo],load_right=L[hi],fraction_256=frac,scaled_45188=scaled,rate_4519C=rate,pid04_byte=pid)
    for name,address in [('spark','38888'),('divisor','3E3EC')]:
        for side,offset in [('left',lo),('right',hi)]:
            pos=i*len(L)+offset
            ans[name+'_'+side+'_addr']='0x%05X'%(int(address,16)+2*pos)
            ans[name+'_'+side+'_raw']=D[address][pos]
    return ans
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--map',type=int,choices=P,default=500,help='Selected MAP in tenths of a kPa')
    parser.add_argument('--rpm',type=int,choices=N,default=3000)
    parser.add_argument('--iat',type=int,choices=[t-40 for t in A],default=20,help='Intake air in degrees C')
    parser.add_argument('--coolant',type=int,choices=[t-40 for t in W],default=90,help='Coolant in degrees C')
    parser.add_argument('--ref',type=int,default=1010,help='Reference in tenths of a kPa')
    parser.add_argument('--grid',action='store_true',help='Emit all 288 RPM and selected MAP combinations as CSV')
    a=parser.parse_args()
    if not one('3C8F6')<=a.ref<=one('3C8F8'):parser.error('Reference must be 600 to 1036 in this calculation')
    if a.grid:
        import sys
        rows=[compute(p,n,a.iat+40,a.coolant+40,a.ref) for n in N for p in P]
        writer=csv.DictWriter(sys.stdout,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    else:
        for k,v in compute(a.map,a.rpm,a.iat+40,a.coolant+40,a.ref).items():print(f'{k:27} {v}')
if __name__=='__main__':main()
