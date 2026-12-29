# F006.Drv and FO06.Drv in MPPS

**F006 with two zeros is the Fiat 59F lead.** The [OpenMPPS V18 driver table](https://github.com/racitup/openmpps/blob/d80cf65692a1f0f478bb65778139a0051936b7a5/README.md#L194-L197) assigns it to four Fiat Marelli families. The standalone upload was **FO06** with a letter O, which that table assigns to Ford. Both files are already in the supplied MPPS **21.0.1.3** archive.

## What carries over from V18

| MPPS label | OpenMPPS V18 catalog | Link | V21 ZIP member | Bytes |
|---|---|---|---|---:|
| [F006](https://github.com/racitup/openmpps/blob/d80cf65692a1f0f478bb65778139a0051936b7a5/README.md#L253) | Fiat Marelli IAW 59F, 49F, 4EF, 5NF | K-Line | `MPPS/Drives/F006.Drv` | 37,428 |
| [FO06](https://github.com/racitup/openmpps/blob/d80cf65692a1f0f478bb65778139a0051936b7a5/README.md#L275) | Ford Siemens SID 206 | CAN | `MPPS/Drives/FO06.Drv` | 50,553 |

Of 179 distinct driver labels in that V18 table, **177** occur as exact filename stems among the 202 V21 `.Drv` members. All 22 V18 `F001`–`F022` and all ten `FO01`–`FO10` labels recur. Only `A025` and `B005` from the full table are absent. This makes F006 the best V21 candidate by name. We have no V18 binary comparison or V21 selection record proving its contents or function. No V18 software was needed for this comparison.

The V18 table names a driver, ECU family, connection and make. It has no read, write or EEPROM columns. OpenMPPS lists its [Python implementations separately](https://github.com/racitup/openmpps/blob/d80cf65692a1f0f478bb65778139a0051936b7a5/README.md#L185-L197). The listed full reads are for F011 and Suzuki_Marelli_8DS. The [F011 entry](https://github.com/racitup/openmpps/blob/d80cf65692a1f0f478bb65778139a0051936b7a5/README.md#L258) is for a different Marelli family on CAN. No F006 Python reader is listed.

The [compatibility table](https://github.com/racitup/openmpps/blob/d80cf65692a1f0f478bb65778139a0051936b7a5/README.md#L68-L73) lists V18 as tested and gives no V21 result. The author's [V21 comment](https://github.com/racitup/openmpps/blob/d80cf65692a1f0f478bb65778139a0051936b7a5/README.md#L148-L152) concerns cable similarity. The [requirements](https://github.com/racitup/openmpps/blob/d80cf65692a1f0f478bb65778139a0051936b7a5/README.md#L45-L49) call for an MPPS licence and cable. The operator has V21 software only and a generic FTDI KKL. The [pin 7 scope results](../bench/1808-0MZ-lab081.md) verify outgoing K-Line bursts on that KKL. They cannot establish MPPS interface compatibility.

## V21 file identities

The standalone file matches only the letter-O entry in this ZIP.

| File | SHA-256 |
|---|---|
| `F006.Drv` | `cff50d6ed6bc39c293488ec616226e29c1120902662d1dbdc4bab75032db4fbd` |
| `FO06.Drv` | `3f849178398fb9ce8873ad7d1828f4e746ba1693c2c420f8f7a7efa1c12657e2` |

## Static inspection

- `Mpps.exe` reports file version **21.0.1.3**. The separate `MultiBoot.exe` reports **3.5.6.3** and has the version comment "Marelli Managment" (original spelling). The comment identifies no specific 59F model. A search of these two programs and `Database/DataBase.Ini` found no plain ASCII or UTF-16LE reference to `FO06`, `F006`, `59F`, `55181132` or `18080MZ`.
- All 202 `.Drv` members lack the initial Windows `MZ` signature. All 61 `Check` DLLs have it. The AMT and FTDI Windows USB drivers live in the separate `Device Driver` directory. Both V21 candidates are opaque application files. Neither should be installed as a Windows driver or written to the ECU.
- FO06 has byte entropy of 7.9966 bits/byte. Its longest printable ASCII run is nine characters. 7-Zip did not recognize an archive. These properties alone cannot distinguish compression, encryption or another private representation.
- None of the 37,421 overlapping eight-byte sequences in F006 or 50,546 in FO06 occurs verbatim in any of the [34 firmware references](../firmware/manifest.csv), including the **1812-0MZ** M3 reference. This comparison checks literal data only. The project still lacks a read of the physical **1808-0MZ** ECU.

## Relevance to 59F Lab

The [AMT MPPS vehicle list](https://update.amtcartech.com/MPPS/Carlist.Csv) previously saved for this project contains the following entry.

| Make and model | Engine | ECU | Link | Read | Write | Auto Checksum |
|---|---|---|---|---|---|---|
| Fiat Punto | 1.2 8V | Marelli IAW 59F | K-Line | No | No | Checksum Button |

I also checked **all 11 Fiat rows** for the four families listed under F006. The four 59F rows (600, Doblò, Panda and Punto), two 49F, two 4EF and three 5NF rows all show the same K-Line, Read No, Write No and Checksum Button fields. This is consistent with the V18 catalog. A family can have a driver entry without a supported memory read.

The saved CSV has SHA-256 `85d78b7f9f518b1f2aad9a310d98a8abeefb21b01a512b36b429f0c01bf1dcb6`. The current request returned an HTML waiting page. The saved list has no module filename column, exact HW303 software suffix or confirmed correspondence to this particular MPPS build. Its checksum entry offers no evidence of flash or EEPROM reading. Separate Multi Boot capabilities remain unverified.

The included AMT INF lists USB `1C43:0500`. The FTDI INF includes `0403:6001`, the ID reported by the project KKL. Matching an FTDI driver entry cannot establish that the KKL implements the MPPS interface. Leave the existing cable and drivers unchanged.

For the project **59F.M3 HW303, 55181132, 18080MZ**, the useful evidence would be a V21 selection record naming F006 and a documented successful read of the actual ECU with known memory coverage. Flash and ECU EEPROM need separate evidence. Neither a driver listing nor a checksum button supplies either backup. There is no reason from this evidence alone to buy an MPPS cable or seek V18 software. The [memory read plan](memory.md#first-priority-for-59f-lab) remains unchanged. This inspection involved no installation, execution of package code or contact with an ECU. It provides no malware or authenticity assessment.

## Recheck with private inputs

From the repository root, run the [offline checker](../tools/check_mpps_fo06.py) with Python 3.10 or later. It checks the standalone digest, archive matches, selected version and USB strings and literal eight-byte comparisons against the firmware manifest. The optional inputs check the exact OpenMPPS README and saved AMT CSV snapshots before comparing the two catalogs. The source archive includes software, licence material and previous session records. Keep both inputs private. The public project contains only the findings and checker.

```sh
python3 -B tools/check_mpps_fo06.py "/private/FO06.Drv" "/private/MPPS to chat.zip" \
  --openmpps-readme "/private/openmpps-README.md" \
  --vehicle-list "/private/Carlist.Csv"
```

Use the [raw README at the pinned revision](https://raw.githubusercontent.com/racitup/openmpps/d80cf65692a1f0f478bb65778139a0051936b7a5/README.md) for the name comparison. Omit either optional argument if that snapshot is unavailable. The private-input checks still run.
