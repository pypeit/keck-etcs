#!/usr/bin/env python
"""List the S25a thermal rows of K monitor files: eps_eff against TUBETEMP per night (plan S25b verification).

Usage:
    conda run -n pypeit14b python scripts/mosfire/list_thermal_monitor.py DATE [DATE ...] [--band K] [--json OUT]

For each night, reads ``$KECK_ETCS_DATA/mosfire/<DATE>/<band>/harvest/<DATE>_monitor.ecsv`` and reports
whether every on-sky row carries ``tube_temp_C``, the number of ``sky_continuum`` rows, and the night's
``thermal_eps_eff`` (value, err = 1.4826 MAD over frames, or no value and flag ``noise_limited`` when no
frame measures the continuum; ``monitor.THERMAL_MIN_SNR``), its ``tube_temp_C`` and ``thermal_fit_resid``.
The table lists the fitted eps_eff against TUBETEMP (D60: a correlation means T belongs to something else).
"""
import argparse
import json
import sys

import numpy as np
from astropy.table import Table

from keck_etcs import paths


def night_summary(date, band='K'):
    p = paths.night_dir('mosfire', date, band=band) / 'harvest' / f'{date}_monitor.ecsv'
    if not p.exists():
        return {'night': date, 'file': str(p), 'missing': True}
    t = Table.read(p, format='ascii.ecsv')
    m = np.asarray(t['metric']).astype(str)
    tt = np.ma.filled(np.ma.asarray(t['tube_temp_C'], dtype=float), np.nan) if 'tube_temp_C' in t.colnames \
        else np.full(len(t), np.nan)
    frames = np.asarray(t['frame']).astype(str) if 'frame' in t.colnames else np.array([''] * len(t))
    onsky = (frames != 'night') & ~np.char.startswith(frames, 'group:')     # calibration groups are not on sky
    out = {'night': date, 'file': str(p), 'n_rows': len(t),
           'tube_temp_all_rows': bool(np.isfinite(tt[onsky]).all()) if onsky.any() else False,
           'n_sky_continuum': int((m == 'sky_continuum').sum()),
           'n_sky_continuum_above': int((m == 'sky_continuum_above').sum())}
    night = (m == 'thermal_eps_eff') & (frames == 'night')
    if night.any():
        r = t[np.where(night)[0][0]]
        val = np.ma.filled(np.ma.asarray([r['value']], dtype=float), np.nan)[0]
        err = np.ma.filled(np.ma.asarray([r['err']], dtype=float), np.nan)[0]
        out.update(eps_eff=None if not np.isfinite(val) else float(val), eps_eff_err=float(err),
                   tube_temp_C=float(tt[np.where(night)[0][0]]), flag=str(r['flag']), n_frames=int(r['n']))
    res = m == 'thermal_fit_resid'
    if res.any():
        out['fit_resid'] = float(np.asarray(t['value'][res], float)[0])
    return out


def main(dates, band='K', json_out=None):
    rows = [night_summary(d, band) for d in dates]
    print(f'{"night":9s} {"rows":>5s} {"T_all":>5s} {"cont":>5s} {"eps_eff":>8s} {"err":>6s} {"TUBETEMP":>8s} {"resid":>6s} {"frames":>6s}')
    for r in rows:
        if r.get('missing'):
            print(f'{r["night"]:9s} missing {r["file"]}')
            continue
        f = lambda k, fmt: format(r[k], fmt) if r.get(k) is not None and np.isfinite(r[k]) else '-'
        print(f'{r["night"]:9s} {r["n_rows"]:5d} {str(r["tube_temp_all_rows"]):>5s} {r["n_sky_continuum"]:5d} '
              f'{f("eps_eff", "8.3f")} {f("eps_eff_err", "6.3f")} {f("tube_temp_C", "8.2f")} {f("fit_resid", "6.3f")} '
              f'{f("n_frames", "6d")} {r.get("flag", "")}')
    ok = [r for r in rows if r.get('eps_eff') is not None]
    if len(ok) >= 3:
        x = np.array([r['tube_temp_C'] for r in ok]); y = np.array([r['eps_eff'] for r in ok])
        slope = np.polyfit(x, y, 1)[0]
        print(f'eps_eff against TUBETEMP: slope {slope:+.4f} per K over {len(ok)} nights (Pearson r '
              f'{np.corrcoef(x, y)[0, 1]:+.2f})')
    if json_out:
        with open(json_out, 'w') as fh:
            json.dump(rows, fh, indent=1)
    # a value-less night row flagged noise_limited is a valid outcome (short standard frames only, S25b)
    return 0 if all(r.get('tube_temp_all_rows') and r.get('n_sky_continuum') and 'flag' in r for r in rows) else 1


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('dates', nargs='+')
    p.add_argument('--band', default='K')
    p.add_argument('--json', dest='json_out')
    a = p.parse_args()
    sys.exit(main(a.dates, a.band, a.json_out))
