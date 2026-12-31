"""Rebuild or verify the source-only 59F CAN study distribution."""
import argparse
from hashlib import sha256
import io
from pathlib import Path
import re
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'analysis/can'
OUTPUT = ROOT / 'downloads/59F_CAN_1.2.zip'
MEMBERS = ('README.md', 'Evidence.md', 'Transmit.md', 'messages.csv', 'Explorer.html',
           'scope.py', 'test_scope.py', 'IAW59F_M3_HW303_1812.dbc')
WEB = 'https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/blob/main/'


def package():
    sys.path.insert(0, str(SOURCE))
    try:
        from test_scope import example_files
        files = example_files()
    finally:
        sys.path.pop(0)

    def online(match):
        relative = (SOURCE / match[1]).resolve().relative_to(ROOT)
        return '](' + WEB + relative.as_posix() + ')'

    for name in MEMBERS:
        data = (SOURCE / name).read_bytes()
        if name.endswith('.md'):
            data = re.sub(r'\]\(((?:\.\./|check(?:_tx)?\.py|explorer\.py)[^)]*)\)', online, data.decode()).encode()
        files[name] = data
    for name in ('test1.csv','test2.csv','test3.csv','pins.png'):
        files['bench/' + name] = (ROOT / 'bench/can' / name).read_bytes()
    files['SHA256SUMS.txt'] = ''.join(
        f'{sha256(data).hexdigest()}  {name}\n' for name,data in sorted(files.items())
    ).encode()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as archive:
        for name, data in sorted(files.items()):
            entry = zipfile.ZipInfo(OUTPUT.stem + '/' + name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data)
    return buf.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    for test in (('test_scope.py',), ('check.py',), ('check_tx.py',), ('explorer.py','--check')):
        subprocess.run([sys.executable, '-B', *test], cwd=SOURCE, check=True)
    data = package()
    manifest = OUTPUT.with_name('SHA256SUMS.txt')
    line = sha256(data).hexdigest() + '  ' + OUTPUT.name
    if not args.check:
        OUTPUT.write_bytes(data)
        lines = [s for s in manifest.read_text().splitlines() if not s.endswith('  ' + OUTPUT.name)]
        manifest.write_bytes(('\n'.join(lines + [line]) + '\n').encode())
    actual = [s for s in manifest.read_text().splitlines() if s.endswith('  ' + OUTPUT.name)]
    if OUTPUT.read_bytes() != data or actual != [line]:
        raise SystemExit('Rebuild the CAN study ZIP and its download manifest')
    print(line)


if __name__ == '__main__':
    main()
