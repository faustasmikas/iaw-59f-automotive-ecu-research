# Bench59 | Steady-state ECU response mapper

For a disconnected, fuel-free, dummy-load bench. This starter is a signal source and recorder. It contains no Fiat waveform calibration or ECU connector pinout. It does not read or write ECU memory. No real Fiat data is included. All CSV files under synthetic/ are fictitious.

## First run without hardware

Use Python 3.10+ and run from this directory.

    python -m pip install numpy pyserial
    python bench.py --demo
    python test_decoder.py
    python capture.py plan.csv COM6 run

The last command checks the plan only. The demo creates synthetic/quality.csv and three grids with MAP rows and RPM columns. Individual injector pulse width and summed on-time per 720 degrees are separate. The spark table is in crank degrees BTDC with positive numbers for advance. Do not copy these numbers into an ECU.

## Signal chain

Use a Raspberry Pi Pico RP2040, a sigrok-compatible 8-channel FX2 analyzer, and your scope. Choose the fx2lafw 8-bit model. Confirm recognition with sigrok-cli --scan and test 2 MS/s. Install the sigrok firmware package and USB driver as needed. Only one program can claim the analyzer. Close PulseView before CLI capture.

| Analyzer | Logic signal |
|---|---|
| D0 | Pico GP2, rising edge once per 720 degrees at simulated cylinder 1 compression TDC |
| D1 | GP3, digital tooth source before sensor interface |
| D2 | GP4, cam logic before interface, disabled by default |
| D3 | Conditioned injector 1 command, high while energized |
| D4..D6 | Optional conditioned injectors 2..4 for scope review |
| D7 | Conditioned 1/4 wasted-spark primary command, high during dwell, falling at spark command |

Only D0, D3 and D7 are decoded. The other channels can be inspected separately. Use the same sampling clock for all channels. The logic analyzer must see only compatible logic levels. Keep ECU power, loads and return currents off the logic breadboard. Check ground paths with the scope, PC, supply and USB connected before energizing. Never ground a floating sensor lead with an earth-grounded scope clip.

### Interface hardware to build or buy separately

- Fused, current-limited power and ECU harness with separate switched ignition. Use verified donor schematics and retain the working authorization system for initial tests. Keep all real coils, plugs, pumps and injectors disconnected. Include a physical power cut switch. Do not run unattended. The Pico can continue generating pulses after a host failure.
- Scope the actual donor crank sensor waveform and verify tooth count, polarity, electrical type and first edge relative to crank TDC. For a floating inductive pickup, use a differential bipolar VR simulator accepting digital timing. Confirm the ECU sees the right zero crossings across the entire RPM range. A VR receiver chip works in the opposite direction. For a verified Hall/open-collector cam input, use an appropriate transistor buffer and confirm pull-up and inversion. Do not connect sensor pins straight to Pico GPIO.
- For manual initial load tests use the stock MAP sensor and vacuum pump with an absolute reference, plus the real TPS. For automated tests use a buffered MCP4728 module via a bidirectional I2C level shifter, separate regulated 5 V and a verified sensor return reference. Use protected, current-limited outputs and disconnect the replaced sensors. Check DAC startup voltages and output range with a meter before connection. Never join two 5 V supplies. Verify that powering down cannot backfeed the ECU. Use two resistor substitution boxes between the appropriate temperature signals and sensor returns for IAT and coolant. Match measured NTC resistance or a service table. Verify temperature in diagnostics.
- Use appropriate automotive ECU simulator dummy loads matched to the specific drivers, plus protected attenuating comparator inputs with hysteresis and 3.3 V logic outputs. Confirm pin functions, low-side vs logic drive, current and transient limits. Resistive substitutes may cause driver faults. Validate the output transition that ends coil dwell with your scope. A missing output can mean an inhibit, a fault or unsuitable load. Never connect primary or injector driver pins to a USB logic analyzer.

## Waveform setup

Open PicoStim/PicoStim.ino with Earle Philhower's Arduino-Pico board package. Select Raspberry Pi Pico. Installation guide https://arduino-pico.readthedocs.io/en/latest/install.html

Use GP numbers, not physical header numbers. The example is a 60-2 logic pattern with a 50% tooth duty cycle on GP3. GP2 rises for 2 degrees at the start of every 720 degree cycle. GP5 is reserved. The state machine emits a four-bit word every half degree. D0 and D1 come from the same clock. Inspect on the scope disconnected from the ECU first.

1. Edit firstTooth for the measured first rising tooth after the gap, in half-degree ticks after cylinder 1 TDC modulo one turn. Check the actual trigger edge after conditioning. The zero default is arbitrary. Change the tooth algorithm if the donor differs.
2. Enter verified cam-high windows in cam(t) for a full 720 degrees in half-degree ticks if required. Account for buffer inversion. Cam output is low until configured. Do not infer cam phase from the gap alone.
3. For optional DAC operation set useDac=true, verify address and wire GP0 SDA and GP1 SCL through the level shifter. A and B update volatile channels using VDD reference. Check EEPROM power-on defaults independently. Scope both signals before hooking up the ECU.
4. Send newline-terminated USB serial commands at 115200. R 250 starts at 250 RPM. R 1500 changes to 1500 RPM. Supported 100..7200. Change gradually as appropriate. The ? command returns the setpoint and sticky FIFO stall bit. If stall is 1, discard the run, reset and investigate. A 2048 requests about half the DAC supply for MAP. B 2048 is the equivalent TPS request. These are electrical examples only. STOP halts waveform output until Pico reset. DAC levels persist.
5. Verify the synthesized signals, ECU RPM and sensor readings. Confirm synchronization, start authorization, injection and coil activity. Check diagnostic codes and fallback values before each run. Simulate start conditions first, including key-on barometric MAP, cranking, then a transition to running. Run consecutive starting tests consistently. Hold supply voltage, coolant and IAT steady. Use compatible TPS and MAP combinations and allow enrichment to decay. Check for fuel trim drift and lambda, knock or plausibility fallback. A bench cannot reproduce combustion feedback.

## Capture and analysis

The included plan assumes an externally established constant 50 kPa absolute load. Replace the values with your measured conditions. Blank A and B cells retain the existing analog settings. For automation enter calibrated integer DAC codes from 0 to 4095. MAP labels come from the operator, not from an ADC. CSV can include extra columns for measured TPS, temperatures, battery voltage and mode. Use separate runs for different conditions. Never load a generic MAP voltage curve. Each RPM/MAP pair must be unique within a run.

Start and check the simulated engine manually first. Set the first operating point. Close the serial terminal. A dry run is the default. Use your actual serial port in place of COM6. Use small steps since the script jumps to each row. Begin with the three point plan, verify repeatability then expand the grid.

    python capture.py plan.csv COM6 run --settle 5 --seconds 3 --run
    python bench.py run/run.csv --out maps

The capture script needs sigrok-cli in PATH. It issues STOP on normal completion, leaves the DAC unchanged and requires a Pico reset for another run. Monitor power and disconnect it yourself. A 3 second capture uses 6 MB per cell. Use longer captures at low RPM. A fresh capture folder is required for every run. Analyze repeats separately.

For manual captures the equivalent example is

    sigrok-cli -d fx2lafw --config samplerate=2000000 --samples 6000000 -O binary -o cell.bin

Use an uncompressed raw eight-channel file with D0 in bit 0 and exactly one byte per sample. Create a CSV in the same folder with header file,hz,rpm,map_kpa and one line per file, for example cell.bin,2000000,1500,50. Do not pass .sr archives directly. Verify channel order with a known test pulse.

Use --inj-low or --coil-low on bench.py if the conditioned logic is low during energization. Set --offset to true TDC degrees after D0 if a residual fixed offset was measured, for example --offset 1.5. Verify polarity and phase before trusting absolute angle. A fixed time delay creates a speed-dependent angle error. Check at several speeds. Correct relative channel delay separately if significant.

For each complete D0 interval T the measured RPM is 120/T with T in seconds. Spark advance equals minus 720 times elapsed fraction of T at dwell release, plus offset, wrapped to ±180 degrees for one wasted-spark pair. The software assumes uniform speed per cycle and two events per cycle for that pair. Injection is assigned by pulse start, even if it ends in the next cycle. An incomplete final pulse may require recording again. No injector dead time is subtracted.

Review quality.csv before using the grids. The decoder rejects unstable marker periods and blanks flagged cells for missing events, varying injection counts, unusual phase or excessive variation. These are heuristics. The marker verifies the simulator, not ECU synchronization. Missing spark or fuel can be legitimate at cut points. Inspect raw traces and log transition tests separately. The median tables show commanded behavior including corrections and fallback, not internal firmware tables.

## Validation

Compiled with Arduino-Pico 6.5.0 for RP2040, both DAC settings. Tested the decoder on synthetic signals and the capture pipeline with mock devices. No hardware testing on an ECU or Pico has been performed.
