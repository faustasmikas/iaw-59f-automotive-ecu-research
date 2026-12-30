"""Build the optional 59F Lab 0.10 B29 bench sketch. No physical I/O."""
from hashlib import sha256
from pathlib import Path
import argparse
import io
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKETCH = ROOT / 'lab/0.10/Can59S3'
ZIP = ROOT / 'downloads/59F_B29_RX_1.0.zip'


def source():
    # Keep one copy of the tested pulse decoder and host protocol in the repository.
    s = (SKETCH / 'Can59S3.ino').read_text(encoding='utf-8')
    start = s.index('#include "BenchFrame.h"')
    s = '''// 59F B29 RX 1.0 for Lab 0.10. Isolated 50 kbit/s bench only.
// Read B29.md. GPIO4 sees ONLY the verified 3.3 V divider tap, never B29 directly.
// No TX, no ACK. Leave B20 and GPIO5 disconnected from the logger.
#define BENCH_PULSES 1
#include <driver/gpio.h>
''' + s[start:]
    marker = '    rmt_rx_register_event_callbacks(channel,&cb,nullptr)==ESP_OK &&'
    assert s.count(marker) == 1
    # IDF 5.5.2 enables the weak pull-up during channel creation.
    s = s.replace(marker, '''    gpio_set_pull_mode(cfg.gpio_num, GPIO_FLOATING)==ESP_OK &&
''' + marker)
    return s.encode('utf-8')


def package():
    files = {'Can59B29/Can59B29.ino': source(),
             'Can59B29/BenchFrame.h': (SKETCH / 'BenchFrame.h').read_bytes(),
             'B29.md': (ROOT / 'bench/can/B29.md').read_bytes()}
    files['SHA256SUMS.txt'] = ''.join(f'{sha256(data).hexdigest()}  {name}\n'
                                      for name, data in sorted(files.items())).encode()
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w') as archive:
        for name, data in sorted(files.items()):
            entry = zipfile.ZipInfo(ZIP.stem + '/' + name, (2026,1,1,0,0,0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data)
    return out.getvalue()


def check():
    from check_lab010_can import compile_replay, pair, replay
    with tempfile.TemporaryDirectory() as d:
        decoder = compile_replay(Path(d))
        # Static divider model only. No assumption of an exact GPIO switching voltage.
        for test, spb, first, repeats in [(1, 2, 150, 7), (3, 8, 516, 1)]:
            _, b29 = pair(test)
            for hi, lo in [(22*1.01,33*.99),(22*.99,33*1.01)]:
                volts = [v*lo/(hi+lo) for v in b29]
                assert min(volts) >= 0 and max(volts) < 3.3
                for threshold in (.825,2.475):
                    levels = [int(x>threshold) for x in volts]
                    for i in range(repeats):
                        a = first + i*127*spb
                        r = replay(decoder, levels[a:a+127*spb], spb)
                        assert r.returncode==0 and r.stdout=='0DD 7 0 00140000000000'
            print(f'Test {test} B29, {repeats} attempts at both input and 1% divider limits')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    check()
    data = package()
    manifest = ZIP.with_name('SHA256SUMS.txt')
    line = sha256(data).hexdigest() + '  ' + ZIP.name
    if not args.check:
        ZIP.write_bytes(data)
        other = [s for s in manifest.read_text().splitlines() if not s.endswith('  ' + ZIP.name)]
        manifest.write_bytes(('\n'.join(other+[line]) + '\n').encode())
    if data != ZIP.read_bytes() or line not in manifest.read_text().splitlines():
        raise SystemExit('Rebuild the B29 RX package and checksum')
    print(line)
