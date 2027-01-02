# Firmware reference library

[Original 22 BINs](../downloads/IAW_Flash_BIN.zip) · [12 additional motorcycle BINs](Motorcycle/README.md) · [59F subset](../downloads/IAW_59F_BIN.zip) · [Full manifest](manifest.csv) · [SHA-256 checks](SHA256SUMS.txt)

**[Spare 1808-0MZ flash](59F/320KiB/IAW59F_M3_HW303_1808-0MZ_55181132.bin)** · [FGTech read evidence](../bench/1808-0MZ-fgtech.md) · [Matched XDF and explorer](../calibration/HW303_1808/README.md). Five identical exports across two spares share this 320 KiB BIN. The [first spare KKL recording](../bench/1808-0MZ-kline.md) and [both recordings of spare 2](../bench/spare2/README.md) reproduce it. The [second spare package](../downloads/59F_HW303_1808_Spare2.zip) includes the BIN, sanitized recordings, timestamps and verifier. No separate donor read or ECU EEPROM is included. Backup and programming assumptions are documented in the [memory guide](../docs/memory.md).

**[ECU1 boot-mode inventory](../bench/boot/README.md).** The owner supplied four 335,872-byte boot files for this 59F.M3 HW303 1808-0MZ unit. The [full-file hashes and coverage](../bench/boot/README.md#reproduce-the-comparison) identify three identical pre-write files and one incomplete post-write readback. The flash prefixes of ECU1 reads 1–3 match the shared flash BIN. Scan 4 is excluded from that count and must not be used for recovery. The 8,192-byte extensions stay private. The proposed 2,048-byte EEPROM interval is repeatable before the rewrite. Its physical coverage remains unverified.

**[ECU2 boot inventory and hashes](../bench/boot/ecu2.md#file-inventory-and-offline-checks).** The four 335,872-byte ECU2 files include two identical baseline exports, one file with matching flash and a sparse extension, and one fresh read identical to ECU1's incomplete scan 4. The shared flash BIN has eleven matching source files in total. These include five 320 KiB exports and three 320 KiB prefixes from each of the two boot sets. ECU2 scan 3 is counted for flash only. All extensions remain private.

The [modified 328 KiB copy](../bench/boot/README.md#additional-328-kib-file-integrity-check) shares the project identifiers and original extension, but 850 flash bytes differ and its checksum fails. Its hash is recorded separately from the verified library. The separate 2 KiB reference has no verified ECU association. Both files remain private.

The [bench identification](../bench/1808-0MZ.md) shows why a single match can mislead. The 1812 M3 shares the tested ECU's ISO code. Two mixed-ID files contain the correct 1808 software, part, hardware and family in a secondary block, but their ISO and primary identity fields conflict.

The current library has **35 distinct images**. The [motorcycle supplement](Motorcycle/README.md) adds four 59M and eight 5AM references. The [file comparison](../analysis/motorcycle/README.md) identifies a 320 KiB counterpart to an earlier 304 KiB 5AM file. Exact hardware remains unknown on files with blank hardware fields.

The original collection below contains 17 distinct installer references, three mixed-ID working files and two earlier comparison images. Duplicate installer entries were consolidated by content. The original source member names remain in the manifest. The installer applications are excluded. Folders marked uncertain or mixed retain the identification ambiguity.

| File | KiB | Use in this project |
|---|---:|---|
| [59FM2023_field_HW005_3804-MFP.bin](59F/256KiB_ID_uncertain/59FM2023_field_HW005_3804-MFP.bin) | 256 | Conflicting or incomplete hardware identity |
| [59FM2024_HW_unknown_1702-MFL.bin](59F/256KiB_ID_uncertain/59FM2024_HW_unknown_1702-MFL.bin) | 256 | Conflicting or incomplete hardware identity |
| [59FM3023_field_HW002_3804-ML4.bin](59F/256KiB_ID_uncertain/59FM3023_field_HW002_3804-ML4.bin) | 256 | Conflicting or incomplete hardware identity |
| [59FM5005_field_HW003_3502-Y2P.bin](59F/256KiB_ID_uncertain/59FM5005_field_HW003_3502-Y2P.bin) | 256 | Conflicting or incomplete hardware identity |
| [59FM7024_field_HW003_3804-763.bin](59F/256KiB_ID_uncertain/59FM7024_field_HW003_3804-763.bin) | 256 | Conflicting or incomplete hardware identity |
| [IAW59F_M1_HW304_1808-06B_46820325.bin](59F/304KiB/IAW59F_M1_HW304_1808-06B_46820325.bin) | 304 | M1 control, different hardware |
| [IAW59F_M2_HW303_1812-0F5_71740039.bin](59F/304KiB/IAW59F_M2_HW303_1812-0F5_71740039.bin) | 304 | 1812 variant comparison |
| [IAW59F_M3_HW303_1812-0MZ_71736339.bin](59F/304KiB/IAW59F_M3_HW303_1812-0MZ_71736339.bin) | 304 | **HW303 study target, 1812** |
| [IAW59F_M5_HW303_1812-0YZ_71736340.bin](59F/304KiB/IAW59F_M5_HW303_1812-0YZ_71736340.bin) | 304 | 1812 variant comparison |
| [IAW59F_M7_HW303_1812-0YZ_71736340.bin](59F/304KiB/IAW59F_M7_HW303_1812-0YZ_71736340.bin) | 304 | 1812 variant comparison |
| [IAW5AF_N8_HW306_19CC-W29_51793110.bin](5AF/IAW5AF_N8_HW306_19CC-W29_51793110.bin) | 304 | Family comparison |
| [IAW5AF_P3_HW303_19BA-W34_55192305.bin](5AF/IAW5AF_P3_HW303_19BA-W34_55192305.bin) | 304 | Family comparison |
| [IAW5AF_SP_HW607_20B8-W6F_55192636.bin](5AF/IAW5AF_SP_HW607_20B8-W6F_55192636.bin) | 304 | Family comparison |
| [IAW5AM_QL_HW610_2234-SE01_96517706B_5AM610P.bin](5AM/IAW5AM_QL_HW610_2234-SE01_96517706B_5AM610P.bin) | 304 | Family comparison |
| [IAW5AM_QL_HW610_2234-SE01_96517706B_5AM610TOT.bin](5AM/IAW5AM_QL_HW610_2234-SE01_96517706B_5AM610TOT.bin) | 304 | Family comparison |
| [5AM610_ID_unconfirmed.bin](5AM/ID_unconfirmed/5AM610_ID_unconfirmed.bin) | 304 | 5AM marker at 44016. Hardware unconfirmed |
| [5AM_ID_unconfirmed.bin](5AM/ID_unconfirmed/5AM_ID_unconfirmed.bin) | 304 | 5AM marker and near-match to M08. Hardware unconfirmed |
| [Ducati_ST4s_IAW59M_S09DC011.bin](Earlier_uploads/Ducati_ST4s_IAW59M_S09DC011.bin) | 256 | Motorcycle throttle-axis comparison |
| [IAW59F_M3_HW023_3804-ML4_46820323.bin](Earlier_uploads/IAW59F_M3_HW023_3804-ML4_46820323.bin) | 256 | **HW023 study target, 3804** |
| [mrtrasf_New500_update_mixed.bin](Mixed_ID/mrtrasf_New500_update_mixed.bin) | 304 | Working file with mixed identifiers |
| [mrtrasf_Tuning2_mixed.bin](Mixed_ID/mrtrasf_Tuning2_mixed.bin) | 304 | Working file with mixed identifiers |
| [mrtrasf_v55_mixed.bin](Mixed_ID/mrtrasf_v55_mixed.bin) | 304 | Working file with mixed identifiers |

For local verification, run `sha256sum -c SHA256SUMS.txt` from this folder or use [the repository check](../docs/verification.md). The hashes verify file identity. They cannot establish provenance, compatibility or factory status.
