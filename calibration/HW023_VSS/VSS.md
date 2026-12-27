# Vehicle speed on the Punto 59F.M3 HW023

**The stock 3804-ML4 file reads vehicle speed over CAN.** It contains code for a direct pulse input, but the stock software skips that routine. I found no automatic fallback to the pulse input on loss of CAN. The ECU connector pin, its electrical characteristics and the source module upstream of CAN remain unverified. These results do not establish which path the HW303 1808-0MZ uses.

The reference is the supplied 262,144-byte binary, SHA-256 `6a179092fa7844303f0c9ee012203fc7e147af6b4ffe667acb7f55e27a97af4b`. Code and data offsets are hexadecimal. R denotes RAM.

## Which signal reaches the speed calculation

- `3E0B7 = 1` enables processing. `3E0BE = 1` selects CAN. This is a shared setting that also affects CAN setup, fuel level and other inputs. It is unsuitable as a dedicated VSS switch.
- `0EA4A–0EA5C` skips the pulse capture at `0F356`. The latter reads timer registers and writes a period to R452E2. The speed routine at `0F3F2` branches via `0F470` to `0F55E`, bypassing the period calculation.
- Receive descriptor `3C4B2` lists standard ID **0x0E5** and length 4. See `121CA–121E0`, `1252E–12624` and `1205A–1206A`. Payload bytes 0 and 1 form a big-endian word at R4513E, in tenths of a km/h. Bit 7 of byte 2 sets the invalid flag at R45140. The ECU uses the change in byte 3 to update a distance counter.
- `0F55E–0F57C` divides by ten, truncating to whole km/h at R45242. The OBD Mode 01 PID 0D handler reads this value after a status check at `1E86E–1E890`. For example, the first two bytes `01 F4` correspond to 50 km/h. A diagnostic readout alone cannot identify the physical source.

## What changes with speed

| Function | Observed behavior in this file |
|---|---|
| Movement | Below 4 km/h the ECU clears R4525C. At 4 km/h or higher it sets the flag. The threshold is `3D468`. |
| Idle feedback | At 90 °C the signed limits are −300 to 5888 when stationary and −110 to 2000 when moving. These are controller units, not RPM. See `0865A–08686`, `0994E–09964` and `09B28–09B3C`. The first pair also applies below −37 °C. |
| Idle target | Motion plus R45261 clear selects mode 1 at `0FDAE–0FDC4`. In this mode `09CB4–09CDE` loads a possible idle offset from `3DCD4`. At 80 °C and 100 °C its values are 0 RPM for unmatched, 200 RPM for ratio class 1 and 50 RPM for classes 2–5. Other modes clear this term. Additional terms and limits determine the final target. |
| Ratio estimation | Motion is required to match one of five speed-to-engine-RPM classes. Stopped gives class 0 at `0FAF2–0FBA4`. The stock classes need not correspond to the gears in a 126p. |
| Spark | When the timing blend uses an adjusted-RPM curve, mode 1 selects `38B92` and other modes select `38D42` at `2362A–23644`. A separate transient correction uses a ratio-class factor at `397D4`. The base spark and fuel maps still use calculated load and engine RPM. |
| Diagnostics | Parts of the front oxygen and catalyst monitors require 20–130 km/h inclusive at `18C42` and `1B030`. These conditions govern diagnostic tests. They do not establish that lambda control stops at zero speed. |

I found no direct requirement for road speed to start, no speed-based switch to a lower stationary RPM limiter and no fuel cut caused by zero speed alone. The 6500/6530 RPM state machine at `0F050` uses engine speed. A separate pulse intervention at `21DEE` requires R453D9 equal to 8, road speed below 50 km/h and filtered engine speed above 2000 RPM. The identified code that sets that state is gated off by stock `3E0B6 = 0` at `0DB4E`.

## Zero speed and missing messages

| Synthetic input, diagnostics enabled | Observed result |
|---|---|
| Valid 0 km/h | Stationary and initially valid. A separate plausibility test can still fail. |
| Speed message times out with other traffic present | The per-message handler clears the received speed and flags it invalid. The speed routine takes the P0500 path. |
| All receive traffic times out after 50 km/h | The general CAN fault path for U1601 ran first. The last speed remained 50 km/h with status 4. |
| All traffic absent with initially zeroed RAM | The same general fault path left speed at zero with status 4. |

The individual timeout at `126B8–126BE` and general timeout at `12626–12660` have different conditions. The general fault can prevent the individual check. See `0F5CA–0F64C` for the status paths. The low-speed plausibility test at `1009C` requires speed below 10 km/h, coolant above 40 °C, engine speed strictly between 2000 and 4000 RPM, R45640 equal to 1024 and at least 2000 elapsed counter units. A valid zero at ordinary idle does not meet these conditions. Stored faults and lamp behavior depend on further processing.

## Verification and files

I ran isolated ROM routines with synthetic register and RAM values, including 7,503 combinations of speed and pulse period and 216 exact-grid idle cases. The script uses Unicorn M68020 and supplies the CPU32 signed table read at exact grid points. These are software tests. No physical pin, real bus traffic, vehicle behavior or HW303 firmware was tested.

To repeat, install Python 3 and `unicorn==2.1.4`, then run `python check_vss.py path_to_stock_file.bin`. The script checks the file hash first. The ZIP contains the script, test output and the three v2.1 XDF variants. The XDFs revise titles and descriptions of 12 items, including the idle feedback limits that v2.0 labelled by coolant alone. The addresses, scaling, links and table dimensions are unchanged. Use these definitions only for the matching HW023 image.

For the swap, use the matching donor wiring diagram and connector designation. If the donor still runs, a passive log of the speed message alongside ECU live speed and a high-impedance scope trace of the documented signal can help identify the wiring. A matching pulse train and CAN speed show that both exist. To establish which one the HW303 actually selects, check its own firmware or perform an isolated input test with the correct electrical interface.
