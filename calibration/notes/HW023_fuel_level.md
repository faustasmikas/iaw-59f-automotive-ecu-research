# Fuel level on the Punto 59F.M3 HW023

Applies to the 262,144-byte S3804ML4 file, SHA-256 `6a179092fa7844303f0c9ee012203fc7e147af6b4ffe667acb7f55e27a97af4b`. This is a supplement to XDF group 38. File offsets are hex. R denotes RAM. All other numbers are decimal unless prefixed with 0x.

## Observed effect

The stock ECU uses fuel level for diagnostic decisions. I found no direct use of the level, validity or level flag in injector duration, ignition advance, pump relay, start permission or the RPM limiter. Actual loss of fuel pressure is a different physical issue. Loss of the entire CAN network also affects other inputs.

### Input path

- The stock bytes at `3E0BE`, `3E0C2` and `3D3DC` are all 1. `1154C–1155C` selects the CAN path. The alternate input 121 switch branch is not selected.
- Receive descriptor `3C502` carries ID `0x0F0`, length 8. Payload byte 5, counting from 1, goes to `R45158`. Its bit 0 becomes the invalid flag `R45143` at `1207C–12084`. Byte 6 goes to `R45144`. See `121CA–121E0` and `12562–125EA`.
- With status `R451B4 = 0`, `11670–116A8` multiplies the received byte by 10. The midpoint `3D3B2 = 180` and half-width `3D3AE = 20` set the switch points. Values 0–16 clear `R451A9`, 17–20 retain its previous state, and 21–255 set it. Initialization at `102C4` clears the flag. These are encoded values. The physical unit and valid transmitter range are unconfirmed.
- `126C4–126CA` flags a stale individual frame and clears the input byte. `11486–114AA` reports index 29 (P0460). The general CAN timeout path at `12626–12660` reports index 45 (U1601) and can select status 4 at `114AC–114BE`. A timeout on the whole bus can prevent the individual stale-frame path from running. Both codes are not guaranteed to appear together.

### What changes in diagnostics

The stock helper at `1489C` returns false only when status is zero **and** the level flag is clear. It gates the transfer of a seven-byte fault snapshot at `14414` and positive diagnostic event processing at `1491C`. The latter can lead to a separate freeze-frame capture at `14DDC`. A low reading can therefore suppress recording of some monitor failures, including misfire and catalyst events. This does not establish that the monitors themselves stop running or that every fault is suppressed.

The monitor manager at `1410C` receives misfire results at `1A334` and `1A448` and catalyst results at `1B4BE`. Event IDs 100, 101 and 102 correspond to diagnostic record indices 48, 49 and 50. The code lists at `3A59A`, `3A5A6` and `3A5B2` include P0300–P0304 and P0420. These extended event indices are separate from the 48 ordinary diagnostic indices.

### Isolated ROM tests

I exercised 2,560 combinations of the 256 possible input bytes, both previous flag states and status values 0 through 4 with the stock calibration. All matched the level and diagnostic helper logic above. I then submitted synthetic positive events to the isolated diagnostic routines with an empty record set, `R4498D = 0` and `R451AD = 0`.

| Input condition | Snapshot copy | Event 100 | Events 101 and 102 |
|---|---|---|---|
| Valid level 10 | Skipped | No increment | No increment |
| Valid level 21 | Allowed | Reached state 2 on first event | Reached state 2 on third event |
| Invalid status 4 | Allowed | Special branch skips increment | Reached state 2 on tenth event |

The alternate count is `3BFD6 = 10`, versus `3BFD5 = 3` normally. These are event-processing calls, not engine cycles, seconds or promised lamp behavior. Other statuses and overrides yield different results.

With synthetic receive timestamps and diagnostics enabled, a stale fuel frame alone set the invalid flag and selected the P0460 path. A general receive timeout selected the CAN fault path and status 4. Tests used isolated M68020 emulation with initialized RAM. No real CAN traffic, engine start or HW303 firmware was tested.
