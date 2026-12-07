#!/usr/bin/env python
"""How much the D60 thermal term moves each regression fixture (plan S25a).

Usage:
    conda run -n pypeit14b python scripts/mosfire/thermal_fixture_impact.py

For every fixture of ``keck_etcs/tests/regression.py``, ``compute`` of the
example is compared with the frozen output: per array field, the largest
relative change, where it occurs and the wavelength there, plus the
summary S/N medians, and the thermal share of the sky (``thermal_e / sky_e``)
at its maximum. Fields new in the output (``thermal_e``,
``meta.inputs.ambient_temp_C``) are listed separately.
"""
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from keck_etcs import etc  # noqa: E402
from keck_etcs.tests.regression import FIXTURES, round_floats  # noqa: E402


def main():
    for name, example in FIXTURES.items():
        old = json.loads((REPO / 'keck_etcs' / 'tests' / 'data' / f'reference_{name}.json').read_text())['output']
        new = round_floats(etc.compute(json.loads((REPO / 'examples' / f'{example}.json').read_text())))
        wave = np.asarray(new['wave_A'])
        added = sorted(set(new) - set(old)) + [f'meta.inputs.{k}' for k in set(new['meta']['inputs']) - set(old['meta']['inputs'])]
        print(f'{name}: new fields {added}')
        for k in sorted(old):
            a, b = new.get(k), old[k]
            if isinstance(b, list) and b and isinstance(b[0], (int, float)):
                a, b = np.asarray(a, float), np.asarray(b, float)
                rel = np.abs(a - b) / np.maximum(np.maximum(np.abs(a), np.abs(b)), 1e-300)
                i = int(np.argmax(rel))
                if rel[i] > 0:
                    print(f'    {k:14s} max rel {rel[i]:.2e} at {wave[i]:.1f} A; {int((rel > 1e-6).sum())} pixel(s) above 1e-6')
        for k in ('snr_pixel_median', 'snr_resel_median', 'snr_line'):
            a, b = new['summary'].get(k), old['summary'].get(k)
            if a is not None and b is not None and a != b:
                print(f'    summary.{k}: {b} -> {a} (rel {abs(a - b) / abs(b):.2e})')
        th, sk = np.asarray(new['thermal_e']), np.asarray(new['sky_e'])
        f = th / np.where(sk > 0, sk, np.inf)
        print(f'    thermal_e / sky_e: max {f.max():.2e} at {wave[int(np.argmax(f))]:.1f} A, median {np.median(f):.2e}')


if __name__ == '__main__':
    main()
