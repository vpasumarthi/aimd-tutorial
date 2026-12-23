# Constrained MD: samples and your own outputs

The [analysis notebook](../notebooks/03_constrained_md.ipynb) has two routes. Both use the same parser and estimators. Neither connects to a cluster or executes VASP.

## Bundled sample route

Open the notebook from a repository checkout and run all cells with `ROUTE = "sample"` and `MANIFEST = None`. It loads `data/constrained_md/sample.json`, which lists 11 deterministic synthetic windows from 1.00 to 2.00 angstrom. Each contains 160 records, with 20 discarded. These are teaching signals, not simulated free energies. Real Pt-water trajectories elsewhere in this repository do not validate this profile.

In Colab, the notebook downloads the manifest and sample REPORT files from the repository's published `main` branch. Until these changes are published, use a local checkout or copy the edited checkout into a cloud workspace and set `MANIFEST` in the configuration cell to the checkout's absolute `data/constrained_md/sample.json` path. No upload or publication is performed by this workflow.

## Prepare and run your system on HPC

1. Create one directory per distance. Copy the saved [INCAR](../inputs/constrained_md/INCAR), [ICONST](../inputs/constrained_md/ICONST), and [KPOINTS](../inputs/constrained_md/KPOINTS) templates into each directory. Review electronic convergence, cutoff, sampling, thermostat, temperature, timestep, and run length for your system. The Gamma-only mesh is a starting example, especially unsuitable as an assumed converged metallic slab mesh.
2. Supply a physically prepared POSCAR for each target distance. The saved ICONST contains `<O_INDEX_1_BASED>` and `<H_INDEX_1_BASED>` placeholders and is deliberately invalid until you replace both with indices from the final POSCAR order. Replace the INCAR `SYSTEM` placeholder too. The notebook's `R 1 3 0` is a syntax example only. Use exactly one primitive `R i j 0` constraint. Check the initial minimum-image distance against the manifest's `xi`. Editing ICONST does not set the target distance. Relax surrounding atoms appropriately and equilibrate each window. A generic POSCAR is deliberately not supplied because it would imply an unvalidated molecular environment and reaction path.
3. Supply your licensed POTCAR with species in POSCAR order. Check that your installed VASP supports constrained MD and `LBLUEOUT`. Keep the same physical model, temperature and coordinate definition across windows. See the [VASP Blue-Moon output documentation](https://vasp.at/wiki/Blue_moon_ensemble_calculations) and [ICONST documentation](https://vasp.at/wiki/ICONST).
4. Use your site's existing scheduler script, modules, MPI launcher, allocation and walltime. Run from the individual window directory using the site's documented VASP command. The repository supplies no universal submission script: those settings depend on the installation. Inspect scheduler logs and OUTCAR for successful completion, electronic convergence and constraint stability before analyzing.
5. After completion, use your existing approved transfer method to retrieve full `REPORT` files with their headers intact. Also retain each window's INCAR, ICONST, POSCAR, CONTCAR, OUTCAR and job log for provenance. The following is a command example to adapt and run yourself, not an action executed by the notebook:

   ```bash
   # Substitute your existing host alias and actual run location.
   rsync -av cluster-alias:/path/to/completed/windows/ /local/path/my_run/
   ```

   Retrieve only the required files if the run directories contain large wavefunctions. Keep restarts separate until you verify chronology, overlapping samples, constraint identity and equilibration. Do not concatenate unrelated windows or strip the Blue-Moon section headers.

## Configure the user route

Copy [user.example.json](../inputs/constrained_md/user.example.json) to `/local/path/my_run/analysis.json`. Replace the provenance placeholder with system, temperature, VASP version, run IDs and output sampling interval. Update the window list, measured starting distances, paths, discarded record counts, block count, minimum production count and convergence window. Paths can be absolute or relative to this manifest. For example:

```text
my_run/
  analysis.json
  window_1.00/REPORT
  window_1.10/REPORT
```

Edit only the dedicated configuration cell: set `ROUTE = "user"` and `MANIFEST = "/local/path/my_run/analysis.json"`, then restart the kernel and run all cells. Use the same approach for files already placed in a Colab runtime. No sample fallback occurs. A minimum of two strictly increasing, positive distances is required; arbitrary spacing and filenames are supported. Per-window equilibration cutoffs count records, not time. At least two records per block and the configured minimum production count must remain.

The implementation cells need no edits for supported user files.

This analysis assumes a single primitive distance in angstrom and gradients in eV/angstrom for user data, giving integrated energies in eV. Confirm those conventions for the installed VASP and chosen coordinate. Complex coordinates, multiple constraints and alternate units require a different analysis. The parser rejects multiple rows per Blue-Moon section; it cannot detect every misdeclared physical setup. Synthetic markers are rejected in the user route, but absence of a marker is not proof of real simulation provenance.

The sign follows the [VASP Blue-Moon definition](https://vasp.at/wiki/Blue_moon_ensemble): the ratio of the last and second `b_m>` columns is `dA/dxi`. Integrate it with a positive sign from the smallest distance; do not negate it as a mechanical force. The first window defines zero energy. No unit conversion or additional radial/Jacobian correction is applied. A differently defined radial potential of mean force needs a separate derivation. The template thermostat settings are examples consistent with the [constrained-MD setup documentation](https://vasp.at/wiki/Constrained_molecular_dynamics), not validated parameters for your system.

## Reproducible local or cloud execution

For this notebook alone, Python 3.13 with the following analysis dependencies is sufficient. From a checkout containing these changes:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-analysis.txt
OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg MPLCONFIGDIR=/tmp/aimd-mpl python scripts/validate_constrained_md.py
```

For interactive work, install JupyterLab in that environment and open `notebooks/03_constrained_md.ipynb`. For the full book, install `requirements.txt` and run `jupyter-book build .`. The full book has more dependencies and executes all notebooks. Use a single process on an 8 GB machine. The focused validator executes the sample notebook and a generated user-route fixture without network access, submissions or VASP. It also checks invalid input behavior and analytical reference values. It is not validation against a completed physical VASP simulation. A cloud environment needs the checkout, Python dependencies and any user outputs explicitly placed there by their owner; no credentials or automated cluster connection are required.

### Local validation checkpoint

Validated with Python 3.13.7, NumPy 2.4.4, SciPy 1.16.0 and Matplotlib 3.10.0:

- Eight focused tests passed after the acceptance review, including execution of the sample and generated user-route analysis cells. All 11 sample windows retained 140 records each. The three-window fixture recovered gradients `[1, 2, 3]` and integrated energies `[0, 0.45, 1.95]` on an uneven grid.
- Five existing correction/provenance tests passed before the acceptance review; they were not rerun because this review did not change their covered estimators or data. Bundled real water and Pt-water trajectory bytes remained identical to HEAD.
- Notebook schema and `git diff --check` passed. Static Jupyter Book rendering completed without warnings and copied all four downloadable template/configuration files.
- Full executed Jupyter Book acceptance passed after permission was granted through the supported elevated-execution flow for local kernel socket binding. All 21 code cells ran: bulk water 6/6 with four figures, Pt-water 8/8 with four figures, and constrained MD 7/7 with three figures. The final build reported no warnings, and executed notebooks contained no error or stderr outputs. The constrained-MD result retained the synthetic banner and 140 production records for each of 11 windows.

No physical VASP run, cluster operation, upload, commit, push or publication was performed. The public Colab route requires these local files to be published first, or an explicitly supplied checkout as described above.

### Practical acceptance checks

1. Restart the notebook and run the default sample route. Confirm the synthetic banner, 11 windows, 140 retained records per window and three figures.
2. Place your full REPORT files beside an edited manifest. Change only the dedicated configuration cell and JSON settings. Confirm each printed absolute file path, discard count, units and provenance before interpreting figures. The title deliberately says provenance is unverified.
3. Temporarily point one manifest entry at a nonexistent file. Execution should stop with that path, without downloading or substituting sample data. Restore the path and rerun from a fresh kernel.
4. Before any external VASP run, replace both ICONST placeholders and the INCAR system identifier; supply POSCAR, POTCAR and your site's job script. Confirm target distances and atom ordering. These analysis tests do not establish that this physical setup is runnable or converged.
5. To reproduce the completed kernel-based check, use the bounded-thread build command below in an environment permitting Jupyter kernels. Colab downloads and real user REPORT validation remain separate acceptance steps, requiring published files and actual user outputs respectively.

### Executed-book command and permission history

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 MPLBACKEND=module://matplotlib_inline.backend_inline MPLCONFIGDIR=/tmp/aimd-mpl jupyter-book build . --all
```

The original restricted command, `OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg MPLCONFIGDIR=/tmp/aimd-mpl jupyter-book build .`, failed with `PermissionError: [Errno 1] Operation not permitted` at `jupyter_client/connect.py`, `tmp_sock.bind((ip, 0))`. The later supported permission request was granted; no permission denial was bypassed. The first permitted build executed successfully but `Agg` suppressed notebook figures. The final command above corrected the backend and forced re-execution of all notebooks, producing all 11 figures. Numerical-library thread counts stayed at one. The repository's forced-execution configuration was unchanged.

The final per-notebook execution times were 24.70 seconds (bulk water), 118.90 seconds (Pt-water), and 3.19 seconds (constrained MD). This verifies execution against bundled data and the local kernel environment, not scientific convergence, remote cluster access, public Colab downloads or real user VASP REPORT files.
