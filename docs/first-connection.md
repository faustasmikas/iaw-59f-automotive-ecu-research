# First connection with a 409.1 KKL cable

**Aim for one repeatable ECU identification response.** The expected Punto Mk2 1.2 8V label is **IAW 59F.M3 HW303 1808-0MZ**. This procedure has been checked against the software and wiring references. A physical test on this ECU is still pending.

## 1. Leave the ECU disconnected

- [ ] Mark the spare and original separately. Photograph the label and connector faces. Check for bent terminals, corrosion or previous repairs. Record the full hardware and software markings and Fiat part number. Keep serial numbers private.
- [ ] Plug only the KKL USB end into the PC. In Windows **Device Manager → Ports (COM & LPT)**, find the COM port that disappears and returns when you reconnect the cable. Under **Properties → Details → Hardware Ids**, note the VID and PID. A common FTDI pair is `0403:6001`. It cannot prove the chip is genuine.
- [ ] If there is no COM port, check the USB device and use the correct manufacturer's virtual COM port driver. Keep the adapter's factory settings. No FTDI EEPROM changes or Decoder driver are needed for Lab.

The COM port proves the USB side is visible. The K-Line electronics may also need power from the diagnostic socket. A USB-only test cannot establish ECU communication.

### Project cable check on Windows

The received KKL cable for the **59F.M3 HW303 1808-0MZ** project appeared under `FTDIBUS` with `VID_0403+PID_6001`. This is consistent with the normal FTDI driver. The device-specific suffix has been omitted. The identifier alone cannot establish the exact chip model, authenticity, assigned COM port or a working K-Line connection.

With the ECU disconnected, open **59F Lab 0.3 → Cable & ID → Refresh list**. The [Windows code](../lab/0.3/source/serial_windows.go) accepts both `+` and `&` between VID and PID. Windows may show a USB converter and a serial port for one cable. Match the **COM** entry to Device Manager by unplugging and reconnecting the USB cable, refreshing each time. The trailing `0000` in a device instance path is not a COM number. Record the COM number, driver provider and version. Leave **Read ECU ID once** for a verified diagnostic connection.

## 2. Choose a connection

**If the Punto still has its working ECU and original wiring**, use its diagnostic socket to check the cable first. Leave the original ECU installed. Connect with ignition off, then turn the key to MAR with the engine stopped. Record this as a donor test. It tells you nothing about the spare's identity yet.

**If you have only a loose spare**, leave it unpowered until you have verified the wiring. Use the [loom tracing guide](../wiring/README.md), [printable check sheet](../wiring/Punto_59F_loom_check.pdf) or [continuity CSV](../wiring/continuity.csv). With the battery isolated and the ECU and relevant modules unplugged, check the following against the exact donor diagram and loom.

- [ ] Establish connector orientation from the moulded cavity numbers. The two project drawings place pin 1 on opposite sides.
- [ ] Trace the battery and ignition feeds separately. B4 and B17 are candidates. Identify the actual power return. **Leave B10 and B34 unbridged.** The Punto reference lists B34 as a shield and leaves B10 undocumented. The case alone is an unverified return.
- [ ] Trace the K-Line candidate B16 to **diagnostic socket pin 7**. Socket pin 16 is supply. Confusing the two connectors could put battery voltage on a signal line.

If any check is unresolved, stop here. On a verified bench harness use a fused, current-limited supply, keep the injectors, coils and fuel pump disconnected and switch power off before changing connections. Stop if the supply hits its limit or anything heats unexpectedly.

## 3. Compare two identification attempts on the same ECU

1. **MultiECUScan** provides an independent check. Select the KKL interface and its COM port. For an EU EOBD donor choose the applicable **Fiat → Punto '99 or Punto '03 → 1.2 8V → Magneti Marelli IAW 4AF/4EF/59F/5AF EOBD Injection** profile. The [supported vehicles list](https://www.multiecuscan.net/SupportedVehiclesList.aspx) shows KL and INFO for both entries. The '99 list also contains a separate 59F profile. Check the actual donor variant and stop on a mismatch warning. Record the ECU information only. Skip resets, fault clearing and actuator tests. Disconnect and close the program to release the port.
2. **[59F Lab 0.3](../downloads/59F_Lab_0.3.zip)** is experimental. Extract the ZIP, run `59FLab-Windows-x64.exe` on Windows x64, and keep the console open. In **Cable & ID**, select the same COM port. Once the connection and wiring are verified, tick the confirmation and click **Read ECU ID once**. Under **Session record**, choose **Save JSON** even on failure. Keep the original file private. When done, close Lab and switch off the ignition or bench power before unplugging.

## 4. Decide what to investigate next

| Result | Next step |
|---|---|
| No COM port or a port-open error | Resolve the driver, port selection or another program holding the cable. Leave ECU wiring alone. |
| Neither program gets an ECU reply | Recheck the selected profile, supply, grounds, ignition state and K-Line route. An echo of the transmitted bytes alone cannot confirm an ECU reply. |
| MultiECUScan works and Lab fails | Keep the working setup. Record Lab's exact stage and error so its initialization or ID request can be checked. |
| Lab reaches **Identification response** | Compare part, hardware and software fields with the label and MultiECUScan. Lab's field positions come from the **1812-0MZ** reference and need checking on **1808-0MZ**. |

For troubleshooting, share only the donor/spare designation, bench or vehicle setup, label variant, hardware and software, cable VID/PID, MultiECUScan result and Lab stage/error with identifying data removed. Keep VINs, serial numbers, raw frames and session files private.

**Stop after identification.** [Lab 0.3](../lab/0.3/README.md) cannot read or write ECU flash or EEPROM. A simulated BIN and the installer-derived 1812 image cannot restore your 1808 ECU. A timeout does not establish a need for boot mode or drilling. See [identification, backup and programming](memory.md) for what would constitute a verified backup.
