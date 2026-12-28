# Reproduce the checks

These are offline checks against the distributed reference files. Run from a fresh checkout with Python 3.10 or later. No ECU, network or serial connection is needed for the repository scan.

## Files and definitions

```sh
python3 tools/verify.py
python3 calibration/HW303_1812/Research/check_build.py
python3 calibration/HW023_v2/verify.py firmware/Earlier_uploads/IAW59F_M3_HW023_3804-ML4_46820323.bin --ducati firmware/Earlier_uploads/Ducati_ST4s_IAW59M_S09DC011.bin
python3 calibration/HW303_checksum/hw303_checksum.py firmware/59F/304KiB/IAW59F_M3_HW303_1812-0MZ_71736339.bin
```

The [repository checker](../tools/verify.py) checks file hashes, ZIP members including nested inputs, XDF XML, local Markdown paths, the load grid and cavity coverage. It checks executable signatures and filenames against the expected Lab package layout. This is an inventory check, with no claim of malware scanning or independent supplier authentication.

The [1812 rebuild](../calibration/HW303_1812/Research/README.md) runs in a temporary directory, reconstructs the definitions and compares 21 generated files byte for byte. It checks 12,716 cells per image for the four 1812 inputs in each XDF variant. The [HW023 v2 report](../calibration/HW023_v2/Validation.txt) covers the original 3804-ML4 definitions. The v2.1 update changes labels and descriptions. The [checksum comparison](../calibration/HW303_checksum/README.md) is read-only and experimental.

## Optional calculation and VSS checks

With Node.js available, run the load replay from the repository root. The VSS test additionally uses the Python package `unicorn==2.1.4` in your chosen virtual environment.

```sh
python3 analysis/load-model/replay.py
python3 calibration/HW023_VSS/check_vss.py firmware/Earlier_uploads/IAW59F_M3_HW023_3804-ML4_46820323.bin
```

The 1812 arithmetic replay checks 3,288 combinations. The older VSS test checks 7,503 speed and period combinations plus 216 exact-grid idle cases. It executes selected code with synthetic RAM inputs. It does not reproduce an engine, a physical CAN connection or the newer 1808 software. [Test output](../calibration/HW023_VSS/test_log.txt) accompanies the older study.

## Application source

Use Go 1.22 or later with the standard library. The following commands run local tests and vet the Linux and Windows paths on a Linux host.

```sh
for dir in lab/0.1/source lab/0.2/source lab/0.3/source lab/0.4/source
do
  (
    cd "$dir" &&
    go test -count=1 -timeout 45s ./... &&
    go vet ./... &&
    GOOS=windows GOARCH=amd64 go vet ./...
  ) || exit 1
done
```

The [release readmes](../lab/README.md) include build commands. Run the separate [bench tests](../bench/Bench59/README.md) from the bench directory with its Python dependencies installed. The six tests use synthetic signals.

### Lab 0.4 release checks

On Linux amd64, run `python3 tools/pack_lab04.py` from the repository root to test, vet, rebuild both programs and update the ZIP and download manifest. The published build used Go 1.27.5. Different toolchains can change binary hashes. The repository checker compares every distributed 0.4 source file and notice with its browsable copy.

For the optional browser check, install the Python Playwright package and Chromium. Run `python3 tools/test_lab04_ui.py` on Linux amd64 with Go on PATH. It substitutes a single pseudoterminal in a temporary build, exercises the UI with synthetic frames and checks exports and cancellation. The release executables contain no virtual adapter.

## Boundaries of the evidence

All four application versions passed their offline Go tests and vet checks in the publishing environment. The reference checks, calculation replay, HW023 speed checks and synthetic bench tests also passed. Those tests did not involve a connected interface, a Windows runtime, native TunerPro import or a physical ECU.

The later [physical 1808-0MZ test](../bench/1808-0MZ.md) provided one successful Lab ID trace. The private exchange passed offline review in Lab 0.3 and 0.4 and an independent frame check. The 0.4 browser also recognized four scans in the private AlfaOBD log. Fault reading over K-Line and Mode 01 capture have only been tested with synthetic replies. The repository checker compares the public identity fields against the 1812 M3 and three mixed-ID references. It has no access to the private capture. Flash and EEPROM transfers and recovery remain untested.
