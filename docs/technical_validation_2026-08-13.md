---
orphan: true
summary: "Scientific validation of the three AIMD tutorial notebooks, their input sketches, analysis formulas, data, and provenance."
read_when:
  - "revising the AIMD tutorial notebooks"
  - "reviewing VASP templates or Blue-Moon analysis"
  - "preparing the tutorial for scientific review"
---

# Technical validation, 2026-08-13

## Decision

The August audit identified two bounded corrections. Current publication
readiness depends on the dated revalidation below. In the current worktree: the Blue-Moon uncertainty
propagation now uses the full cumulative-trapezoid coefficient for each window,
and both tracked public trajectory derivatives now carry portable SHA-256
provenance.

No defect was established in the bulk RDF normalization, MSD unit conversion,
surface density normalization, orientation Jacobians, lateral RDF
normalization, or Blue-Moon gradient estimator. The VASP inputs remain sketches,
not validated production defaults.

## Resolved corrections

### Resolved P1: Blue-Moon integration uncertainty under-counted the shared interior-window coefficient

**Where:** `notebooks/03_constrained_md.ipynb`, JSON cell 11, under
"Integrate the free-energy gradient."

**Pre-fix evidence:** `gradient_errors` is one standard error per constrained
window. The earlier code assigned a variance to each trapezoid and then summed
those segment variances:

```python
segment_variances = (0.5 * segment_widths) ** 2 * (
    gradient_errors[:-1] ** 2 + gradient_errors[1:] ** 2
)
delta_a_error[1:] = np.sqrt(np.cumsum(segment_variances))
```

Adjacent trapezoids share an endpoint gradient. Under the notebook's stated
independent-window assumption, an interior gradient has coefficient
`(dx[j-1] + dx[j]) / 2` in the cumulative integral. Its variance contribution
must therefore use the square of that combined coefficient. The earlier code
instead added the two squared half-width coefficients separately. For uniform
spacing, it assigned one half of the correct variance to every interior window.

**Resolution:** `notebooks/03_constrained_md.ipynb`, JSON cell 11, now constructs
the full coefficient of every window gradient at each cumulative endpoint and
evaluates `sum((weight * gradient_error) ** 2)`. The accompanying prose states
the independent-window assumption and explains why adjacent half-width
coefficients are added before squaring. An embedded deterministic regression
check verifies variances `[0.0, 0.5, 1.5, 2.5, 3.5]` for unit spacing and unit
uncertainties. Independent local verification parsed the notebook JSON and
matched the helper against an explicit coefficient-matrix calculation on both
uniform and nonuniform grids. A block bootstrap that integrates one block
estimate from every window would still be better if cross-window covariance is
defined.

**What would falsify this issue:** evidence that `gradient_errors` represents
independent segment-integral errors rather than the per-window block standard
errors produced in JSON cell 9. The current data flow shows that it is per
window.

### Resolved P2: Distributed public derivatives lacked recorded derivative checksums

**Where:**

- `data/bulk_water/README.md`
- `data/bulk_water/bulk_water_64.metadata.json`
- `data/water_pt111/README.md`
- `data/water_pt111/pt144_water151.metadata.json`

**Pre-fix evidence:** both metadata files recorded the source archive MD5 and the
transformations, but neither recorded a checksum for the tracked `.extxyz.gz`
derivative. A targeted search found no derivative checksum in either data
directory. The derivative checksums measured during the audit were:

```text
e8e49c7beeded0226aa705de7ca098ce5ddd5a2157baa33bf6b7ae7e5333186b  data/bulk_water/bulk_water_64.extxyz.gz
50dab8202e942e797cd6fd2691e76c7760ab6fb322069be59bca5c1aee3f6c1a  data/water_pt111/pt144_water151.extxyz.gz
```

Measured with:

```bash
shasum -a 256 data/bulk_water/bulk_water_64.extxyz.gz \
  data/water_pt111/pt144_water151.extxyz.gz
rg -n 'source_archive_md5|sha256|checksum' \
  data/bulk_water data/water_pt111 --glob '*.md' --glob '*.json'
```

**Resolution:** the following files now record, generate, or document the
derivative checksums:

- `data/bulk_water/bulk_water_64.metadata.json`
- `data/bulk_water/README.md`
- `scripts/make_bulk_water_subset.py`
- `data/water_pt111/pt144_water151.metadata.json`
- `data/water_pt111/README.md`
- `scripts/make_pt_water_subset.py`

Each metadata file now has `output_sha256`. Each generation script computes it
after writing the derivative. Each README gives the exact repository-root
regeneration command, including `--metadata`, and a standard-library
verification command. Local verification recomputed both SHA-256 values and
matched them to the metadata and README values. Git blob comparison also showed
that the two tracked `.extxyz.gz` derivatives themselves did not change.

**What would falsify this issue:** a canonical manifest elsewhere that records
these exact derivative bytes and is shipped with exported copies. Git protects
repository history, but no such portable manifest was found in this repo.

## Review questions, not confirmed defects

### Define the Pt reference plane from a layer, not one extreme atom

**Where:** `notebooks/02_water_on_pt111.ipynb`, JSON cell 10,
`surface_geometry()`.

The prose says distances are measured from the "top Pt plane," while the code
uses `np.max(pt_unwrapped)`, the highest individual Pt atom. If surface Pt atoms
move, this makes density and layer membership follow an extreme value rather
than a plane and can add frame-dependent jitter.

**Proposed check:** identify the top crystallographic layer once, track those
atoms, and compare its mean or fitted plane against the current maximum for all
frames. Change the definition only if the difference is material relative to
the density-bin width or the 3.5 Angstrom layer boundary.

**Resolution that would remove the concern:** show that the source Pt layers are
fixed and coplanar, or that the maximum-to-layer-plane difference is negligible
for every analyzed frame.

### Decide whether the VASP sketches need conservative force defaults

**Where:**

- `notebooks/01_bulk_water.ipynb`, JSON cell 3
- `notebooks/02_water_on_pt111.ipynb`, JSON cell 6
- `notebooks/03_constrained_md.ipynb`, JSON cell 3

All three use `PREC = Normal`, `EDIFF = 1E-5`, and `LREAL = Auto`. Tutorial 2
also uses a three-layer Pt slab and `ISMEAR = 1`, `SIGMA = 0.2`. The notebooks
correctly call these teaching sketches and tell readers to converge the relevant
settings. The unresolved product decision is whether a practical beginner
tutorial should instead start from more conservative force settings or provide
an explicit force-drift validation checklist.

**Proposed check:** on a licensed local installation, compare force and energy
drift against tighter precision, reciprocal-space projection, electronic
convergence, slab thickness, k-point, and smearing choices. No VASP calculation
was authorized or run in this audit.

**Resolution that would remove the concern:** local convergence evidence showing
the sketches meet a stated force and drift tolerance, or a clear statement that
they are syntax-only examples and must not be launched unchanged.

### Replace fixed equilibration fractions with source-specific evidence when available

**Where:** Tutorials 1 and 2 use
`analysis_start = max(1, int(0.10 * len(trajectory)))`.

The ten-percent discard is transparent and harmless for demonstrating code, but
it is not itself an equilibration test. Tutorial 1 also states correctly that
the deposited energy trace cannot replace temperature or conserved-quantity
checks.

**Proposed check:** determine whether the deposited trajectories are already
production segments. If not, document an equilibration criterion from the
source data. Preserve the current qualitative labels if that evidence is not
available.

**Resolution that would remove the concern:** source documentation establishing
that the entire deposited sequence is equilibrated production data.

### Treat eight-block standard errors as illustrative

**Where:** `notebooks/03_constrained_md.ipynb`, JSON cell 9,
`block_ratio_error()`.

The ratio-of-sums structure is preserved correctly, but eight blocks are chosen
without an autocorrelation or block-length plateau test. The notebook already
labels the synthetic analysis as a workflow demonstration.

**Proposed correction:** state that the eight-block error is illustrative, or
show standard error versus block length before applying the method to research
data.

**Resolution that would remove the concern:** a plateau in the uncertainty over
several block lengths longer than the integrated autocorrelation time.

## Checks reported by the August audit

- **Bulk RDF:** JSON cell 9 uses unordered `N(N-1)/2` normalization for like
  species, `N_A N_B` for unlike species, shell volumes, frame volumes, and
  periodic minimum-image distances. Intramolecular O-H and H-H peaks are
  disclosed.
- **Bulk MSD:** JSON cells 11 and 13 require a fixed cell, reject ambiguous
  saved-frame steps, round-trip check rewrapping, average over time origins,
  and use the correct conversion `1 Angstrom^2/fs = 0.1 cm^2/s`. The short,
  thinned result is labeled qualitative.
- **Surface density:** Tutorial 2 JSON cell 12 divides atomic counts by frames,
  lateral area, and bin width, so the stated Angstrom$^{-3}$ number density is
  dimensionally correct.
- **Orientation:** Tutorial 2 JSON cells 13-14 use signed dipole cosine and
  absolute plane-normal cosine. The isotropic reference densities of 0.5 on
  `[-1, 1]` and 1 on `[0, 1]` are correct. Molecules failing the nearest-O and
  1.30 Angstrom checks are excluded and counted.
- **Lateral RDF:** Tutorial 2 JSON cells 15-16 use in-plane displacements,
  unordered pair counts, fluctuating per-frame occupancy, annular area, and
  lateral cell area. The `r_max < half the shortest lateral repeat` guard keeps
  the plotted range inside the unique-image radius for this 120-degree cell.
- **Blue-Moon mean gradient:** Tutorial 3 JSON cell 7 computes the documented
  ratio of the summed weighted field to summed `|Z|^(-1/2)` field. The parser
  rejects missing, malformed, non-finite, and undersampled inputs and explicitly
  limits itself to one constrained coordinate.
- **Synthetic reproducibility:** every one of the 11 tracked REPORT files has
  160 `b_m>` records. Regeneration with Python 3 produced byte-identical files:

  ```bash
  python3 scripts/make_synthetic_reports.py \
    /tmp/aimd-synthetic-validation-20260813
  for f in data/constrained_md/REPORT_*.synthetic; do
    cmp "$f" "/tmp/aimd-synthetic-validation-20260813/${f##*/}"
  done
  ```

- **Licensing boundary:** the notebooks distinguish setup sketches from public
  analysis trajectories, label the synthetic REPORT files repeatedly, and do
  not ship VASP, POTCAR, or proprietary VASP output.

## August execution limits (historical)

The notebooks were not independently executed in this sandbox. The local
command below failed before starting a kernel because the sandbox prohibits the
local socket bind used by Jupyter:

```bash
jupyter nbconvert --to notebook --execute --ExecutePreprocessor.timeout=600 \
  --output-dir=/tmp/aimd-validation-executed notebooks/*.ipynb
```

The failure was `PermissionError: [Errno 1] Operation not permitted` from
`jupyter_client` while selecting a kernel port. This is an environment limit,
not a notebook failure. The roadmap records a clean warnings-as-errors build on
2026-08-08; this audit did not independently reverify that build.

## Revalidate the corrections, 2026-10-10

This review starts from local HEAD
`cbcf08f8a5c78f6aa0b2f7bd6bf906930c52467c` and the actual seven-file worktree
diff, plus this previously untracked document. The August findings above are
historical context, not evidence for the checks below. No commit, push, or
deployment is authorized by this review.

### Check the scientific calculation

For cumulative endpoint `k`, the first gradient has coefficient `dx[0]/2`,
the last has coefficient `dx[k-1]/2`, and each interior gradient `j` has
coefficient `(dx[j-1] + dx[j])/2`. Since the integral is a linear combination
of gradients, its variance is `w.T @ Cov(gradient) @ w`. Under the independent
window assumption, this reduces to `sum((w * gradient_error)**2)`.
The notebook helper computes that expression. This is a direct mathematical
derivation, not a conclusion borrowed from the earlier audit.

`scripts/validate_corrections.py` extracts the actual notebook helper and uses
SciPy integration of basis vectors as an independent reference. Measured results:

- Unit grid/unit errors: variances `[0, 0.5, 1.5, 2.5, 3.5]`.
- Nonuniform grid `[0, 0.2, 0.9, 2, 5]` with errors `[1, 0, 2, 3, 0.5]`:
  variances `[0, 0.01, 0.5, 5.9725, 41.635]`.
- Two windows `[0, 2]` with errors `[3, 4]`: final variance `25`.
- All-zero errors on an increasing grid: all-zero propagated errors.
- Empty, single-point, multidimensional, mismatched, repeated, decreasing,
  negative-error, NaN, and infinity inputs: `ValueError`.

Before this review's finite-value guard, direct execution returned `[0, nan]`
for `x=[0, nan]`, and `[0, inf]` for errors `[1, inf]`. The guard resolves that
bounded failure. The prose now identifies the band as pointwise one-standard-error
sampling uncertainty, states that cumulative endpoints remain correlated, and
excludes quadrature error. The eight-block standard error is explicitly
illustrative. No uncertainty model for research data is established here.

For the shipped 11 synthetic windows, each has 140 production records after the
20-record discard. Direct execution of the notebook's statistics functions gives
final integrated mean `-0.03676575747498341`; the previous propagation gives
standard error `0.015100927525715527`, and the correction gives
`0.021206185103935883`. The mean is unchanged. These numbers retain the
notebook's illustrative units and must not be interpreted as VASP results.

The estimator and REPORT field order were independently checked against the
[official VASP documentation](https://vasp.at/wiki/Blue_moon_ensemble_calculations).
The numerical reference uses the installed SciPy 1.16.0 implementation, whose
[documentation](https://docs.scipy.org/doc/scipy-1.16.0/reference/generated/scipy.integrate.cumulative_trapezoid.html)
defines the cumulative trapezoid operation.

### Check the derivative provenance and generators

The same validation script independently hashes both tracked compressed files,
matches metadata and README checksums, and compares their complete bytes with
`git show HEAD:<path>`. Both derivatives are unchanged. It reads the actual files
and verifies all selected frame indices and timestamps: 501 bulk frames at
20 fs spacing, and 503 Pt-water frames at 17 fs spacing.

Both generator entry points are tested with temporary fixtures. The source
decoders are mocked, while the compressed ASE writer, metadata path handling,
and SHA-256 computation are real. The emitted hashes match the files written.
Both reject an incorrect source MD5 before creating outputs. The hash helpers
also pass empty-file and multi-chunk-file checks. REPORT checks reject missing,
short, malformed, nonnumeric, and nonfinite data, a zero denominator, and too few
records for eight blocks.

The public source metadata APIs independently report:

| Source archive | Bytes | Source checksum |
| --- | ---: | --- |
| `Bulk_H2O_n64_trajectory.zip` | 83,218,682 | `md5:f31c68762326ff42a6146b3827ba8280` |
| `IF-Pt-111-225-H2O-X-AIMD_Le_2017_PhysRevLett.traj.zip` | 51,359,988 | `MD5:8709fadbac24b794885c5d634f019dd2` |

Sources: [Materials Cloud record API](https://archive.materialscloud.org/api/records/05j11-ky482)
and [ElectroFace dataset API](https://dataverse.ai4ec.ac.cn/api/datasets/:persistentId/?persistentId=doi:10.12463/AI4EC/8NPZZC).
The ElectroFace response is version 4.1. Materials Cloud reports CC BY 4.0.
Raw responses are saved in `/tmp/aimd-validation-20261010/materialscloud-source.json`
and `electroface-source.json`. No source archive was downloaded. Full regeneration
from upstream XYZ/PDB/XTC is therefore not independently revalidated.

The tracked gzip headers include timestamps and filenames. SHA-256 identifies
those compressed bytes, not just the decompressed coordinates. Both READMEs now
explain that regeneration can produce a new checksum even if the trajectory
content stays unchanged. The new script code hashes after the writer closes.

### Repeat the local checks

The working runtime is `/Users/vish/miniconda3/envs/py313/bin/python3`, Python
3.13.7. The 11 installed build/analysis packages match their pins in
`requirements.txt`. `nglview` is absent, and no notebook imports it.
MDAnalysis 2.9.0 from `scripts/requirements-data.txt` is also installed. The
deployment workflow uses Python 3.11, which is not exercised by these local runs.

Run sequentially from the repository root:

```bash
export PATH=/Users/vish/miniconda3/envs/py313/bin:$PATH
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export MPLCONFIGDIR=/tmp/aimd-validation-20261010/mpl
export IPYTHONDIR=/tmp/aimd-validation-20261010/ipython
mkdir -p "$MPLCONFIGDIR" "$IPYTHONDIR" /tmp/aimd-validation-20261010/executed
python3 scripts/validate_corrections.py
jupyter nbconvert --to notebook --execute --ExecutePreprocessor.timeout=600 \
  --output-dir=/tmp/aimd-validation-20261010/executed \
  notebooks/03_constrained_md.ipynb
jupyter nbconvert --to notebook --execute --ExecutePreprocessor.timeout=600 \
  --output-dir=/tmp/aimd-validation-20261010/executed \
  notebooks/01_bulk_water.ipynb notebooks/02_water_on_pt111.ipynb
```

Measured: `validate_corrections.py` reports `Ran 5 tests in 79.372s ... OK`.
All three executed notebooks have non-null sequential execution counts and no
error outputs: six bulk-water cells, eight Pt-water cells, and six constrained-MD
cells. The initial sandboxed nbconvert attempt failed on a local socket bind;
the authorized retries outside the sandbox complete using real Jupyter kernels.
Execution outputs stay under `/tmp`; tracked notebooks are not replaced with them.

Fresh build command:

```bash
jupyter-book build . --path-output /tmp/aimd-validation-20261010/book \
  --all -W -n --keep-going
```

Measured exit status: `0`, with `build succeeded.` and no warning/error diagnostic.
The build executes notebooks again in sequence: bulk water in 72.66 seconds,
Pt-water in 210.47 seconds, and constrained MD in 4.97 seconds. The HTML output is
`/tmp/aimd-validation-20261010/book/_build/html/`. The document has `orphan: true`
so the validation record can build outside the tutorial table of contents.

The rendered constrained-MD page was inspected in the in-app browser, served
with `python3 -u -m http.server 0 --bind 127.0.0.1 --directory
/tmp/aimd-validation-20261010/book/_build/html`. Its uncertainty explanation,
syntax-highlighted helper, gradient error bars, integrated uncertainty band, and
convergence plots are readable. All three local figure assets load successfully.
Light and dark code contrast was verified on a fresh localhost origin. The first
preview on port 8765 had an empty theme attribute and uninitialized scripts;
the same generated files initialized correctly on port 61877, without changing
site files. The first preview is not evidence of a source defect.

Rendered provenance URLs match the official VASP page, the two dataset DOIs,
associated paper DOIs, and the CC BY 4.0 license URL. The rendered data READMEs
include the derivative hashes, regeneration commands, and verification snippets.
The API checks above establish source archive checksums, not paper methodology
validation or full archive decoding.

Additional measured checks:

- `git diff --check`: exit `0`.
- `nbformat.validate(nbformat.read(path, as_version=4))` for all three source
  notebooks: valid. `py_compile.compile(path, doraise=True)` for the two
  generators and validation script: valid.
- `python3 scripts/make_synthetic_reports.py
  /tmp/aimd-validation-20261010/synthetic`, followed by `read_bytes()` equality
  for every tracked REPORT against its generated counterpart: all 11 files
  byte-identical.
- `git ls-remote origin refs/heads/main`: remote main remains
  `cbcf08f8a5c78f6aa0b2f7bd6bf906930c52467c`, matching local HEAD.

The logs are `corrections-tests.log`, `constrained-execution.log`,
`broader-execution.log`, and `book-build.log` under
`/tmp/aimd-validation-20261010/`. These temporary artifacts are evidence from
this run, not files for publication. The validation script is the repeatable
test entry point.

### Commit and publish only after explicit authorization

The bounded corrections are ready for publication: the independent-window
formula and its failure checks pass, the data are unchanged, all notebooks
execute, and the book builds. Remaining limits are full upstream regeneration,
research-grade sampling/covariance validation, VASP execution, and the workflow's
Python 3.11 environment. None of those is claimed as tested by this local review.

After explicit authorization, recheck status and remote main for concurrent
changes. Stage only the nine reviewed files, inspect the staged diff, and commit:

```bash
git diff --check
git add data/bulk_water/README.md data/bulk_water/bulk_water_64.metadata.json \
  data/water_pt111/README.md data/water_pt111/pt144_water151.metadata.json \
  notebooks/03_constrained_md.ipynb \
  scripts/make_bulk_water_subset.py scripts/make_pt_water_subset.py \
  scripts/validate_corrections.py docs/technical_validation_2026-08-13.md
git diff --cached --stat
git diff --cached
git commit -m "fix: correct Blue-Moon uncertainty and record derivative checksums"
```

Publication requires a separate explicit instruction to run `git push origin
main`. `.github/workflows/deploy.yml` builds and deploys GitHub Pages on a push
to main. Verify that workflow's build/deploy result after publication. Do not
commit executed notebook copies, build output, or downloaded source archives.
