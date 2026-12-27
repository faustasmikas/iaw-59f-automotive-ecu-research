# Compact editorial notes. Specific native checks are distinguished from transferred meanings.
def compact(s):return {int(l.split(' ',1)[0],16):l.split(' ',1)[1] for l in s.strip().split('\n') if l.strip()}
reviewed=compact("""
4402A Class selector for fuel learning. The code rounds MAP and speed to the nearest breakpoint indices before choosing this byte. Class records have a 12-byte stride.
45D12 First temperature blend bank. The code adds 16 bytes times the bank number before interpolating on update count.
45D22 Second bank for temperature blending. The same call and update count coordinate serve all three banks.
45D32 Third bank for temperature blending. The 16-byte stride represents eight unsigned words per bank.
461D2 An integer speed band selects this limit. Only the integer part of the coordinate at DFCA is used.
483D2 Word loaded into R12 at 0x1B352 before a pulse scheduling call. The adjacent word is excluded because this read is 16 bits.
4866B Diagnostic reporting variant. In one path entries 40 and 41 can obtain a different code. The byte has additional readers.
4A288 Weights the crank period sample when updating the filtered period. The running filter state occupies two RAM words.
4A28A Weights the current engine speed in the smoothing calculation. The reference stores 200 counts.
4A28C Filter coefficient for the signed change in engine speed. The code loads it before the state update.
4A28E Multiplier applied to the speed change signal before the second variation result is stored.
4A290 The crank interval check takes its short-period branch when the interval is below this value. Units are timer counts.
4A292 The crank interval check takes its long-period branch above this count. This comparison uses period counts rather than RPM.
4A294 The startup test increments this byte by one before comparing it to the event counter.
4A296 Speed margin loaded at initialization. The ECU uses it in comparisons of the filtered speed and reference terms.
4A2A6 Clears the low-speed output state below this RPM. The previous state is retained between the two low-speed boundaries.
4A2A8 Asserts the low-speed output state above this RPM. The separate release boundary is at 0x4A2A6.
4A312 Reloads the persistence counter when the speed diagnostic has returned below its upper condition.
4A35E Upper bound for an elapsed-count comparison during the startup input sampling loop. The electrical input pin remains unidentified.
4A362 Interval used together with the count at 0x4A366 by the input sampling logic.
4A366 Count supplied alongside the sample interval. The associated input function is provisional.
4A37E The routine compares road speed with this word. Below it a second test on filtered RPM can select a separate intervention value.
4A380 Elapsed count for a state change in the discrete input routine. The electrical input pin remains unverified.
4A384 Second timed comparison in the discrete input routine. This duration is read as two adjacent words.
4A388 Elapsed-time test before the input update. Connector and port mappings require an independent check.
4A38C Time the steering input condition must persist before an update on the discrete input path.
4A390 Time comparison in the steering monitor routine following the branch controlled by 0x4A3A3.
4A394 Change qualification interval applied on the branch enabled by 0x4A398.
4A398 Selects the input branch that uses the delay at 0x4A394. A specific ECU pin has not been established.
4A399 Tests this byte before the path that checks the second input condition and uses 0x4A39E.
4A39E Interval used in the conditional input test associated with 0x4A399.
4A3A3 Selects the monitor branch associated with event 31, whose base diagnostic code is P0550. Other conditions also apply.
4A3A4 The cam monitor reads this option after the general cam input configuration at 0x4A79A.
4A3A6 The routine tests both words of this elapsed-time limit before accepting a combined input change.
4A3AA Selects a timed input state machine. An electrical input function has not been established.
4A3AB Applies a polarity change to the discrete input before comparison. The received-data branch has separate handling.
4A3AE Added to and subtracted from the level midpoint at 0x4A3B2 to form two switching thresholds.
4A3B2 Centre of the fuel level switching band. The two thresholds in the M3 reference are 160 and 200 internal units.
4A3B4 Interval used to qualify the fuel switch condition before updating the stored level.
4A3B6 Initial observation interval for the fuel switch. The logic also checks the change count at 0x4A3BA.
4A3BA Number of changes used in the fuel input startup decision. The associated base event is P0460.
4A46C Channel 0. The ECU multiplies the channel index by 32 bytes before looking up a signed limit by RPM.
4A48C Channel 1 in the four-bank knock correction limit array. All channels use the same RPM axis.
4A4AC Channel 2 in the four-bank knock correction limit array. All channels use the same RPM axis.
4A4CC Channel 3 in the four-bank knock correction limit array. All channels use the same RPM axis.
4A52E Window around each matching RPM point at 0x4A51C. The code tests both sides of the point using the same index.
4A536 Window around each matching load point at 0x4A516. The same index selects the point and its width.
4A79A Affects the cam plausibility path. Event 10 normally maps to P0340. One branch substitutes P1340 when this option is zero.
4A79E Upper speed for an event-dependent refresh condition. A second event path uses 0x4A7A0.
4A7A6 One of the shared speed comparisons used to set update flags in the event routine.
4A7A8 The routine compares speed twice with this threshold while updating the auxiliary refresh flags.
4A894 The second request timer requires calculated load below this unsigned threshold. The M3 value of zero prevents that comparison from passing.
4A898 Interpolated on the 16-point speed coordinate at 0x4A652. The elapsed test sets a flag used before the first entry offset is added.
4A8B8 Elapsed count required on the low-load branch before setting the second request flag. The load test comes first.
4A96E Intake temperature must exceed this boundary in the low-throttle request path. The reference stores 40 counts.
4A970 A saved coolant reading selects the lower boundary for current coolant temperature. The result feeds the low-throttle entry check.
4A982 The state 512 branch stores this delay when request 1 is active. The timer unit is unresolved.
4A984 The state 512 branch stores this delay when request 2 is active. Request 1 uses the adjacent word.
4A986 Second speed offset surface used by the low-throttle transition function. Its result is saved separately from 0x4A9E0.
4A9E0 Speed offset interpolated on operating state and coolant temperature for the transition path.
4AA42 Added to the speed reference for a transition comparison before an optional fixed speed replaces the sum.
4AA44 Alternative speed boundary substituted for the reference plus 0x4AA42 on a conditional path.
4AA62 Additional speed term applied to the reference on a conditional branch before testing the entry offsets.
""")
transferred=compact("""
44C60 Early running interval in which the coolant and intake temperature ceilings may apply.
44DD6 Coolant boundary used to select a channel-specific ignition dispatch path during early modes.
44DD8 Threshold for choosing between the two pairs of ignition windows based on speed difference.
458AC Elapsed count limit for the startup spark branch. Temperature conditions must also pass.
458BC Duration used to blend the starting angle with the running timing request.
458F6 The optional input can inhibit startup timing when the associated condition is active.
458FC Step toward zero when the received request clears in an eligible operating state.
45900 Offset selected during relay state 4. A separate condition qualifies its use.
45904 Reload value for the countdown that paces the signed correction step.
45906 Reload value for the countdown used on rising correction branches.
45910 Signed addition to requested spark timing when the caller and the external condition both permit it.
4595A Scales the pre-blend timing reduction before the ceiling at 0x4595C is applied.
4595E Scales the post-blend reduction on the eligible proportional branches.
45962 In mode 3 a fixed value replaces the calculated post-blend reduction.
459EC Upper input threshold for a conditional timing branch. The comparison uses an unsigned value.
45A5E Upper signed bound on the optional timing correction in state 32.
475FC Scales a term in the denominator of the load-to-pulse calculation together with the filtered pressure change result.
4768A Conditional multiplier for the fuel divisor. The earlier calculation used 1000 counts as unity.
476CE Fixed replacement for the combined fuel divisor in mode 8.
4A2D4 A cam diagnostic sequence checks this byte. Physical event numbers differ between processor versions.
4A5C2 Waiting interval for the pulse transition branch in state 2 or after state 16.
4A5C6 Alternate elapsed-time limit on the state 8 branch after selected prior states.
4A870 Initial value for the positive variation filter. The running accumulator uses extra fractional bits.
4A874 The positive variation transition is complete when the filtered result falls to this boundary or below.
4A87A The negative variation test negates this value before comparison against the signed filtered change.
4AA3A Signed speed-change boundary. Exceeding it restarts the transition timer on the applicable path.
4AA3C Duration selected on entry into state 2048.
4AA3E Duration selected when request 6 dispatches state 8192.
4AA40 Duration selected when request 5 dispatches state 4096.
4AA54 Duration selected when state 2048 switches to state 4096.
4AA56 Duration selected for the transition from state 2048 to state 8192.
4AA5E Entry requires the speed reference plus this offset to exceed engine speed. There is also a road speed window.
4AA60 The rolling condition compares RPM with the speed reference plus this offset to decide whether to remain active.
""")
reviewed.update(compact("""
44CE2 Coolant selects a signed addition in the ignition path. The curve output is stored at D26C.
457E4 Speed is interpolated across ten points. The second input is an integer class shifted by eight bits. D28C is capped at five.
45DE6 Supplies an update count on two feedback branches. Both store the result at D932 before starting a new sequence.
45F6E Unsigned feedback adjustment surface indexed by calculated load and speed. The caller saves the result for further arithmetic.
470B4 First unsigned surface in pair A. This call uses the selected manifold pressure coordinate and the 16-point speed coordinate.
471B4 First unsigned surface in pair B. Both pairs use the same pressure and engine speed axes.
472B4 Second surface in pair A. The code looks this up alongside 0x470B4 at the same operating point.
473B4 Second surface in pair B. The code looks this up alongside 0x471B4 at the same operating point.
48656 Subtracted from the running pulse accumulator when enough has accumulated. Otherwise the routine clears the accumulator.
4865C One path adds the requested pulse to the 32-bit accumulator. The other path clears it.
497E2 Load multiplier on the pressure and RPM axes. The code multiplies a pressure-derived term by this cell and divides by 10000. Temperature terms are applied later.
49A22 Lookup on the pressure and speed axes. The result is combined with the intake temperature curve before the load is corrected relative to a temperature pivot.
49C82 Load multiplier on pressure and coolant temperature. The result at DC2E is used with a divisor of 10000 before the 30000 load ceiling.
49E2E Pressure model on corrected throttle and RPM. The X input includes the correction from 0x4A02E. The physical unit of the output is unverified.
4A02E Throttle and actuator position select a correction. The program adds it to the throttle input before calculating the coordinate used at 0x49E2E.
4A612 Second calculated load coordinate. The eight points use the same load input as the 12-point coordinate at 0x4A5FA.
4A6C2 Manifold pressure input coordinate for the load model. Its 12 breakpoints are separate from the calculated load coordinate at 0x4A5FA.
4A795 Input processing and heater routines for the front oxygen channel test this configuration byte.
4A796 Input processing, heater checks and monitoring for the second oxygen channel test this configuration byte.
"""))
transferred.update(compact("""
44D04 Limits the downward step of the accumulated timing request.
44D36 Step added to the timing request while preparing the state 512 transition on the first branch.
44D66 Alternative rate limit used when the transition branch flag is clear.
44DC6 Caps the upward step of the timing accumulator on the first conditional branch.
44DC8 Caps the upward step when the first branch condition is clear and the second applies.
44E1A Lower signed offset used by the second pair of ignition windows.
44E92 Coolant determines the threshold for entering the conditional ignition path.
451B2 Initial hold count on the two paths that use the signed timing table at 0x456AA.
4534A Signed timing term scaled by the 32-bit class factor from 0x45332, using 1000 as unity.
4558A Signed timing term for state 4. Each speed ratio class selects a separate row.
457CA Selects the additional timing component that uses 0x457E4 and the adjacent hold and fade counts.
457CC Initial hold count before the additional timing component begins to fade.
457CE Initial fade count. The earlier strategy also uses this value as a divisor.
4585C Throttle below this speed-dependent threshold clears the transition observation counter.
45884 Initializes the observation countdown for several timing transition paths.
458AA Weights the bounded timing correction during auxiliary relay state 8.
45908 Upper endpoint of the correction based on RPM relative to a running reference.
45A64 Time comparison while road speed remains in the selected timing window.
45A6E Minimum magnitude of the speed change signal for the state 128 speed-window test.
45A86 Alternative lower offset used on a conditional branch of the speed-difference calculation.
46F62 Supplies the starting factor or lower bound for the blended fuel correction.
47026 A saved coolant reading selects the threshold for the initial mode 2 comparison.
47068 Intake temperature selects a fuel divisor correction. Applied before the final pulse calculation.
474F4 Scales the relative pulse subtraction before the first optional gain is formed.
474F6 Second coefficient applied to the relative pulse subtraction on the pair B branch.
474FA Caps the first processed term before it is subtracted from the reference value.
47574 The earlier strategy adds one and copies the result to four counters on the shared branch.
47584 Speed-dependent count used for the indexed channel on the alternate branch.
47604 The distance below 1000 determines the downward step in the stored factor.
47606 Sets the interval between upward updates to the stored factor.
47608 Sets the interval between downward updates to the stored factor.
4760A Selects two gains based on the relative amount subtracted from the pulse.
47614 Smooths the signed pressure correction before the positive-value test.
47618 Coolant determines the elapsed count required before this calculation proceeds.
47638 Threshold used by the conditional pulse adjustment when the scaled result exceeds the curve.
483CC Minimum applied by the alternate pulse bound path.
483D0 Multiplies the pulse by this value divided by 1000 when the associated mode is active.
4843E Angle term supplied to the auxiliary pulse window and scheduling calculation.
485F6 Filtered engine speed must exceed this value for one of the low-throttle intervention branches.
4860A The earlier strategy doubles and scales this input before comparing it with a pulse-dependent product.
48658 Caps changes in the requested injection phase between consecutive calculations.
486CC Both heater calculations use the ratio of this reference to supply voltage twice before limiting the output.
487F2 Initial rear heater command before voltage correction and the next state transition.
48898 Elapsed-time threshold used for heater feedback checks in state 5.
4966C Normalizes the throttle contribution to the blend before its upper limit is applied.
4966E Throttle-dependent switching threshold for the associated high-input condition.
4975E Subtracted from a selected coolant sample to form the estimated temperature.
49762 Upper bound on the slowly changing coolant estimate.
49770 The coolant adjustment waits for this elapsed count.
49782 Supply voltage filter weight when the associated condition is set.
49784 Alternative supply voltage filter weight when the condition is clear.
49794 The sensor and model pressure values are compared against this maximum permitted difference.
497AA Weights the speed and load contribution used to calculate the diagnostic load signal.
497AC Subtracted from the high-load threshold at 0x49E02 on release.
497AE Lower bound on the updated reference pressure.
497B2 Minimum elapsed count before collecting pressure samples in state 2.
4A236 Lower limit applied to the calculated substitute pressure.
4A238 Used above and below the pressure reference during a transition.
4A25C A pressure reading below this boundary starts a time comparison.
4A25E Time limit used in the additional low manifold pressure check.
4A264 Elapsed threshold before the next pressure transition.
4A27C Default mode for the pressure update. Other logic can override it.
4A284 Selects whether a stored reference is used during pressure initialization.
4A285 Permits a pressure correction based on the model output and a separate adjustment term.
4A3BE The delayed high-coolant condition can be set above this temperature.
"""))
reviewed.update(compact("""
440D8 Coolant coordinate used with the learned RAM table at E310. Its flash starting values are documented separately from the running table.
46900 The idle voltage calculation uses the band selected from saved speed to choose between two groups of settings. This coordinate does not feed a conventional grid.
4A7AC Filtered speed is passed at 0x307D2. The locator stores the result at DFE8. A fixed interpolation table using this coordinate has not been established.
"""))
reviewed.update(compact("""
4411C Absolute input boundary. The first qualifying event requests monitor number 107 and increments its event count.
4411E The event ratio uses 10000 times the event count divided by the sample count. A second routine also reads this word when limiting learned corrections.
44120 Minimum count for the delayed reporting path. The earlier threshold at 0x44121 gates the ratio calculation.
44121 Minimum number of samples before the routine computes the event ratio. M3 stores one here.
44123 Step used to move positive or negative rear feedback correction cells toward zero when their absolute value exceeds 0x4411E.
46308 First word of the rear feedback operating window. The M3 record contains 270 and 920 for the pressure limits and 1200 and 4000 for speed.
"""))
transferred.update(compact("""
440B2 Tolerance for the magnitude of the difference between two fuel factors before allowing an update.
440B4 Propagation weight for a nearby cell when neither coordinate is two positions away from the source.
440EA The learning attempt can expire after this count if too few switching events have occurred.
44104 Increment added to the event counter for the first observation window.
44106 Symmetric bound on the signed learned correction after the bounded trim deviation has been added.
4410E Event count increment applied at the start of the second observation window.
44112 Scaled time threshold used to determine whether the rear trim observation is valid.
45AD0 Gain applied to negative deviation on the regular transition path.
45AD2 Alternative gain applied to a negative deviation when the secondary condition is active.
45AD4 Magnitude of the signed step that updates the learned transition term.
45AD6 Scales load rate before applying the upstream oxygen voltage term.
45B56 Added to the current count to establish the deadline for the relay condition.
45B60 A positive throttle change above this value starts the separate speed and throttle check.
45B62 The relay request path requires engine speed above this threshold.
45C14 Boundary used to set the relay inhibit condition.
45C1C Boundary for the temperature condition that qualifies relay operation.
45C38 Elapsed-count threshold for the timed relay state.
45C3C Road speed above this value prevents the request in the applicable state.
45C40 Hold interval for a persistent first fan request outside the initial modes.
45C4E First fan coolant boundary on the alternative operating-state branch.
45C54 Second fan coolant boundary on the alternative operating-state branch.
45C60 Reload interval for the periodic check of temperature change and supply voltage.
45C84 The weighted temperature and update count select a value for the temperature blend calculation.
45D04 Increment added on entry to the blend update state under the selected feedback conditions.
45D08 One-time increment applied when the feedback condition changes and the pending flag was set.
45D46 Supply voltage must exceed this limit for the temperature adaptation condition to pass.
45D54 Exclusive upper bound on the temperature update count.
45D56 Selects the counter-based temperature update path.
45D57 Reload count before the next adjustment of the temperature factor.
45D7C Coolant sets the minimum count before the routine tests the sensor level.
45DA0 Initial counter value on entering the first low-signal observation state.
45DA8 Upper bound on adjustment of the upstream oxygen switching reference.
45DDE Countdown reloaded when the conditions for feedback are no longer met.
46076 Maximum permitted value of the filtered feedback multiplier.
4607A Delay before subtracting the computed switching correction from the running term.
4617D Permits an additional entry path based on transition count under selected operating conditions.
46188 Time test on re-entry to feedback before restoring the wider correction window.
4618C The observation count must reach this value before the high and low switching tests run.
461F2 Upper bound on the feedback correction counter.
461FE Time before returning from the high-load oxygen feedback condition after the load flag clears.
46208 Initial countdown for the rear feedback branch entered under high load.
46210 Selects an intermediate point between the two learned rear sensor reference endpoints.
46214 Stops downward changes in the learned rear oxygen reference at the lower limit.
46216 Stops upward changes in the learned rear oxygen reference at the upper limit.
462FE Smooths the bounded downstream trim before it contributes to feedback.
46303 On the outer response branch this setting affects whether the current error is cleared or retained.
46304 Controls whether the inner response branch clears the current difference.
46305 Counter step on a conditional rear feedback waiting path.
483C4 Delay before clearing the output condition once both requests end in the applicable state.
4889E Minimum elapsed count for considering a partially completed monitor window.
488A0 Change in upstream event count required for the second-stage transition.
488A2 Required difference in rear sensor event count before starting the second stage.
48972 Filter coefficient applied to the model surface at 0x488EA.
48974 Filter coefficient paired with the alternate target at 0x4896E.
489B9 Class-dependent qualification byte for the catalyst monitor. The labels are internal speed ratio classes.
489C4 Minimum count before computing the event fraction for the catalyst monitor.
489C6 Second minimum observation count before reporting the catalyst monitor result.
489CA The estimate must exceed this word before the next group of test conditions is examined.
489F0 Selects the time input used in the monitor rate calculation.
48A3A Lookup result used with a saved timestamp to test elapsed time.
48A4C Reaching this boundary in the qualifying state resets two counters and restarts the sequence.
48A4E Coolant selects a counter limit used before the next misfire monitor branch.
48D70 Lower speed condition applied to a stored sample after the first comparison.
48E8A Counter reload for the misfire observation delay.
48E8E Counter reloaded when a positive throttle change exceeds the boundary at 0x48E8C.
48E90 Counter reloaded when a negative throttle change exceeds the magnitude set at 0x48E8C.
48E9A Signed percentage applied to the first corrected comparison term to form its upper bound.
48F0E Saved speed below this threshold can qualify the first corrected comparison.
48F10 The second comparison is available only above this saved speed.
48F13 Controls whether an extra condition must be active before accepting a misfire sample.
48F14 Speed boundary below which the conditional countdown can restart.
48F16 Countdown reload when the signed comparison and speed test both pass.
48F18 The negative of this lookup result contributes to the corrected comparison for each channel.
4909A Multiplies the shared count to obtain a second reporting threshold per channel.
4909C Scales the event count for comparison with the accumulated misfire result.
49112 Minimum elapsed count before advancing after the optional road speed check.
49182 Second load and coolant surface used to bound the corrected comparison term.
492EC Minimum duration for evaluating a window that lost stability. The earlier comparison scales the setting by 100.
492EE Maximum duration of a stable window. The earlier comparison scales the setting by 100.
492FB Qualifies an event when the signed result falls outside the limits selected at 0x49274 and 0x492B0.
492FC Selects application of the signal bounds at 0x492F6 and 0x492F8.
49302 Maximum absolute change allowed on the stable-condition branch.
49304 Selects the counter used by the front sensor monitor.
49386 Conditional boundary for the extra channel-specific knock limit.
493FE Seeds all four channel values and their associated higher precision filter states.
4A44A Alternate signed correction selected instead of the usual per-channel calculation.
4A52C The magnitude of filtered speed change must be below this limit before testing the learning windows.
4A54F Selects whether the current channel correction contributes to the final sum.
4A550 Controls whether the learned channel bank is included before applying the signed speed floor.
4A5A0 Minimum reading used in the comparison of two knock channels before the diagnostic report.
4A5A6 Calculated load boundary used with engine speed to qualify the signal sum test.
4A5AB Selects the conditional P1325 report following the knock channel signal checks.
"""))
reviewed.update(compact("""
4630A The upper pressure limit is the second word of the rear feedback record. A selected manifold pressure above the limit fails the check.
4630C The first speed test reads the third word of the feedback record. RPM must reach this lower boundary.
4630E The second speed test reads the fourth word of the feedback record. RPM above this boundary fails the check.
468F0 Compares a saved temperature with the threshold before loading one of the feedback limit pairs. A separate state also selects the first pair.
468F2 Upper word of the first idle feedback clamp pair. The routine loads it with the lower limit at 0x468F6.
468F6 Lower word of the first idle feedback clamp pair selected in the temperature and state test.
46A42 Multiplies the extra idle term before applying the upper limit. Selector 3 uses a separate fixed addition.
46A44 Upper limit for the product from 0x46A42 before the addition is included in the running command.
46A48 Fixed increment used when the selector equals 3. Other nonzero selector values use the gain and upper limit.
46B98 Normal pair at 0x46B98. The command limit uses the first word of the record selected by the pointer at DF9C.
46B9A Second word of the normal pair. Caps the normal idle speed request.
46B9C Override pair at 0x46B9C. The pointer change at 0x3ABEE selects this command ceiling.
46B9E Second word of the override pair. Caps the override idle speed request.
48048 This byte gates a magnitude calculation at 0x182E8. The effect on diagnostic reporting was not established in HW303.
4804C Idle actuator request selects a coordinate with 16 breakpoints. The physical unit remains unresolved.
"""))
transferred.update(compact("""
465BE Initial idle speed addition selected by coolant before it decays.
46666 Weights the coolant-dependent decay step by the speed excess. The earlier calculation used 1000 as unity.
4667E Amount subtracted from the initial idle addition on each qualifying update. The result stops at zero.
4669E Initial pressure reference term for the idle controller.
466B0 Scales multiple additions from the reference and compensation paths, including a stored idle offset.
466E2 Upper bound for the filtered throttle-dependent term on the normal transition path.
468CC Added to the actuator request while the relevant auxiliary condition is active.
468E8 Minimum elapsed count for an idle command change when the saved speed is below target.
468EA Subtracted from the base command to form the signed tracking target.
468EC Maximum single increase toward the offset target.
46916 Alternate step selected for nonzero speed coordinates with an even band index.
46918 Decrement applied on the second release branch.
4691C Upper count used with a second accumulator condition to end the voltage correction phase.
46980 Base addition to the idle speed request under the auxiliary relay condition.
46984 Threshold used to select the upper auxiliary correction branch.
4698A Minimum interval between signed corrections to the idle pressure term.
4698E Size of an upward or downward correction to the pressure offset.
46990 Addition to the pressure reference when the auxiliary condition is active.
46992 Signed lower boundary that must be exceeded before the pressure control calculation.
46994 The absolute speed error must be below this value before updating the pressure correction counter.
4699A Maximum absolute speed error for the idle learning interval test.
469A2 Upper bound on the adaptive contribution with stationary limits selected.
469A4 Lower signed bound on one adaptive term when the vehicle is stationary.
469A6 Lower signed bound on the second adaptive term when the vehicle is stationary.
469B0 Fixed command used by the override branch after the previous controller value is saved.
469B2 Lower limit on the combined command before subtracting the duty-dependent term.
469B8 Signed addition to idle air demand on a discrete input condition. The associated connector pin is unknown.
469BC Conditional increment for a received input when the communication path is active.
469C2 Signed idle speed addition selected by operating state and coolant before comparison with other offsets.
46A2A Elapsed count for returning the cooling-related contribution to its initial state.
46A2E Upward correction step on the first auxiliary input branch.
46A38 Elapsed count for the steering-related state transition.
46A3E Downward step applied to the extra RPM term in the second selector state.
46A46 Fixed speed addition used by selector 3.
46A4A Added to the working speed reference when the corresponding condition is active.
46A4C Selects which point in the calculation updates the idle reference.
46A51 Controls a status override on the selected idle path.
46A52 Filter weight for the scaled pressure request once the initial addition has returned to zero.
46A7C Final signed feedback gain before limiting. The earlier fixed-point denominator is 16384.
46A7E Signed boundary used in the test on filtered speed change.
46A80 Weights the stored adaptive contribution by speed above reference before combining it with feedback.
46AA0 Upper bound for idle term A with moving limits selected.
46AA2 Lower signed bound for idle term A with moving limits selected.
46AA4 Upper bound for idle term B with moving limits selected.
46AA6 Lower signed bound for idle term B with moving limits selected.
46AA8 Amount removed from a positive value of term B on decay. The result stops at zero.
46AAA Amount removed from a positive value of term A on decay. The result stops at zero.
46ACC Alternative pressure filter while the initial idle speed addition remains active.
46AD0 Maximum decrease of the signed addition before it is included in the command.
46AD2 Maximum increase while tracking the additional idle speed term.
46B30 Gain applied to the positive portion of the rolling idle correction.
46B34 Weights the previous filtered error together with the saved engine speed.
46B38 Coefficient applied to the signed current error in the second filter calculation.
46B3A Absolute speed change must stay below this threshold for the idle ramp to progress.
46B3C Maximum change in the controller term relative to its saved value before the ramp.
46B3E Stability limit for the change in the second saved controller term.
46B44 Divisor used when converting accumulated time into the ramp contribution.
46B4A Used in limiting the speed addition and as a lower bound for the working reference.
46B4E Maximum number of qualifying samples before the status changes.
46B54 Amount subtracted from the previous transition boundary on the return test.
46B56 Addition to the reference when the temperature correction condition is active.
46B5C Increment applied to the first rolling idle accumulator on a qualifying update.
46B5E Amount removed from the first accumulator on release. The result stops at zero.
46B60 Maximum value of the first rolling idle accumulator after incrementing.
46B64 Decrement for the second rolling idle accumulator on release.
46B66 Upper bound on the second rolling idle accumulator.
46B7A Road speed selects a pressure difference threshold used in the rolling idle counter logic.
46B94 Selection for the rolling idle branch. The earlier strategy clears related counters in the zero mode.
48000 Minimum coolant temperature before throttle, speed variation and event count can qualify the actuator check.
48004 Maximum permitted absolute speed change before the high speed test.
48006 Minimum engine speed for qualifying the timed actuator condition.
48008 Count tested after an entry into the designated actuator state.
4800E Elapsed time before the controller accepts the selected actuator mode.
48012 Time input for a position branch that can store the current target.
48016 Coolant boundary tested before evaluating a ratio of actuator terms.
48022 Upper bound applied to the position result before it is saved.
48026 Voltage boundary for entering the low-supply condition in the selected actuator states.
4802C Drive interval loaded after a qualifying change of actuator state.
4802E Upper position boundary for the repeated second-direction check.
4803A Time interval before recalculating the absolute speed error for the position check.
4803E Minimum elapsed count before updating the learned position.
48044 Interval for the intermediate actuator state group.
48046 Interval for the alternative actuator state group.
480EC Base position result. A learned offset and tracked position are subtracted before filtering.
4836C Upper threshold on the filtered actuator position error, selected by absolute RPM error.
"""))
reviewed.update(compact("""
4A2C0 Initialization loop loads this value into seven state words beside the speed ratio references. The M3 reference stores 9.
4A2CA Used as the loop bound when matching ratio references. M3 uses the first five entries of a seven-word array.
4A2DA Twelve unsigned weights multiply successive samples. The products are accumulated into a two-word result.
4A30C Both speed source branches compare their result with this threshold. A value at or above the threshold can assert the movement flag.
4A31E Initialization copies seven words into the RAM array at E736. The reference count at 0x4A2CA is five. The last two storage slots contain zero.
4A32C The magnitude of the difference from a reference is multiplied by 1000 and divided by that reference. A value below this setting qualifies for the match.
4A5D4 Second word in a set of three test inputs passed to the idle override routine. Its physical interpretation remains provisional.
"""))
transferred.update(compact("""
442DF Controls the status reporting branch associated with the malfunction indicator output.
442E0 Selects the idle actuator status branch associated with P0505.
442E6 Selects the engine speed output status branch associated with P0654.
442EC An additional condition used when storing or clearing the second fan status.
46536 Minimum coolant reading required together with the other purge test conditions.
46542 The initial one-count ramp also applies below this duration in the higher duty region.
46548 Reloaded countdown before reducing the retained multiplier and the adjacent term.
4656A Filters the subtraction term toward zero on the initial purge branch.
46582 Lower target approached by periodic reduction of the retained purge contribution.
46584 Amount removed from the stored purge contribution when the countdown expires.
4658E Waiting count used after all four channel conditions are present.
46590 Maximum correction size tested on the outer fuel adaptation branches.
489F2 Upper input limit for accepting an oxygen activity observation.
489F4 The idle speed reference must remain below this limit to accumulate front oxygen sensor changes.
489F6 Maximum allowed difference between the pressure sample and the saved reference.
48A0C Upper comparison on the trim test quantity outside the second class.
48A12 Exclusive upper bound on the pressure coordinate when sampling the learned fuel multiplier.
48A16 Exclusive upper bound on the speed coordinate when sampling the learned fuel multiplier.
48A1A Required elapsed interval before collecting a correction clamp sample.
48A20 Number of long enough observations required before enabling the subsequent test.
48A22 Required sum of absolute front sensor changes before incrementing the activity counter.
48A27 Selects the conditions for accepting the second learned trim estimate.
48A2A Absolute magnitude of the first controller term must stay within this stability band.
48A2C Corresponding stability band for the second controller term.
48A30 Minimum intake temperature used in qualifying the trim test.
48A32 Controls the status contribution of the low and high learned trim comparisons.
48A34 Count of lower clamp observations required during the qualifying state 8 window.
49306 Selects additional state transition checks in the rear oxygen signal monitor.
4930A Initial count for the high input branch of the rear signal monitor.
4930C Initial count for the low input branch of the rear signal monitor.
49402 Event count selected on the conditional input branch.
49405 Alternative recovery boundary selected by an internal flag. The value 255 has no established special meaning.
4940E Minimum coolant temperature increase above the saved starting reading.
49412 Selects a two-stage indication sequence. Each stage uses part of the indication interval.
49519 Maximum preliminary count for monitor events before updating the result bits.
4952C Upper limit on the purge contribution when the feedback and temperature conditions hold.
4A2AA Time before restarting the selected crank timer function.
4A2B2 Second smoothing stage for the first speed ratio result.
4A2B4 Third smoothing stage for the second filtered speed ratio.
4A2B6 The magnitude of the difference between the first and third filters must remain below this tolerance.
4A2BE Maximum allowed change in the third filter for stable ratio learning.
4A2C6 Large enough changes can allow a pending ratio update before the usual time condition passes.
4A2C8 The difference between the first and previous second filter results is checked against this threshold.
4A2D5 Event channel codes are compared against this byte by the misfire and pulse calculations.
4A2FA Minimum coolant temperature before the low road speed test checks state and engine speed.
4A316 The parallel speed ratio filter must lie within this distance of the third filter.
4A338 First upper boundary used by the fixed ratio classifier.
4A33A Second upper boundary used by the fixed ratio classifier.
4A33E Amount added to the last active ratio reference to obtain the high boundary.
4A340 Amount added to the last active ratio reference to obtain a separate return boundary.
4A342 Upper comparison for the raw ratio change on the normal classifier branch.
4A344 Upper comparison for the alternate ratio change signal.
4A346 Lower comparison for the raw ratio change on the normal classifier branch.
4A348 Lower comparison for the alternate ratio change signal.
4A7EE The falling-load condition requires the previous load to exceed the current load plus this margin.
4A87E Saved coolant determines the length of an additional observation period during the initial transition.
"""))
reviewed.update(compact("""
4464C Alternate ignition surface load breakpoints. The locator receives the calculated load stored at DBCA.
44BF6 Three saved intake-temperature points used on the ignition correction path. Temperature labels use the earlier 40-count offset convention.
44EB2 In the state 2 timing calculation, the program selects a discrete class record and interpolates its hold count using the 24-point engine speed axis.
458F0 The first temperature comparison requires a value strictly above 10 and below 11 in the reference. No integer satisfies both conditions on that branch.
458F2 Exclusive upper boundary for the startup ignition temperature comparison. See the adjacent lower boundary at 0x458F0.
45ADE The front oxygen feedback signal supplies the coordinate. The absolute voltage scaling is carried over from HW023.
45AFE Four points for the biased term used by the additional feedback delay surface. The underlying physical signal remains unresolved.
45B06 Eight ordered points for the second input to the additional feedback delay calculation at 0x45B16.
461AA Twelve trim difference points with a 32768 bias. The program adds 0x8000 before locating the coordinate.
4621A Eight points around the reference fuel factor used by the rear oxygen reference curve.
462DA Rear oxygen input supplied to the locator for the feedback path. The unit scale follows the earlier signal identification.
4654A Pressure change coordinate paired with the purge request on the correction surface. The pressure scale remains unconfirmed.
46596 Positive speed excess used by the idle decay and transition paths. The first point represents zero excess.
4691E Accumulated voltage term shared by the idle floor and air addition curves. These numbers represent an accumulator.
46B6A Vehicle speed coordinate from DC70 used by the rolling idle pressure test. The M3 axis covers the low speed range from 0 to 7.
4768C Signed pressure change with a bias of 10000. A second path supplies 10000 directly to select the neutral point.
476D2 The program adds 32767 to the mean correction before calculating the coordinate used at 0x476E2.
4832C Absolute speed error shared by the upper and lower actuator position test limits.
483D6 Pressure difference shared by the pulse gain and pulse offset curves. The unit is unresolved.
48662 Bit masks for the first 32 Mode 01 PIDs. The code fetches all four bytes individually. The M3 bytes are BE 3E B8 11.
489CE Load input to the catalyst model surface at 0x488EA. The locator reads the same DBCA signal used by the main maps.
490FE Averaged engine speed supplies one coordinate for the misfire count threshold.
49108 Averaged load supplies the other coordinate for the misfire count threshold.
491EE Twelve points used with the stored speed axis by the two misfire comparison surfaces. The coordinate is saved in a stack slot.
49226 Six stored load points used by the second group of misfire checks. The coordinate is saved in a separate stack slot.
493B8 Raw channel input selected by a channel index before the knock sensor conversion curve. Sensor scaling remains unresolved.
496EE Third input to the shared temperature conversion. The code selects these breakpoints before using the output cells at 0x4972E.
4970E Coolant sensor ADC breakpoints. The code selects these points before the shared temperature output lookup at 0x4972E.
4A172 Pressure difference with a bias of 10000. This coordinate is shared by the two pressure filter curves.
4A516 Three load points for the knock adaptation grid. A second path uses matching half-widths at 0x4A536.
4A6EA Pressure reference points shared by a timing correction and a fuel-related lookup. The scale remains in internal counts.
4A780 Eight actuator position points used with throttle for the pressure model correction at 0x4A02E.
4A764 Saved coolant supplies the coordinate for startup and transition lookups. The raw temperature offset used for display is 40 counts.
"""))
transferred.update(compact("""
442DC The purge valve output diagnostic reports through the P0443 record.
442DD The first cooling fan driver check uses the status record for P0480.
44D02 Maximum upward step for the scaled timing request on the rising branch.
458F8 Ceiling on the spark reduction associated with a received input. The specific physical input remains unresolved.
4590E Signed amount added to the positive speed correction when the countdown expires. Zero is the lower bound.
45A56 Engine speed must be below this ceiling for the optional state 32 correction.
45A5C Signed lower bound of the state 32 timing correction. The upper bound is at 0x45A5E.
45C3A Second coolant limit checked on a conditional relay request path.
45D5C Coolant selects the second counter limit during oxygen feedback initialization.
45D9E Initial value of the first observation counter on entering the high signal state.
45DA2 Initial value of the second observation counter above the switching reference.
45DE0 Countdown reloaded outside state 64 and decremented by qualifying events in that state.
46074 Lower limit on the filtered multiplier. The unfiltered trim has a separate bound.
4617A Ceiling compared with the normalized throttle term on the feedback path.
4617E Selects the current upstream signal or an alternate stored signal.
46184 Width added to the blended lower bound before the upper limit is applied.
4622A Offset from the rear oxygen reference selected using the fuel factor.
46642 Coolant-dependent multiplier for the bounded transition result. The earlier formula divides by 1000.
4675A Comparison curve for the normal idle transition flag. The return test also applies the release subtraction.
4699E The sign of the controller term determines the direction of the update to a learned value.
469A0 Upper bound for term B when stationary limits are selected.
469B4 Largest upward step in the rate-limited speed target path. Other states can copy the target directly.
469BA Ceiling for the ramp associated with a received auxiliary request.
469BE Decrement applied to the received-input contribution after the request clears. The result stops at zero.
46A26 Coolant above this threshold can request hot idle. Intake temperature supplies a second condition.
46A32 Maximum allowed speed addition from the hot idle ramp.
46A3C Increment for the first selector state. The resulting speed adjustment is bounded by the adjacent ceiling.
47668 Blends the initial coolant factor with a saved value using complementary weights.
476E2 Multiplier on the fuel divisor selected by mean correction. The earlier calculation divided the result by 10000.
48042 Default drive interval when the actuator state has no separate time selection. Timer units are unresolved.
483C8 Lower bound on the normal injector pulse request. The HW303 timer scale needs verification.
485F8 Six intervention levels selected by speed excess band. Selection also depends on the configured bin width.
48A08 Lower threshold on the filtered learned multiplier outside the second class.
490FA Speed margin added to the current reading before comparison with the saved channel speed.
4930E Second rear sensor counter reload when the high input branch is selected.
49310 Second rear sensor counter reload when the low input branch is selected.
493D8 Converts the selected channel input before its smoothed component is subtracted. Physical units are unresolved.
49414 Each indication stage uses half this interval. A seconds conversion has not been established.
49752 Fallback reading used when the intake temperature signal is unavailable.
49756 Upper range argument for the third temperature input. The physical installation is unconfirmed.
49796 Fraction of a downward step subtracted from the previous substitute pressure estimate.
497A6 Multiplied by 0x497A8 to form the gain used when rescaling calculated load.
497B0 Upper limit on the pressure reference. The earlier strategy also uses this value during initialization.
497BE Required coolant temperature for the pressure reference update.
49C62 Intake temperature gain combined with the sensitivity at 0x49A22 using a divisor of 1000.
4A232 Upper signed limit on the corrected pressure term before filtering.
4A234 Lower signed limit on the corrected pressure term before filtering.
4A286 Qualifies the upstream signal fault check in combination with the heater state and other conditions.
4A2B0 Filter weight for the rate-limited speed ratio estimate.
4A2D8 Fraction of the pulse command applied above the coolant boundary at 0x4A2D6.
4A34E Signed weight on the previous ratio term in the change detection calculation.
4A356 Limits positive and negative changes of the road speed estimate before it is saved.
4A3A2 Allows a phase change on one of the synchronization branches. Other conditions can also select the change.
4A596 Second command parameter of the first knock interface configuration. Physical units are unresolved.
4A5A4 Speed boundary used with the calculated load threshold before accumulating the knock signal.
4A5AC Timer setup parameter for the knock interface. A hardware time conversion has not been verified.
4A5D0 Alternate fuel divisor contribution during the monitor sequence. The exit path restores the nominal factor.
4A5D6 Third override argument. A nonzero request can replace the normal filtered idle speed term.
4A850 Coolant selects the delay for a transition condition. The timer unit is unresolved.
"""))
