# IAW 59F.M3 HW303 · 1808-0MZ · FGTech 320 KiB

**Two files from the spare matched at all 327,680 bytes.** This research definition uses the entire untrimmed FGTech Galletto 4 export. Software `18080MZ`, Fiat `55181132`, family `59FM3`, hardware `IAW59FHW303` and ISO `0D 07 8F 19 91` agree with the project's diagnostic identification. The images came from the spare. The same label on another ECU does not prove its contents match.

> AI-assisted research for offline inspection. Units, functional labels and logic can be wrong. Keep both original files. No writes, vehicle operation, checksum correction or recovery were tested. A wrong definition or write can damage an engine or ECU. You are responsible for any resulting loss or damage.

[Download the matched package](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/raw/refs/heads/main/downloads/IAW59F_M3_HW303_1808-0MZ_research.zip) · [Calibration explorer](Explorer.html) · [Raw linked XDF](IAW59F_M3_HW303_1808-0MZ.xdf) · [1812 to 1808 comparison](Crosswalk.csv) · [Spare BIN on GitHub](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/blob/main/firmware/59F/320KiB/IAW59F_M3_HW303_1808-0MZ_55181132.bin)

## Open the read

1. Extract the package. Open `Explorer.html` in a browser to inspect embedded spare values, switch from raw to provisional engineering units, compare a matching 1812 object or export a table. **Check a local BIN** compares the ID, size, gap, range sum and, where Web Crypto is available, the SHA-256. Selecting a file leaves the displayed data unchanged.
2. In TunerPro, choose **XDF → Select XDF**, select `IAW59F_M3_HW303_1808-0MZ.xdf`, then **File → Open Bin** and choose a working copy of the full 327,680-byte spare read. A copy with a `.bin` extension is enough. Do not remove any bytes. Use category view and search for the five-digit addresses below. This XDF displays native counts and links to the actual breakpoint arrays.
3. Check `4840E`. Expect 24 rows by 12 columns, first value 120, minimum −70, final value 340. At `4E27E` expect 6500. If these checks fail, stop and check the file and definition pairing. No checksum plug-in is included.

### Useful landmarks

All three address columns below are hexadecimal **file offsets**, with zero base. Each location in the middle column comes from the actual 1808 file. Instruction sites refer only to this 320 KiB version.

| Function | 1808 / 320 KiB | Earlier 1812 / 304 KiB | 1808 evidence |
|---|---|---|---|
| Main spark | [4840E](Explorer.html#4840E) | 4440C | Signed 24 × 12 grid, calls 1CDC6 and 1CE74 |
| Idle target | [4A600](Explorer.html#4A600) | 465FE | Curve calls 3C5A6 and 3C704 |
| Main fuel divisor | [4ABA2](Explorer.html#4ABA2) | 46BA0 | 24 × 12 grid, call 419A8 |
| Pressure-based load multiplier | [4D7C0](Explorer.html#4D7C0) | 497E2 | 24 × 12 grid, call 32A26 |
| Calculated load axis | [4E5D8](Explorer.html#4E5D8) | 4A5FA | 12 points, 1000–9000. Locator at 3F4C8 |
| Engine speed axis | [4E600](Explorer.html#4E600) | 4A622 | 24 points, 650–6600 RPM. Locator at 3F4F4 |
| Selected MAP axis | [4E6A0](Explorer.html#4E6A0) | 4A6C2 | 12 points, 230–1000 raw. Locator at 3F562 |
| Primary and secondary RPM thresholds | [4E27E](Explorer.html#4E27E) and [4E280](Explorer.html#4E280) | 4A2A0 and 4A2A2 | 6500 and 6530. Loads at 33E22 and 33E2A |
| Release margin | [4E282](Explorer.html#4E282) | 4A2A4 | 50 counts, separate from the diagnostic threshold |
| Coil dwell | [4D2FA](Explorer.html#4D2FA) | 4931C | Voltage curve, calls 289A0 and 28A30 |

Spark and the fuel divisor share calculated load and RPM. The pressure-based multiplier uses the MAP coordinate. In the 1808 code the load coordinate goes to DFC8, RPM to DFCC and MAP to DFD6. The fuel code copies DFCC to E08A at 41580–41584. All three full grids and those axes match their 1812 counterparts byte for byte. The earlier label for the divisor describes a fuel calculation term. It cannot be read directly as milliseconds or a measured lambda.

### Injector sizing

| Quantity | 1808 / 320 KiB | Earlier 1812 / 304 KiB | Observed on this spare |
|---|---|---|---|
| Pulse gain by voltage | [4C5B2](Explorer.html#4C5B2) | 485D2 | 16 × 1000 |
| Voltage addition | [4C3E6](Explorer.html#4C3E6) | 48406 | 143 counts at 14 V |
| Voltage axis | [4E680](Explorer.html#4E680) | 4A6A2 | 60–160 in the decivolt model |
| Pressure difference axis | [4C3B6](Explorer.html#4C3B6) | 483D6 | 0–700 raw |
| Pressure gain | [4C3CE](Explorer.html#4C3CE) | 483EE | 501 at zero, 511 at 700 |
| Signed pressure addition | [4C406](Explorer.html#4C406) | 48426 | +110 at zero, −87 at 700 |
| Normal and alternate floors | [4C3A8](Explorer.html#4C3A8) and [4C3AC](Explorer.html#4C3AC) | 483C8 and 483CC | 600 counts each |
| Phase table | [4C432](Explorer.html#4C432) | 48452 | 16 × 12 grid |

The six arrays, limits and phase map here match the corresponding 1812 data. The 1808 pressure lookups at 1EFDC and 1EFEA store D34C and D348. The voltage reader at 1EFFE and 1F00E stores D34A and D346. The builder starts at 1F020. It uses the two multipliers at 1F03C and 1F08E, the signed pressure term at 1F0CC, alternative floors at 1F172 and 1F178 and a voltage addition after the nonzero check at 1F196. This supports the order of the earlier pulse model. It does not validate a replacement injector, the assumed timer scale or a safe gain.

**The position shift varies.** Adding `0x4000` to the old voltage gain would give `0x4C5D2`, where the spare contains 100 and 2000. The actual gain starts 32 bytes earlier. Applying one offset to the 1812 XDF can corrupt unrelated settings.

## Scope of the transfer

The XDF contains 1,403 entries in 52 groups, covering 24,078 unique bytes with 265 axis links. The 1,104 scalars, 137 curves, 66 grids, 66 breakpoint arrays and 30 other indexed or discrete objects were checked against this file. Of the 1,441 original entries, 38 were left out. Filtering the [comparison CSV](Crosswalk.csv) by `omitted` lists those entries. A blank location means unresolved.

**1,400 matched objects have identical raw values.** Of the remaining three, the voltage-based coil dwell curve differs at all 16 points, including **1750 vs 1425 counts at 14 V**. The oxygen activity test comparison at `4C9D2` uses 800 vs 850. The candidate diagnostic flags at `4C64C` differ at three byte positions. This comparison covers only the mapped objects. It cannot establish that the programs or the complete calibrations are interchangeable.

The generator compares unique multi-object byte spans at several shifts. Separately inspected operands cover a few changed entries and boundaries. It requires a corresponding instruction reference in the 1808 program, which may be a direct operand, an indexed read, a pointer, a lookup with matching stride or a locator with matching length. The linear instruction scan does not establish reachability. Table roles, engineering units and axis associations come from earlier research except where separately traced. Descriptions explicitly labelled **1812 reference only** retain the earlier software's addresses. Use the 1808 title and evidence fields for this file. The XML and browser were checked offline. TunerPro itself was not run.

## Verify the files

Both uploads have SHA-256 `ad68c91d457697eb28afed0b93ad3a13a827a35f4dae95cc48202dbfd5857aa6`. The package keeps one exact copy. The range sum is `0x7214` with inverse `0x8DEB`. The 64 KiB FF interval and the extra 16 KiB prefix must be preserved. No separate ECU EEPROM was supplied.

With Python 3.9 or later, from the extracted directory run

```sh
python verify.py
python verify.py "flash spare ecu" "flash spare ecu second read"
```

The second command takes the two source paths. It checks both against the spare's hash and counts differences. An exact match does not prove a complete physical read, factory history or recovery support. See [the read report](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/blob/main/bench/1808-0MZ-fgtech.md) and [the generator and checks](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research/tree/main/calibration/HW303_1808).
