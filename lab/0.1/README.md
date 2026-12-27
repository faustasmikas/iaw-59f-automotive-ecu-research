# 59F Lab 0.1 · KKL workbench

A PC application for the Fiat IAW 59F.M3 HW303 project. The software runs without an ESP32, an internet connection or a Decoder driver.

**The only live ECU operation is an experimental identification request.** The flash and EEPROM functions operate on virtual copies in your browser. The app cannot read a physical ECU memory bank, erase or program it, correct its firmware checksum or change the USB adapter configuration.

## Start with no hardware

1. Extract the archive. On Windows 10/11 x64 launch `59FLab-Windows-x64.exe`. The console displays a local address and opens it in your default browser. If the browser does not open, copy the complete address including the part after the hash sign. The Windows executable is unsigned. The source and build commands are included for review.
2. On Linux x86-64 run `chmod +x 59FLab-linux-amd64`, then `./59FLab-linux-amd64` and open the printed address. The tool binds only to 127.0.0.1 on a random port. Keep the console running during the session.
3. Select **Run ID simulation**. The displayed example includes a synthetic identification record and cable echo. Choose **Save JSON** to see how a session will be recorded. Simulated records are marked explicitly.
4. Open **Virtual ECU**. Flash starts with the unmodified M3 1812-0MZ installer image. The EEPROM example is a synthetic 1,024-byte bank of FF. The actual ECU EEPROM size is unknown. Use **Start from an existing backup** to initialize either bank with a local file of a different size.
5. Download the virtual bank. Stage a test pattern, enable the bad-readback option, then choose **Write virtual bank and verify**. The verification must fail and the previous bank must remain intact. Disable the fault and repeat. Download the changed virtual bank, then restore the first download by staging it as the candidate and verifying again.
6. **Compare backups** checks every byte of two existing files and identifies the first eight changed ranges. It works with unequal lengths. A matching pair cannot prove that the correct memory was read. SHA-256 here identifies files. It does not validate the ECU firmware checksum.
7. Reloading the page discards virtual bank changes. Close the console or press Ctrl+C to stop the server. Keep the local address and any real identification record private.

The virtual block size of 256 bytes is an implementation choice for local testing. The transport format, physical addressing, EEPROM capacity, erase geometry and write commands of the actual ECU are unconfirmed. Never flash a simulated file. The 1812 image comes from a software installer and its stock status is unknown. Your donor is marked 1808-0MZ.

## With the KKL cable

- First plug only the cable into the PC. Leave the factory USB configuration intact. Use its normal signed serial driver. Open **Cable & ID** and refresh. Enumeration does not open a port. COM availability alone says nothing about ECU communication.
- **Do not power the harness from the quoted five-pin guide alone.** See [Evidence.md](Evidence.md) for conflicting ground and supply information. A verified harness matching the physical controller is a prerequisite for a live test. The PC program cannot verify wiring.
- If the exact wiring has been independently established, use only a single bench ECU with a suitably fused and current-limited supply. Close all other diagnostic software. Select the KKL port deliberately and confirm the wiring. **Read ECU ID once** tries a fixed diagnostic exchange. No scanning, unlock, automatic retry, memory address requests or programming services are implemented.
- The parser checks addressing, length, service and checksum. The JSON includes received bytes for diagnostics. Echo alone does not count as a reply. A timeout may reflect the driver, timing, power, addressing or protocol. A negative response is a stop. A successful response does not imply flash or EEPROM support.

## Build and test

The Go source in `source` uses only the standard library. The browser assets and the reference file are built into the executable. Go 1.27.5 was used with external package downloads disabled during application compilation. On Linux x86-64 with Go installed, run the following in `source`.

```sh
go test -buildvcs=false -timeout 15s -v ./...
go vet -buildvcs=false ./...
GOOS=windows GOARCH=amd64 go vet -buildvcs=false ./...
CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build -buildvcs=false -trimpath -ldflags="-s -w" -o ../59FLab-linux-amd64 .
CGO_ENABLED=0 GOOS=windows GOARCH=amd64 go build -buildvcs=false -trimpath -ldflags="-s -w" -o ../59FLab-Windows-x64.exe .
```

On Windows x64 with Go installed the native build command is `go build -buildvcs=false -trimpath -o ../59FLab-Windows-x64.exe .`. Both executables also accept the arguments `demo` and `ports` for JSON output without the browser. The original 5am_util project informed the serial trial. Its licence and the Go distribution licence accompany this release.

## Validation

- Built for Linux amd64 and Windows amd64. Go tests passed on Linux, including an actual operating-system pseudoterminal with a simulated responder. Static checks passed for both builds.
- Tested the Linux browser UI in headless Chromium. Checked simulated identification, file export, flash and EEPROM banks, user-selected backing files, size rejection, verification failure, rollback, restore, byte comparisons and mobile widths. Only local requests occurred.
- The operating-system serial test verifies framing and the software path. It cannot verify 12 V levels, chip authenticity, USB timing, ECU behavior, or physical write recovery. The Windows executable was cross-compiled. No Windows host, physical KKL, Decoder PCB or ECU was tested.
