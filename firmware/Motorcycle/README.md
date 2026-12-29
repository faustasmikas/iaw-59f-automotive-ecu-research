# Motorcycle flash references

**Offline research only.** These 12 distinct files preserve the original bytes. Factory status, programming safety and complete physical coverage are unverified. One source was explicitly labelled modified. None is a backup of the Fiat donor. The names record an embedded field or text marker plus a SHA-256 prefix. Similar names can identify different contents.

[Download the supplement](../../downloads/IAW_motorcycle_references.zip) · [Inventory with original names and hashes](inventory.csv) · [Comparison with 59F](../../analysis/motorcycle/README.md) · [All incoming files](../../analysis/motorcycle/intake.csv)

The owner supplied `motocikle bin.zip`, SHA-256 `f6f11bc8cddccafb65d1662eb70cc9058f120d5928e7dfaf329793030623d927`. The outer TXT and PDF suffixes on these 12 entries misdescribe raw binary files. The 59M images contain `59M @0107` at 38012 with 256 KiB and the 5AM images contain `5AM X0000` at 48016 with 320 KiB. Executable lookup patterns corroborate the two groups. Only five images have populated hardware fields. A marker alone cannot identify the hardware revision.

| Entry | Family | KiB | Hardware field | Software field or marker | Part field |
|---|---|---:|---|---|---|
| [M01](59M/59M_0130DD29_845fa42470.bin) | 59M | 256 | IAW59MHW010 | 0130DD29 | 28640801C |
| [M02](59M/59M_0130PN02_944a4bd9c9.bin) | 59M | 256 | IAW59MHW010 | 0130PN02 | 96513303B |
| [M03](5AM/5AM_3215SSA5_199d252e40.bin) | 5AM | 320 | IAW5AMHW610 | 3215SSA5 | 96521110BLD |
| [M04](5AM/5AM_B19ER28_39ee482e01.bin) | 5AM | 320 | Blank | B19ER28? / 2219 | Blank |
| [M05](5AM/5AM_2219DG18_0166ecc419.bin) | 5AM | 320 | IAW5AMHW610 | 2219DG18 | 28641191A |
| [M07](59M/59M_S0110001HYPMON_a865fad0d6.bin) | 59M | 256 | Blank | S0110001HYPMON | Blank |
| [M08](5AM/5AM_A05DU33_4e411f333e.bin) | 5AM | 320 | Blank | A05DU33? / 1205 | Blank |
| [M09](59M/59M_S0110001HYPMON_dedc0d1195.bin) | 59M | 256 | Blank | S0110001HYPMON | Blank |
| [M10](5AM/5AM_A11DG12_6a54fc9eaa.bin) | 5AM | 320 | Blank | A11DG12? / 1210 | Blank |
| [M15](5AM/5AM_B16PD09_4f48cd9003.bin) | 5AM | 320 | Blank | B16PD09? / 2216 | Blank |
| [M16](5AM/5AM_B16PD09_52cd86392d.bin) | 5AM | 320 | Blank | B16PD09? / 2216 | Blank |
| [M17](5AM/5AM_2219DQ12_3aa035d7e3.bin) | 5AM | 320 | IAW5AMHW610 | 2219DQ12 | 28641181F |

The ranges in the inventory are file offsets. M15 is the explicitly modified source. No modification was validated. See the [wiring photo](../../wiring/IAW_59F_5AF_bench_pins.png) separately. Neither XDF-labelled file in this particular ZIP describes the requested families.
