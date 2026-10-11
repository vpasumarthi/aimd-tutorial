#!/usr/bin/env python3
"""Create the compact ElectroFace Pt(111)-water tutorial trajectory.

The source XTC stores the full Pt144 + 151 H2O system. This script selects
frames only. It does not remove atoms, crop the slab, or manufacture VASP files.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import tempfile
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from ase import Atoms
from ase.geometry import cellpar_to_cell
from ase.io import write

try:
    import MDAnalysis as mda
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "MDAnalysis is required. Install scripts/requirements-data.txt in a separate environment."
    ) from exc


SOURCE_MD5 = "8709fadbac24b794885c5d634f019dd2"
SOURCE_TIMESTEP_FS = 0.5
STRIDE = 34
EXPECTED_COUNTS = Counter({"Pt": 144, "O": 151, "H": 302})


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


def find_members(archive: ZipFile) -> tuple[str, str]:
    pdb_files = [name for name in archive.namelist() if name.lower().endswith(".pdb")]
    xtc_files = [name for name in archive.namelist() if name.lower().endswith(".xtc")]
    if len(pdb_files) != 1 or len(xtc_files) != 1:
        raise ValueError(
            f"Expected one PDB and one XTC, found {pdb_files!r} and {xtc_files!r}"
        )
    return pdb_files[0], xtc_files[0]


def element_symbols(universe: mda.Universe) -> list[str]:
    if hasattr(universe.atoms, "elements"):
        symbols = [str(value).title() for value in universe.atoms.elements]
    else:
        symbols = ["Pt" if name.upper().startswith("PT") else name[0].upper()
                   for name in universe.atoms.names]
    counts = Counter(symbols)
    if counts != EXPECTED_COUNTS:
        raise ValueError(f"Expected {dict(EXPECTED_COUNTS)}, found {dict(counts)}")
    return symbols


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source_zip", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--metadata", type=Path)
    args = parser.parse_args()

    checksum = md5sum(args.source_zip)
    if checksum != SOURCE_MD5:
        raise ValueError(f"Source MD5 is {checksum}, expected {SOURCE_MD5}")

    frames: list[Atoms] = []
    with ZipFile(args.source_zip) as archive, tempfile.TemporaryDirectory() as tmp:
        pdb_member, xtc_member = find_members(archive)
        pdb_path = Path(archive.extract(pdb_member, tmp))
        xtc_path = Path(archive.extract(xtc_member, tmp))
        topology = mda.Universe(str(pdb_path))
        topology_dimensions = np.asarray(topology.dimensions, dtype=float)
        if topology_dimensions.shape != (6,) or np.any(topology_dimensions[:3] <= 0):
            raise ValueError("The PDB topology does not contain a valid CRYST1 cell")

        universe = mda.Universe(str(pdb_path), str(xtc_path))
        symbols = element_symbols(universe)
        source_frame_count = len(universe.trajectory)

        for source_index in range(0, source_frame_count, STRIDE):
            ts = universe.trajectory[source_index]
            # This XTC omits box records. The source is NVT, so apply the
            # constant CRYST1 cell deposited in topology.pdb to every frame.
            dimensions = topology_dimensions if ts.dimensions is None else ts.dimensions
            if np.any(np.asarray(dimensions[:3]) <= 0):
                raise ValueError(f"Missing periodic cell at source frame {source_index}")
            cell = cellpar_to_cell(np.asarray(dimensions, dtype=float))
            atoms = Atoms(
                symbols=symbols,
                positions=np.asarray(ts.positions, dtype=float).copy(),
                cell=cell,
                pbc=True,
            )
            atoms.info.update(
                source_frame=source_index,
                time_fs=source_index * SOURCE_TIMESTEP_FS,
            )
            frames.append(atoms)

    if not frames:
        raise ValueError("No frames selected")
    if any(Counter(frame.get_chemical_symbols()) != EXPECTED_COUNTS for frame in frames):
        raise ValueError("Composition changed between selected frames")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    write(args.output, frames, format="extxyz")
    metadata = {
        "source_doi": "10.12463/AI4EC/8NPZZC",
        "source_file": "IF-Pt-111-225-H2O-X-AIMD_Le_2017_PhysRevLett.traj.zip",
        "source_archive_md5": checksum,
        "output_sha256": sha256sum(args.output),
        "source_frame_count": source_frame_count,
        "selected_frame_count": len(frames),
        "first_source_frame": int(frames[0].info["source_frame"]),
        "last_source_frame": int(frames[-1].info["source_frame"]),
        "source_stride": STRIDE,
        "source_timestep_fs": SOURCE_TIMESTEP_FS,
        "output_timestep_fs": STRIDE * SOURCE_TIMESTEP_FS,
        "selected_duration_fs": float(
            frames[-1].info["time_fs"] - frames[0].info["time_fs"]
        ),
        "composition": "Pt144O151H302 (Pt144 + 151 H2O)",
        "cell_from_pdb_cryst1": {
            "lengths_angstrom": [float(value) for value in topology_dimensions[:3]],
            "angles_degrees": [float(value) for value in topology_dimensions[3:]],
        },
        "source_method": "CP2K AIMD; PBE-D3; NVT at 330 K",
        "license": "CC BY 4.0",
        "transformations": [
            "selected every 34th frame without removing atoms",
            "decoded deposited XTC coordinates using MDAnalysis",
            "applied the constant periodic cell from topology.pdb CRYST1 to each frame",
            "converted PDB/XTC topology and coordinates to gzip-compressed extended XYZ",
        ],
    }
    metadata_path = args.metadata or args.output.with_suffix(".json")
    metadata_path.write_text(json.dumps(metadata, indent=2) + "\n")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
