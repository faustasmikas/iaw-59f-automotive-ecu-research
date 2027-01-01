# 59F Lab 0.11 | CAN and KKL over two USB ports

**For this 59F bench, leave the six-pin TJA1050 module disconnected.** The ECU drives B20 up from about 0 V to 4.13 V and B29 down from about 4.92 V to 0.78 V. This is characteristic of low-speed fault-tolerant CAN. The [TJA1050](https://www.nxp.com/docs/en/data-sheet/TJA1050.pdf) is a high-speed transceiver with different bias and termination. Do not fit a 120 Ω resistor here. The board may already carry one. Its RXD can also expose an ESP32 to 5 V.

[Measured waveforms and decoding](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/blob/main/bench/can/README.md) · [Arduino sketch](Can59S3/Can59S3.ino) · [Bench decoder](Can59S3/BenchFrame.h) · [Launch Lab](README.md#start-here)

The sketch was compiled for ESP32-S3. Its decoder was replayed on the paired scope recordings. The circuit, USB connection and new app have **not** been tested together on physical hardware. Use the already verified, isolated, fused and current-limited bench. Disconnect pump, coils and injectors. Keep the computer, scope and both interfaces on a verified common ground. Stop if ground paths or voltages are uncertain. This circuit has no vehicle transient protection, galvanic isolation or fault-tolerant single-wire operation. Use a purpose-built ISO 11898-3 receiver for a vehicle.

## 1. Make a receive-only bench input

For these measured levels a bare **LM393 or LM393B in DIP-8** can compare the two wires without a driver. Buy four 10 kΩ 1% resistors, one 4.7 kΩ resistor and one 100 nF ceramic capacitor. Use a known regulated 5 V supply and the S3's 3.3 V rail. Check the [TI comparator pinout](https://www.ti.com/lit/ds/symlink/lm393.pdf) for your exact part. Avoid modules with unknown pull-ups. This is a proposed circuit for the measured 0–5 V bench signals only.

```text
                     LM393 comparator 1                 ESP32-S3
B29 (CANL) ──10k──┬── pin 3  (+)
                  └──10k── GND
B20 (CANH) ──10k──┬── pin 2  (−)
                  └──10k── GND                          3V3
                                                         │
                                                        4.7k
                      pin 1  OUT ────────────────────────┴── GPIO4
                      pin 8  VCC ── regulated +5 V
                      pin 4  GND ── bench ground ─────────── GND
```

* With power off, place 100 nF directly between pins 8 and 4. Tie unused pin 5 to ground, pin 6 to 3.3 V and leave output pin 7 open. Leave GPIO5 unconnected. Confirm GPIO4 is free on your board. The open-collector output needs the **3.3 V** pull-up. Never connect +12 V to the comparator or ESP32. Never connect either CAN wire, a 5 V output or K-Line directly to a GPIO.
* Each input divider halves the measured levels. For recessive, pin 3 should be near 2.46 V and pin 2 near 0.01 V, so OUT goes high. For dominant, pin 3 should be near 0.39 V and pin 2 near 2.07 V, so OUT goes low. The dividers put a light 20 kΩ load on each line to ground. They serve as inputs only.
* Check OUT with the Hantek before connecting GPIO4. Always reference the scope to verified ground. First power the receiver and its pull-up. With the ECU disconnected, simulate recessive by applying the regulated 5 V to the B29 **input of the divider** and ground to the B20 divider input. Expect about 3.3 V at OUT. Reverse those two test inputs and expect near 0 V. Disconnect the test voltages completely before attaching the ECU. Never apply them to an ECU pin.
* Power down for rewiring. With the ECU attached, check that the original line levels remain close to the measurements, OUT stays within 0–3.3 V and has approximately 20 µs minimum pulses. Only then attach GPIO4 with power off. Power the comparator and S3 before the ECU. Avoid feeding an unpowered receiver.

## 2. Upload the sketch

1. Install **esp32 by Espressif Systems 3.3.7** in Arduino IDE Boards Manager. Open `Can59S3/Can59S3.ino` with `BenchFrame.h` in the same folder. Select **ESP32S3 Dev Module** or the matching S3 board, **USB Mode → Hardware CDC and JTAG**. Keep the flash size and PSRAM settings appropriate to the board. No additional libraries are required.
2. Keep `BENCH_PULSES 1` and `CAN_KBIT 50` for this ECU. Upload over a data USB cable. The sketch emits identical records on UART0 (the on-board USB-to-serial bridge) and the native USB Serial/JTAG connector. Use one port. In Windows Device Manager, unplug only the S3 to see which COM port disappears. Its number can change after upload. The FTDI KKL remains separate.
3. Close Arduino Serial Monitor before opening Lab. The sketch needs no PC commands or Wi-Fi. Test the USB connection without the ECU first. With GPIO4 held at a stable 3.3 V through the receiver pull-up and the CAN inputs held recessive, CAN-only recording should reach **Recording · PULSE · 50 kbit/s** with zero frames. This verifies the logger heartbeat without needing CAN traffic.

Optional Arduino CLI build from the extracted release folder

```sh
arduino-cli compile --fqbn esp32:esp32:esp32s3 Can59S3
```

### What the two builds do

* **PULSE** records the 50 kbit/s retry pattern found on the isolated 59F. The S3 RMT peripheral measures high and low durations on GPIO4. After ten quiet bit times it checks a standard 11-bit data frame, DLC, stuffing, CRC-15/CAN, CRC delimiter and ACK slot. The idle timeout supplies the trailing recessive level. A dominant ACK also requires a valid trailer. There is no transmitter. This is a bench decoder for spaced bursts. It can miss traffic during rearming, reject error flags and drop bursts without an exact loss count. A sequence gap counts lost USB records only.
* **TWAI** is an optional build with `BENCH_PULSES 0` for a confirmed compatible 3.3 V logic receiver on an acknowledged Classical CAN network. It uses hardware listen-only mode with no TX queue and no electrical TX path. Standard, extended and remote frames are logged. TWAI reception does not report the ACK bit. A bare ECU can retry with no traffic delivered by a controller. The current level measurements still rule out assuming a conventional high-speed bus. Selecting a different decoder does not change the electrical interface.
* Both builds support 50 or 100 kbit/s at compile time. The measured project rate supports 50. Neither build sends ACK, data, error flags or control messages. There is no CAN FD support.

## 3. Record to the PC

1. Keep the existing KKL on B16 (OBD pin 7) with the verified bench power and ground harness. Leave the FTDI EEPROM alone. Close other diagnostic software. Only the KKL sends diagnostic requests.
2. Launch **59F Lab → CAN + OBD**. Choose the S3 port (921600, 8N1), then the separate FTDI `0403:6001` KKL (10400, 8N1), or **CAN only**. The project cable is excluded from the S3 list. Start with one minute and RPM, coolant, speed. The original 13 PIDs remain available. Verify the setup, then select **Start recording**.
3. The app waits up to seven seconds for a valid logger heartbeat before opening KKL. Standard modes wait at least a second between sweep starts. Fast modes request either RPM alone or the three focus channels without the one-second delay. All modes keep a 60 ms gap between OBD requests. An individual refusal 22 or 12 disables that PID for the run. A KKL transport failure stops OBD only. Close other applications if the port is busy.
4. **Stop and save** before closing the console. Closing a browser tab leaves the capture running until the time limit. Reopen the local URL to recover the controls. The app stops on a logger fault, restart, three seconds without a heartbeat, a file error, the selected time limit or about 1 GiB. Keep enough free space. Existing CSV files are never overwritten.

## 4. Read the CSV

Files are written locally under `%USERPROFILE%\59F-Lab-logs` on Windows or `~/59F-Lab-logs` on Linux. Lab shows the full path and flushes about every 350 ms. Import data_hex and PID as text in spreadsheets to preserve leading zeroes. Review logs privately before sharing.

| Field | Meaning |
|---|---|
| elapsed_us, utc | Monotonic PC time since capture began and informational PC clock. Sort by elapsed_us when comparing streams. OBD and serial batches can arrive out of file order. |
| source, kind | CAN no_ack, ack or twai, S3 heartbeat, OBD start/mask/sample/unavailable/error or Lab start/stop/interrupted |
| esp_us, seq | S3 time near burst completion or TWAI dequeue, then cumulative S3 record number. USB batching, comparator delay and scheduling affect alignment. An OBD reply is not a simultaneous sensor sample. |
| can_id_hex, format, dlc, data_hex | Raw identifier, S or X for standard or extended, R suffix for remote requests, byte count and payload. The UI shows the first 256 ID/type pairs and all valid records go to disk. |
| pid_hex, name, value, unit, detail, trace | OBD reading, status and request/reply trace. OBD load in percent is distinct from Fiat air mass flow in kg/h. |
| seq_gap, missed, overrun, issues | Sequence losses since the preceding record, then cumulative S3 counters in heartbeats. Issues are rejected bursts for PULSE or bus errors for TWAI. Dashboard counters start at the first valid heartbeat. |

On this bench a run of `0x0DD`, DLC 7, `00 14 00 00 00 00 00`, **No ACK** near 2.54 ms indicates repeated attempts. It does not imply a normal 394 Hz update rate. Software cannot make the isolated ECU advance its queue by listening. No resistor supplies an ACK. Compare real temperature/RPM changes with KKL before interpreting bytes. The provisional 1812 captions do not establish units for 1808. The 1812 incoming speed and fuel frames require an appropriate sender.

### USB framing

ASCII lines use `body*HHHH` and newline. HHHH is CRC-16/XMODEM over the body. A heartbeat every 500 ms is `L1,S,count,us,boot_hex,rate_kbit,missed,overrun,issues,OK|FAULT,PULSE|TWAI`. Data is `L1,kind,seq,us,id_hex,format,dlc,data_hex` with kind A for unacknowledged, K for acknowledged and F for TWAI. Each port is independently checked. Boot noise before the first heartbeat is ignored.
