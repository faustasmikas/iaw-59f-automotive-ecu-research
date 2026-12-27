# Deceleration fuel cut on the Punto 59F.M3 HW023

Applies to the stock 3804-ML4, SHA-256 `6a179092fa7844303f0c9ee012203fc7e147af6b4ffe667acb7f55e27a97af4b`. Addresses are hex file offsets or RAM (R). See XDF group 15 and the [boundary checks](HW023_DFCO.csv).

## Entry

The DFCO request runs from operating states 32 and 256. At 10650 and 10688 the throttle logic enters state 1 from ordinary part throttle below 12 and leaves above 16. The values at 3C7B2 and 3C7B0 are processed throttle counts, not percentages. The two thresholds prevent rapid switching.

At 06D74 the saved coolant coordinate selects the threshold at 3E296. Current coolant must be strictly warmer than this threshold. For saved coolant at -30, -20, -10 and 0 °C the respective limits are 70, 20, 15 and 10 °C. Higher saved breakpoints also give 10 °C. Intake temperature must exceed 0 °C (3E294). The inhibit counter R45684 must be clear. These tests are on entry.

At 07608 and 076EE the low-throttle path compares engine RPM with a reference plus 3E23A. The alternate low-load entry test requires unsigned calculated load below 3E1BA, which is zero in this binary. The reference pointer at offset 100 decimal in the table at 298B2 resolves to R454EA, the running idle target. Bit 9 of R4498E adds 50 RPM (3E388) to the reference used here and on exit.

## Cut and return

| Stage | Code | Effect |
|---|---|---|
| Entry request 1 | 06FF8 or 070C4 | Selects state 512. The 3E2A8 interval is 120 internal counts. Channel pulse reduction is handled at 04CE8. |
| Full cut | 07844, 071D6, 20904, 208AA | Request 3 selects state 1024. The pulse routine returns zero even with a nonzero incoming pulse and battery correction. |
| Normal return | 077E0–07808 | If the closed-throttle RPM hold condition fails, a second load and RPM check can still keep the cut active. Otherwise request 4 selects state 2048. |
| Faster fall | 077C8–07832 | If the signed speed difference stays at or below -55 long enough for the 50-count timer, another exit test uses the normal reference plus 3E306 plus 80 RPM. Request 5 selects state 4096 and starts a re-entry inhibit. |
| Rising demand | 07834–07842 | A rising-load or throttle-change flag can trigger request 6, selecting state 8192. |

The full-cut delay can end early when the channel logic sets R457BC. R45BC0 clear also shortens the sequence with these stock settings. The 120-count delay uses R45464, whereas the 50-count test uses R45460. They are different counters. Conversion to seconds is unresolved.

Reopening the throttle at 3,000 RPM released full cut in the test. At high RPM the alternate test can hold the cut if load is at most 20,000 raw and RPM is at least reference + 5,000 (3E1BC and 3E2AC). At 6,000 RPM a simulated load rise released it. A transition can still zero small pulses before normal injection resumes.

## Reading the results

3E23A and 3E306 are 9 × 5 offset tables. Coolant is the row and the stock speed-ratio coordinate selects the column. Class 0 is unmatched, classes 4 and 5 share column 4. A missing speed input can affect the class and idle reference. No direct minimum vehicle speed appears in the main DFCO entry test. Missing CAN can affect other systems.

The CSV uses a fixed 750 RPM reference with the extra 50 RPM inactive. It lists the first and last integer RPM satisfying the strict comparisons. The live target can change. In particular, a moving idle offset can raise it. These are isolated M68020 ROM tests using exact grid values for CPU32 table instructions. They cover the dispatcher, entry and exit comparisons, and the zero-pulse branch. No complete engine simulation, injector measurement or HW303 test was performed.
