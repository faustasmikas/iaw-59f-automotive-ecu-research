"""Bundle the projected lambda, AFR and spark tables. Python 3.10+."""
import argparse
import hashlib
import io
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'downloads' / 'Speeduino_59F_targets.zip'
SOURCE = ROOT / 'analysis' / 'speeduino'
BASE = 'https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/blob/main/'


def build():
    subprocess.run([sys.executable, '-B', SOURCE.parent/'load-model/targets.py', '--check'], check=True)
    names = ('59F_1812_lambda_estimate_24x12.csv', '59F_1812_base_spark_deg_24x12.csv',
             '59F_Speeduino_targets.html', 'Speeduino_59F_cell_audit.csv')
    files = {f:(SOURCE/f).read_bytes() for f in names}
    for kind in ('lambda_estimate', 'ignition_base', 'AFR_stoich_14_7'):
        for ext in ('.csv','.table'):
            name = 'Speeduino_59F_'+kind+ext
            files[name] = (SOURCE/name).read_bytes()
    guide = (SOURCE/'README.md').read_text(encoding='utf-8')
    guide = guide.replace('](../../', ']('+BASE).replace('](../', ']('+BASE+'analysis/')
    files['README.md'] = guide.encode()
    files['START_HERE.txt'] = """Fiat 1.2 FIRE 8V  |  Speeduino 202501.7  |  1812-0MZ reference

Read README.md and open 59F_Speeduino_targets.html locally. Use an offline copy
of your tune. Check the units, MAP load and all cells against the 16 x 16 CSVs.
The 24 x 12 files are for research only.

Choose ONE mixture table. The Lambda Target Table and AFR Target Table share
the same memory. Use lambda_estimate.table for the lambda editor. The optional
AFR file assumes 14.7 stoichiometric AFR. Set your actual project value in the
viewer to recalculate AFR. Use ignition_base.table for the primary Spark Table.

The AI-assisted estimates are untested on an engine or in TunerStudio. No
1808-0MZ flash data was available. Review high-load cells, check locked
timing with a strobe and verify fuel delivery with a calibrated wideband.
No original ECU safety corrections are included. Keep a backup.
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
