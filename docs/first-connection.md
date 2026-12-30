# First connection with a 409.1 KKL cable

**Aim for one repeatable ECU identification response.** The [first successful bench session](../bench/1808-0MZ.md) identified an **IAW 59F.M3 HW303 1808-0MZ**, Fiat drawing number **55181132**. Keep separate records for each unit.

**Already tested the 1808?** The [five refused reads](../bench/1808-0MZ-lab09.md) included two attempts with an explicit normal session. No further cable or identification tests are needed to explain these replies.

**Adding CAN to a working KKL setup?** See [59F Lab 0.10](../lab/0.10/CAN.md). The S3 is a second USB receiver. Keep the KKL on B16. B20 and B29 show split idle voltages, so leave the high-speed TJA1050 disconnected.

## ESP32 as a KKL replacement

An **ESP32-C3** has enough serial hardware for a custom bench adapter. Lab 0.9 has no ESP32 adapter mode. Neither an unmodified C3 nor an S3 development board connects directly to the automotive K-Line. This assessment is based on the Lab 0.9 source and chip documentation. No ESP32 adapter has been built or tested against the HW303 1808-0MZ.

```text
PC running Lab  ⇄  USB data  ⇄  ESP32-C3  ⇄  3.3 V UART  ⇄  K-Line transceiver  ⇄  ECU B16
```

Use a protected ISO 9141 interface with 3.3 V compatible logic in both directions, a suitable K-Line pull-up and the correct supply and ground. For a non-isolated interface, share the bench signal ground. Check the module schematic. An [L9637](https://www.st.com/en/automotive-analog-and-power/l9637.html) is an example of a K-Line interface IC. The chip name alone does not establish that a module has 3.3 V logic. Add level conversion if required. The line can idle near battery voltage. Never connect it or a 5 V receiver output directly to an ESP32 GPIO. No relay is required for the existing diagnostic functions.

| Lab 0.9 behavior | Implication |
|---|---|
| The [Windows](../lab/0.9/source/serial_windows.go) and [Linux](../lab/0.9/source/serial_linux.go) drivers request 10,400 baud, 8N1. [Fast initialization](../lab/0.9/source/protocol.go) uses a serial BREAK for 25 ms and releases it for 25 ms before the start message. | A byte-only USB bridge misses the wake signal. The ECU-side UART rate and wake timing must be implemented independently of the USB data rate. |
| [Read ID, faults and live data](../lab/0.9/source/main.go) accept an enumerated serial port. | A COM port appearing in the list does not establish that the board handles BREAK or forwards UART traffic correctly. |
| [Session log](../lab/0.9/source/main.go) and the [three-ID check](../lab/0.9/source/connection.go) require FTDI 0403:6001. The [desktop interface](../lab/0.9/source/desk.html) also checks the USB ID. | Add a separate, explicitly selected ESP32 adapter mode in both the UI and backend. Keep the existing FTDI driver and cable-only checks separate. |

**Preferred C3 design.** Use the [fixed-function USB Serial/JTAG port](https://docs.espressif.com/projects/esp-idf/en/stable/esp32c3/api-guides/usb-serial-jtag-console.html) if the board exposes it, or a board's USB-to-UART bridge. Use [UART1](https://docs.espressif.com/projects/esp-idf/en/stable/esp32c3/api-reference/peripherals/uart.html) for the transceiver. A Lab adapter driver would explicitly request the wake pulse and first transmission as a single timed operation on the C3. Keep debug text off both data paths and the K-Line released during reset. This avoids relying on the C3 USB console to forward PC BREAK events.

**S3 alternative.** On a board exposing the USB OTG port, [programmable USB CDC](https://docs.espressif.com/projects/esp-idf/en/v5.4.2/esp32s3/api-reference/peripherals/usb_device.html) can implement line coding and the [TinyUSB BREAK callback](https://github.com/hathach/tinyusb/blob/master/src/class/cdc/cdc_device.h). Host-driver behavior and physical timing would still need validation. The FTDI-specific checks also apply to this option.

**Decision for the backup project.** Keep the working KKL. The ECU sent valid service refusals over it. Substituting either board does not supply a [flash or EEPROM read method](memory.md#first-priority-for-59f-lab). A C3 would be useful if a future supported method needs local timing or additional control signals.

## 1. Leave the ECU disconnected

For the Decoder study, the [optional USB-only check](../lab/0.7/README.md#usb-only-driver-check) tests driver settings with the OBD plug disconnected. Skip this check if the cable is attached to a bench or vehicle.

- [ ] Mark the spare and original separately. Photograph the label and connector faces. Check for bent terminals, corrosion or previous repairs. Record the full hardware and software markings and Fiat part number. Keep serial numbers private.
- [ ] Plug only the KKL USB end into the PC. In Windows **Device Manager → Ports (COM & LPT)**, find the COM port that disappears and returns when you reconnect the cable. Under **Properties → Details → Hardware Ids**, note the VID and PID. A common FTDI pair is `0403:6001`. It cannot prove the chip is genuine.
- [ ] If there is no COM port, check the USB device and use the correct manufacturer's virtual COM port driver. Keep the adapter's factory settings. No FTDI EEPROM changes or Decoder driver are needed for Lab.

The COM port proves the USB side is visible. The K-Line electronics may also need power from the diagnostic socket. A USB-only test cannot establish ECU communication.

### Project cable check on Windows

The project KKL cable appeared under `FTDIBUS` with `VID_0403+PID_6001`. The PCB markings read FT232RL and LM393. A live ECU reply confirmed diagnostic communication. USB identifiers alone cannot prove chip authenticity or a working K-Line connection.

With the ECU disconnected, open **59F Lab 0.4 → Cable & ID → Refresh list**. The [Windows code](../lab/0.4/source/serial_windows.go) accepts both `+` and `&` between VID and PID. Windows may show a USB converter and a serial port for one cable. Match the **COM** entry to Device Manager by unplugging and reconnecting the USB cable, refreshing each time. The trailing `0000` in a device instance path is not a COM number. Record the COM number, driver provider and version. Leave **Read ECU ID once** for a verified diagnostic connection.

## 2. Choose a connection

**If the Punto still has its working ECU and original wiring**, use its diagnostic socket to check the cable first. Leave the original ECU installed. Connect with ignition off, then turn the key to MAR with the engine stopped. Record this as a donor test. It tells you nothing about the spare's identity yet.

**If you have only a loose spare**, leave it unpowered until you have verified the wiring. Use the [loom tracing guide](../wiring/README.md), [printable check sheet](../wiring/Punto_59F_loom_check.pdf) or [continuity CSV](../wiring/continuity.csv). With the battery isolated and the ECU and relevant modules unplugged, check the following against the exact donor diagram and loom.

- [ ] Establish connector orientation from the moulded cavity numbers. The two project drawings place pin 1 on opposite sides.
- [ ] Trace the battery and ignition feeds separately. The successful test powered B4 and B17 together and grounded B10, B34 and the case together. This does not resolve the actual power return. The Punto reference lists B34 as a shield and leaves B10 undocumented. Verify the return independently before using a new harness.
- [ ] The test used ECU B16 for K-Line. Trace it to **diagnostic socket pin 7** on the actual loom. Socket pin 16 is supply. Confusing the two connectors could put battery voltage on a signal line.

If any check is unresolved, stop here. On a verified bench harness use a fused, current-limited supply, keep the injectors, coils and fuel pump disconnected and switch power off before changing connections. Stop if the supply hits its limit or anything heats unexpectedly.

## 3. Compare two identification attempts on the same ECU

1. **MultiECUScan** provides an independent check. Select the KKL interface and its COM port. For an EU EOBD donor choose the applicable **Fiat → Punto '99 or Punto '03 → 1.2 8V → Magneti Marelli IAW 4AF/4EF/59F/5AF EOBD Injection** profile. The [supported vehicles list](https://www.multiecuscan.net/SupportedVehiclesList.aspx) shows KL and INFO for both entries. The '99 list also contains a separate 59F profile. Check the actual donor variant and stop on a mismatch warning. Record the ECU information only. Skip resets, fault clearing and actuator tests. Disconnect and close the program to release the port.
2. **[59F Lab 0.4](../downloads/59F_Lab_0.4.zip)** is experimental. Extract the ZIP, run `59FLab-Windows-x64.exe` on Windows x64, and keep the console open. In **Cable & ID**, select the same COM port. Once the connection and wiring are verified, tick the confirmation and click **Read ECU ID once**. Under **Session record**, choose **Save ID JSON** even on failure. Keep the original file private. When done, close Lab and switch off the ignition or bench power before unplugging.

## 4. Decide what to investigate next

| Result | Next step |
|---|---|
| No COM port or a port-open error | Resolve the driver, port selection or another program holding the cable. Leave ECU wiring alone. |
| Neither program gets an ECU reply | Recheck the selected profile, supply, grounds, ignition state and K-Line route. An echo of the transmitted bytes alone cannot confirm an ECU reply. |
| MultiECUScan works and Lab fails | Keep the working setup. Record Lab's exact stage and error so its initialization or ID request can be checked. |
| Lab reaches **Identification response** | Compare part, hardware, software and family with the label and the other tools. These four fields agreed in the [first 1808 capture](../bench/1808-0MZ.md). |

For troubleshooting, share only the donor/spare designation, bench or vehicle setup, label variant, hardware and software, cable VID/PID, MultiECUScan result and Lab stage/error with identifying data removed. Keep VINs, serial numbers, raw frames and session files private.

## 5. Optional 0.4 tests on one isolated bench ECU

Keep the first connection limited to identification. Once it agrees with an independent tool, the [0.4 test guide](../lab/0.4/README.md) covers two separate experiments. Leave other diagnostic tools closed. Let each session time out before starting the next one.

1. Choose **Fault codes → Read faults once → Save scan JSON**. Check the code list against a separate AlfaOBD or MultiECUScan session on the same setup. Lab never clears codes.
2. Choose **Live data → One sweep → Start capture → Save trace JSON**. This uses functional addressing and expects one ECU to answer. If successful, try 10 sweeps and **Save CSV**. Disconnected sensors may report substitutes.
3. Save the available trace privately and stop the trial on an unexpected response. Record the stage and error. The [stationary 1808 test](../bench/1808-0MZ-lab04.md) confirmed both operations. An individual `7F 01 22` reply can occur on a faulty or disconnected sensor. Lab skips that PID until a fresh capture.

**Keep memory operations separate.** Lab 0.4 has no flash transfer. In [Lab 0.5 on the project ECU](../bench/1808-0MZ-lab05.md) all three flash service requests were refused. Skip further identical trials. Faults and live data still work. A simulated BIN and the installer-derived 1812 image cannot restore your 1808 ECU. A timeout does not establish a need for boot mode or drilling. See [identification, backup and programming](memory.md) for what would constitute a verified backup.
