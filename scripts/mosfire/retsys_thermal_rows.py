#!/usr/bin/env python
"""Re-express a night's ``sky_continuum_above`` monitor rows with the band's measured era T_sys (plan S25c, K-6).

Usage:
    conda run -n pypeit14b python scripts/mosfire/retsys_thermal_rows.py DATE [DATE ...] [--band K] [--dry-run]
        [--refit]

Before S25c the K group had no era curve, so the pods converted the K
continuum floor with the provisional XTcalc 2012 curve
(``mosfire_thru_K_provisional.ecsv``; the rows' ``cards['tsys']`` says
so). K-6 (a) requires the conversion with the era curve times the filter,
as ``compute`` and the D61 excess curve use. The conversion is
``above = det / (A_eff * T_sys(lam)) * 10`` per pixel, and the 10th
percentile is taken per 100 A bin. The ratio ``T_old / T_new`` is smooth
over a bin (the filter cancels), so each row's ``value`` and
``cards['floor_sigma']`` are multiplied by the ratio at the bin centre
(the two filter-free curves; the filter cancels). ``err`` (the Gemini floor) does
not depend on T_sys. The rows record ``cards['tsys']`` (the new note),
``cards['tsys_rescaled_from']`` and ``cards['tsys_ratio']``. Rows that
already carry the era note are left alone, so a rerun changes nothing.

``--refit`` then runs ``fit_thermal_continuum.py DATE --monitor`` (the
thermal rows are refitted and replaced). Rows are changed only in the local
harvest file; the pod's original stays on the bucket.

``--check-exact FILE`` compares the rescaled values with a monitor file
recomputed from the raw frames with the era T_sys
(``harvest_sens.py monitor``), bin by bin.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from astropy.table import Column, MaskedColumn, Table

from keck_etcs import paths
from keck_etcs.calib import monitor as mo
from keck_etcs.instruments.base import DATA_DIR
from keck_etcs.instruments.mosfire import MOSFIRE


def filter_free(band, date=None):
    """``(callable, rel)``: the group's filter-free curve, provisional (date None) or the date's era curve.
    The filter is the same in both conversions and cancels in the ratio."""
    group = MOSFIRE.group_of(band)
    if date is None:
        rel = MOSFIRE.throughput_provisional_file(group)
        t = Table.read(DATA_DIR / rel, format='ascii.ecsv')
        w, th = np.asarray(t['wave'], float), np.asarray(t['thru_median'], float)
    else:
        era, _ = MOSFIRE.era_for_date(f'{date[:4]}-{date[4:6]}-{date[6:]}')
        c = MOSFIRE.throughput(era, group)
        w, th, rel = c['wave_A'], c['thru'], c['file']

    def f(x):
        return np.interp(x, w, th)          # held at the curve's ends (see retsys)
    return f, rel


def retsys(date, band='K', dry_run=False):
    f = paths.night_dir('mosfire', date, band=band) / 'harvest' / f'{date}_monitor.ecsv'
    if not f.exists():
        return {'night': date, 'missing': str(f)}
    t = Table.read(f, format='ascii.ecsv')
    old_fn, old_rel = filter_free(band)
    new_fn, _ = filter_free(band, date)
    _, new_note = mo.band_tsys('keck_mosfire', band, date)
    if 'PROVISIONAL' in new_note:
        raise SystemExit(f'{date}: the era T_sys is still provisional ({new_note}); build the era curves first')
    era, _ = MOSFIRE.era_for_date(f'{date[:4]}-{date[4:6]}-{date[6:]}')
    w_hi = float(MOSFIRE.throughput(era, MOSFIRE.group_of(band))['valid_range_A'][1])   # provisional: 23991 A
    sel = np.flatnonzero(np.asarray(t['metric']).astype(str) == 'sky_continuum_above')
    n_done, ratios = 0, []
    # ECSV reads 'cards' as a fixed-width string column: assigning a longer JSON in place would truncate it
    # (and lose floor_sigma), so the column is edited as a Python list and put back whole
    cmask = np.ma.getmaskarray(t['cards'])
    cards_col = ['' if m else str(c) for c, m in zip(t['cards'], cmask)]
    values = np.ma.filled(np.ma.asarray(t['value'], dtype=float), np.nan)
    for i in sel:
        cards = json.loads(cards_col[i] or '{}')
        note = str(cards.get('tsys', ''))
        if old_rel not in note:
            continue
        # the last window bin (23900-24000 A) runs past the era curves' end (23923 A): the conversion
        # there used the pixels below the end only, so the ratio is taken at the end of the shorter curve
        w = min(float(t['wave_A'][i]), w_hi)
        r = float(old_fn(w) / new_fn(w))
        ratios.append(r)
        if np.isfinite(values[i]):
            values[i] = values[i] * r
        if cards.get('floor_sigma') is not None:
            cards['floor_sigma'] = round(float(cards['floor_sigma']) * r, 4)
        cards.update({'tsys': new_note, 'tsys_rescaled_from': note, 'tsys_ratio': round(r, 5)})
        cards_col[i] = json.dumps(cards)
        n_done += 1
    ratios = np.asarray(ratios, float)
    if ratios.size and not np.isfinite(ratios).all():
        raise SystemExit(f'{date}: non-finite T_sys ratio at some bin; the curves do not cover the window')
    out = {'night': date, 'rows': int(sel.size), 'rescaled': n_done, 'new_tsys': new_note,
           'ratio_median': round(float(np.median(ratios)), 5) if ratios.size else None,
           'ratio_range': (round(float(ratios.min()), 5), round(float(ratios.max()), 5)) if ratios.size else None}
    if n_done and not dry_run:
        t.replace_column('cards', MaskedColumn(cards_col, mask=cmask) if cmask.any() else Column(cards_col))
        if np.ma.is_masked(t['value']) or hasattr(t['value'], 'mask'):
            col = np.ma.masked_invalid(values)
            t['value'] = col
        else:
            t['value'] = values
        t.meta.setdefault('tsys_rescale', {})
        t.meta['tsys_rescale'] = {'script': 'scripts/mosfire/retsys_thermal_rows.py', 'from': old_rel,
                                  'to': new_note, 'rows': n_done}
        t.write(f, format='ascii.ecsv', overwrite=True)
    return out


def check_exact(date, exact_file, band='K'):
    """Bin-by-bin ratio rescaled / exact for the frames and bins both files have."""
    a = Table.read(paths.night_dir('mosfire', date, band=band) / 'harvest' / f'{date}_monitor.ecsv',
                   format='ascii.ecsv')
    b = Table.read(exact_file, format='ascii.ecsv')

    def d(t):
        m = np.asarray(t['metric']).astype(str) == 'sky_continuum_above'
        v = np.ma.filled(np.ma.asarray(t['value'], dtype=float), np.nan)
        return {(str(t['frame'][i]), round(float(t['wave_A'][i]), 1)): v[i] for i in np.flatnonzero(m)}
    da, db = d(a), d(b)
    keys = [k for k in da if k in db and np.isfinite(da[k]) and np.isfinite(db[k]) and db[k] != 0]
    r = np.array([da[k] / db[k] for k in keys])
    print(f'{date}: {len(keys)} common bins; rescaled/exact median {np.median(r):.5f}, '
          f'range {r.min():.5f}-{r.max():.5f}')
    return r


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('dates', nargs='+')
    p.add_argument('--band', default='K')
    p.add_argument('--dry-run', action='store_true')
    p.add_argument('--refit', action='store_true', help='then fit_thermal_continuum.py DATE --monitor')
    p.add_argument('--check-exact', help='monitor file recomputed from the raw frames (one DATE)')
    a = p.parse_args(argv)
    if a.check_exact:
        check_exact(a.dates[0], a.check_exact, a.band)
        return 0
    script = Path(__file__).resolve().parent / 'fit_thermal_continuum.py'
    for date in a.dates:
        out = retsys(date, a.band, a.dry_run)
        print(json.dumps(out))
        if a.refit and not a.dry_run and 'missing' not in out:
            r = subprocess.run([sys.executable, str(script), date, '--monitor', '--band', a.band],
                               capture_output=True, text=True)
            if r.returncode:
                print(r.stdout[-2000:], r.stderr[-2000:])
    return 0


if __name__ == '__main__':
    sys.exit(main())
