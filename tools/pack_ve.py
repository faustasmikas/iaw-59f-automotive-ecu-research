"""Bundle the 1812 air calculation, Speeduino table and instructions. Python 3.10+."""
import argparse
import hashlib
import io
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'downloads' / 'Speeduino_59F_VE.zip'
SOURCE = ROOT / 'analysis'
BASE = 'https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/blob/main/'


def build():
    subprocess.run([sys.executable, '-B', SOURCE/'load-model/ve.py', '--check'], check=True)
    names = ('59F_1812_VE.csv', '59F_1812_VE_detail.csv', '59F_HW303_VE.html',
             'Speeduino_59F_VE1_16x16.table', 'Speeduino_59F_VE1_16x16.csv')
    files = {f:(SOURCE/f).read_bytes() for f in names}
    guide = (SOURCE/'VE.md').read_text(encoding='utf-8')
    guide = guide.replace('](../', ']('+BASE).replace('](load-model/', ']('+BASE+'analysis/load-model/')
    files['README.md'] = guide.encode()
    files['START_HERE.txt'] = """Fiat 1.2 FIRE 8V  |  Speeduino VE1  |  provisional air model

Open 59F_HW303_VE.html locally to view both grids. See README.md for assumptions.
The original 24 RPM by 12 MAP grid is for reference. It is not a Speeduino file.
The separate 16 by 16 .table is for checking offline in a copy of the primary VE
table in TunerStudio. Compare all cells with the matching CSV before use.

Assumed firmware definition 202501.7. MAP load, Fixed MAP/100 multiplication,
stoich/target AFR incorporation. At 3000 RPM expect 69 at 30 kPa and 94 at 100 kPa.
The conversion ends at 6600 RPM and 100 kPa. No extrapolation.

AI-assisted estimate only. No TunerStudio import or running-engine validation.
The 1812 reference differs from the 1808 project ECU. The absolute scale is
inferred. Check injector data, fuel pressure, Required Fuel, timing, temperatures
and wideband readings independently before putting load on the engine.
The file contains no ignition map or startup settings. Keep a backup.
""".encode()
    files['SHA256SUMS.txt'] = ''.join(f'{hashlib.sha256(v).hexdigest()}  {k}\n'
                                     for k,v in sorted(files.items())).encode()
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    check = parser.parse_args().check
    members = {OUT.stem+'/'+k:v for k,v in build().items()}
    manifest = OUT.with_name('SHA256SUMS.txt')
    if not check:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf,'w') as archive:
            for name, payload in sorted(members.items()):
                entry = zipfile.ZipInfo(name)
                entry.external_attr = 0o100644 << 16
                archive.writestr(entry, payload, compress_type=zipfile.ZIP_DEFLATED)
        OUT.write_bytes(buf.getvalue())
        lines = [s for s in manifest.read_text().splitlines() if not s.endswith('  '+OUT.name)]
        lines.append(hashlib.sha256(OUT.read_bytes()).hexdigest()+'  '+OUT.name)
        manifest.write_text('\n'.join(sorted(lines,key=lambda s:s.split(maxsplit=1)[1]))+'\n')
    with zipfile.ZipFile(OUT) as archive:
        if sorted(archive.namelist()) != sorted(members) or any(
                archive.read(n) != v for n,v in members.items()):
            raise SystemExit('Rebuild '+OUT.name)
    digest = hashlib.sha256(OUT.read_bytes()).hexdigest()
    if digest+'  '+OUT.name not in manifest.read_text().splitlines():
        raise SystemExit('Check download manifest')
    print(OUT.name,digest)


if __name__ == '__main__':
    main()
