# 59F Lab 0.2 | KKL identification and readback verification

Target hardware is a Punto Mk2 IAW 59F.M3 HW303 marked 1808-0MZ. The live operation is an **experimental ECU identification request only**. This build cannot read, erase or write ECU memory. It does not contain a simulated ECU, a sample BIN, a universal command console or an adapter programming function.

## Start

Extract the ZIP. On Windows x64, run the unsigned executable `59FLab-Windows-x64.exe`. It opens the local address displayed in the console. On Linux x64, run `chmod +x 59FLab-linux-amd64`, then `./59FLab-linux-amd64` and open the printed address. Keep the console open. Close it to quit.

**While you only have the PC**, you can test the version check in **Check readback**. Select the default flash download from 0.1 as file A. Its exact bytes match the 1812-0MZ installer reference. It should trigger both a reference warning and a software mismatch. Do not use any simulated image for recovery. A modified copy may evade exact hash matching.

## Cable and ID

1. Keep the KKL cable's normal COM driver and USB settings. Listing devices does not open a serial port. A missing COM port can indicate a driver or adapter problem.
2. Use a confirmed diagnostic connection with the matching loom. The available diagrams disagree on ground connections. A shield must never be assumed to be a power return. Do not power an unverified harness.
3. Close other programs using the cable. Select its port, check the wiring confirmation and choose **Read ECU ID once**. Initialization and addressing are experimental. A failed trial cannot establish whether the ECU supports programming.
4. Save the JSON from **Session record**, including on failure. Keep it private. There is no need to share a key, a PIN or EEPROM contents. An independent identification result from MultiECUScan is useful if the session fails.
5. The viewer accepts successful 59F Lab ID logs from 0.1 and 0.2. It reconstructs the fields from the two recorded replies, checks frame integrity and rejects the built-in simulation. This confirms internal consistency only. A JSON file cannot prove where the replies came from. Opening a log does not open the COM port.

## Checking backups and readbacks

Choose **Flash** or **EEPROM**. Load a file as A to see its size, SHA-256 and warnings. For a double read, choose a separately acquired copy as B. For post-write comparison, choose the intended image as A and an independent readback from a supported programmer as B. Both must cover the same regions with the same representation. The report counts unequal and unpaired bytes and shows up to eight changed ranges. **Save report** exports metadata and the comparison without binary contents.

For flash, the parser recognizes the header format of the five 304 KiB 59F installer references. The 1808-0MZ M3 layout remains unverified. Unknown layouts stay unclassified. If an ID session is open, the program compares available hardware, family, software and part strings. Identical fields cannot prove that two images belong to the same physical ECU. For EEPROM there is no verified HW303 geometry, so the program compares file bytes without imposing a size. An all-FF file may genuinely be blank. The 4 MiB selection limit is a local UI limit.

The program serves a local page on 127.0.0.1 only. File comparisons run in the browser. ID log review uses the local executable. SHA-256 identifies files. It does not verify the ECU's programming checksum. No result authorizes a write.

## Build and tests

The Go source in `source` uses only the standard library. The executables accept `ports` for JSON device enumeration. The UTF-8 HTML and JavaScript are embedded. In the source folder on Linux with Go installed, run

```sh
go test -count=1 -timeout 15s ./...
go vet ./...
GOOS=windows GOARCH=amd64 go vet ./...
CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build -buildvcs=false -trimpath -ldflags="-s -w" -o ../59FLab-linux-amd64 .
CGO_ENABLED=0 GOOS=windows GOARCH=amd64 go build -buildvcs=false -trimpath -ldflags="-s -w" -o ../59FLab-Windows-x64.exe .
```

The Linux Go tests cover framing, checksum errors, invalid requests, port validation, saved replies, a Linux pseudoterminal and disabled endpoints. The mock responder exists only in test source. Chromium tests on Linux covered the five reference hashes, a renamed 0.1 example, an invalid simulation log, a constructed ID record, file lengths, first and last byte differences, blank files, local requests, reports and a phone-size viewport. Windows was cross-compiled. No Windows host, KKL adapter or ECU was tested. The earlier 5am_util project informed the serial trial. Its licence and the Go licence are included.

See [Evidence.md](Evidence.md) for what still prevents physical memory operations.
