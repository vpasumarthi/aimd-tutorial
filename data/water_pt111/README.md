---
orphan: true
---

# Pt(111)-water tutorial subset

This directory contains a temporal subset from the ElectroFace dataset entry
for the trajectory associated with Le *et al.* (2017).

- Dataset: Yong-Bin Zhuang, **ElectroFace**, version 4,
  <https://doi.org/10.12463/AI4EC/8NPZZC>
- Source file: `IF-Pt-111-225-H2O-X-AIMD_Le_2017_PhysRevLett.traj.zip`
- Associated publication: J. Le, M. Iannuzzi, A. Cuesta, and J. Cheng,
  *Phys. Rev. Lett.* **119**, 016801 (2017),
  <https://doi.org/10.1103/PhysRevLett.119.016801>
- Source method: CP2K AIMD, PBE-D3, NVT at 330 K, 0.5 fs time step
- System: Pt144 + 151 H2O in the complete published periodic cell
- Cell: 16.869, 16.869, 27.887 Angstrom with angles 90, 90, 120 degrees
- License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

`pt144_water151.extxyz.gz` retains every atom and selects every 34th source
frame: `0, 34, ..., 17068`. This gives 503 frames at 17 fs spacing over 8.534 ps
from a source containing 17,091 frames. The deposited PDB/XTC topology and
trajectory are decoded and represented
as gzip-compressed extended XYZ. The XTC omits box records, so the constant
periodic cell from the deposited PDB `CRYST1` record is applied to every frame.
XTC is a lossy compressed trajectory format,
and this derivative does not restore precision absent from the source. It is not
VASP output. Exact frame indices and transformations are recorded in
`pt144_water151.metadata.json`.

The source archive MD5 is `8709fadbac24b794885c5d634f019dd2`. The derivative
is suitable for density, orientation, and lateral pair-correlation tutorials.

Regenerate it with `scripts/make_pt_water_subset.py` after downloading the full
source archive to temporary storage. Attribution and this notice must accompany
redistributed copies or derivatives.
