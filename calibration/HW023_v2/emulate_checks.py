"""Optional arithmetic and boundary checks. Run with the stock file as the sole argument.
Shares the SHA-256 gate and isolated M68020 emulator used in emulate_load.py.
"""
from emulate_load import execute,rd,wr,put,emu,reg,tbl,UC_HOOK_CODE
from unicorn.m68k_const import *
from load_model import D,N,L,locator
def write(p,x,n=1):emu.mem_write(p,x.to_bytes(n,'big'))
def expect(got,want,label):
    if got!=want:raise AssertionError((label,got,want))
def state(s,n):
    if s==0:return 2 if n>=6500 else 0
    if s==2:return 4 if n>=6530 else 8 if n<6500 else 2
    if s==4:return 2 if n<6530 else 4
    if s==8:return 2 if n>=6500 else 0 if n<6450 else 8
def main():
    execute(0xe756,0xe768)
    count=0
    for s in [0,2,4,8]:
        for n in list(range(6350,6651))+[0,500,7000,10000,20000]:
            wr(0x4523c,n)
            put(UC_M68K_REG_A1,0x4523c)
            write(0x4525a,s)
            execute(0xf050,0xf0d8)
            new=state(s,n)
            expect((rd(0x4525a,1),rd(0x45259,1)),(new,int(n>=6500 or new==8)),(s,n))
            count+=1
    print('PASS',count,'individual RPM state and output flag checks, including the three threshold equalities.')
    count=0
    for rpm in (0,6400,6500,6529,6530,6531,6600,7000):
        for elapsed in (0,2,998,999,1000,1001,5000):
            for start in [0,0xffffff00]:
                write(0x45259,1)
                wr(0x45240,rpm)
                write(0x4494a,start,4)
                write(0x45460,(start+elapsed)&0xffffffff,4)
                execute(0x21d7a,0x21e6c)
                on=int(rpm>6530 or elapsed>=1000)
                expect((rd(0x44952),rd(0x44954,1),rd(0x44946)),(100*on,on,256*on),(rpm,elapsed))
                count+=1
    print('PASS',count,'gated timer and filtered RPM tests. Count and scaled interval only. No output hardware simulated.')
    count=0
    for v in range(0,2001,10):
        for rpm in [650,1000,1600,3000,3500,6500]:
            period=15000000//rpm
            wr(0x45238,period)
            put(UC_M68K_REG_D3,v)
            execute(0xf652,0xf6a6)
            expect(rd(0x45288),min(65535,(v*16000*32//1000)*period//1800000),(v,period))
            count+=1
    print('PASS',count,'pre-filter speed ratio calculations. Sampled inputs in 0.1 km/h and period counts.')
    count=0
    for v in list(range(0,65536,101))+[29999,30000,30001,39999,40000,40001,49999,50000,50001,65535]:
        write(0x4fe04,0x4f000,4)
        write(0x4f07a,0x4f200,4)
        wr(0x4fe08,v)
        wr(0x4fe0a,30000)
        wr(0x4fe0c,50000)
        execute(0x1f8c8,0x1f914)
        expect(rd(0x4f200,1),min(255,((50000-v)&65535)*256//20000),v)
        count+=1
    print('PASS',count,'OBD trim helper tests with the stock reporting range.')
    for rpm in range(0,8001):
        wr(0x4fe04,rpm)
        execute(0x7a1a,0x7a70)
        for k,ram in [('3DF46',0x4560e),('3DF76',0x45610),('3DF96',0x45612),('3DFA6',0x45614)]:
            expect(rd(ram),locator(D[k],rpm),('RPM band',k,rpm))
        if rpm in (6500,6530,6600,7000):
            print('RPM',rpm,'main 24-point coordinate 0x%04X'%rd(0x4560e))
    print('PASS 8001 RPM values on each of four axes. Main 24-point index clamps at 6600 RPM.')
    for period in (1000,1500,2143,2273,2307,2500,5000,7500,15000,60000,100000):
        put(UC_M68K_REG_D2,period)
        execute(0xeec6,0xeefe)
        expect(rd(0x4523c),15000000//period,('speed calculation',period))
    print('PASS 11 normal period to speed conversion cases.')
    # Direct spark and fuel paths at their 288 common grid intersections.
    # A TBL.SW whose fractional byte is zero returns the stored signed word unchanged.
    emu.hook_add(UC_HOOK_CODE,tbl,begin=0xba54,end=0xba54)
    write(0x451ac,1)
    write(0x44f48,0)
    write(0x45635,1)
    write(0x4525a,0)
    write(0x456d3,0)
    wr(0x45184,0)
    wr(0x45188,5564)
    for a in [0x45700,0x45702,0x45706,0x4570c,0x4570e,0x457ce]:wr(a,1000)
    wr(0x457c6,10000)
    count=0
    for rpm in N:
        wr(0x4fe04,rpm)
        execute(0x7a1a,0x7a70)
        wr(0x456da,rd(0x4560e))
        for load in L:
            wr(0x4fe04,load)
            execute(0x79e8,0x7a18)
            execute(0x23510,0x2356e)
            expect(reg(UC_M68K_REG_D4)&65535,D['38888'][count]&65535,('spark',rpm,load))
            execute(0x4ab4,0x4be4)
            execute(0x5a6c,0x5c5c)
            execute(0x4784,0x4788)
            fuel=D['3E3EC'][count]
            expect(rd(0x457c8),fuel,('fuel',rpm,load))
            execute(0x4bea,0x4c74)
            expect(rd(0x456fa),5564*31250//(146*fuel),('denominator',rpm,load))
            count+=1
    print('PASS',count,'paired main map intersections. Direct spark and neutral fuel corrections. Denominator test with fixed scaled load 5564 and no pressure change.')
    for i,voltage in enumerate(D['3DFC6']):
        wr(0x4fe04,voltage)
        execute(0x7a72,0x7a8a)
        execute(0x20806,0x20818)
        expect(rd(0x4493a),D['3A1FE'][i],('injector voltage offset',voltage))
        for prior in (0,600,2500):
            put(UC_M68K_REG_D4,prior)
            execute(0x20928,0x20936)
            expect(reg(UC_M68K_REG_D0),prior+(rd(0x4493a) if prior else 0),('injector contribution',voltage))
        execute(0x187aa,0x187d2)
        expect(rd(0x44e14),D['3B2EC'][i],('dwell',voltage))
        put(UC_M68K_REG_D2,0)
        put(UC_M68K_REG_A2,0x4f000)
        execute(0x225a6,0x225d4)
        expect(rd(0x4f002),D['3B2EC'][i]*200//160,('dwell hardware count',voltage))
    print('PASS 16 voltage points. Verified zero and nonzero pulse additions, initial dwell and conversion to timer counts.')
    for period in (2300,5000,10000,15000):
        for excess in [1,500,2000,5000,10000]:
            wr(0x45238,period)
            put(UC_M68K_REG_D4,26213+excess)
            put(UC_M68K_REG_D2,0)
            put(UC_M68K_REG_A3,0x4f080)
            wr(0x4f080,120)
            execute(0x216e6,0x21724)
            expect(reg(UC_M68K_REG_D3)&65535,min(540,120+excess*180//period),('angle increment',period,excess))
    print('PASS 20 excess duration to angle calculations, including the 540-degree cap.')
    for limit in [137,141]:
        for old in [0,1]:
            for temp in range(120,151):
                for i,v in enumerate([temp,limit,3,old]):wr(0x4fe04+2*i,v)
                execute(0x4120,0x415a)
                expect(reg(UC_M68K_REG_D0)&255,int(temp>=limit-(3 if old else 0)),('fan',temp,limit,old))
    print('PASS 124 fan temperature hysteresis helper cases. Other fan requests omitted.')
if __name__=='__main__':main()
