#!/usr/bin/env python3
"""Check the uncertainty/provenance corrections without downloads or data writes.

Run from any directory with the tutorial and data-generation dependencies.
The generator tests mock source decoding, but use the real compressed writer.
They establish checksum emission, not reproduction from the upstream archives.
"""

import ast
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np
from ase import Atoms
from ase.io import read
from scipy.integrate import cumulative_trapezoid

ROOT = Path(__file__).resolve().parents[1]


def notebook_functions():
    notebook = json.loads((ROOT / 'notebooks/03_constrained_md.ipynb').read_text())
    functions = []
    for cell in notebook['cells']:
        if cell['cell_type'] == 'code' and 'def ' in ''.join(cell['source']):
            functions.extend(node for node in ast.parse(''.join(cell['source'])).body
                             if isinstance(node, ast.FunctionDef))
    namespace = {'np': np, 'Path': Path}
    exec(compile(ast.Module(body=functions, type_ignores=[]), '<notebook>', 'exec'), namespace)
    return namespace


class Corrections(unittest.TestCase):
    def test_trapezoid_variance(self):
        error = notebook_functions()['cumulative_trapezoid_error']
        np.testing.assert_allclose(error(np.arange(5), np.ones(5)) ** 2,
                                   [0, 0.5, 1.5, 2.5, 3.5])
        # An independent reference: integrate each basis vector with SciPy.
        for x, sigma in [([0, 2], [3, 4]), ([0, 0.2, 0.9, 2, 5], [1, 0, 2, 3, 0.5]),
                         ([-3, -1, 0, 4], [0, 0, 0, 0])]:
            coefficients = cumulative_trapezoid(np.eye(len(x)), x, axis=0, initial=0)
            expected = (coefficients ** 2) @ (np.asarray(sigma) ** 2)
            np.testing.assert_allclose(error(x, sigma) ** 2, expected)

    def test_trapezoid_rejects_invalid_input(self):
        error = notebook_functions()['cumulative_trapezoid_error']
        cases = [([], []), ([1], [1]), ([[0, 1]], [[1, 1]]), ([0, 1], [1]),
                 ([0, 0], [1, 1]), ([1, 0], [1, 1]), ([0, 1], [1, -1])]
        for value in [np.nan, np.inf, -np.inf]:
            cases.extend([([0, value], [1, 1]), ([0, 1], [1, value])])
        for x, sigma in cases:
            with self.subTest(x=x, sigma=sigma), self.assertRaises(ValueError):
                error(x, sigma)

    def test_report_failures(self):
        functions = notebook_functions()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'REPORT'
            with self.assertRaises(FileNotFoundError):
                functions['parse_report_file'](path)
            for text in ['', 'b_m> 1 2 3\n', 'b_m> 1 x 3 4\n', 'b_m> 1 nan 3 4\n']:
                path.write_text(text)
                with self.subTest(text=text), self.assertRaises(ValueError):
                    functions['parse_report_file'](path)
        with self.assertRaises(ValueError):
            functions['gradient_ratio'](np.zeros((40, 4)))
        with self.assertRaises(ValueError):
            functions['block_ratio_error'](np.ones((15, 4)))

    def test_distributed_provenance(self):
        for directory, name in [('bulk_water', 'bulk_water_64'),
                                ('water_pt111', 'pt144_water151')]:
            relative = f'data/{directory}/{name}.extxyz.gz'
            data = (ROOT / relative).read_bytes()
            metadata = json.loads((ROOT / f'data/{directory}/{name}.metadata.json').read_text())
            checksum = hashlib.sha256(data).hexdigest()
            self.assertEqual(checksum, metadata['output_sha256'])
            self.assertIn(checksum, (ROOT / f'data/{directory}/README.md').read_text())
            self.assertEqual(data, subprocess.check_output(['git', 'show', f'HEAD:{relative}'], cwd=ROOT))
            frames = read(ROOT / relative, index=':', format='extxyz')
            self.assertEqual(len(frames), metadata['selected_frame_count'])
            np.testing.assert_array_equal([a.info['source_frame'] for a in frames],
                                          np.arange(0, metadata['last_source_frame'] + 1,
                                                    metadata['source_stride']))
            np.testing.assert_allclose([a.info['time_fs'] for a in frames],
                                       np.arange(len(frames)) * metadata['output_timestep_fs'])
            print(f'{relative}: SHA-256 {checksum}; {len(frames)} frames; HEAD bytes unchanged')

    def test_generators_emit_output_checksum(self):
        for name in ['make_bulk_water_subset', 'make_pt_water_subset']:
            with self.subTest(generator=name), tempfile.TemporaryDirectory() as directory:
                spec = importlib.util.spec_from_file_location(name, ROOT / f'scripts/{name}.py')
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                base = Path(directory)
                source, output, metadata = base / 'source.zip', base / 'out.extxyz.gz', base / 'custom.json'
                with ZipFile(source, 'w') as archive:
                    archive.writestr('topology.pdb', 'fixture')
                    archive.writestr('trajectory.xtc', 'fixture')
                argv = [name, str(source), str(output), '--metadata', str(metadata)]
                # An unrecognized source must fail before creating a derivative.
                with patch.object(sys, 'argv', argv), self.assertRaises(ValueError):
                    module.main()
                self.assertFalse(output.exists())
                self.assertFalse(metadata.exists())
                # Exercise multiple digest chunks, including an empty file.
                for content in [b'', b'0123456789' * 220000]:
                    fixture = base / 'digest.bin'
                    fixture.write_bytes(content)
                    self.assertEqual(module.sha256sum(fixture), hashlib.sha256(content).hexdigest())
                if name == 'make_bulk_water_subset':
                    frames = [Atoms('O64H128', cell=np.eye(3) * 12.42, pbc=True) for _ in range(2)]
                    for index, frame in enumerate(frames):
                        frame.info.update(source_frame=index * 40, time_fs=index * 20.0)
                    decoder = patch.object(module, 'read_selected_frames', return_value=(frames, 41))
                else:
                    symbols = ['Pt'] * 144 + ['O'] * 151 + ['H'] * 302
                    dimensions = np.array([16.869, 16.869, 27.887, 90, 90, 120])
                    trajectory = [SimpleNamespace(dimensions=None, positions=np.zeros((597, 3)))]
                    universe = SimpleNamespace(dimensions=dimensions, trajectory=trajectory,
                                               atoms=SimpleNamespace(elements=symbols))
                    decoder = patch.object(module.mda, 'Universe', return_value=universe)
                with patch.object(sys, 'argv', argv), decoder, redirect_stdout(io.StringIO()), \
                     patch.object(module, 'SOURCE_MD5', module.md5sum(source)):
                    module.main()
                result = json.loads(metadata.read_text())
                self.assertEqual(result['output_sha256'], hashlib.sha256(output.read_bytes()).hexdigest())
                self.assertEqual(result['selected_frame_count'], len(read(output, index=':', format='extxyz')))


if __name__ == '__main__':
    unittest.main(verbosity=2)
