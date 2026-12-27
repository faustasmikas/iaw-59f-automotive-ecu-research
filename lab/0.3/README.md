# 59F Lab 0.3 | ST10 HEX, KKL identification and file comparisons

Target hardware is a Punto Mk2 IAW 59F.M3 HW303 marked 1808-0MZ. The live operation is an **experimental ECU identification request only**. This build cannot read, erase or write ECU memory. It does not contain a simulated ECU, a sample BIN, a universal command console or an adapter programming function.

## Start

Extract the ZIP. On Windows x64, run the unsigned executable `59FLab-Windows-x64.exe`. It opens the local address displayed in the console. On Linux x64, run `chmod +x 59FLab-linux-amd64`, then `./59FLab-linux-amd64` and open the printed address. Keep the console open. Close it to quit.

## New in 0.3 · ST10 HEX

This tab operates on existing files and requires no hardware. The live KKL identification trial remains unchanged. The application cannot access physical flash or EEPROM. It does not run ST10Flasher.

Choose an Intel HEX file as A. A quick check is to select application.hex from your STSW-ST10004 archive. The expected result is 1,313 bytes and an example warning. Choose an independent HEX file as B to compare data and coverage at the same recorded addresses. Gaps remain missing. Two equivalent files with different line lengths can match. The viewer reports the first ten represented ranges and up to eight changed addresses.

Alternatively, B can be a recognized 304 KiB Decoder 59F reference with the expected zero gap. This mode tests an assumed 0x04000 shift against recorded addresses. It explicitly omits the gap and compares only shared addresses. Original files remain unchanged. No firmware or reconstructed backup is exported.

The two block charts use ST10F269 Table 2 as alternative hypotheses. Green shows the fraction of each block represented. Block totals and out-of-map byte counts are shown separately. Coverage by itself cannot establish a read's authenticity.

The parser accepts Intel HEX record types 00–05 within the 0x00000–0x4FFFF data window. It checks lengths, checksums, EOF and overlap consistency. Identical duplicate bytes are counted once. It rejects conflicting overlaps and data records crossing a 64 KiB boundary. Start-address records are counted and excluded from byte comparisons. The report's file hash covers the original file. The additional address-and-data hash uses a 0x50000-byte presence mask followed by the same-size data array. The mask distinguishes absent addresses from explicit zeros. Neither hash is an ECU checksum.

## Cable and ID

1. Keep the KKL cable's normal COM driver and USB settings. Listing devices does not open a serial port. A missing COM port can indicate a driver or adapter problem.
2. Use a confirmed diagnostic connection with the matching loom. The available diagrams disagree on ground connections. A shield must never be assumed to be a power return. Do not power an unverified harness.
3. Close other programs using the cable. Select its port, check the wiring confirmation and choose **Read ECU ID once**. Initialization and addressing are experimental. A failed trial cannot establish whether the ECU supports programming.
4. Save the JSON from **Session record**, including on failure. Keep it private. There is no need to share a key, a PIN or EEPROM contents. An independent identification result from MultiECUScan is useful if the session fails.
5. The viewer accepts successful 59F Lab ID logs from 0.1, 0.2 and 0.3. It reconstructs the fields from the two recorded replies, checks frame integrity and rejects the built-in simulation. This confirms internal consistency only. A JSON file cannot prove where the replies came from. Opening a log does not open the COM port.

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

The HEX viewer was tested in Chromium on Linux with the uploaded Intel HEX, different line endings, both F269 layout hypotheses, reference gaps, malformed files, conflicting records and missing bytes. Tests also covered report export and narrow screens. No ECU memory commands were added.

The Linux Go tests cover framing, checksum errors, invalid requests, port validation, saved replies, a Linux pseudoterminal and disabled endpoints. The mock responder exists only in test source. Chromium tests on Linux covered the five reference hashes, a renamed 0.1 example, an invalid simulation log, a constructed ID record, file lengths, first and last byte differences, blank files, local requests, reports and a phone-size viewport. Windows was cross-compiled. No Windows host, KKL adapter or ECU was tested. The earlier 5am_util project informed the serial trial. Its licence and the Go licence are included.

See [Decoder evidence](Decoder_Evidence.md) and [ST10 findings](ST10_compatibility.md) for what still prevents physical memory operations.
