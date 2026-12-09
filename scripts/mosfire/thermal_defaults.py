#!/usr/bin/env python
"""The K thermal defaults from the merged monitor table: per-era eps_eff, the sample TUBETEMP, the correlation (plan S25c, D60).

Usage:
    conda run -n pypeit14b python scripts/mosfire/thermal_defaults.py [--table F] [--json OUT] [--png FIG]
        [--validation-manifest CSV | --no-validation-exclusion]

Reads ``keck_etcs/data/mosfire/monitor/calib_monitor.ecsv`` (or ``--table``).

- **Nights.** Every K night with a fitted night ``thermal_eps_eff``: frame
  ``night``, a value, and neither ``twilight`` nor ``noise_limited``
  (``monitor.thermal_fit``; K-8 (a)). The fits use T = the night's median
  ``TUBETEMP`` and the era T_sys (K-6 (a); ``retsys_thermal_rows.py``
  for the pod rows).
- **Validation nights left out.** The nights of
  ``nautilus/manifests/nights_validation_K.csv`` (``--validation-manifest``)
  take no part in the eps_eff sample or the TUBETEMP sample, so the
  2.30-2.40 um continuum check of the validation (design 9.7) tests
  defaults that night did not help set (S25c, the user's decision of
  2026-12-09). The JSON lists them under ``excluded_validation``.
- **Clip.** Per era, D22's rule as ``combine.py`` applies it: one fresh pass;
  nights more than ``combine.MAD_CLIP`` raw MADs from the era median are left
  out, when the era has at least ``combine.MIN_FOR_CLIP`` nights.
- **Defaults.** The era medians of the kept nights (``eps_eff_by_era``),
  their overall median (``eps_eff``, the value for an era without one),
  and the median ``TUBETEMP`` over every on-sky K frame of the sample
  (one value per frame), with its 5-95 percent and full range (the
  ``ambient_temp_C`` default and its documented spread).
- **Correlation.** eps_eff against the night's TUBETEMP over the kept nights,
  pooled with the era offsets removed and per era: OLS slope +- error,
  Pearson r and p, residual scatter (rms and 1.4826 MAD). D60 holds T at
  TUBETEMP, so a significant slope means T is not the whole story.
- **Constancy.** The scatter of eps_eff at fixed TUBETEMP (the residual MAD
  after the slope) against the 3-MAD band, and the nights outside it.

Prints the tables; ``--json`` writes the numbers (the provenance of
``THERMAL`` in ``keck_etcs/instruments/mosfire.py``); ``--png`` draws eps_eff
against TUBETEMP by era.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from astropy.table import Table
from scipy import stats

from keck_etcs.calib import combine
from keck_etcs.core.sky import planck_photons
from keck_etcs.instruments.mosfire import MOSFIRE

TABLE = Path(__file__).resolve().parents[2] / 'keck_etcs' / 'data' / 'mosfire' / 'monitor' / 'calib_monitor.ecsv'
VALIDATION_MANIFEST = Path(__file__).resolve().parents[2] / 'nautilus' / 'manifests' / 'nights_validation_K.csv'


def validation_nights(path):
    if not path:
        return []
    t = Table.read(path, format='ascii.csv')
    return sorted({str(n) for n in t['night']})


def era_of(night):
    return MOSFIRE.era_for_date(f'{night[:4]}-{night[4:6]}-{night[6:]}')[0]


def load(table, skip=()):
    t = Table.read(table, format='ascii.ecsv')
    t = t[np.asarray(t['filter']).astype(str) == 'K']
    t = t[~np.isin(np.asarray(t['night']).astype(str), list(skip))]
    metric = np.asarray(t['metric']).astype(str)
    frame = np.asarray(t['frame']).astype(str)
    flag = np.asarray(t['flag']).astype(str)
    value = np.ma.filled(np.ma.asarray(t['value'], dtype=float), np.nan)
    err = np.ma.filled(np.ma.asarray(t['err'], dtype=float), np.nan)
    tube = np.ma.filled(np.ma.asarray(t['tube_temp_C'], dtype=float), np.nan)
    nights = []
    for i in np.flatnonzero((metric == 'thermal_eps_eff') & (frame == 'night')):
        f = flag[i]
        nights.append({'night': str(t['night'][i]), 'value': value[i], 'err': err[i], 'tube_C': tube[i],
                       'n': int(t['n'][i]) if not np.ma.is_masked(t['n'][i]) else 0, 'flag': f,
                       'fitted': bool(np.isfinite(value[i]) and 'twilight' not in f and 'noise_limited' not in f)})
    # TUBETEMP per on-sky frame of every K night (calibration groups and thermal rows are not on sky)
    onsky = (frame != 'night') & ~np.char.startswith(frame, 'group:') & np.isfinite(tube) \
        & (np.asarray(t['source']).astype(str) != 'thermal')
    per_frame = {}
    for i in np.flatnonzero(onsky):
        per_frame[(str(t['night'][i]), frame[i])] = tube[i]
    return nights, per_frame


def fit_line(x, y):
    res = stats.linregress(x, y)
    resid = y - (res.intercept + res.slope * x)
    return {'n': int(len(x)), 'slope_per_K': float(res.slope), 'slope_err': float(res.stderr),
            'intercept': float(res.intercept), 'pearson_r': float(res.rvalue), 'p': float(res.pvalue),
            'resid_rms': float(np.sqrt(np.mean(resid ** 2))),
            'resid_mad_sigma': float(1.4826 * np.median(np.abs(resid - np.median(resid))))}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--table', default=str(TABLE))
    p.add_argument('--json')
    p.add_argument('--png')
    p.add_argument('--validation-manifest', default=str(VALIDATION_MANIFEST),
                   help='manifest whose nights are left out of the sample')
    p.add_argument('--no-validation-exclusion', action='store_true',
                   help='keep the validation nights in the sample')
    a = p.parse_args(argv)
    skip = [] if a.no_validation_exclusion else validation_nights(a.validation_manifest)
    nights, per_frame = load(a.table, skip)
    print(f'validation nights left out: {skip}')
    fitted = [n for n in nights if n['fitted']]
    print(f'{len(nights)} K nights with a night thermal row; {len(fitted)} fitted '
          f'({sum("twilight" in n["flag"] for n in nights)} twilight, '
          f'{sum("noise_limited" in n["flag"] for n in nights)} noise_limited)')
    out = {'script': 'scripts/mosfire/thermal_defaults.py', 'table': Path(a.table).name,
           'clip': {'mad_clip': combine.MAD_CLIP, 'min_for_clip': combine.MIN_FOR_CLIP, 'mad': 'raw (D22)'},
           'excluded_validation': skip, 'eras': {}}
    kept = []
    for era in MOSFIRE.eras:
        rows = [n for n in fitted if era_of(n['night']) is era]
        if not rows:
            out['eras'][era.tag] = {'n_fitted': 0}
            print(f'era {era.tag}: no fitted night')
            continue
        v = np.array([r['value'] for r in rows])
        med = float(np.median(v))
        mad = float(np.median(np.abs(v - med)))
        clip = len(rows) >= combine.MIN_FOR_CLIP and mad > 0
        keep = [r for r in rows if not (clip and abs(r['value'] - med) > combine.MAD_CLIP * mad)]
        drop = [r for r in rows if r not in keep]
        vk = np.array([r['value'] for r in keep])
        e = {'n_fitted': len(rows), 'n_kept': len(keep), 'clip_ref_median': round(med, 4),
             'clip_ref_mad': round(mad, 4), 'eps_eff': round(float(np.median(vk)), 4),
             'mad': round(float(np.median(np.abs(vk - np.median(vk)))), 4),
             'excluded': [(r['night'], round(r['value'], 3)) for r in drop],
             'tube_C_median_of_nights': round(float(np.nanmedian([r['tube_C'] for r in keep])), 2)}
        out['eras'][era.tag] = e
        for r in keep:
            r['era'] = era.tag
        kept += keep
        print(f"era {era.tag}: {len(rows)} fitted, {len(keep)} kept; eps_eff {e['eps_eff']:.3f} (MAD {e['mad']:.3f}; "
              f"clip ref {med:.3f} +- {combine.MAD_CLIP:g} x {mad:.3f}); excluded {e['excluded']}")
        for r in sorted(rows, key=lambda r: r['night']):
            print(f"    {r['night']}  eps_eff {r['value']:.3f} +- {r['err']:.3f}  TUBETEMP {r['tube_C']:+.2f} C  "
                  f"frames {r['n']:3d}  {'kept' if r in keep else 'EXCLUDED'}")
    vk = np.array([r['value'] for r in kept])
    out['eps_eff_overall'] = round(float(np.median(vk)), 4)
    tubes = np.array(list(per_frame.values()))
    nights_with_frames = len({k[0] for k in per_frame})
    out['tubetemp'] = {'median_C': round(float(np.median(tubes)), 2),
                       'p05_p95_C': [round(float(np.percentile(tubes, 5)), 2), round(float(np.percentile(tubes, 95)), 2)],
                       'range_C': [round(float(tubes.min()), 2), round(float(tubes.max()), 2)],
                       'n_frames': int(tubes.size), 'n_nights': nights_with_frames}
    print(f"overall eps_eff (median of {len(kept)} kept nights) {out['eps_eff_overall']:.3f}")
    print(f"TUBETEMP over {tubes.size} on-sky K frames of {nights_with_frames} nights: median "
          f"{out['tubetemp']['median_C']:+.2f} C, 5-95% {out['tubetemp']['p05_p95_C']}, range {out['tubetemp']['range_C']}")
    # what the TUBETEMP spread does to the term: P_ph(T) / P_ph(T_median), median over 2.30-2.40 um
    wl = np.arange(23000.0, 24001.0, 50.0)
    t0 = out['tubetemp']['median_C'] + 273.15

    def move(tc):
        return round(float(np.median(planck_photons(wl, tc + 273.15) / planck_photons(wl, t0))) - 1.0, 3)
    out['tubetemp']['term_change'] = {'p05': move(out['tubetemp']['p05_p95_C'][0]),
                                      'p95': move(out['tubetemp']['p05_p95_C'][1]),
                                      'min': move(out['tubetemp']['range_C'][0]),
                                      'max': move(out['tubetemp']['range_C'][1]),
                                      'per_K': move(out['tubetemp']['median_C'] + 1.0)}
    print(f"the term (2.30-2.40 um) against the median TUBETEMP: 5-95% {out['tubetemp']['term_change']['p05']:+.0%} to "
          f"{out['tubetemp']['term_change']['p95']:+.0%}, full range {out['tubetemp']['term_change']['min']:+.0%} to "
          f"{out['tubetemp']['term_change']['max']:+.0%}, {out['tubetemp']['term_change']['per_K']:+.1%} per K")
    # correlation: pooled with era offsets removed, and per era
    x = np.array([r['tube_C'] for r in kept])
    off = {tag: np.median([r['value'] for r in kept if r['era'] == tag]) for tag in {r['era'] for r in kept}}
    y = np.array([r['value'] - off[r['era']] for r in kept])
    out['correlation'] = {'pooled_era_offsets_removed': fit_line(x, y), 'per_era': {}}
    for tag in sorted(off):
        s = np.array([r['era'] == tag for r in kept])
        if s.sum() >= 3:
            out['correlation']['per_era'][tag] = fit_line(x[s], vk[s])
    c = out['correlation']['pooled_era_offsets_removed']
    print(f"eps_eff vs TUBETEMP (pooled, era offsets removed, {c['n']} nights): slope {c['slope_per_K']:+.4f} +- "
          f"{c['slope_err']:.4f} per K ({abs(c['slope_per_K']) / c['slope_err']:.1f} sigma), r {c['pearson_r']:+.2f} "
          f"(p {c['p']:.2f}); residual rms {c['resid_rms']:.3f}, 1.4826 MAD {c['resid_mad_sigma']:.3f}")
    for tag, cc in out['correlation']['per_era'].items():
        print(f"    era {tag}: n {cc['n']} slope {cc['slope_per_K']:+.4f} +- {cc['slope_err']:.4f} per K, "
              f"r {cc['pearson_r']:+.2f} (p {cc['p']:.2f}), residual rms {cc['resid_rms']:.3f}")
    # constancy at fixed TUBETEMP: the residual scatter about the slope against the 3-MAD band
    band = combine.MAD_CLIP * c['resid_mad_sigma'] / 1.4826
    resid = y - (c['intercept'] + c['slope_per_K'] * x)
    outside = [(r['night'], round(float(d), 3)) for r, d in zip(kept, resid) if abs(d) > band]
    out['constancy'] = {'resid_mad_raw': round(c['resid_mad_sigma'] / 1.4826, 4), 'band_3mad': round(band, 4),
                        'frac_scatter': round(c['resid_mad_sigma'] / out['eps_eff_overall'], 3),
                        'outside_after_slope': outside}
    print(f"at fixed TUBETEMP: residual scatter {c['resid_mad_sigma']:.3f} (1.4826 MAD; "
          f"{100 * out['constancy']['frac_scatter']:.0f}% of eps_eff); 3-MAD band +-{band:.3f}; outside: {outside}")
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=1))
        print(f'wrote {a.json}')
    if a.png:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(6.4, 4.2))
        for k, tag in enumerate(sorted(off)):
            rs = [r for r in fitted if era_of(r['night']).tag == tag]
            kx = [r['tube_C'] for r in rs if r in kept]
            ky = [r['value'] for r in rs if r in kept]
            ax.errorbar(kx, ky, yerr=[r['err'] for r in rs if r in kept], fmt='o', color=f'C{k}', label=f'{tag}')
            ex = [r for r in rs if r not in kept]
            if ex:
                ax.plot([r['tube_C'] for r in ex], [r['value'] for r in ex], 'o', mfc='none', color=f'C{k}',
                        label=f'{tag} (excluded)')
            ax.axhline(out['eras'][tag]['eps_eff'], color=f'C{k}', ls=':', lw=1)
        ax.set_xlabel('TUBETEMP [C] (night median)')
        ax.set_ylabel(r'fitted $\epsilon_{\rm eff}$ (2.30-2.40 $\mu$m)')
        ax.set_title('MOSFIRE K thermal emissivity per night (D60)', fontsize=10)
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(a.png, dpi=120)
        print(f'wrote {a.png}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
