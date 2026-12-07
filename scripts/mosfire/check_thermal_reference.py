#!/usr/bin/env python
"""Does ``compute()`` with the D60 thermal term reproduce the K reference continua? (plan S25a)

Usage:
    conda run -n pypeit14b python scripts/mosfire/check_thermal_reference.py [--source monitor|s23d]
        [--window 23000 24000] [--tol 0.30] [--json OUT.json]

The references are the two K nights of design D56. Their between-line sky
comes, per frame and 100 A bin, as the 10th-percentile floor of the measured
sky above the telescope (with the band's provisional T_sys) and of the
Gemini model, from either

- ``--source monitor`` (default): the ``sky_continuum_above`` rows of the
  night's monitor file (``$KECK_ETCS_DATA/mosfire/<night>/K/harvest/<night>_monitor.ecsv``,
  ``keck_etcs.calib.monitor.sky_continuum``, S25a: the reference-pixel
  pedestal subtracted as for the D61 excess curve; twilight frames dropped), or
- ``--source s23d``: the S23d measurement of ``scripts/mosfire/fit_thermal_continuum.py``
  (``<night>/K/thermal/thermal_<night>.ecsv``; no pedestal subtraction).

The nights:

- 2012-11-28, HIP 17971, LONGSLIT-3x0.7 (0.7"), four 2.9 s frames, TUBETEMP 1.59 C;
- 2019-10-13, Per-emb 25 and HIP 17971, LONGSLIT-46x1.5 (1.5"), TUBETEMP 4.79 C.

For each night ``compute`` is run in K at the night's slit width, median
airmass and 1.6 mm (the PWV of the S23d fit), with the instrument defaults
(``eps_eff``, ``ambient_temp_C`` null) and again at the night's TUBETEMP.
Its sky per pixel is turned back into a surface brightness with the same
conversion as the measurement, ``SB = b / (A_tel * T_sys * w * p * dlam) * 10``
(``b = sky_e / (n_spat * t * n_frames)``, ``T_sys`` = the output
``throughput``, which is the same provisional curve times the filter), and
reduced to the same 10th-percentile floors per 100 A bin. The check is the
median over the bins of ``--window`` (2.30-2.40 um) of the floor ratio
``compute / measured``, which must lie within ``--tol`` (30 percent) of 1.
The thermal part alone (``thermal_e``) is compared with the measured excess
(measured minus model floor) the same way.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from astropy.table import Table

from keck_etcs import etc, paths
from keck_etcs.instruments.mosfire import AREA_M2, PLATESCALE

NIGHTS = {'20121128': {'slit': 0.7}, '20191013': {'slit': 1.5}}
BIN_A = 100.0
PERCENTILE = 10.0


def floors(wave, value, lo, hi):
    edges = np.arange(lo, hi + 0.5 * BIN_A, BIN_A)
    cen = 0.5 * (edges[:-1] + edges[1:])
    out = [np.percentile(value[(wave >= a) & (wave < b)], PERCENTILE) if ((wave >= a) & (wave < b)).sum() >= 10
           else np.nan for a, b in zip(edges[:-1], edges[1:])]
    return cen, np.asarray(out, float)


def run(night, slit, airmass, tube_C, lo, hi):
    """compute() floors (total sky and thermal part) in Gemini units per 100 A bin over lo-hi."""
    inp = {'band': 'K', 'slit_width_arcsec': slit, 'airmass': airmass, 'pwv_mm': 1.6, 'exptime_s': 100.0,
           'n_frames': 1, 'nod': 'stare', 'throughput': {'date': f'{night[:4]}-{night[4:6]}-{night[6:]}'},
           'ambient_temp_C': tube_C}
    out = etc.compute(inp)
    wave = np.asarray(out['wave_A'])
    norm = out['n_spatial_pix'] * out['summary']['exptime_s'] * out['summary']['n_frames']
    conv = AREA_M2 * np.asarray(out['throughput']) * slit * PLATESCALE * out['dispersion_A_per_pix'] / 10.0
    sb = np.asarray(out['sky_e']) / norm / conv
    th = np.asarray(out['thermal_e']) / norm / conv
    cen, f_sky = floors(wave, sb, lo, hi)
    _, f_th = floors(wave, th, lo, hi)
    return cen, f_sky, f_th, out


def reference(night, source):
    """``(bins, measured floor, model floor, median airmass, median TUBETEMP, file)`` of a reference night."""
    nd = paths.night_dir('mosfire', night, band='K')
    if source == 's23d':
        f = nd / 'thermal' / f'thermal_{night}.ecsv'
        t = Table.read(f, format='ascii.ecsv')
        cen = np.unique(np.asarray(t['wave_A'], float))
        meas = np.array([np.nanmedian(t['measured'][t['wave_A'] == c]) for c in cen])
        model = np.array([np.nanmedian(t['model'][t['wave_A'] == c]) for c in cen])
        js = json.loads(f.with_suffix('.json').read_text())
        return (cen, meas, model, float(np.median([fr['airmass'] for fr in js['frames']])),
                float(t.meta['tube_temp_C_median']), f)
    f = nd / 'harvest' / f'{night}_monitor.ecsv'
    t = Table.read(f, format='ascii.ecsv')
    dark = np.array(['twilight' not in str(x) for x in t['flag']])
    s = t[(t['metric'] == 'sky_continuum_above') & dark]
    w = np.asarray(s['wave_A'], float)
    cen = np.unique(w)
    val = np.ma.filled(np.ma.asarray(s['value'], float), np.nan)
    err = np.ma.filled(np.ma.asarray(s['err'], float), np.nan)
    meas = np.array([np.nanmedian(val[w == c]) for c in cen])
    model = np.array([np.nanmedian(err[w == c]) for c in cen])
    tubes = np.ma.filled(np.ma.asarray(s['tube_temp_C'], float), np.nan)
    return cen, meas, model, float(np.nanmedian(np.asarray(s['airmass'], float))), float(np.nanmedian(tubes)), f


def main(window=(23000.0, 24000.0), tol=0.30, json_out=None, source='monitor'):
    lo, hi = window
    res, ok_all = {}, True
    for night, cfg in NIGHTS.items():
        cen_m, meas, model, airmass, tube, f = reference(night, source)
        res[night] = {'slit_arcsec': cfg['slit'], 'airmass': airmass, 'tube_temp_C': tube, 'source': str(f),
                      'cases': {}}
        print(f'{night}: {cfg["slit"]}" X={airmass:.3f} TUBETEMP {tube:.2f} C, measured from {f.name}')
        for label, tC in (('defaults', None), ('TUBETEMP', tube)):
            cen, f_sky, f_th, out = run(night, cfg['slit'], airmass, tC, lo, hi)
            m = np.interp(cen, cen_m, meas, left=np.nan, right=np.nan)
            x = np.interp(cen, cen_m, meas - model, left=np.nan, right=np.nan)
            r_sky, r_th = f_sky / m, f_th / x
            good = np.isfinite(r_sky)
            med_sky, med_th = float(np.nanmedian(r_sky)), float(np.nanmedian(r_th))
            passed = abs(med_sky - 1.0) <= tol
            ok_all &= passed if label == 'defaults' else True
            res[night]['cases'][label] = {
                'ambient_temp_C': tC, 'bins_A': cen[good].tolist(), 'measured_floor': m[good].tolist(),
                'compute_floor': f_sky[good].tolist(), 'measured_excess': x[good].tolist(),
                'compute_thermal_floor': f_th[good].tolist(), 'ratio_sky_median': med_sky,
                'ratio_thermal_over_excess_median': med_th, 'pass': passed,
                'thermal_e_median': float(np.median(out['thermal_e'])), 'sky_e_median': float(np.median(out['sky_e']))}
            print(f'  {label:9s} (T = {"default" if tC is None else f"{tC:.2f} C"}): floor compute/measured '
                  f'{med_sky:.2f} (bins {", ".join(f"{v:.2f}" for v in r_sky[good])}); thermal/excess {med_th:.2f}; '
                  f'{"PASS" if passed else "FAIL"} at {100 * tol:.0f} percent')
            print(f'            floors measured {", ".join(f"{v:.1f}" for v in m[good])}')
            print(f'            floors compute  {", ".join(f"{v:.1f}" for v in f_sky[good])}  (Gemini units)')
    print('overall at the default constants:', 'PASS' if ok_all else 'FAIL')
    if json_out:
        Path(json_out).write_text(json.dumps({'window_A': list(window), 'tol': tol, 'source': source, 'nights': res,
                                              'script': 'scripts/mosfire/check_thermal_reference.py'}, indent=1) + '\n')
    return 0 if ok_all else 1


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--window', type=float, nargs=2, default=(23000.0, 24000.0), metavar=('LO', 'HI'))
    p.add_argument('--tol', type=float, default=0.30)
    p.add_argument('--json', dest='json_out')
    p.add_argument('--source', choices=('monitor', 's23d'), default='monitor')
    a = p.parse_args()
    sys.exit(main(tuple(a.window), a.tol, a.json_out, a.source))
