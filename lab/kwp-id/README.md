# 59F KWP ID 1.0

**AI-generated experimental software.** Review the source and verify the wiring independently. Use at your own risk. You are responsible for damage or data loss. The Python tool has passed offline and virtual serial checks. Physical use of this version on a Windows KKL remains untested.

This single-file Python check reproduces the opening diagnostic exchange used by 59F Lab for the Punto 59F.M3 HW303 1808-0MZ. It answers one question. Can the Python serial connection obtain a valid ECU ID with steady power? If you only need the ID, you can keep using 59F Lab.

## Optional bench check

Use the isolated, previously verified KKL bench with the engine, coils, injectors and pump disconnected. Use a fused, current-limited supply. Close 59F Lab, MultiECUScan, AlfaOBD and any other serial client. Leave power on for at least five seconds **before** running the command. Do not time a power switch to the request.

1. Extract the ZIP to a writable folder and open a terminal there. Only `kwp_59f_id.py` is needed to run it.
2. Use Python 3.9 or later. If pySerial 3.5 is already installed in this Python environment, skip installation. Otherwise run `python -m pip install pyserial==3.5`.
3. Use the actual KKL port. For the project PC the command is

```text
python kwp_59f_id.py --port COM3
```

One invocation makes one attempt. A fresh private `59F-kwp-id-*.json` is created in the current folder. It contains complete post-transmit bytes and can include vehicle-specific data. Keep it out of public repositories. A matching result prints

```text
55181132 | IAW59FHW303 | 18080MZ | 59FM3 | 0D 07 8F 19 91
Result project_id The five public ID fields match the project ECU.
```

| Result | Meaning |
|---|---|
| `project_id` | Both replies passed validation and all five fields matched. With a delayed start this demonstrates successful initialization under steady power. |
| `different_id` | A structurally valid record has different fields. Check the ECU label. |
| `invalid_id_fields` | The ID frame has the expected length but the text fields are unusable. |
| `zero_only` | Start received only zero bytes. There is no acknowledgement. |
| `echo_only` | The sent frame came back without an ECU reply. |
| `silence` | No bytes, including echo. Check the selected COM port and whether the KKL has external power. |
| `negative` | A matching ECU negative reply was received. The code is shown. |
| `partial_*`, `wrong_header`, `bad_checksum`, `trailing_bytes`, `overflow`, `empty_frame`, `unexpected_payload` | No usable complete exchange. Keep the log for analysis. |
| `serial_error` | The port or driver reported an error. Check for another application using it. |

Exit code 0 requires a matching ID. Code 1 means no match or an incomplete check. Code 2 indicates a usage, log or input problem. The program sends no session changes, keepalives, security requests, memory reads, programming or erase commands. There is no sweep, retry or raw send mode. **It cannot make a flash or EEPROM backup.**

## Offline replay

No cable or pySerial required. Provide a saved Lab ID JSON, Lab 0.5 header JSON, Lab 0.9 session JSON or this tool's own raw log.

```text
python kwp_59f_id.py --replay "59F-ID.json"
```

Only the first Start and ID TX/RX pairs are examined. Incoming bytes are parsed again, independently of saved result labels. This confirms the bytes in the file. It cannot prove where a file came from or when power was applied. Lab's privacy-reduced KKL summary does not contain raw RX. The original probe's after-echo transcript also lacks the required TX/RX pairs.

## Timing and evidence

The port uses 10,400 baud, 8N1 with flow control, DTR and RTS off. After 400 ms idle, the script clears the input, requests 25 ms of serial BREAK, releases it for 25 ms and clears the input before Start. A valid acknowledgement must have the expected addresses, checksum and three payload bytes beginning with `C1`. The ID request follows a 60 ms gap. It expects `61 80` plus 61 bytes of data. A complete response without a local echo can pass. A zero prefix is tolerated only before Start echo or reply.

Each receive loop has a 950 ms budget with 10 ms serial read timeouts. Neither a USB fragment nor a local echo restarts the timer. The program checks for trailing bytes in the 60 ms gap or for 20 ms after ID. The JSON stores monotonic host offsets from opening the port and chunk completion times after each write. `FrameCompleteMs` marks the first complete positive frame. `ElapsedMs` includes the guard period. The timestamps cannot measure the physical waveform or power rails.

See the [bench analysis](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/blob/main/bench/1808-0MZ-kwp-start.md) and [59F Lab 0.9 source](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/blob/main/lab/0.9/source/protocol.go).

## Tests and distribution

No compilation is needed. From the extracted directory, run `python -B test_kwp_59f_id.py`. The tests use artificial timing and an invented ID tail. On Linux with pySerial installed, `python3 -B test_virtual_port.py` also exercises an isolated software terminal pair with delayed replies, echo only, silence and a lone zero. No test opens a physical serial port. From the source repository root use `python3 -B tools/pack_kwp_id.py` to reproduce the ZIP. Add `--check` to compare the package with its inputs.

This project includes its own Python code and no driver, firmware, diagnostic program or Python dependency from a third party. The separately installed [pySerial](https://pyserial.readthedocs.io/en/latest/) package is distributed by its authors under the BSD licence. Raw ECU captures are excluded.
