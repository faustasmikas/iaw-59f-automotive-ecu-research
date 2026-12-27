# How to check the HW023 definitions

[Back to the findings](../Research.md)

## Inputs and test commands

Only use the raw 256 KiB binaries for comparisons. The tests reject other images by SHA-256. No ECU, driver, flasher or network connection is needed for the standard Python checks. Replace the example paths with the locations of the original extracted files. Run the commands from the extracted package directory.

| Image | Identifier at 0x38002 | SHA-256 |
|---|---|---|
| Fiat 59F.M3 HW023 | S3804ML4 | `6a179092fa7844303f0c9ee012203fc7e147af6b4ffe667acb7f55e27a97af4b` |
| Ducati ST4s 59M HW010 | S09DC011 | `a293828eba4827f050305b50c86c8756f6d4857b0024c713894c0a4960ebb291` |

```sh
python verify.py
python verify.py "Fiat.bin" --ducati "ducati_st4s_iaw59m.ori"
python load_model.py --rpm 3000 --map 500 --iat 20 --coolant 90 --ref 1010
python load_model.py --grid > my_load_grid.csv
```

The first command checks the XDFs against the released catalog and cell bytes. The second also checks the actual input bytes. Omit the Ducati option if only the Fiat file is available. The model accepts exact input breakpoints and a pressure reference expressed in tenths of a kPa. `--map 500` means 50 kPa. Use `--help` for the allowed lists. The supplied [Load_grid.csv](Load_grid.csv) was produced with the default inputs.

`python make_xdf.py` regenerates all three XDFs from [Parameters.csv](../Parameters.csv) and [Conversions.csv](Conversions.csv) using the Python standard library. Run it in a copy of the package since it replaces those definition files. It does not open a firmware file. Python 3.9 or later is recommended.

The optional experiments use Python with Unicorn 2.1.4 and an emulated M68020. They execute small, bounded portions of the original ROM. A CPU32-specific word table instruction at an **exact breakpoint** is supplied by the script as a direct read of the addressed word. The binary still computes its index, row stride and address. The lower byte of every substituted horizontal coordinate must be zero. Off-grid surface instructions are outside this experiment. No peripheral outputs are driven.

```sh
python emulate_load.py "Fiat.bin"
python emulate_checks.py "Fiat.bin"
python emulate_reference.py "Fiat.bin" "ducati_st4s_iaw59m.ori"
```

- [Load validation](../Load_validation.txt) covers all 12 × 24 × 16 × 16 = 73,728 combinations of selected pressure, RPM, intake air and coolant breakpoints at reference 1010. Another 864 vary temperature and reference in three sets. Each trial compares the load, packed main load coordinate, scaled load, rate and PID 04 byte with [load_model.py](../load_model.py).
- [State validation](../State_validation.txt) covers the four RPM axes, single-step limiter states, elapsed-count comparisons, fan hysteresis, speed ratio arithmetic, OBD trim encoding, spark and fuel data paths, voltage offsets, dwell scaling and scheduled duration. The paired-map test forces the direct spark branch and neutral fuel corrections in emulated RAM. The fixed scaled load in the denominator test deliberately isolates one operation. These synthetic states need not occur simultaneously in a running engine.
- [Reference validation](../Reference_validation.txt) uses the ST4s binary for its 20 throttle transfer points, 640 paired table intersections, temperature and voltage lookups and speed-flag boundaries. It does not provide any firmware evidence for 5AM or the two Monster variants.
- [Structural validation](../Validation.txt) and [viewer validation](../Viewer_validation.txt) cover separate checks. The browser test renders every definition in each display mode, exports a table, exercises alternate sensor axes and links, and compares the interactive calculator with the 288-row example. Native TunerPro behavior remains untested.

## Reading the evidence

Offsets and program counters in the CSV files are hexadecimal, even where shown without a prefix. Values and dimensions are decimal. To preserve leading zeros, import address, byte and PID fields as text. `F` denotes a flash location and `R` denotes a RAM address in the normalized disassembly. The main program A5 bases used for relative references are `40022` on Fiat and `44934` on the ST4s. Startup and secondary code can have other bases. Data words are big-endian.

1. Find the object in [Parameters.csv](../Parameters.csv). The last byte is inclusive. `trace_pcs` lists evidence for the role. `other_pcs` includes other accesses and call sites. `source` tracks earlier Fiat entries, new entries and the additional breakpoint definitions. It is not a confidence score.
2. Search [Fiat_sites.csv](Fiat_sites.csv) for the corresponding instruction and its original bytes. [Fiat_paths.csv](Fiat_paths.csv) and [Ducati_paths.csv](Ducati_paths.csv) show selected stretches of code. The byte checks confirm the recorded locations. Interpretation of an instruction's purpose still requires the surrounding data flow.
3. [Fiat_calls.csv](Fiat_calls.csv) records 346 resolved main-program helper calls. [Ducati_calls.csv](Ducati_calls.csv) records 88 calls identified in the ST4s scan. An indexed base can describe multiple records and a curve can be used by multiple calls. These counts are independent of XDF entry counts.
4. [Cells.csv](Cells.csv) records all 12,508 cells including scalar values and the extra axes. Rows and columns start at zero. `x_raw` and `y_raw` are stock labels. `stored_hex` is the actual big-endian representation. [Conversions.csv](Conversions.csv) includes identity rules where the stored value already has its displayed unit. Some scaling is local arithmetic. X/256 and X/16384 remain raw in the XDFs to avoid loss of display precision. The explorer and CSVs show those conversions.
5. [Fixed_operands.csv](Fixed_operands.csv) accounts for 1,186 fixed accesses by starting address. 1,114 are scalar starts, 14 fall within other objects, 7 lie in breakpoint arrays, 22 are structural or address references, 26 remain outside the parameter definitions and 3 lie beyond the calibration survey. Access width alone does not establish a safe edit. [Outside_XDF.csv](Outside_XDF.csv) lists every gap after removing linked definitions from `38000–3EF43`.

The survey covers the main code from `04064` through `2A051`. Some information may be encoded directly in instructions, packed into flags, selected indirectly, loaded from persistent memory or stored separately. No independent EEPROM read was supplied. The seven learned defaults are flash initialization data, with live lookup values held in RAM. The original LLM files and the forum are hypotheses. [Forum_checks.csv](Forum_checks.csv) tests the proposed addresses. None fit the untrimmed Fiat file. Subtracting the 48 KiB difference is also unreliable. For example, `497E2 − C000 = 3D7E2` lands on the idle feedback clamp. `44454 − C000 = 38454` lands inside an idle actuator axis.

## Locator and row geometry

At `0B984`, the locator uses a descending search with a predecrement at `0B996`. The pointer P is one word past the last breakpoint. With maximum index N, the start is `P − 2 × (N + 1)`. For example, `07A22–07A34` passes P = `3DF76` and N = 23. This selects `3DF46` through `3DF74`. The pointer happens to be the beginning of another vector.

The high byte of the result is the lower zero-based index. Its low byte is the fraction in 256ths, truncated towards the lower point. Values outside the axis clamp to its endpoints. At `0B9E2` and `0BA30`, the Y index multiplies the **byte stride**. For 12 word columns the stride is 24. The 59M main maps use 40. Functions `0B9C6` and `0B9D4` implement unsigned and signed word curves. Code and ROM checks establish storage, indexing and observed use. Exact rounding of every possible interpolated result has not been tested.

The five 5 × 6 grids at `3A872`, `3A940`, `3B204`, `3B240` and `3B27C` use direct bins. The bound vectors are `3C118` for RPM and `3C10E` for scaled load. The comparison at `14050` counts bounds strictly below the input, so equality remains in the lower bin. The signed interpretation of `3B204` is unresolved. The stock words are nonnegative. `3C876` appears once with IAT axis `3C816`. The same output words are read with coolant axis `3C856` and third ADC axis `3C836`.

## Pressure to load

The Fiat reads ADC register `FFF2B4`. Its normal path averages two readings, multiplies by 956/1000 and adds 121 at `10F44–10F7A`. PID 0B uses `R4516C`. The model uses selected `R45170` and a separate reference `R4516E`. A fixed reference of 1010 is one initialization path. Updated bounds are 600 and 1036.

The abbreviated calculation below uses stock constants. The slash pair denotes integer division on nonnegative operands. P and B are selected and reference pressure counts. A is the intake temperature in °C + 40. Square brackets here denote the lookup result for the specified input. The Python model uses stock breakpoints to avoid assumptions about off-grid rounding.

```text
d       = max(0, P - (B * 100 // 1060))
base    = d * 8897 // 1000
p_term  = base * [3C92A P,RPM] // 10000
gain    = [3CB6A P,RPM] * [3CDAA A] // 1000
step    = p_term * gain // 30000
air     = clamp(p_term - (A - 80) * step, 0, 65535)
load    = min(30000, air * [3CDCA P,coolant] // 10000)
scaled  = load * (45 * 310) // 10000
rate    = min(16000, scaled * 4 * RPM * 60 // 10000000)
percent = rate * 1013 * 100 // (B * 1712)
PID04   = min(255, percent * 255 // 100)
```

`10456–10496` updates temperature terms. `11062–11198` derives the load and rate. `079E8` creates the main and reduced coordinates at `R4560A` and `R4560C`. `26BA0–26BE0` derives PID 04. Since the ECU can update the inputs on different events, a transient observation need not match a steady input case.

The throttle channel at `FFF2B6` uses gain 1057/1000, two filters with coefficients 1000 and 700, then lower endpoint subtraction. Initial references of 210 and 700 give a span of 490 before learning. The conversion at `1E8FA–1E918` uses `255 × R45192 / (R45198 − R45196)` for the PID byte. `3DEFE` is the actual 16-point TPS axis. Its direct fixed-table users are `3D176`, `3E134` and `3E156`. [ST4s_throttle.csv](ST4s_throttle.csv) shows why the motorcycle degree scale does not carry over. See the [separate ST4s main axes](ST4s_main_axes.csv) for the next conversion stage.

## Fuel, ignition and scheduling

The main spark path at `23556–2356E` reads `38888` when `R451AC` is set, `R44F48` is clear and the alternate gate `38AD0` is zero. Another path at `2361A` uses it for a blend. The caller at `23342` and downstream corrections feed a timing domain linked to `R448BC`. PID 0E at `1E896` adds 640 and divides by 5 for a half-degree byte with a 64-degree offset. This supports 0.1° per stored count for the direct spark table. Multipliers in adjacent code need their own checks.

The fuel routine saves `R4560E` into `R456DA` at `0474C`. The normal `04AF8` lookup uses `R4560A` and that saved coordinate. A clear refresh flag at `04AE0` can reuse `R456E0`. Events 1 and 2 use fuel refresh threshold `3E0C8` = 4700 and event 3 uses `3E0CA` = 5700. Event 0 also requests an update. These thresholds control recomputation. A separate path handles the speed intervention.

After corrections and state selection, `04784` stores the working factor in `R457C8`. At `04C2E–04C74`, the positive-range denominator is the integer quotient of `146 × R457C8 × filtered_3EEF8` divided by 1000. The numerator is `R45188 × 31250`. The resulting quotient has a 62500 cap. Other branches can substitute values, trim the pulse or set it to zero. A 1000-count cell here has no proven equivalence to a measured mixture.

The normal period computation at `0EE82–0EEF2` converts a hardware period by 160/200. For nonzero ordinary periods T, RPM is the integer quotient of 15,000,000 divided by T. The time interpretation follows from three separate relationships.

1. The scheduler uses a 720° cycle. The phase helper at `0B586` subtracts `angle × scale × 256 / 600` from its reference and wraps in 30,720 units. The scale is 100 for injection and 10 for spark. This agrees with whole crank degrees and tenths respectively.
2. Above 26,213 interval counts, the long-pulse code at `216E6–21724` converts the excess into a phase increment of `excess × 180 / T`. Thus T internal counts cover 180°, which physically takes 30,000,000 µs divided by RPM. Comparison to the speed equation gives 2 µs per count. At 3,000 RPM, T = 5,000 and 500 excess counts add 18°, equivalent to 1 ms.
3. Injector and coil output calculations at `2142E` and `225A6` both multiply by 200/160 and cap the result at 32767. `20928–20934` skips the voltage addition when the incoming command is zero. The emulator checked the arithmetic. Physical pin edges and actual dwell were not measured.

The voltage coordinate `3DFC6` is located at `07A7E`. In the supply path, `FFF2B8`, a gain of 236/1000 and the P0560 reporting call help identify the signal. ST4s uses the same ADC input and a gain of 239/1000. Its voltage legend and the GuzziDiag X/10 conversion support tenths of a volt. The ST4s file also has a different speed calculation, 7,500,000 divided by its own period. Period constants must be verified per binary.

## State and sensor conventions

| Existing state | Next state after one speed update |
|---|---|
| 0 | 2 at or above 6500, otherwise 0 |
| 2 | 4 at or above 6530, 8 below 6500, otherwise 2 |
| 4 | 2 below 6530, otherwise 4 |
| 8 | 2 at or above 6500, 0 below 6450, otherwise 8 |

At `0F0C0` the request flag is active at or above 6500 or when the resulting state is 8. The stock `21D7A` path with that flag active compares **filtered** speed strictly above 6530 or an elapsed count at least 1000. The intervening filter matters. `0BB2A` uses a target shifted left eight bits and a weight limited to 1000. It adds the truncated product of the error and weight divided by 1000, snapping to target if that increment is zero. The related signed helper `0BB74` lacks the same weight cap. The system count at `R45460` advances by two at `0D1CA`. Another event counter at `R45464` is used by `0B572`. The command conversion of 2 µs/count does not apply to these timers.

The stock road speed path takes `R4513E` in tenths of a km/h, with `0F566` dividing by ten for `R45242`. The arithmetic at `0F676–0F69C` gives `((speed_raw × 16000 × 32) // 1000) × T // 1800000`. In a continuous approximation at 1000 RPM, km/h equals the ratio word times 3/128. `0FB24–0FB56` accepts the first reference whose absolute relative error in thousandths is strictly less than 250. Filtering, confirmation, state guards and learned data matter. Class 0 is possible. Channel order at `3D4BA` and coil pairing at `3E390` do not establish physical cylinder numbers.

PIDs 06 and 07 and the second bytes of 14 and 15 use the trim helper at `1F8C8`. With each stock reporting pair of 30000 and 50000, the **in-range** byte is `min(255, (50000 − raw) × 256 // 20000)`. Raw 40000 gives 128, and 45000 gives 64. Outside the expected range, unsigned word subtraction can wrap before saturation. The diagnostic codes at `3A49A` and `3A538` agree for all 48 positions. Report selection can remap an index, especially the fuel-trim codes, so these rows describe the stored arrays.

## Stock image integrity

`25A24` and `25A28` clear the scan pointer and accumulator. At `2683A–26850` the ECU adds 64 bytes per pass. After the pointer exceeds `3FFFF`, it compares the low 16 bits with the word at `3FFB8` and reports through diagnostic index 39, P0605. On this file, the sum of **all** 262,144 bytes modulo 65536 is `444C`, equal to that word. This is a read-only consistency check for the stock file. It establishes neither a correction method nor compatibility with a writing tool.
