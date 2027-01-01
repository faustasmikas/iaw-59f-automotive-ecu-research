# Rev limiter on the Fiat 59F.M3 HW303 1808-0MZ

**The limiter in both spare ECU images works in stages.** It changes the mixture calculation, adjusts the requested ignition angle and has a path that skips normal injector scheduling. No calibration switch for spark-only limiting was identified in these paths.

This study uses the [320 KiB FGTech read](../../bench/1808-0MZ-fgtech.md) for Fiat 55181132, software `18080MZ`. [Five exports from two spares](../../bench/spare2/README.md) agree. The original factory status of the software is unverified. The evidence below comes from code and offline tests. No running-engine or electrical output measurements were made. All five-digit hexadecimal numbers are **file offsets in this 320 KiB image**. Four-digit names denote runtime storage.

## What happens as RPM rises and falls

The speed routine at `33E22–33ED0` uses current RPM (`DC6E`), a state byte (`DC8B`) and a separate active flag (`DC8A`). It updates one state per invocation.

| Previous state | RPM test | Next state |
|---|---|---|
| 0, normal | At least 6,500 | 2 |
| 2, first intervention | At least 6,530 | 4 |
| 4, stronger intervention | Below 6,530 | 2 |
| 2 | Below 6,500 | 8, recovery |
| 8 | At least 6,500 | 2 |
| 8 | Below 6,450 | 0 |

Otherwise the prior state holds. On a gradual descent from state 2, the ECU enters recovery at 6,499, holds it at 6,450 and clears it at 6,449 RPM. The active flag is set when current speed is at least 6,500 or the resulting state is 8. A rapid speed drop can cross several thresholds in one sample. The recovery boundary alone cannot predict the first resumed injector pulse.

The [1808 explorer](../../calibration/HW303_1808/Explorer.html#4E27E) shows `4E27E` = 6,500, `4E280` = 6,530 and `4E282` = 50. The last is subtracted from **6,500** in state 8. The 6,600 value at `4E2EE` belongs to a separate overspeed diagnostic comparison at `34D0A–34D1A`, gated off by `4E2EC` = 0. The final RPM breakpoint at 6,600 also has a different purpose.

## Why 6,530 does not guarantee an immediate cut

The ECU computes a second speed value, `DC72`, using the filter at `33CB4–33CD6`. In the active branch at `1F9A8–1FA0E`, the zero bin width at `4C5E4` bypasses the six-entry table at `4C5D8`. The branch requests level 100 if **filtered RPM exceeds 6,530** or the elapsed counter reaches the 32-bit threshold at `4C5E6` (1,000 counts). The inactive path refreshes the timestamp at `1FA10–1FA18`. The timer is not restarted on every crossing of 6,530. Its time in seconds was not independently verified.

The following replay cases all enter with state 2 and current RPM 6,530, giving state 4 and an active flag. Only the supplied filter output and elapsed count differ.

| Filtered RPM | Elapsed counts | Request level | Injector decision with an eligible channel and event |
|---:|---:|---:|---|
| 6,529 | 998 | 0 | Continue normal logic |
| 6,530 | 998 | 0 | Continue normal logic |
| 6,531 | 0 | 100 | Skip normal scheduling |
| 6,530 | 1,000 | 100 | Skip normal scheduling |
| 6,529 | 1,002 | 100 | Skip normal scheduling |

At `1FA60–1FA86`, level 100 produces an increment of 256 in `D352` and sets `D360`. The event gate at `1F426–1F472` checks the active flag, enable and elapsed event count. When due, it passes channel `D340` to `365B4` and jumps to the function exit. This bypasses the usual pulse calculation at `1F626` and scheduling calls such as `1F712` to `35A06`. The replay also checks a repeated call in the same event tick and the next tick. Channel eligibility, other interventions and pulses already scheduled can affect the real outputs. The internal level of 100 cannot tell us the measured percentage of missing pulses.

## Fuel and ignition are separate decisions

* **Mixture.** The state selector at `42C54` changes the divisor used for fuel calculation. State 2 enters a blend at `42D20`. State 4 selects `4B602` = 1,300 at `42DE0`. That number is neither a measured lambda nor a pulse duration. The scheduling decision above can still suppress injection.
* **Spark.** The correction routine at `1DFA4` reads the speed state. Its targets include 100 and 50 raw counts at `4990A` and `4990C`. The routine returns `D218` at `1E2D0`. The caller at `1C786–1C792` adds it to the timing request. Other corrections and bounds follow. This is evidence for changing an angle. It does not establish a missing spark, the final angle or a coil shutdown.
* **Coils.** The event code at `1E7BC` and `1E880` indexes the pair table at `4F1FA` containing 0, 1, 1, 0. This agrees with the two wasted-spark coils. The traced limiter logic did not expose a selector that redirects injector suppression to these outputs.

A true spark-only limiter would need control over which coil events are scheduled while maintaining fuel delivery. The known XDF thresholds only change the RPM decisions. Setting an ignition cell to zero still requests an angle. Modifying DFCO changes overrun behavior. Neither selects spark cut.

On this ECU a change to the event scheduling code would likely be necessary unless another existing mode is established. Coil dwell must be handled correctly because interrupting an already charged coil can fire the plug. Continued injection during skipped sparks can send unburned fuel into the exhaust, causing afterfire, heat damage or fire even without a catalyst. Retaining an independent overspeed fuel safeguard is prudent.

## Reproduce the checks

Run `python3 -B analysis/limiter/check.py` from the repository root with standard Python 3. The [check script](check.py) requires the exact archived SHA-256. It replays the relevant instructions for 28 state transitions and the injector branches, with supplied RPM and counter inputs. It models five time and arithmetic helpers, checks selected spark and fuel instruction sequences, and stops before channel actions. It does not simulate the entire ECU, run the filtering loop or write any file. Physical confirmation would require simultaneous injector and coil measurements against crank position. A diagnostic RPM or pulse-width log cannot resolve individual missing events.
