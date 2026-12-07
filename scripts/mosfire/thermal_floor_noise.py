#!/usr/bin/env python
"""Can a frame measure the K sky continuum? The floor noise against the expected thermal term (plan S25b).

Usage:
    conda run -n pypeit14b python scripts/mosfire/thermal_floor_noise.py DATE [DATE ...] [--band K]

Reads the ``sky_continuum_above`` rows of each night's monitor file
(``<night>/<band>/harvest/<DATE>_monitor.ecsv``), whose cards carry ``floor_sigma`` (the robust pixel
noise per 100 A bin, ``monitor.binned_floor_sigma``), and prints per frame the exposure time, the median
noise over the bins, the thermal term at the default constants (``THERMAL``, the frame's TUBETEMP) and
their ratio ``snr_default``, with the frame's fitted eps_eff. ``monitor.THERMAL_MIN_SNR`` is chosen from it.
"""
import argparse
import json
import sys

import numpy as np
from astropy.table import Table

from keck_etcs import paths
from keck_etcs.core.sky import planck_photons
from keck_etcs.instruments.mosfire import THERMAL


def frames_of(date, band):
    p = paths.night_dir('mosfire', date, band=band) / 'harvest' / f'{date}_monitor.ecsv'
    t = Table.read(p, format='ascii.ecsv')
    a = t[t['metric'] == 'sky_continuum_above']
    eps = {str(r['frame']): float(r['value']) for r in t[t['metric'] == 'thermal_eps_eff']}
    out = []
    for f in sorted(set(a['frame'].astype(str))):
        s = a[a['frame'] == f]
        c = [json.loads(str(x)) for x in s['cards']]
        sig = np.array([x.get('floor_sigma') if x.get('floor_sigma') is not None else np.nan for x in c], float)
        T = float(s['tube_temp_C'][0]) + 273.15 if np.isfinite(float(s['tube_temp_C'][0])) else THERMAL['T_amb_K']
        th = THERMAL['eps_eff'] * planck_photons(np.asarray(s['wave_A'], float), T)
        out.append({'night': date, 'frame': f, 'texp': c[0].get('TRUITIME'), 'slit': float(s['slit_width'][0]),
                    'sigma': float(np.nanmedian(sig)), 'thermal_default': float(np.median(th)),
                    'snr_default': float(np.nanmedian(th / sig)), 'eps_eff': eps.get(f)})
    return out


def main(dates, band='K'):
    print(f'{"night":9s} {"frame":18s} {"texp":>6s} {"slit":>4s} {"sigma":>7s} {"B_th":>6s} {"snr":>6s} {"eps":>7s}')
    for d in dates:
        for r in frames_of(d, band):
            e = f'{r["eps_eff"]:7.3f}' if r['eps_eff'] is not None else '      -'
            print(f'{d:9s} {r["frame"]:18s} {r["texp"]:6.1f} {r["slit"]:4.1f} {r["sigma"]:7.2f} '
                  f'{r["thermal_default"]:6.2f} {r["snr_default"]:6.2f} {e}')
    return 0


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('dates', nargs='+')
    p.add_argument('--band', default='K')
    a = p.parse_args()
    sys.exit(main(a.dates, a.band))
