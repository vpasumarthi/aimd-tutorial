---
orphan: true
---

# Bulk-water tutorial subset

This directory contains a temporal subset derived from **MD trajectories of bulk
water and of the water-vacuum interface** by Zhendong Guo, Francesco Ambrosio,
and Alfredo Pasquarello.

- Dataset: <https://doi.org/10.24435/materialscloud:2019.0030/v1>
- Source file: `Bulk_H2O_n64_trajectory.zip`
- Associated publication: F. Ambrosio, Z. Guo, and A. Pasquarello,
  *J. Phys. Chem. Lett.* **9**, 3212-3216 (2018),
  <https://doi.org/10.1021/acs.jpclett.8b00891>
- Source method: AIMD with rVV10 (`b = 9.3`) at 350 K
- System: 64 H2O in a 12.42 Angstrom cubic periodic cell
- License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

`bulk_water_64.extxyz.gz` contains source frames `0, 40, ..., 20000`, or
501 frames at 20 fs spacing over 10 ps. Every atom is retained. Coordinates are
wrapped into the published cell and the deposited XYZ is represented as
gzip-compressed extended XYZ. It is not VASP output. Exact machine-readable
details are in `bulk_water_64.metadata.json`.

The tracked derivative has SHA-256 checksum
`e8e49c7beeded0226aa705de7ca098ce5ddd5a2157baa33bf6b7ae7e5333186b`.
The same value is recorded as `output_sha256` in the metadata.
This checksum identifies the compressed bytes. Regeneration writes a new
checksum; gzip headers can change even when the trajectory content is unchanged.

The source archive contains 20,039 frames at 0.5 fs spacing. Its MD5 checksum is
`f31c68762326ff42a6146b3827ba8280`. The tutorial derivative is suitable for RDF
and qualitative MSD demonstrations, but its short, thinned time series is not a
converged transport calculation.

From the repository root, regenerate the derivative after downloading the
source archive to temporary storage. Pass `--metadata` because the tracked
metadata filename is not the script default.

```bash
python3 scripts/make_bulk_water_subset.py \
  /tmp/Bulk_H2O_n64_trajectory.zip \
  data/bulk_water/bulk_water_64.extxyz.gz \
  --metadata data/bulk_water/bulk_water_64.metadata.json
```

Verify the tracked bytes against the recorded checksum with only Python's
standard library:

```bash
python3 - <<'PY'
import hashlib
import json
from pathlib import Path

data = Path("data/bulk_water/bulk_water_64.extxyz.gz")
metadata = Path("data/bulk_water/bulk_water_64.metadata.json")
actual = hashlib.sha256(data.read_bytes()).hexdigest()
expected = json.loads(metadata.read_text())["output_sha256"]
assert actual == expected, f"SHA-256 mismatch: {actual} != {expected}"
print(actual)
PY
```

Attribution and this notice must accompany redistributed copies or derivatives.
