# 59F Lab · K-Line listener 1.1

**Version 1.1 recognizes the actual Galletto ID reply and checks existing recordings offline.** This separate companion contains no active Lab diagnostic or programming code. The PC listens to the KKL port and stores a local trace. Only FGTech Galletto 4 should communicate with the ECU. The target is the owner's Fiat IAW 59F.M3 HW303 spare, 1808-0MZ, Fiat 55181132.

> **Experimental AI-generated software and wiring.** Use at your own risk. You are responsible for damage or data loss. Software alone cannot guarantee an electrically silent KKL. Verify a one-way interface before attaching it to the ECU. The owner recorded the real session with version 1.0. Version 1.1 was tested by replaying the files. The wiring used for that session is unconfirmed.

[Download the ZIP](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/raw/refs/heads/main/downloads/59F_Lab_KLine_1.1.zip) · [Quick start](START-HERE.txt) · [One-way tap and Hantek checks](TAP.md) · [Source and tests](source)

## Review an existing stream

1. Extract the application. Start `59F-KLine-Windows-x64.exe` on Windows or `./59F-KLine-linux-amd64` on Linux. Use the complete console URL if necessary. Leave the KKL and ECU disconnected.
2. Choose **Open stream.raw**. Select one raw file from a recording folder, up to 4 MiB. The browser sends the file only to the local application on loopback. Review never opens the serial port or changes a live session. It checks the raw content and order. The raw file has no timestamps, so the live three-second rule applies only to live or timed replay.
3. The 592-byte run has four matching spare IDs. The 377,692-byte run has one and contains 5,472 matching data responses. See the [physical capture report](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/blob/main/bench/1808-0MZ-kline.md). No repeat session is needed.
4. **Save verified 320 KiB BIN** appears only for complete data with the exact known spare SHA-256. Only the 256 KiB of payload comes from the stream. The tool inserts 64 KiB of FF at file offset 0x8000 to match the FGTech format, then checks the result against a digest. The reference BIN is never loaded. No download is offered on missing data, changed calibrations or a failed check. This verifier is specific to the captured format and spare. It cannot initiate a read, prove electrical direction or read EEPROM.

## Set up the listener

1. Keep the spare on the same isolated, current-limited bench as the successful FGTech read. Keep loads disconnected. **Read [TAP.md](TAP.md) first.** Use a verified receive-only branch sensing the Galletto / ECU B16 junction. Never connect two active testers directly. Connect the listener end to OBD 7, common ground to OBD 4/5 and the correct fused supply to OBD 16. Keep power switching with Galletto.
2. Extract the entire ZIP into a writable local folder. Keep at least 1 GB free, prevent sleep, leave USB connected and avoid cloud-synced folders. Close normal 59F Lab, MultiECUScan, AlfaOBD, terminals and other clients of the KKL. Use distinct USB devices. Leave the KKL EEPROM unchanged.
3. On 64-bit Windows launch **`59F-KLine-Windows-x64.exe`**. The build is unsigned. On Linux amd64 run `chmod +x 59F-KLine-linux-amd64` then `./59F-KLine-linux-amd64`. Keep the console open. If necessary paste the entire printed loopback address, including its fragment, into a recent Edge, Chrome or Firefox browser. No internet, Python, ESP32 or Go installation is needed for use.
4. Select the KKL port. Previously it was **COM3** with FTDI **0403:6001**. Confirm by unplugging the KKL from USB with the bench disconnected and refreshing the list. Select the port that reappears. Never select Galletto. Refresh only lists devices. Start at **10,400 baud, 8N1** for this combination. The owner's KKL captured the full observed Galletto payload at that fixed setting.
5. Confirm the hardware isolation and click **Start listening**. Wait for **Listening**, then click the ECU model button in Galletto. Wait for Galletto to finish. There is no automatic cutoff or retry. A delay or long idle never triggers a transmission.

## Decide before the long read

| Display | Evidence | What to do |
|---|---|---|
| No input | No bytes delivered by the driver | Check port, power, common reference and tap on the dummy setup. Confirm Galletto itself identifies the ECU. |
| K-Line activity only | Any USB serial byte, including an isolated zero or bad data | Save the short run first. Check signal timing and voltage. No recognized model query yet. |
| Model request | Correctly addressed and checksummed `1A 80`, `21 80` or generic `1A xx` from the tester address | The request was seen. Look for an independent reply. A generic identifier alone may request other information. |
| Spare ECU reply **Confirmed** | Valid `1A 80` or `21 80` followed within 3 s by the reverse-addressed 61-byte ID record with all five spare fields | This confirms the known 59F ID exchange. Check Galletto's result agrees. |
| Different ID, negative reply, or generic exchange | The exact spare match is absent | Save the short log. A different Galletto protocol can work without triggering the green result. |

**For the first test, a short capture is enough if identification is unclear.** Use **Stop & save**. Keep the files private. No need to repeat a half-hour read just to debug this step.

On a good result, click **Mark read start** just before starting the read in Galletto. Wait for **Recording read**. This inserts one local marker at the current host byte offset. It freezes ID evidence without clearing data, changing baud, reopening the port, or commanding Galletto. The marker is available after any input so unknown protocols can still be recorded. Check that **After marker** increases. After Galletto finishes, let the count settle for at least two seconds and click **Stop & save**. Stopping closes only the listener.

The capture runs in the local executable independently of the browser. Closing the tab does not stop recording. Reopen the console URL to reconnect. Use the stop button before closing the console. Ctrl+C attempts a clean stop. A crash, sleep, storage failure or USB disconnection can leave partial files. There is no automatic reconnect or upload.

## Interpret the evidence

Galletto uses `1A 80` with the full `5A 80` reply. Version 1.0 treated it as generic, which left the third indicator unlit. Version 1.1 checks the same five fields on both forms and retains the first confirmed result. The original recognizer uses the [earlier diagnostic traces](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/blob/main/bench/1808-0MZ-kwp-start.md). It checks addressed KWP physical headers, embedded or explicit lengths, additive checksums, address pair 10/F1 and response order. The known request in those traces is `82 10 F1 21 80 24`. The response payload begins `61 80`. The fields must match `55181132`, `IAW59FHW303`, `18080MZ`, `59FM3` and ISO `0D 07 8F 19 91`. Fragmented reads and multiple frames in one USB read are supported. A host gap over a second discards an unfinished candidate. A checksum, identity or timing mismatch cannot produce a full match. Other layouts may be missed. The shared wire itself cannot distinguish physical transmitters.

**One fixed rate per recording.** The rate selector is manual. Galletto might change speed after ID. The previous 38,400 and 62,000 measurements were isolated KKL transmit tests. Neither rate is established for Galletto. The activity graph counts received bytes over recent browser polling intervals. It cannot certify framing, electrical timing or complete transfer coverage. Firmware bytes lost to a mismatched baud cannot be recovered from this UART log. If necessary measure the short exchange with the Hantek and compare bit duration before another run. A separate raw logic capture through an appropriate automotive receiver is preferable if speed changes must be preserved.

### What silent means

Windows opens the selected device exclusively with `GENERIC_READ`, sets 8N1, disables software and hardware flow control and requests inactive DTR/RTS. Linux opens `O_RDONLY`, requests exclusive access, selects raw mode with echo and flow control off and checks settings. The receiver has only `Receive` and `Close`. It never writes to the port, sends a break, wakes the ECU, performs an echo test or issues a keepalive. The program fails if the driver will not accept the requested read-only configuration. USB configuration, operating system probes, initial terminal state and hardware pull-ups are separate electrical risks. A physically one-way path is essential.

## Local files

Look beside the executable in `59F-Lab-logs/59F-KLine-…`. A unique suffix prevents overwrites even if the PC clock is wrong. Treat the whole directory as sensitive. Do not post raw logs publicly. The local summary includes the PC folder path.

| File | Contents |
|---|---|
| `stream.raw` | Exactly the UART bytes received, both directions interleaved. No echo removal, filtering or inserted marker. Never use as a flash image. |
| `timeline.jsonl` | Start settings, USB reads with zero-based `offset` and `length`, optional driver flags, the optional `read_marker` and end. Zero-length flag reports omit length. Each `us` is elapsed host microseconds measured with a monotonic clock. |
| `summary.json` | Port, rate, byte count, timing, observed ID, marker offset, warnings, error and SHA-256. `FileVerified` checks the closed file against the streaming digest. It does not check the completeness of the wire traffic. |

Clock values are host observations. USB batching can merge messages or split a frame. There is no direction tag for raw chunks. Both files are written as input arrives and synced approximately once a second during normal operation and at stop. A new session never appends to an old one. A missing summary indicates an unfinished session or storage failure.

Windows flags include `01` queue overflow, `02` overrun, `04` parity, `08` framing and `10` break (hex). An initial wake pulse can cause an isolated warning. Repeated flags during transfer are reason to investigate. Linux does not report those flags here. The absence of warnings cannot guarantee lossless capture on either platform.

## Build and verification

The Go standard library is the only runtime dependency. Device enumeration and browser launch come from 59F Lab 0.10. This executable has its own receiver, recorder and UI. See [Go licence](Go-LICENSE.txt). Build with Go 1.22 or newer and Python 3.9+ from this directory. The supplied release uses Go 1.27.5.

```sh
(cd source && go test ./... && go vet ./... && GOOS=windows GOARCH=amd64 go vet ./...)
python3 package.py
```

The build produces `59F_Lab_KLine_1.1.zip` in the current folder. The optional Linux browser test, `python3 test_ui.py`, needs Python Playwright and Chromium. It compiles a test-only pseudoterminal server. Test injection is absent from both production programs.

Tested offline with four prior Lab ID files including a duplicate, synthetic split and corrupt frames, a Linux pseudoterminal, a simulated disconnect and 2,808,000 bytes across 45 minutes of simulated timestamps. The virtual serial test checks that no reverse bytes arrive. The UI test reopens the browser during capture and checks the marked offset, data, timing index and digest. These are software checks. Windows was cross-compiled. For optional private replay set `KLINE_SESSION_ZIP` to the absolute path of the original private nine-session archive before running the Go tests and browser check. Both passed on these captures. The archive is excluded from distribution. No 1.1 hardware test or independent KKL read was performed.
