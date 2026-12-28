# IAW 59F project instructions

## First priority for 59F Lab

Obtain repeatable, read-only backups of **both the flash and the ECU EEPROM** from the physical Fiat IAW 59F.M3 HW303, 1808-0MZ (ID `18080MZ`, part 55181132). Track the two memories separately. Record the bytes and ranges actually returned by the ECU. Keep writes, tuning and unrelated diagnostic features secondary unless the user redirects the project.

The available setup is a PC, 59F Lab, an FT232RL KKL 409.1 cable and a bench ECU. The owner has no working programmer for this ECU and cannot capture signals from one. Plan around those constraints. Prefer a sealed case and the existing cable. Consult the [read plan](docs/memory.md#first-priority-for-59f-lab) before proposing a bench test.

## Publish project work to GitHub

For every task in this project, publish all relevant new findings, corrections and deliverables to [faustasmikas/iaw-59f-automotive-ecu-research](https://github.com/faustasmikas/iaw-59f-automotive-ecu-research) on `main` before reporting completion. This is standing authorization for routine project uploads. Do not wait for a separate upload request. Follow any later instructions from the user about a specific task.

- Record new technical findings even when the work started as a question in chat. Update the appropriate guide, evidence table or research notes. Include the ECU hardware, software marking, evidence, uncertainty and test scope. Distinguish reference images, simulations and physical ECU results.
- Publish new 59F Lab versions and other project software with source, build instructions, tests, release packages and relevant notices. Preserve earlier versions. Include calibration and XDF packages, wiring and bench studies, ECU operation, diagnostics, memory read and write findings, checksum research and comparisons.
- Include relevant ECU flash, EPROM and EEPROM images. Record the source, hardware and software IDs, memory type, coverage, file size and SHA-256 in the firmware inventory. Label incomplete, modified, simulated or uncertain data explicitly. Keep the HW303 1812-0MZ reference distinct from the 1808-0MZ project ECU.
- This repository is public. Check images, logs and nested archives for vehicle identifiers, key material, credentials and other private data before upload. Publish a clearly identified sanitized copy and the relevant findings if an original contains private data. Keep the original private. If no safe copy can be prepared, publish the non-sensitive findings and explain what was withheld.
- Exclude third-party ECU reader and writer programs, their decompiled code, installers, drivers and adapter firmware, including GuzziDiag and 59F Decoder / IAW Decoder. Keep relevant compatibility findings and source attribution. This exclusion does not apply to the project's own software or ECU reference images.

## Keep the project easy to use

- Preserve the prominent warning at the top of [README.md](README.md) about AI-generated software and conclusions, independent verification, backups and the user's responsibility for damage or data loss.
- Keep the main README, download index, file manifests, checksums and links current. Give each standalone interactive HTML tool a shortcut in [interactive/README.md](interactive/README.md) and [interactive/index.html](interactive/index.html). Link application-dependent screens through their launch instructions. Rebuild the offline ZIP with `python3 tools/pack_interactive.py` whenever a bundled page or menu changes.
- Run the relevant tests plus `python3 tools/verify.py` and `python3 tools/pack_interactive.py --check`. Update expected inventories when adding releases. Inspect the staged changes and preserve unrelated work.
- Verify the published commit and changed files on GitHub. Include the commit link in the response. If publication is blocked, retain the work locally and report the blocker and anything still pending. If a task yields no new findings or files, no empty commit is needed.
