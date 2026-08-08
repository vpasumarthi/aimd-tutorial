#!/usr/bin/env python3
"""Regenerate the deterministic, format-authentic synthetic REPORT excerpts."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np


WINDOWS = np.round(np.arange(1.0, 2.01, 0.1), 2)
N_SAMPLES = 160


def target_gradient(xi: float) -> float:
    """Smooth illustrative gradient with two basins and one barrier."""
    return 30.0 * (xi - 1.10) * (xi - 1.50) * (xi - 1.90)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20260731)
    for xi in WINDOWS:
        lines = [
            "# SYNTHETIC TUTORIAL EXCERPT. NOT PRODUCED BY VASP.\n",
            f"# Illustrative constrained coordinate xi = {xi:.2f} angstrom\n",
        ]
        noise = np.zeros(N_SAMPLES)
        innovations = rng.normal(scale=0.22, size=N_SAMPLES)
        for index in range(1, N_SAMPLES):
            noise[index] = 0.72 * noise[index - 1] + innovations[index]

        for sample in range(N_SAMPLES):
            zeta = 0.92 + 0.025 * np.sin(0.17 * sample + xi)
            gkt = 0.035 * np.cos(0.11 * sample + 2.0 * xi)
            lam = target_gradient(float(xi)) + noise[sample] - gkt
            weighted = zeta * (lam + gkt)
            lines.extend(
                [
                    f"# MD step {sample + 1}\n",
                    ">Blue_moon\n",
                    "       lambda        |z|^(-1/2)    GkT           |z|^(-1/2)*(lambda+GkT)\n",
                    f"  b_m> {lam: .6E} {zeta: .6E} {gkt: .6E} {weighted: .6E}\n",
                ]
            )

        path = args.output_dir / f"REPORT_{xi:.2f}.synthetic"
        path.write_text("".join(lines))
        print(path)


if __name__ == "__main__":
    main()

