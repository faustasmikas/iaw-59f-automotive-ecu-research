# Galletto error logs after a reported 328 KiB rewrite

**An error-marked record falls between two likely boot reads. The write remains unverified.** Treat [scan 4](README.md#readback-after-the-reported-rewrite) as evidence only. Keep the three identical originals. The logs do not establish which bytes are now on the ECU.

The owner supplied an EOBD2 log ZIP during the 59F.M3 HW303 1808-0MZ investigation. The archive covers more than one group of operations. The opaque binary records do not independently identify the ECU, the profile or the operation. This review used file metadata, exact byte comparisons and compression sizes. No hardware session was run.

## Which records matter

[All 50 entries in CSV order](galletto-timeline.csv). Times are the ZIP's local modification times. Use them to match files from the same PC. Ignore the calendar dates. Groups A and B have different filename prefixes and clock settings. Each group is sorted internally by stored timestamp. Times can cross midnight. The intervals between entries are not measured operation durations.

| Record | Time | Bytes | Bytes in ZIP | ERR suffix | Observation |
|---|---|---:|---:|---|---|
| A16 | 22:53:14 | 282,410 | 244,052 | No | First of four records of this size |
| A17 | 00:12:00 | 282,410 | 244,052 | No | Differs from A16 only in the first 16 bytes |
| A18 | 00:16:28 | 282,410 | 244,052 | No | Identical to A17 |
| A19 | 00:18:16 | 23,767 | 23,157 | **Yes** | First error after A18. Check this operation first |
| A20 | 00:18:54 | 1,640 | 1,397 | No | Separate short entry. No evidence of verification |
| A21 | 00:22:12 | 282,410 | 39,166 | No | Same length as A16–A18, much more repetitive |
| A22 | 00:37:12 | 23,483 | 22,801 | No | First 19,040 bytes identical to A19 |
| A23–A30 | 00:40:20 to 01:09:08 | Various | Various | **All eight** | Four entries are 23,812 bytes. A23 and A27 are identical |

Two previously supplied [second-spare 320 KiB exports](../spare2/README.md) match A04 and A05 to the second in both the ZIP timestamp and extended UTC field. This shows how an export can be paired to a log despite an incorrect clock. The two records are about 421 kB apiece. They belong to a different size group from A16–A21. Avoid pairing files by the digits in their names alone. Two numeric stems occur both with and without the error suffix at different times.

## What the archive can establish

The four 282,410-byte entries form a plausible match to the three identical pre-write files and anomalous fourth file. The fourth log takes only 39,166 bytes in the ZIP compared with 244,052 for each of the first three. This is consistent with the much more repetitive fourth export. A log and an export could both reflect the same program buffer. Neither file size nor repetition distinguishes erased memory from unread ranges filled by the tool. A log offset is not a flash address.

A19 warrants review because of its position in that sequence. A22 and A23 also share 23,456 consecutive bytes beginning at offset 16, yet only A23 has the error suffix. The suffix alone gives no error code or failing step. Absence of the suffix cannot certify a completed read, erase, write or verification. The [59F Lab general reject](README.md#what-code-10-tells-us) is a separate observation.

All 50 ZIP members passed CRC checks. There are 18 error-marked files, 32 without that suffix and 30 distinct file contents. The CRC check tests archive integrity only. No readable status tied a specific write to a successful verification. The supplied FGTech English message list contains generic errors without a documented mapping to these records. The [manufacturer documentation reviewed](../../docs/memory.md#can-59f-lab-initiate-an-authorized-flash-read) does not give a log decoder.

## Evidence to preserve

Keep the original file properties, the existing on-screen result or saved report, and A18–A21 together. If the software supplier can interpret the records, request the operation, error text, failed stage and verification coverage for A19 and A21. A completed independent read-only comparison against the same ECU's original can establish current memory contents. Compare the 320 KiB flash first and assess the 8 KiB extension separately. Avoid further writing and engine operation pending verification.

The public CSV records time of day, sizes, suffixes and exact duplicates. The first occurrence of identical content is listed for duplicates. The original filenames, PC dates, proprietary records and unit-specific data stay private.
