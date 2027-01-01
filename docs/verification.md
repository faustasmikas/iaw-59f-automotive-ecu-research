# Reproduce the checks

## Second spare and 1808 checksum corrector

The [capture study](../bench/spare2/README.md) records two more 1808-0MZ reads and two sanitized KKL streams. Use the [corrector guide](../calibration/Checksum1808/README.md) for calculation boundaries. These checks use Python 3.9 or later. The optional browser test also needs Playwright and Chromium.

```sh
python3 -B bench/spare2/verify_captures.py
python3 -B calibration/Checksum1808/test_checksum.py
python3 -B tools/test_checksum1808_ui.py
python3 -B tools/pack_spare2.py --check
```

With the private second-spare folder, append `--private "path/to/second spare ecu"` to the capture command. This rechecks both original dumps and validates each published frame and timestamp against the private streams. Run `python3 -B tools/pack_spare2.py` to rebuild the offline page from the template, original BIN and 1808 crosswalk and refresh both ZIPs. Then run `python3 -B tools/pack_interactive.py` to update the offline menu. The tests use synthetic changes and do not establish safe calibration values, programming compatibility or acceptance by the ECU.

## K-Line listener 1.1

See the [physical capture study](../bench/1808-0MZ-kline.md) and [build notes](../lab/KLine_1.1/README.md#build-and-verification). Set `KLINE_SESSION_ZIP` to the absolute path of the original private nine-session archive for the optional hardware-log cases. The archive is excluded from GitHub. From the repository root run

```sh
(cd lab/KLine_1.1/source && go test -count=1 -v ./... && go vet ./... && GOOS=windows go vet ./...)
python3 -B lab/KLine_1.1/test_ui.py
```

The private cases compare timed replay with file-only review, verify all five ID matches, reconstruct the spare from the long trace and compare it with the same-session file. Truncation, a bad frame checksum and changed payload with a corrected frame checksum must all block export. The browser test downloads the reconstructed file locally and compares every byte. No real device is required.

## K-Line listener 1.0

See the [listener build guide](../lab/KLine_1.0/README.md#build-and-verification). From the repository root on Linux amd64 run

```sh
(cd lab/KLine_1.0/source && go test -count=1 -v ./... && go vet ./... && GOOS=windows go vet ./...)
python3 -B lab/KLine_1.0/test_ui.py
```

The Go tests include a receive-only virtual serial check, stream and marker integrity, disconnects, invalid requests and identification checks. The browser test requires Chromium and Playwright. Four earlier Lab ID files, including one duplicate, also passed the optional private trace replay. To repeat privately, set `KLINE_TEST_ID_FILES` to a path list of Lab ID JSON files. No raw bench logs ship with the listener. No physical Windows KKL or Galletto test has been established.

## HW303 spare flash

Run these checks in the repository root with Python 3.10+ and assertions enabled. The last line requires Python Playwright and Chromium. The verifier accepts both original paths as optional arguments.

```sh
python3 -B calibration/HW303_1808/verify.py
python3 -B calibration/HW303_1808/build.py --check --package
python3 -B calibration/HW303_1808/test.py
python3 -B calibration/HW303_1808/test.py --ui
```

The [320 KiB export](../bench/1808-0MZ-fgtech.md) is archived once. The [generator](../calibration/HW303_1808/build.py) compares byte spans and ST10 references with the 1812 study. Omit `--check` to regenerate outputs. The independent tests decode every XDF object from both BINs, verify linked axes and check the browser's comparison, CSV and ID handling. File checks cannot certify physical memory coverage, ECU operation or TunerPro compatibility.

These are offline checks against the distributed reference files. Run from a fresh checkout with Python 3.10 or later. No ECU, network or serial connection is needed for the repository scan.

## HW303 CAN interpretation

[Lab 0.10 field recordings](../bench/can/lab010/README.md) verify simultaneous B29 pickup and KKL polling. Run `python3 -B tools/check_lab010_logs.py` to reproduce sequence, timing, KWP and reference table checks on the two sanitized CSVs. The optional `--originals` comparison also checks the adapter echoes against the original files. The packaged guides describe the test status at release time.

The [CAN study](../analysis/can/Evidence.md) checks four 1812 references, one HW023 file, calculated timing, object directions, field offsets and simulated voltage traces. The [transmit check](../analysis/can/check_tx.py) tests three scheduling policies, a busy-object model and 459 measured intervals. The four saved K-Line bursts serve as negative controls. Run the final line with the optional cantools package to check 65,536 road-speed words, 768 engine, node and level examples and the logged `00 56` with an independent DBC parser.

The [explorer data check](../analysis/can/explorer.py) compares the HTML with `messages.csv` and both sanitized captures. Add `--ui` to test local CSV import, filtering, display widths and timing views using Python Playwright and Chromium. Optionally add `--originals FOCUS.csv ALL.csv` to that UI test to compare the raw logs with the embedded summaries. Without `--check` the script refreshes the embedded public data. After a page change, rebuild both `python3 -B tools/pack_can.py` and `python3 -B tools/pack_interactive.py`.

```sh
python3 -B analysis/can/check.py
python3 -B analysis/can/check_tx.py
python3 -B analysis/can/explorer.py --check
python3 -B analysis/can/test_scope.py -v
python3 -B tools/pack_can.py --check
python3 -B analysis/can/check.py --cantools
```

## HW303 byte coverage

The [binary explorer](../analysis/binary/README.md) uses Python 3.10+ and the reference files in this checkout. The optional UI test requires Python Playwright and Chromium. Run the packer after rebuilding a page and before testing the bundled copy.

```sh
python3 -B analysis/binary/build.py --check
python3 -B analysis/binary/test_viewer.py
python3 -B analysis/binary/test_viewer.py --ui
```

The [review](../analysis/binary/Review.md) checks all 84 original gaps, presence and width of diagnostic group members, 284 jump-table destinations, two receive layouts and 512 synthetic fuel-level comparisons. The [review CSV](../analysis/binary/review.csv) preserves the old and new inclusive offsets. The public tests use the published width table. To check the A6 reply content against the original stationary 1808 captures, supply one or both private inputs locally. The script reads only JSON and text log members and reports counts without emitting individual values.

```sh
python3 -B analysis/binary/test_viewer.py --lab "/path/to/59F-session-records.json" --diagnostics "/path/to/to codex IAWDiag_V0.52.zip"
```

## Files and definitions

```sh
python3 tools/verify.py
python3 -B analysis/motorcycle/compare.py
python3 calibration/HW303_1812/Research/check_build.py
python3 calibration/HW023_v2/verify.py firmware/Earlier_uploads/IAW59F_M3_HW023_3804-ML4_46820323.bin --ducati firmware/Earlier_uploads/Ducati_ST4s_IAW59M_S09DC011.bin
python3 calibration/HW303_checksum/hw303_checksum.py firmware/59F/304KiB/IAW59F_M3_HW303_1812-0MZ_71736339.bin
```

The [repository checker](../tools/verify.py) checks file hashes, ZIP members including nested inputs, XDF XML, local Markdown paths, the load grid and cavity coverage. It checks executable signatures and filenames against the expected Lab package layout. This is an inventory check, with no claim of malware scanning or independent supplier authentication.

The [motorcycle comparison](../analysis/motorcycle/README.md) checks twelve image hashes, the unmodified bench photo, both generations of lookup code, prior XDF landmarks, file offsets and the complete-object match list. The [file checker](../analysis/motorcycle/inspect_layout.py) is tested on the references and temporary negative controls, including a truncated file and a file with 8 KiB appended. Neither is saved.

The [1812 rebuild](../calibration/HW303_1812/Research/README.md) runs in a temporary directory, reconstructs the definitions and compares 21 generated files byte for byte. It checks 12,716 cells per image for the four 1812 inputs in each XDF variant. The [HW023 v2 report](../calibration/HW023_v2/Validation.txt) covers the original 3804-ML4 definitions. The v2.1 update changes labels and descriptions. The [checksum comparison](../calibration/HW303_checksum/README.md) is read-only and experimental.

## Optional calculation and VSS checks

With Node.js available, run the load replay from the repository root. The VSS test additionally uses the Python package `unicorn==2.1.4` in your chosen virtual environment.

```sh
python3 analysis/load-model/replay.py
python3 calibration/HW023_VSS/check_vss.py firmware/Earlier_uploads/IAW59F_M3_HW023_3804-ML4_46820323.bin
```

The 1812 arithmetic replay checks 3,288 combinations. The older VSS test checks 7,503 speed and period combinations plus 216 exact-grid idle cases. It executes selected code with synthetic RAM inputs. It does not reproduce an engine, a physical CAN connection or the newer 1808 software. [Test output](../calibration/HW023_VSS/test_log.txt) accompanies the older study.

## Fuel divisor and throttle ceiling

Run `python3 -B analysis/load-model/lambda_evidence.py --check` with Python 3.10 or later. The [fuel path study](../analysis/46BA0.md) checks 288 grid points at six throttle inputs, specific feedback, coolant and speed branches, the four HW303 reference grids and the raw CSV. It does not measure exhaust lambda or final injection pulses.

## Injector pulse width

Run `python3 -B analysis/injectors/check.py` with Python 3.10 or later. This checks reference files, the XDF, pressure and voltage traces, lookup interpolation, the selected pulse arithmetic and limiting states. Add `--ui` with Python Playwright and Chromium to test the [standalone calculator](../analysis/injectors/Explorer.html), FIC data, fixed rail examples and read-only BIN matching. [Limits of these checks](../analysis/injectors/README.md#reproducing-the-checks) include synthetic RAM state, a modeled arithmetic helper and an unverified physical timer scale.

## VE and Speeduino tables

Run `python3 -B analysis/load-model/ve.py --check` from the repository root to verify the generated [VE files](../analysis/VE.md). Python compares the 288 original points with the instruction model, checks the warm-state calculation and verifies the 16 × 16 Speeduino axes, rounding and XML against the CSV. For an independent JavaScript check use `python3 -B analysis/load-model/test_ve.py` with Playwright and Chromium. It checks all 256 Speeduino points and compares the embedded .table and CSV downloads byte for byte with their standalone files. Actual import and fueling remain untested. Run `python3 -B tools/pack_ve.py --check` to compare the standalone ZIP with its inputs. Omit `--check` after rebuilding the tables or changing the guide.

For [lambda and spark](../analysis/speeduino/README.md), run `python3 -B analysis/load-model/targets.py --check` and `python3 -B tools/pack_targets.py --check`. The builder replays unsigned and signed interpolation on the 1812 reference and checks a second implementation at 288 source cells and 4,000 additional coordinates. It verifies both MAP projections and the companion VE1 axes. The optional `python3 -B analysis/load-model/test_targets.py` requires Playwright and Chromium. It checks all three XML exports, CSVs, stoichiometric AFR changes, input errors and a narrow viewport. No TunerStudio or running-engine validation has been performed.

## Application source

Use Go 1.22 or later with the standard library. The following commands run local tests and vet the Linux and Windows paths on a Linux host.

```sh
for dir in lab/0.1/source lab/0.2/source lab/0.3/source lab/0.4/source lab/0.5/source lab/0.6/source lab/0.7/source lab/0.8/source lab/0.8.1/source lab/0.9/source lab/0.10/source lab/0.11/source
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

### Python KWP ID

Run `python3 -B tools/pack_kwp_id.py --check` to execute the offline tests and compare the [package](../downloads/59F_KWP_ID_1.0.zip) with its source and manifest. On Linux with pySerial 3.5, run `python3 -B lab/kwp-id/test_virtual_port.py -v` for four additional virtual serial tests. The [bench report](../bench/1808-0MZ-kwp-start.md) covers the original transcript and previously captured 59F Lab files. See [offline replay](../lab/kwp-id/README.md#offline-replay) to repeat the ID check on a private log.

### Lab 0.11 diagnostics

From the repository root, use the following offline checks. The browser test requires Linux, Python Playwright, Chromium and Go. It runs the local app against a virtual serial port. No ECU or USB adapter is needed.

```sh
python3 -B tools/check_lab011.py
(cd lab/0.11/source && go test -race ./...)
python3 -B tools/test_lab011_ui.py
python3 -B tools/pack_lab011.py
```

The first check compares the Fiat groups and control dispatch with the spare's 320 KiB image. The final command runs tests and vet, rebuilds both binaries and refreshes the ZIP and download hashes. The [A2 screenshot](Lab011-simulated-A2.png) shows simulated values and virtual serial timing. See the [evidence table](../lab/0.11/Diagnostics.md) for physical evidence and provisional channel meanings.

The original private Lab session can also be compared with the earlier diagnostic recording. Run `python3 -B tools/check_lab011.py --records /path/to/59F-session-records.json --diag /path/to/IAWDiag.zip` with the original files. The repository excludes both logs.

The virtual tests cannot confirm actuator wiring, relearn requirements or actual polling rates. Service commands can alter stored data and energize outputs. Keep all vehicle loads disconnected on the isolated bench.

### Lab 0.10 USB CAN + KKL

The [scope report](../bench/can/README.md) uses paired physical voltages. The Arduino decoder is also built on the host for a waveform replay. The browser test uses two Linux pseudoterminals and synthetic OBD samples. It checks the heartbeat gate, concurrent recording, dropped lines, absence of outgoing serial data on CAN, browser reload, operator stop and heartbeat loss. Run from the repository root with Go, Python, g++, Chromium and Python Playwright. Arduino CLI uses the ESP32 core 3.3.7.

```sh
python3 -B tools/check_lab010_can.py --cpp
python3 -B tools/pack_b29.py --check
python3 -B tools/test_lab010_ui.py
python3 -B tools/pack_lab010.py
arduino-cli compile --fqbn esp32:esp32:esp32s3 lab/0.10/Can59S3
```

The later [physical USB recordings](../bench/can/lab010/README.md) used the B29 divider. The LM393 input remains untested. The [wiring and usage guide](../lab/0.10/CAN.md) distinguishes attempts from controller frames.

### Lab 0.9 session log

The [0.9 guide](../lab/0.9/README.md#session-log-on-the-spare) lists the exact scope. Run these from the repository root with Go 1.22 or later, Linux amd64, Python 3.10 or later, Playwright and Chromium.

```sh
python3 -B tools/test_lab09_ui.py
python3 -B tools/pack_lab09.py
python3 -B tools/verify.py
```

The build checks 65 ID and width pairs against the [sanitized 1808 table](../bench/1808-0MZ-pf1c.csv), runs Go tests, vets both platforms and packages both executables. The browser test uses a temporary Linux port substitution and a synthetic serial peer. It checks all four plans, echoes, negative responses, log exports, re-imports, offline service labels, malformed frames and a narrow viewport. The fixture never opens a physical KKL. These checks do not establish live support or physical memory coverage.

### Lab 0.8.1 single-rate cable test

Use the 0.8 build environment described below. The [physical evidence checker](../tools/check_lab08_bench.py) verifies both 0.8 reports and decodes all three scope recordings with the Python standard library. The [bench notes](../bench/1808-0MZ-lab08.md) separate sampling ratios from the conditional conversion to baud.

```sh
python3 -B tools/check_lab08_bench.py
python3 -B tools/check_lab081_bench.py
python3 -B tools/test_lab081_bench.py
python3 -B tools/pack_lab081.py
python3 -B tools/test_lab08_ui.py --version 0.8.1 --full
python3 -B tools/verify.py
python3 -B tools/pack_interactive.py --check
```

The Linux browser test verifies the original sweep and one burst at each individual OS rate, including exact bytes, fresh confirmation, report contents and separate filenames. The full virtual serial test also checks 1,834 flash exchanges and the diagnostic screens. Windows x64 was cross-compiled. The [physical 0.8.1 tests](../bench/1808-0MZ-lab081.md) covered the two faster modes on a powered KKL with the ECU disconnected. The [pin 7 checker](../tools/check_lab081_bench.py) separately verifies the echo reports and decodes each waveform at fitted and requested rates. The [negative tests](../tools/test_lab081_bench.py) reject swapped timebases, truncated records, incorrect baud rates, a damaged frame and a short echo. The evidence checks require only the standard library. Regenerating the figure with `--plot` requires Matplotlib.

### Lab 0.8 cable test

Run the following on Linux amd64 from the repository root with Go 1.22 or newer, Python 3.10 or newer, Playwright and Chromium. The release builder runs tests and vet before compiling both Windows x64 and Linux amd64. Use the same private input options as for the 0.7 browser check to replay the prior three refusals without contacting the ECU.

```sh
python3 -B tools/pack_lab08.py
python3 -B tools/test_lab08_ui.py --full
python3 -B tools/verify.py
python3 -B tools/pack_interactive.py --check
```

The [new cable check](../lab/0.8/README.md#powered-kkl-echo-test) has its own confirmation and cannot take user-selected bytes or rates. Unit tests cover rejected settings, unsolicited traffic, short, extra, wrong and absent echoes, cleanup failure and request guards. The browser test uses a pseudoterminal to check the three actual OS rate settings, exact byte patterns, a stop after no echo, restored settings, optional scope calculations and JSON export. The Windows build was cross-compiled. No physical cable, ECU or oscilloscope was used here.

### Lab 0.7 release checks

The [offline receiver and driver check](../lab/0.7/README.md) run in the existing application. The [v5.5 analysis](../lab/0.7/Decoder.md) explains the assumptions. From the repository root on Linux amd64, use Go 1.22 or later, Python 3.10 or later and, for the browser checks, Playwright and Chromium.

```sh
python3 -B tools/pack_lab07.py
python3 -B tools/verify.py
python3 -B tools/pack_interactive.py --check
python3 -B tools/test_lab07_ui.py --full
```

The builder tests the Go code, runs vet for Linux and Windows, and builds both releases. The package used Go 1.27.5. The repository verifier checks all 35 matching source, documentation and notice files. The read-plan check compares the original diagnostic reader across 0.5, 0.6 and 0.7.

The browser test replays the four supplied 1812 HW303 images and independently constructed data records. It checks both exported spans, rejection of a damaged final checksum, and a narrow screen. A second Linux pseudoterminal tests rate readback, settings restoration and absence of transmitted bytes. Full tests include 1,834 virtual exchanges for the earlier calibration experiment and the existing diagnostic and file tools. To check private reports, use the same `--id` and `--reports` options as the 0.6 browser test below, with `tools/test_lab07_ui.py`. The three original reports passed offline review. No physical FTDI driver, ECU or Windows hardware was exercised in this release.

### Lab 0.7 bench reports

After release, the operator provided [five distinct reports](../bench/1808-0MZ-lab07.md). Run `python3 -B tools/check_lab07_bench.py` to check the public results and independently reconstruct all synthetic section hashes, the payload and the padded layout. To verify the original ID trace and compare all selected fields with the public results, keep private inputs outside Git and supply the five report types. Byte-identical duplicates are accepted. The optional earlier ID must be a separate file.

```sh
python3 -B tools/check_lab07_bench.py --earlier "/private/0.4/59F-ID.json" /private/0.7/*.json
```

The check uses no serial port. The private 0.7 ID was also supplied to the 0.5 checker with all three original header reports. Each start and ID exchange matched byte for byte. The physical ECU attachment state of the stopped run was confirmed by the operator.

### Lab 0.6 release checks

The [connection test](../lab/0.6/README.md#optional-connection-test) runs inside Lab. Its browser button and console command share the K-Line driver and parser. Tests check the four-request limit, FTDI and port checks, early stops, report privacy and file collisions. The new offline viewer checks the recorded responses rather than relying on a saved error description.

On Linux amd64 with Go and Python installed, run the following from the repository root. The optional browser tests require Playwright and Chromium.

```sh
python3 tools/pack_lab06.py
python3 tools/verify.py
python3 tools/pack_interactive.py --check
python3 tools/test_lab06_ui.py --full
```

The builder runs Go tests, checks both targets with vet and builds both executables. The release used Go 1.27.5. The repository verifier checks all 27 packaged source, guide and notice files. The browser test uses a temporary Linux pseudoterminal and synthetic replies. The full run includes the previous flash, fault, live data and file comparison tests.

With the earlier private 0.4 ID and the three private header JSON files, the following commands replay recorded bytes without opening an adapter. Keep the input files outside Git. The first command checks the 0.5 failure path, including the absence of BIN and HEX downloads. The second checks the 0.6 offline import, rejection of a corrupted record, and three repeated IDs on a virtual port. Screenshot output is disabled for private inputs.

```sh
python3 tools/test_lab05_ui.py --id /private/ID.json --reports /private/header1.json /private/header2.json /private/header3.json
python3 tools/test_lab06_ui.py --id /private/ID.json --reports /private/header1.json /private/header2.json /private/header3.json
```

The Windows x64 console command was also exercised under Wine with a virtual COM port in an isolated test environment. The test covered recorded identity replies, omitted echoes, changed identity bytes, another target, a corrupt checksum, echo only, silence and a negative ID response. The host supplied the three recorded IDs from separate trials in one virtual session. These checks do not establish native Windows driver behavior, physical timing, repeatability in one ECU session or flash access.

### Lab 0.5 release checks

The [0.5 guide](../lab/0.5/README.md) records the release-time test plan. Read the [physical follow-up](../bench/1808-0MZ-lab05.md) before considering it. Run the following from the repository root on Linux amd64 with Go on PATH.

```sh
python3 tools/check_lab05_flash.py
python3 tools/pack_lab05.py
python3 tools/verify.py
python3 tools/pack_interactive.py --check
```

The first command checks source instruction locations, header fields, service tables and catalogue coverage using five reference files. It also compares the 0.5 through 0.7 diagnostic flash implementations and counts differences inside and outside the [proposed read ranges](memory.md#what-a-successful-lab-read-would-cover). The builder runs the Go tests and Linux and Windows vet checks before building the binaries and manifest. The distributed ZIP used Go 1.27.5. The repository check matches 21 packaged source, guide and notice files to the release directory.

With Playwright and Chromium installed, `python3 tools/test_lab05_ui.py --diagnostics` exercises the flash tab through a Linux pseudoterminal plus the previous diagnostic and comparison tabs. The test substitutes the port only in a temporary build. It checks refusal, echo only, wrong target, cancellation, changed data, pending responses and a virtual calibration transfer of 1,834 exchanges. It also checks the independent report parser against altered or incomplete exports. The optional `--id /private/ID.json` replays the original start and ID replies before a synthetic refusal. That option is incompatible with `--artifacts` to avoid writing private files.

### Physical 0.5 header reports

Run `python3 tools/check_lab05_bench.py` for the public [negative reply](../bench/1808-0MZ-lab05.md). With private inputs, the following verifies the three original reports against the earlier 0.4 identification trace, including all nine exchanges. Keep the files outside Git.

```sh
python3 tools/check_lab05_bench.py --id /private/ID.json /private/header1.json /private/header2.json /private/header3.json
```

For a single 0.5 report, `python3 lab/0.5/check_capture.py /private/report.json` checks the trace without opening a device. Each of the original three returns exit code 2, indicating a recorded negative memory reply. Exit code 0 requires two matched passes. Exit code 1 means the files could not be verified.

### Lab 0.4 release checks

On Linux amd64, run `python3 tools/pack_lab04.py` from the repository root to test, vet, rebuild both programs and update the ZIP and download manifest. The published build used Go 1.27.5. Different toolchains can change binary hashes. The repository checker compares every distributed 0.4 source file and notice with its browsable copy.

For the optional browser check, install the Python Playwright package and Chromium. Run `python3 tools/test_lab04_ui.py` on Linux amd64 with Go on PATH. It substitutes a single pseudoterminal in a temporary build, exercises the UI with synthetic frames and checks exports and cancellation. The release executables contain no virtual adapter.

### Physical 0.4 bench capture

Run `python3 tools/check_lab04_bench.py` to check the published PID mask and the 1812 diagnostic code and data offsets. The browser test above also replays the [stationary bench pattern](../bench/1808-0MZ-lab04.md) with a synthetic ID and timestamps. It checks eight codes, 100 exported readings and three unavailable sensors in a second ten-sweep run.

For a private check of the original stationary capture, pass the ID, fault and live JSON paths in that order. This checks 110 exchanges, including the echoed commands, addresses, checksums, PID order and decoded results. The expected values are specific to this run. Other sessions can legitimately differ. Keep logs outside the repository.

```sh
python3 tools/check_lab04_bench.py "/path/to/59F-ID (1).json" /path/to/59F-faults.json /path/to/59F-live.json
```

### GuzziDiag and IAWDiag comparison

Run `python3 tools/test_guzzi_bench.py` for frame tests and the public [identifier table](../bench/1808-0MZ-pf1c.csv) comparison with the 1812 reference. The bit agreement is for the queried identifiers only. For the [physical comparison](../bench/1808-0MZ-guzzi.md), the optional arguments are the two original ZIPs followed by the earlier Lab 0.4 fault JSON. The checker reads only log members of the archives and never executes the included programs or prints raw log lines.

```sh
python3 tools/check_guzzi_bench.py
python3 tools/check_guzzi_bench.py "/private/to codex IAWDiag_V0.52.zip" "/private/flash eeprom test.zip" /private/59F-faults.json
```

The three diagnostic traces contain 602 request/reply pairs. The ten memory utility logs record program stages only. The optional check compares the Fiat identity and fault data, measurement coverage, the fault/control sequence and the terminal utility messages. For Reader 0.28 the checker also checks the stage order, absence of family-detection messages and three fast versus one slow initialization results. This checks only the captured log evidence. The [isolated Windows Reader test](../bench/1808-0MZ-guzzi.md#offline-cross-check) is documented separately. Private captures, the executable and its disassembly stay outside the repository.

## Boundaries of the evidence

All five application versions passed their offline Go tests and vet checks in the publishing environment. The reference checks, calculation replay, HW023 speed checks and synthetic bench tests also passed. Those tests did not involve a connected interface, a Windows runtime, native TunerPro import or a physical ECU.

The later [physical 1808-0MZ test](../bench/1808-0MZ.md) provided one successful Lab ID trace. The private exchange passed offline review in Lab 0.3 and 0.4 and an independent frame check. The 0.4 browser also recognized four scans in the private AlfaOBD log. A subsequent 0.4 trial confirmed physical fault reading and Mode 01 capture on one stationary 1808. It did not establish sensor accuracy or operation with a running engine. The repository checker compares the public identity fields against the 1812 M3 and three mixed-ID references. It has no access to the private capture. The subsequent 0.5 flash trial established that the tested ECU declined the first request. The operator reported working DTC and live data functions. No successful flash, EEPROM or recovery operation was demonstrated.
