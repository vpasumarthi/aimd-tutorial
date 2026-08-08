---
orphan: true
---

# Synthetic constrained-MD REPORT excerpts

Files named `REPORT_*.synthetic` are deterministic synthetic teaching data.
They were not produced by VASP and must not be used as research results. Their
`>Blue_moon` headers and `b_m>` records reproduce the documented REPORT field
layout for a single constrained coordinate.

Each of 11 windows from 1.00 to 2.00 Angstrom contains 160 correlated samples.
The first 20 samples are discarded by the notebook. Regenerate all files with
`scripts/make_synthetic_reports.py`.

Format references:

- <https://vasp.at/wiki/ICONST>
- <https://vasp.at/wiki/Blue_moon_ensemble_calculations>
