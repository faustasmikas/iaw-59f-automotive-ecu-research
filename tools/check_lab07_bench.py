"""Recheck the recorded Lab 0.7 bench results offline, with optional private inputs.

Fixed regression case. The USB-only condition for the stopped link test is
operator testimony. No serial port or cloud access is used by this script.
"""
import argparse
import hashlib
import json
from pathlib import Path

from check_lab04_bench import identity, require

PUBLIC = Path(__file__).resolve().parents[1] / "bench/1808-0MZ-lab07.json"
ID = dict(Part="55181132", Hardware="IAW59FHW303", Software="18080MZ",
          Family="59FM3", ISO="0D 07 8F 19 91", IDSize=61)
LAB = "59F Lab 0.7"
TARGET = "Fiat 55181132 / IAW59FHW303 / 59FM3 / 18080MZ"


def select(r, keys):
    return {k: r[k] for k in keys}


def private(paths, earlier=None):
    """Distinguish reports by file content, never by file name or clock."""
    unique = {p.read_bytes() for p in paths}
    reports = {}
    for raw in unique:
        r = json.loads(raw)
        if 'Trace' in r:
            key = 'Identification'
            ident = identity(r)  # checks the two recorded exchanges and their echoes
            require(r['Error']=='' and r['Stage']=='Identification response', 'ID status')
            if earlier:
                previous = json.loads(earlier.read_bytes())
                require(identity(previous)==ident and earlier.resolve() not in
                        {p.resolve() for p in paths}, 'earlier ID comparison')
            item = select(r, ID)
        elif 'Exchanges' in r:
            require(r['Tool']==LAB and r['Target']==TARGET and r['Port'] in r['Ports'], 'link target')
            key = {'PASS':'Connected', 'STOPPED':'Disconnected'}[r['Status']]
            item = select(r, ('Status','Stage','MatchingIDs'))
            fields = ('Action','RxBytes','Echo','ReplyBytes','ChecksumValid','ElapsedMs','Outcome')
            item['Exchanges'] = [select(e,fields) for e in r['Exchanges']]
        elif 'Steps' in r:
            require(r['Tool']==LAB and r['Test']=='USB only · no ECU or wire speed measurement','rate test')
            key = 'Driver'
            item = select(r, ('Status','Steps'))
        else:
            require(r['Version']==LAB and r['Attempts'] is None and
                    all(r[k]=='' for k in ('Software','Hardware','Part','Variant')), 'receiver type')
            key = 'Receiver'
            item = select(r, ('Source','TargetFields','FrameCount','DataBytes','FillBytes',
                              'PayloadSHA256','LayoutSHA256','Sections','Checks'))
        require(key not in reports, 'different files for the same test')
        reports[key] = item
    require(len(reports)==5, 'expected ID, driver rates, both link results and self-test')
    print(f'{len(paths)} files, {len(unique)} distinct reports. Raw ID start and response validated.')
    return reports


def digest(b):
    return hashlib.sha256(b).hexdigest()


def verify(reports):
    require(reports['Identification']==ID, 'wrong ECU profile')
    for key, times in [('Disconnected',[951]), ('Connected',[65,314,314,306])]:
        link = reports[key]
        ok = key=='Connected'
        status = ('PASS','Complete',3) if ok else ('STOPPED','Start communication',0)
        require((link['Status'],link['Stage'],link['MatchingIDs'])==status, 'wrong link result')
        require(len(link['Exchanges'])==len(times), 'wrong exchange count')
        for i, e in enumerate(link['Exchanges']):
            echo_size, reply_size = (6,67) if i else (5,7)
            expected = dict(Action=f'Read ID {i}' if i else 'Start communication',
                            RxBytes=echo_size+reply_size if ok else 0, Echo=ok,
                            ReplyBytes=reply_size if ok else 0, ChecksumValid=ok,
                            ElapsedMs=times[i], Outcome='OK' if ok else
                            'No ECU response. Check the setup and protocol compatibility')
            require(e==expected, 'unexpected exchange summary')
    require(reports['Driver']==dict(Status='PASS',Steps=[
        dict(Requested=n,Reported=n,Result='Matched') for n in (10400,62000)]), 'rate report')

    # Rebuild the seeded xorshift32 payload independently of the Go receiver.
    group = 16*1024
    fill = bytes(64*1024)
    state = 0x59F303
    payload = bytearray()
    for _ in range(15*group):
        state ^= (state << 13) & 0xFFFFFFFF
        state ^= state >> 17
        state ^= (state << 5) & 0xFFFFFFFF
        payload.append(state & 255)
    parts = [dict(Number=i+1, FileOffset=i*group+(len(fill) if i else 0),
                  SHA256=digest(payload[i*group:(i+1)*group])) for i in range(15)]
    expected = dict(Source='Synthetic self-test',TargetFields=False,FrameCount=15*(282+1),
                    DataBytes=len(payload),FillBytes=len(fill),Sections=parts,
                    PayloadSHA256=digest(payload),
                    LayoutSHA256=digest(payload[:group]+fill+payload[group:]),
                    Checks=['Reassembled bytes match the source','Bad regular checksum rejected',
                            'Bad final checksum rejected','Truncated input rejected'])
    require(reports['Receiver']==expected, 'synthetic data or checks differ')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('paths',nargs='*',type=Path,help='Private 0.7 reports including duplicates')
    parser.add_argument('--earlier',type=Path,help='Separate earlier private Lab ID JSON')
    args = parser.parse_args()
    public = json.loads(PUBLIC.read_bytes())
    verify(public)
    if args.paths:
        require(private(args.paths,args.earlier)==public, 'private/public mismatch')
    elif args.earlier:
        parser.error('Supply the private 0.7 reports with --earlier')
    print('Both link summaries and driver rates verified. All 15 synthetic sections and both hashes match.')
    print('The reports contain no physical flash or ECU EEPROM data.')
