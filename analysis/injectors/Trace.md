# From mixture request to injector pulse

[Practical guide and FIC 365 example](README.md) · [Interactive comparison](Explorer.html) · [Source](pulse.py) · [Regression tests](check.py)

The reference is [Fiat IAW 59F.M3 HW303 1812-0MZ](../../firmware/59F/304KiB/IAW59F_M3_HW303_1812-0MZ_71736339.bin), SHA-256 `7b8161b0187d2e5478d73c1e828f3677dce9b3cd03c3bd4e0851fe7d98b1f983`. Five-digit hexadecimal numbers are offsets in this particular 311,296-byte file. Four-digit names such as `D394` identify runtime storage. A matching software name or file size does not establish that the calibration is original.

## Where the pulse request comes from

The selected manifold pressure, RPM, intake temperature and coolant terms contribute to the [air calculation](../../docs/engine-control.md#from-the-sensors-to-a-cell). The mixture selector returns `E174` at `3D924–3D928`. It may read or skip the [base mixture grid](../46BA0.md). The call at `3D92C` then enters `3DE06`. For ordinary positive inputs, the arithmetic at `3DE50–3DEB6` is consistent with

```text
F = filtered pressure-change factor from the 476AC path, high scale removed
D = floor(E174 × 146 × F / 1000)
E0A6 = min(62500, floor(DBC6 × 31250 / D))         for D > 0
```

`DBC6` is an air-charge term. The literal 31,250 is the immediate operand at `3DE8E`. The 146 comes from `475FC`. The expression describes an intermediate request only. It does not show a 146 cc/min injector rating. A pressure change used at `476AC` is a different input from the pressure difference used by the pulse function. The learning call at `3DEF6` and trim `D968` loaded at `3DEFC` come later. Time-dependent and event-specific changes can intervene before the pulse builder.

A separate mode uses a coolant curve at `475C4` and a reference pressure factor at `475E4`, then doubles the result before the gated call at `3E92C`. One subsequent path uses `D30A:D30C` and the same pulse builder at `1B2C8`. This is a reason to check start behavior before independently changing the coolant curve. It does not establish that every priming or start event passes the multiplier.

## Pressure input

* The measured branch uses ADC gain 956 per 1,000 and offset 121 at `49798` and `4979A`, storing `DBAA` at `2F38C` and `2F39A`. The successful Mode 01 PID 0B branch at `1E656` loads `DBAA`. Its formatter at `1F61C` divides by ten to report whole kPa. This supports 0.1 kPa per count on that path.
* At `2F834` the code can copy `DBAA` to `DBB0`. At `3022A` it can copy `DBB0` to `DBAE`. Faults, filtering or other states can separate the two. The load calculation also uses `DBAE`.
* Startup can restore `DBAC` from `E72C` or load `4979C`, 1,010 counts. Update branches at `2F430–2F4A4` and `2F8D8–2F900` bound reference candidates using `497AE` and `497B0`, 600 and 1,036. A fallback at `2F4A6` reads `497BA`. At `2F3EC` the code compares `DC6A`, engine RPM, with `4979E`. These observations support a tracked air pressure reference. It is not guaranteed to equal ambient pressure.
* `1AF48–1AFA0` forms `D394`. In mode `DFFE = 1` the input to subtract is `DBB0`. For the other tested branch and `D316` between 0 and 720, the code uses a blend. The helper at `35500` uses signed multiplication and division toward zero.

```text
w = 1000 − floor(1000 × D316 / 720)
P = DBB0 + trunc((DBAE − DBB0) × w / 1000)    on the blend branch
D394 = max(0, DBAC − P)                        for the pressure inputs studied
```

When both signals agree, either branch gives the same answer. The locator at `1AFAC` uses the end of axis `483D6` and 11 intervals. The unsigned gain from `483EE` goes to `D34A` at `1AFBC`. The signed addition from `48426` goes to `D346` at `1AFCA`. At 1,000 reference counts and measured and selected pressure 300, the index input is 700. At 200 it becomes 800, but both inputs return the last pair, **511 and −87**.

| Reference minus selected MAP, kPa on the measured scale | 0 | 5 | 10 | 15 | 20 | 30 | 40 | 50 | 55 | 60 | 65 | 70 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pressure gain `483EE` | 501 | 491 | 481 | 471 | 464 | 467 | 477 | 492 | 495 | 506 | 511 | 511 |
| Pressure addition `48426` | 110 | 200 | 290 | 350 | 387 | 316 | 183 | −6 | −15 | −77 | −82 | −87 |

The pressure gain at the final point is **511/501 ≈ 1.020** times its first value. Ideal inverse-flow correction for an isolated 3.0 bar fixed regulator at 70 kPa vacuum would be **√(3.0/3.7) ≈ 0.900**. For 3.5 bar it would be **√(3.5/4.2) ≈ 0.913**. Pressure affects the signed term as well. Fitting the rail pressure from this gain curve alone would be unsound.

## Voltage and pulse builder

`2F194` loads `DBDC`. The call at `2F198` reaches `3B89A` and generates `DFD0` from the 16 points before `4A6C2`. A decivolt scale is supported by the voltage diagnostic and the older calibration. `1AFD4` uses `DFD0` twice. The return from the `485D2` lookup is stored in `D348`, and the return from `48406` in `D344`. The voltage reader is called at `3D8C2` and `1B2BA`.

The builder starts at `1AFF6`. Direct calls at `1B2C8`, `1B5FC` and `1B8BA` pass third argument zero. `1B934` passes one. For a positive, non-overflowing input request `X` the selected path is

```text
A = floor(X × (4 × D34A) / 1000)                1B012–1B022
if DD75 == 1: A = floor(A × [483D0] / 1000)    1B028–1B04C
B = floor(A × D348 / 1000)                     1B064–1B06E
C = floor(B × runtime_factor / 1000)           1B086–1B098
P = max(0, C + signed(D346))                   1B0A2–1B0C0
L = apply_state_limits(P)                      1B0C2–1B16A
return 0 if L == 0 else L + D344                1B16C–1B17E
```

The pointer setup at `3D560` and `365F0` supplies `AAA8` through `DE74`. At `1B08A` the pointer read uses offset `52`, reaching the word at `4AAFA`, which selects `D8FC`. Initialization at `26106` sets it to 1,000. Later stores include `2629E` and `262F2`. It cannot be assumed constant in a running engine.

| Selected inputs to the state logic | Observed behavior in this block |
|---|---|
| `DFFA = 0`, argument 0 | Uses the larger of P and the selected floor. `D2F8 = 1` chooses `483CC`, otherwise `483C8`. Both hold 600. |
| `DFFA = 0400` | Returns zero, including when voltage addition is nonzero. |
| `DFFA` equals `0200`, `0800`, `1000` or `2000` | Argument 0 requires P strictly above the 300 at `483CA`. The tested argument 1 branch clears the pulse. |
| `DFFA = 0`, argument 1 | Requires a positive value after the extra comparison against the signed term and P above the 400 at `483CE`. |

These are equality cases in this function. They do not identify the driving conditions that select a state. The result at `1B600` goes into `D33A:D33C` and can be copied to `D314` with saturation. Further logic, including a conditional fraction at `1B682` from `4A2D8`, and the output scheduler can affect the actual event. The model ends at the builder result.

## Portability and limits

The [local BIN check](Explorer.html#locate) examines only a selected 304 KiB layout or the specific 320 KiB placement with the same region shifted by `0x4000`. It checks the ID fields, lookup and interpolation helper signatures, RAM destinations, repeated multiply/divide target, limits and final voltage addition. It requires a unique match, distinct data spans and increasing axes. It reports file positions and raw data, never modifies them and never feeds them into the 1812 model.

| Reference checked | Voltage gain | Voltage add | Pressure gain | Signed add | Voltage axis | Ordinary floor |
|---|---|---|---|---|---|---|
| 59F M2, M3, M5, M7 HW303 1812 | 485D2 | 48406 | 483EE | 48426 | 4A6A2 | 483C8 |
| 59F M3 HW303 1808-0MZ, 320 KiB FGTech spare | 4C5B2 | 4C3E6 | 4C3CE | 4C406 | 4E680 | 4C3A8 |
| 59F M1 HW304 1808-06B | 485B2 | 483E6 | 483CE | 48406 | 4A680 | 483A8 |
| 5AF N8 HW306 19CC-W29 | 485D8 | 4840C | 483F4 | 4842C | 4A826 | 483CE |
| 5AF P3 HW303 19BA-W34 | 485D4 | 48408 | 483F0 | 48428 | 4A814 | 483CA |
| 5AF SP HW607 20B8-W6F | 485D6 | 4840A | 483F2 | 4842A | 4A8AC | 483CA |

All nine references have 16 unity voltage gains. Their pressure curves need not match. On M1 the helper used for the voltage curves includes sign extension and `48406` contains a signed pressure addition. Its `485D2` begins 100, 2,000. **M1 1808-06B cannot supply M3 1808-0MZ offsets.** A main-program match also cannot identify the original calibration in a file assembled from multiple sources.

The earlier Motorola M3 HW023 3804-ML4 contains the same six arrays as M3 1812, read as big-endian words. Its pressure axis, gain and addition are at `3A1CE`, `3A1E6` and `3A21E`. Voltage axis, gain and addition are at `3DFC6`, `3A3CA` and `3A1FE`. These data comparisons are separate from ST10 code matching.

The checks in [check.py](check.py) compare the reference file hashes with the [repository inventory](../../firmware/manifest.csv) for reproducibility. The signed and unsigned 1D interpolators and axis locator use a limited instruction interpreter. The pressure replay substitutes the arithmetic of `35430`, `35500` and `35804`. The pulse replay substitutes positive integer multiplication and division for `35A64`, restricting the product to the direct non-overflowing division range. Replay starts with supplied state. The early fuel path and later scheduler are contextual traces, outside that replay.

The scanner now checks the [actual spare 320 KiB file](../../calibration/HW303_1808/README.md#injector-sizing) alongside a synthetic 320 KiB placement of the 1812 reference. The spare has the same pulse arrays and different code addresses. Other file layouts still need independent checks. Failing to match means the specific pattern is absent or ambiguous. A successful match does not establish a correct checksum, a usable backup, a verified tune or authorization to flash a controller.
