# Reproduce the analysis

This optional folder rebuilds the definitions and the offline viewer from the input data. No ECU, network or third-party Python packages are needed. From the extracted HW303_1812 directory run the following command using Python 3.9 or newer.

```text
python Research/check_build.py
```

The check uses a temporary folder. It compares all 21 generated files byte for byte with this release and validates every table in all four HW303 1812 BINs. The working folder is deleted at exit. Keep the distributed files intact for this check. Use a separate copy of the main folder for experimentation. The scripts use assertions, so leave Python optimization disabled.

**Inputs.zip** holds the nine comparison and control binaries, a reduced input manifest and the HW023 v2 parameter and conversion CSVs. The M3 target is read separately from Reference. Only the M3 1812-0MZ file matches the XDF target. The remaining files are for offline comparisons. See [Sources.csv](../Evidence/Sources.csv) for the role of each input. None of these files are executed.

## Reading the code

| File | Purpose |
|---|---|
| check_build.py | Creates a temporary reference tree and runs the steps in order |
| common.py | Reads the source records, checks SHA-256 identities and normalizes field byte order |
| c16.py | Scans the chosen C166-family program areas for instructions, calls and operands |
| lookup.py and trace.py | Find locator arguments, interpolation calls and register or RAM origins |
| layout.py and dataset.py | Apply piecewise HW023 correspondence with explicit gaps and changed records |
| catalog.py, descriptions.py and native.py | Construct the reviewed object set, names, descriptions and conversion metadata |
| pid_units.py | Checks the six diagnostic paths and records comparisons, selected inputs and indirect evidence |
| audit_axes.py and evidence.py | Reconcile lookup arguments, document alternate uses, replay the upper endpoint and write the audit CSVs |
| explorer.py and explorer.template | Build the offline HTML with embedded reference values |
| ../make_xdf.py and ../verify.py | Generate the XDF files and independently decode their XML against the references |

The correspondence and many role assignments include manual analysis. The scripts encode decisions for these exact inputs. They are unsuitable for automatic use on another software revision. The control-flow scan is a focused inspection tool and the upper-limit replay interprets only the observed path through the locator. Neither implements a general CPU emulator.

For the catalog, numbers in offset, site, target and RAM columns are hexadecimal. Numerical calibration values, lengths and dimensions are decimal. A vertical bar separates consecutive cells in row order. Labels in a static XDF are a snapshot. In the linked editions a breakpoint is a separate table whose object ID is referenced by other tables. Keep IDs unique when extending the definitions.
