#!/usr/bin/env python3
"""Offline fixture validation, not validation of a physical VASP simulation."""
import ast
import copy
import json
from pathlib import Path
import tempfile
import unittest

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from scipy.integrate import cumulative_trapezoid

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = json.loads((ROOT / 'notebooks/03_constrained_md.ipynb').read_text())


def functions():
    definitions = []
    for cell in NOTEBOOK['cells']:
        if cell['cell_type'] == 'code' and 'def ' in ''.join(cell['source']):
            definitions.extend(node for node in ast.parse(''.join(cell['source'])).body
                               if isinstance(node, ast.FunctionDef))
    scope = {'np': np, 'Path': Path}
    exec(compile(ast.Module(body=definitions, type_ignores=[]), '<notebook functions>', 'exec'), scope)
    return scope


def execute(route, manifest):
    scope = {'IN_COLAB': False}
    for index, cell in enumerate(NOTEBOOK['cells']):
        if cell['cell_type'] != 'code' or index == 1:
            continue  # Colab's optional pip magic is not part of offline validation.
        source = ''.join(cell['source'])
        if 'analysis-configuration' in cell.get('metadata', {}).get('tags', []):
            source = source.replace('ROUTE = "sample"', f'ROUTE = {route!r}')
            source = source.replace('MANIFEST = None', f'MANIFEST = {str(manifest)!r}')
        exec(compile(source, f'notebook cell {index}', 'exec'), scope)
    plt.close('all')
    return scope


def fixture_report(gradient, count=48):
    # Variable positive weights distinguish a ratio of sums from averaging lambdas.
    return ''.join(f'>Blue_moon\nlambda zeta GkT weighted\nb_m> {gradient}D+00 {1+i%3} 0 {gradient*(1+i%3)}\n'
                   for i in range(count))


class Routes(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.config = json.loads((ROOT / 'inputs/constrained_md/user.example.json').read_text())
        self.config.update(provenance='Generated parser fixture; not a real simulation',
                           check_window=1.3, n_blocks=4, minimum_production=16)
        self.config['windows'] = [dict(xi=xi, report=f'custom-{i}/REPORT', discard=i+2)
                                  for i, xi in enumerate([1.0, 1.3, 1.9])]
        for i, window in enumerate(self.config['windows']):
            path = self.base / window['report']
            path.parent.mkdir()
            path.write_text(fixture_report(i+1))
        self.manifest = self.base / 'analysis.json'
        self.f = functions()

    def load(self, config=None):
        self.manifest.write_text(json.dumps(self.config if config is None else config))
        return self.f['load_analysis_config'](self.manifest, 'user')

    def test_sample_end_to_end(self):
        result = execute('sample', ROOT / 'data/constrained_md/sample.json')
        self.assertEqual(len(result['xi_values']), 11)
        self.assertTrue(all(len(r) == 140 for r in result['production_records'].values()))
        self.assertTrue(np.all(np.isfinite(result['delta_a'])))
        for i, window in enumerate(result['config']['windows']):
            raw = [line.split()[1:] for line in window['path'].read_text().splitlines()
                   if line.strip().startswith('b_m>')]
            rows = np.array(raw, dtype=float)[20:]
            expected = rows[:,3].sum()/rows[:,1].sum()
            self.assertAlmostEqual(result['mean_gradients'][i], expected)

    def test_user_fixture_end_to_end(self):
        self.load()
        result = execute('user', self.manifest)
        np.testing.assert_allclose(result['mean_gradients'], [1,2,3])
        np.testing.assert_allclose(result['delta_a'], [0, .45, 1.95])
        np.testing.assert_allclose(result['gradient_errors'], 0, atol=1e-14)
        self.assertEqual([len(r) for r in result['production_records'].values()], [46,45,44])

    def test_manifest_errors(self):
        mutations = [lambda c: c.update(route='sample'),
                     lambda c: c.update(provenance='REPLACE this'),
                     lambda c: c.update(coordinate_unit='nm'),
                     lambda c: c.update(gradient_unit='unknown'),
                     lambda c: c.update(n_blocks=1),
                     lambda c: c.update(minimum_production=True),
                     lambda c: c.update(check_window=1.7),
                     lambda c: c.update(check_window=True),
                     lambda c: c.update(windows=[None, {}]),
                     lambda c: c.update(windows=[]),
                     lambda c: c['windows'][0].pop('discard'),
                     lambda c: c['windows'][0].pop('report'),
                     lambda c: c['windows'][0].update(discard=-1),
                     lambda c: c['windows'][1].update(xi=1.0),
                     lambda c: c['windows'][1].update(xi=float('nan')),
                     lambda c: c['windows'][1].update(report=c['windows'][0]['report'])]
        for mutate in mutations:
            config = copy.deepcopy(self.config)
            mutate(config)
            with self.subTest(config=config), self.assertRaises(ValueError):
                self.load(config)
        self.config['windows'][0]['report'] = 'missing/REPORT'
        with self.assertRaises(FileNotFoundError):
            self.load()

    def test_manifest_root_and_syntax(self):
        for value in [[], None, 3]:
            self.manifest.write_text(json.dumps(value))
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.f['load_analysis_config'](self.manifest, 'user')
        self.manifest.write_text('{incomplete')
        with self.assertRaises(json.JSONDecodeError):
            self.f['load_analysis_config'](self.manifest, 'user')

    def test_configured_small_record_counts(self):
        for i, window in enumerate(self.config['windows']):
            (self.base / window['report']).write_text(fixture_report(i+1, count=20))
        self.load()
        result = execute('user', self.manifest)
        np.testing.assert_allclose(result['mean_gradients'], [1, 2, 3])
        self.assertEqual([len(r) for r in result['production_records'].values()], [18, 17, 16])

    def test_report_errors(self):
        parser = self.f['parse_report_file']
        path = self.base / 'bad'
        with self.assertRaises(FileNotFoundError):
            parser(path)
        invalid = ['', '>Blue_moon\n', 'b_m> 1 1 0 1\n',
                   '>Blue_moon\nb_m> 1 1 0\n', '>Blue_moon\nb_m> 1 x 0 1\n',
                   '>Blue_moon\nb_m> 1 nan 0 1\n', '>Blue_moon\nb_m> 1 -1 0 -1\n',
                   '>Blue_moon\nb_m> 1 1 0 inf\n',
                   '>Blue_moon\nb_m> 1 1 0 1\nb_m> 2 1 0 2\n',
                   fixture_report(1) + '>Blue_moon\n', fixture_report(1, 3)]
        for content in invalid:
            path.write_text(content)
            with self.subTest(content=content[:80]), self.assertRaises(ValueError):
                parser(path)
        path = self.base / self.config['windows'][0]['report']
        path.write_text('# SYNTHETIC\n' + fixture_report(1))
        with self.assertRaisesRegex(ValueError, 'synthetic'):
            self.load()

    def test_insufficient_production(self):
        self.config['windows'][0]['discard'] = 45
        self.load()
        with self.assertRaisesRegex(ValueError, 'need at least'):
            execute('user', self.manifest)

    def test_ratio_and_uncertainty_reference(self):
        records = np.array([[1,1,0,1], [3,3,0,9]])
        self.assertEqual(self.f['gradient_ratio'](records), 2.5)
        records[:, [0, 3]] *= -1
        self.assertEqual(self.f['gradient_ratio'](records), -2.5)
        x, sigma = np.array([1,1.3,1.9]), np.array([.1,.2,.3])
        coefficients = cumulative_trapezoid(np.eye(3), x, axis=0, initial=0)
        expected = np.sqrt((coefficients**2) @ sigma**2)
        np.testing.assert_allclose(self.f['cumulative_trapezoid_error'](x,sigma), expected)


if __name__ == '__main__':
    unittest.main(verbosity=2)
