# Ab Initio Molecular Dynamics Tutorial

A hands-on tutorial for setting up, running, and analyzing ab initio molecular
dynamics (AIMD) simulations with VASP, ASE, and pymatgen. It is built with
Jupyter Book and published to GitHub Pages.

**Live site:** https://vpasumarthi.github.io/aimd-tutorial/

## What it covers

Three self-contained tutorials pair VASP input sketches for HPC work with
Python analysis that runs locally or in Colab:

1. **Bulk liquid water** (`notebooks/01_bulk_water.ipynb`): a 64 H2O setup,
   radial distribution functions, validated periodic unwrapping, and a
   qualitative mean squared displacement analysis.
2. **Water on Pt(111)** (`notebooks/02_water_on_pt111.ipynb`): metal-water slab
   setup at a minimal scale, followed by density, orientation, and lateral-RDF
   analysis of a published Pt144 + 151 H2O trajectory.
3. **Constrained MD / Blue-Moon ensemble** (`notebooks/03_constrained_md.ipynb`):
   correct ICONST and REPORT syntax, defensive `b_m>` parsing, and integration
   of clearly labeled synthetic example data.

## What needs VASP/HPC vs. Colab/local

The AIMD simulations themselves run with VASP on an HPC cluster. Everything else
(structure setup and all trajectory analysis) runs in Google Colab or locally
with the Python stack in `requirements.txt`. See the landing page (`intro.md`)
for the full breakdown. Compact, openly licensed trajectory subsets and
synthetic constrained-MD excerpts are included in `data/`.

## Build locally

```bash
# 1. Install dependencies (Python 3.11 or newer)
pip install -r requirements.txt

# 2. Build the book
jupyter-book build .

# 3. Open the rendered site
open _build/html/index.html
```

The build executes all three notebooks from their cleared source state and
stops on execution errors. The included tutorial data must be present.

To check links:

```bash
jupyter-book build . --builder linkcheck
```

## Deployment

Pushes to `main` trigger the GitHub Actions workflow in
`.github/workflows/deploy.yml`, which builds the book and publishes
`_build/html` to GitHub Pages at the live site URL above.

## Data and VASP notes

- VASP is licensed software and is not run in the notebooks or in Colab.
- No VASP binaries, POTCAR data, or proprietary VASP outputs are shipped.
- Bulk-water and Pt-water analyses use documented CC BY 4.0 temporal subsets
  in compressed extended XYZ, not files presented as VASP output.
- Constrained-MD analysis uses synthetic, format-authentic REPORT excerpts.
- Reproducible data-generation scripts and exact provenance are in `scripts/`
  and the README beside each dataset.
