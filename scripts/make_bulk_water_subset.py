#!/usr/bin/env python3
"""Create the compact bulk-water tutorial trajectory from Materials Cloud.

The source archive is intentionally supplied as an argument and is never copied
into the repository. The output keeps every atom, samples uniformly in time,
and wraps coordinates into the published periodic cell.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from ase import Atoms
from ase.io import write


SOURCE_MEMBER = "Bulk_H2O_n64_trajectory.xyz"
SOURCE_MD5 = "f31c68762326ff42a6146b3827ba8280"
CELL_ANGSTROM = 12.42
SOURCE_TIMESTEP_FS = 0.5
STRIDE = 40
EXPECTED_ATOMS = 192
COMMENT_RE = re.compile(
    r"i\s*=\s*(?P<step>\d+),\s*time\s*=\s*(?P<time>[-+0-9.]+),"
    r"\s*E\s*=\s*(?P<energy>[-+0-9.Ee]+)"
)


def md5sum(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256sum(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_selected_frames(source_zip: Path) -> tuple[list[Atoms], int]:
    selected: list[Atoms] = []
    source_count = 0

    with ZipFile(source_zip) as archive:
        if SOURCE_MEMBER not in archive.namelist():
            raise ValueError(f"Archive does not contain {SOURCE_MEMBER}")

        with archive.open(SOURCE_MEMBER) as handle:
            while True:
                first = handle.readline()
                if not first:
                    break
                natoms = int(first)
                if natoms != EXPECTED_ATOMS:
                    raise ValueError(
                        f"Frame {source_count}: expected {EXPECTED_ATOMS} atoms, got {natoms}"
                    )

                comment = handle.readline().decode("utf-8").strip()
                match = COMMENT_RE.fullmatch(comment)
                if match is None:
                    raise ValueError(f"Frame {source_count}: unrecognized comment {comment!r}")

                symbols: list[str] = []
                positions = np.empty((natoms, 3), dtype=float)
                for atom_index in range(natoms):
                    fields = handle.readline().decode("utf-8").split()
                    if len(fields) != 4:
                        raise ValueError(
                            f"Frame {source_count}, atom {atom_index}: malformed XYZ row"
                        )
                    symbols.append(fields[0])
                    positions[atom_index] = [float(value) for value in fields[1:]]

                source_step = int(match.group("step"))
                source_time = float(match.group("time"))
                if source_step != source_count:
                    raise ValueError(
                        f"Expected source step {source_count}, found {source_step}"
                    )
                if not np.isclose(source_time, source_step * SOURCE_TIMESTEP_FS):
                    raise ValueError(f"Unexpected time at source step {source_step}")

                if source_step % STRIDE == 0:
                    atoms = Atoms(
                        symbols=symbols,
                        positions=positions,
                        cell=np.eye(3) * CELL_ANGSTROM,
                        pbc=True,
                    )
                    atoms.wrap(eps=0.0)
                    atoms.info.update(
                        source_frame=source_step,
                        time_fs=source_time,
                        source_energy_hartree=float(match.group("energy")),
                    )
                    selected.append(atoms)

                source_count += 1

    return selected, source_count


def validate(frames: list[Atoms]) -> dict[str, float | int]:
    if len(frames) < 2:
        raise ValueError("At least two selected frames are required")

    counts = Counter(frames[0].get_chemical_symbols())
    if counts != Counter({"O": 64, "H": 128}):
        raise ValueError(f"Expected O64 H128, found {dict(counts)}")

    positions = np.asarray([frame.positions for frame in frames])
    cell = np.asarray(frames[0].cell)
    scaled = positions @ np.linalg.inv(cell)
    fractional_steps = np.diff(scaled, axis=0)
    fractional_steps -= np.rint(fractional_steps)
    max_fractional_step = float(np.max(np.abs(fractional_steps)))
    if max_fractional_step >= 0.5:
        raise ValueError("Temporal stride makes minimum-image unwrapping ambiguous")

    unwrapped_scaled = np.empty_like(scaled)
    unwrapped_scaled[0] = scaled[0]
    unwrapped_scaled[1:] = scaled[0] + np.cumsum(fractional_steps, axis=0)
    rewrap_error = unwrapped_scaled - scaled
    rewrap_error -= np.rint(rewrap_error)
    max_rewrap_error = float(np.max(np.abs(rewrap_error)))
    if max_rewrap_error > 1e-10:
        raise ValueError(f"Wrap/unwrap validation failed: {max_rewrap_error}")

    return {
        "selected_frame_count": len(frames),
        "first_source_frame": int(frames[0].info["source_frame"]),
        "last_source_frame": int(frames[-1].info["source_frame"]),
        "source_stride": STRIDE,
        "output_timestep_fs": STRIDE * SOURCE_TIMESTEP_FS,
        "selected_duration_fs": float(
            frames[-1].info["time_fs"] - frames[0].info["time_fs"]
        ),
        "max_abs_fractional_step": max_fractional_step,
        "max_fractional_rewrap_error": max_rewrap_error,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source_zip", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--metadata", type=Path)
    args = parser.parse_args()

    checksum = md5sum(args.source_zip)
    if checksum != SOURCE_MD5:
        raise ValueError(f"Source MD5 is {checksum}, expected {SOURCE_MD5}")

    frames, source_count = read_selected_frames(args.source_zip)
    validation = validate(frames)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    write(args.output, frames, format="extxyz")

    metadata = {
        "source_doi": "10.24435/materialscloud:2019.0030/v1",
        "source_file": "Bulk_H2O_n64_trajectory.zip",
        "source_archive_md5": checksum,
        "output_sha256": sha256sum(args.output),
        "source_frame_count": source_count,
        "source_timestep_fs": SOURCE_TIMESTEP_FS,
        "composition": "O64H128 (64 H2O)",
        "cell_angstrom": [CELL_ANGSTROM] * 3,
        "license": "CC BY 4.0",
        "transformations": [
            "selected every 40th frame without removing atoms",
            "wrapped Cartesian coordinates into the published cubic cell",
            "converted deposited XYZ text to gzip-compressed extended XYZ",
        ],
        **validation,
    }
    metadata_path = args.metadata or args.output.with_suffix(".json")
    metadata_path.write_text(json.dumps(metadata, indent=2) + "\n")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
