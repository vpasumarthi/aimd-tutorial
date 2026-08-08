# Ab Initio Molecular Dynamics Tutorial

A hands-on guide to setting up, running, and analyzing AIMD simulations using VASP, ASE, and pymatgen.

## Tutorials

1. **Bulk Liquid Water**: Set up NVT AIMD for 64 H₂O, then analyze an openly licensed 64-water trajectory with RDF and qualitative MSD calculations.
2. **Water on Pt(111)**: Build a minimal Pt₁₂ + 10 H₂O teaching model, then analyze a published production-scale Pt₁₄₄ + 151 H₂O trajectory.
3. **Constrained MD / Blue-Moon Ensemble**: Learn correct ICONST and REPORT syntax, then integrate clearly labeled synthetic Blue-Moon data.

## Prerequisites

- Familiarity with DFT and VASP
- Basic Python (NumPy, Matplotlib)
- Access to an HPC cluster for running VASP

## What needs VASP/HPC vs. what runs in Colab/local

The actual AIMD simulations run with VASP, which is licensed software meant for an HPC cluster. The notebooks never run VASP in the browser or in Colab. Structure setup and all included analysis run in Google Colab or locally with the Python stack in `requirements.txt`.

**Requires VASP on HPC:**
- Running new AIMD simulations and producing original VASP outputs. The notebooks provide practical input sketches, but no POTCAR is included or redistributed.

**Runs in Colab or locally (no VASP):**
- Structure setup, such as building the minimal Pt(111)-water model in Tutorial 2.
- All trajectory analysis and plotting: radial distribution functions, mean squared displacement, and diffusion (Tutorial 1); density profiles and water orientation (Tutorial 2); and Blue-Moon mean-force integration and convergence checks (Tutorial 3).

The bulk-water and Pt-water notebooks read compact temporal subsets of public CC BY 4.0 datasets stored as compressed extended XYZ. They are explicitly documented as converted analysis data, not VASP output. The constrained-MD notebook uses synthetic, format-authentic REPORT excerpts and labels them accordingly.

## Getting started

Browse the tutorials in the sidebar, or open any notebook directly in Google Colab. Data provenance, licensing, frame selection, transformations, and regeneration scripts are included in the repository.
