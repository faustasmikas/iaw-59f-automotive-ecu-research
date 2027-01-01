# FGTech Galletto 4 observed through a KKL at 10,400 baud

**[Second spare recordings](spare2/README.md)** add two matching streams. Both sanitized data streams work in K-Line listener 1.1 offline review.

**The KKL recorded every byte needed to reproduce this FGTech export.** Galletto initiated and controlled the read. The capture establishes reception and offline reconstruction for this spare. It does not show that a generic KKL can perform the read independently. Current 59F Lab cannot initiate it. Neither another baud sweep nor a repeat of this passive capture is needed.

[Listener 1.1 and offline review](../lab/KLine_1.1/README.md) · [Download for Windows and Linux](../downloads/59F_Lab_KLine_1.1.zip) · [Matching BIN](../firmware/59F/320KiB/IAW59F_M3_HW303_1808-0MZ_55181132.bin) · [Initial two exports](1808-0MZ-fgtech.md)

## Short checks and the missing indicator

The owner identified the long log and `flash snff` as the same session on the IAW 59F.M3 HW303 spare. The last run repeated the ID check. The comparison uses those associations and elapsed host time, independent of the clock on the export.

| Listener setting | Captured bytes | Full spare ID matches | Result |
|---|---:|---:|---|
| 10,400 | 0 | 0 | Empty run |
| 10,400 | 377,692 | 1 | Full flash data plus an earlier ID check |
| 9,600 | 148 | 0 | No validated spare reply |
| 19,200 | 276 | 0 | No validated spare reply |
| 38,400 | 349 | 0 | No validated spare reply |
| 57,600 | 369 | 0 | No validated spare reply |
| 62,000 | 357 | 0 | No validated spare reply |
| 115,200 | 374 | 0 | No validated spare reply |
| 10,400 | 592 | 4 | Four identical 148-byte exchanges |

All nine raw files matched their saved SHA-256 and length. All timing indexes ended at the expected byte counts and had contiguous offsets and nondecreasing elapsed times. No manual read marker was present. The long capture ran for 29 min 13.545 s. Seven host break reports occurred outside the data span. No driver warnings were logged within that span. A break flag cannot establish that an ECU supply was switched.

The first 148 bytes of the long session equal each of the four ID exchanges in the last recording. The Galletto request uses `1A 80` and the positive reply uses `5A 80`. The following 61 bytes **exactly match** the earlier [Lab identification](1808-0MZ-kwp-start.md) using `21 80` and `61 80`. All five timed checks had valid frames and matched Fiat `55181132`, `IAW59FHW303`, `18080MZ`, `59FM3` and ISO `0D 07 8F 19 91`. The four final requests completed in about 288–311 ms from receipt of the last request byte to receipt of the last reply byte, measured at the host.

Listener 1.0 treated `1A` as generic, even though [earlier diagnostic evidence](1808-0MZ-guzzi.md) had shown this second form. Later queries replaced the displayed request. The final summary therefore showed a generic `1A 96`. Its 12 request count covered three identification queries per check. The grey third tick was a software limitation. Version 1.1 checks both full reply forms and keeps the first confirmed match visible.

## Galletto requests in the long recording

**The listener captured both sides of the transfer.** The earlier 5,472 count covered only replies containing image data. The [offline image checker](../lab/KLine_1.1/source/review.go) selects those replies. The listener's model-request counter is limited to identification. Neither measures all tester requests.

An independent pass over the 377,692-byte stream checked frame lengths and additive checksums, then paired adjacent frames with reversed addresses. It accounted for 11,010 frames in 5,505 pairs. The inferred tester side accounts for 55,000 bytes and the reply side for 322,685. The seven unframed bytes were zeros at exactly the seven recorded break offsets. Physical direction is inferred from frame addresses and pairing because the KKL records one wire.

| Observed exchange | Pairs | Flash bytes |
|---|---:|---:|
| Identification and other traffic before the transfer | 17 | 0 |
| Transfer with short reply | 16 | 0 |
| Transfer with 48 data bytes | 5,456 | 261,888 |
| Transfer with 16 data bytes | 16 | 256 |
| Total | 5,505 | 262,144 |

All **5,488** transfer pairs used `TransferData` (`0x36` request, `0x76` positive response). Each of the 16 groups began with a short reply followed by 342 data-bearing pairs. No tester frame used `ReadMemoryByAddress` (`0x23`) or `RequestUpload` (`0x35`). The [earlier diagnostic refusal](1808-0MZ-lab09.md) concerned a different operation. The trace shows no single standard request for a complete dump.

The earlier traffic includes `SecurityAccess` (`0x27`) and positive responses (`0x67`). Their presence is evidence of session setup. It does not show that a recorded exchange can establish a fresh authorized session or that the KKL can independently reproduce every action of Galletto. No new capture is needed to confirm that the requests were recorded. The private traffic is excluded from the repository.

## Coverage of the long recording

The receive setting stayed at 10,400 baud, 8N1. The first and last flash payload bytes arrived about 79.509 and 1,678.093 seconds after recording began. The observed data span was about 26 min 39 s. No speed change was needed to recover these bytes. A UART recording alone cannot establish precise electrical bit times, the direction of every byte or what happened to other pins.

The [offline checker](../lab/KLine_1.1/source/review.go) identifies data responses in the saved file and checks their lengths, progression and additive frame checksums. There were **16 groups**, each containing 341 records of 48 bytes and a final 16-byte record. All **5,472** records passed. This gives `16 × (341 × 48 + 16) = 262,144` payload bytes. The other 115,548 captured bytes were excluded from the image. No other BIN supplies data to the reconstruction.

| FGTech file offsets, inclusive | Byte count | Source |
|---|---:|---|
| `00000–07FFF` | 32,768 | First two received groups |
| `08000–17FFF` | 65,536 | Inserted FF padding to reproduce the export layout |
| `18000–4FFFF` | 229,376 | Remaining fourteen received groups |

The 16 KiB prefix and the final calibration pages are present in the recorded payload. The 64 KiB gap is a file layout convention for this comparison. There is no separate payload for that interval. This mapping makes no claim about physical memory at an unobserved address.

| Comparison | SHA-256 |
|---|---|
| Concatenated 256 KiB payload | `c0972a703d3b736fb884102db6802b3a4849bd78d68522047688be97bcd0169a` |
| Reconstructed 320 KiB and each of the three FGTech files | `ad68c91d457697eb28afed0b93ad3a13a827a35f4dae95cc48202dbfd5857aa6` |

Direct comparison found **zero differing bytes** against `flash snff` and both earlier exports. The reconstructed copy and the same-session file count as one acquisition. The archive keeps a single copy of the identical BIN. No ECU EEPROM operation, write, original donor read, recovery capability or factory history was demonstrated.

## Practical decision

The [five previous active Lab attempts](1808-0MZ-lab09.md) were declined in the diagnostic context tested. That result applies to that operation. The Galletto session now establishes that a standard KKL can receive the observed flash data. It leaves the independent session setup, timing, possible interface actions and any access prerequisites unverified. Keep using the proven FGTech read for backups. The next meaningful evidence for a standalone reader would be a supported independent method, not another recording of the same exchange.

The raw captures and private paths are excluded from the public repository. [Reproduction steps](../docs/verification.md#k-line-listener-11) use the original ZIP privately. The listener remains receive-only.
