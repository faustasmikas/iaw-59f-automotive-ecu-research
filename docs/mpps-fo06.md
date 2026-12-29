# FO06.Drv in MPPS v21

**The standalone file matches `MPPS/Drives/FO06.Drv` byte for byte.** It is the only match among 202 application files in that folder. Nothing in the readable metadata links this specific file to the Fiat 59F.M3 HW303, part 55181132, software 1808-0MZ (`18080MZ`).

## Two different filenames

| Archive member | Second character | Bytes | SHA-256 |
|---|---|---:|---|
| `MPPS/Drives/FO06.Drv` | Letter O | 50,553 | `3f849178398fb9ce8873ad7d1828f4e746ba1693c2c420f8f7a7efa1c12657e2` |
| `MPPS/Drives/F006.Drv` | Digit zero | 37,428 | `cff50d6ed6bc39c293488ec616226e29c1120902662d1dbdc4bab75032db4fbd` |

The package has separate `FO01`–`FO10` and `F001`–`F025` series. A filename prefix alone cannot establish the vehicle make, ECU family or which operations the application supports.

## Static inspection

- `Mpps.exe` reports file version **21.0.1.3**. The separate `MultiBoot.exe` reports **3.5.6.3** and has the version comment "Marelli Managment" (original spelling). The comment identifies no specific 59F model. A search of these two programs and `Database/DataBase.Ini` found no plain ASCII or UTF-16LE reference to `FO06`, `F006`, `59F`, `55181132` or `18080MZ`.
- All 202 `.Drv` members lack the initial Windows `MZ` signature. All 61 `Check` DLLs have it. The AMT and FTDI Windows USB drivers live in the separate `Device Driver` directory. The supplied `FO06.Drv` is best classified as an opaque MPPS application file. Its internal function remains unresolved.
- FO06 has byte entropy of 7.9966 bits/byte. Its longest printable ASCII run is nine characters. 7-Zip did not recognize an archive. These properties alone cannot distinguish compression, encryption or another private representation.
- None of the 50,546 overlapping eight-byte sequences in FO06 occurs verbatim in any of the [22 firmware references](../firmware/manifest.csv), including the **1812-0MZ** M3 reference. This comparison checks literal data only. The project still lacks a read of the physical **1808-0MZ** ECU.

## Relevance to 59F Lab

The [AMT MPPS vehicle list](https://update.amtcartech.com/MPPS/Carlist.Csv) previously saved for this project contains the following entry.

| Make and model | Engine | ECU | Link | Read | Write | Auto Checksum |
|---|---|---|---|---|---|---|
| Fiat Punto | 1.2 8V | Marelli IAW 59F | K-Line | No | No | Checksum Button |

The saved CSV has SHA-256 `85d78b7f9f518b1f2aad9a310d98a8abeefb21b01a512b36b429f0c01bf1dcb6`. The current request returned an HTML waiting page. The saved list has no module filename column, exact HW303 software suffix or confirmed correspondence to this particular MPPS build. Its checksum entry offers no evidence of flash or EEPROM reading. Separate Multi Boot capabilities remain unverified.

The included AMT INF lists USB `1C43:0500`. The FTDI INF includes `0403:6001`, the ID reported by the project KKL. Matching an FTDI driver entry cannot establish that the KKL implements the MPPS interface. Leave the existing cable and drivers unchanged. Do not install FO06 as a Windows driver or flash it to the ECU.

To identify a module, look for a vendor mapping or an existing selection record that names both the vehicle profile and the loaded file. The [memory read plan](memory.md#first-priority-for-59f-lab) remains unchanged. This inspection involved no installation, execution of package code or contact with an ECU. It provides no malware or authenticity assessment.

## Recheck with private inputs

From the repository root, run the [offline checker](../tools/check_mpps_fo06.py) with Python 3.10 or later. It checks the standalone digest, archive matches, selected version and USB strings and literal eight-byte comparisons against the firmware manifest. The source archive includes software, licence material and previous session records. Keep both inputs private. The public project contains only the findings and checker.

```sh
python3 -B tools/check_mpps_fo06.py "/private/FO06.Drv" "/private/MPPS to chat.zip"
```
