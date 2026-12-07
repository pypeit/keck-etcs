"""Review one MOSFIRE band's calibration products from the repository alone.

Written for H-band prompt 7 (2026-12-07): a single command that lets the user
look over a band's results on any machine with a checkout and the
``keck_etcs`` package installed. It needs no PypeIt, no S3 access and no
``KECK_ETCS_DATA``. If the data root is present, it also reports the
validation night and the XTcalc comparison.

Prints:
  - the era throughput files (median over the common window, n_std, the
    measured range, calib_version);
  - every standard of the band in ``standards.ecsv`` (date, star, class,
    slit, thru_median_common, flag);
  - ``compute()`` on ``examples/<band>_point.json`` (summary, saturation,
    warnings);
  - if found under ``$KECK_ETCS_DATA``: the validation summary and the
    XTcalc comparison table.

Writes ``<outdir>/review_<band>.png`` with four panels:
  (a) the era curves (median +- MAD) over each standard's filter-free curve
      (grey = used, red = excluded or narrow);
  (b) thru_median_common per standard against date, by era and flag;
  (c) the sky-excess curve, if the band has one;
  (d) S/N per pixel and the sky/thermal counts for the example.

Usage::

    python scripts/mosfire/review_band.py --band H [--outdir DIR] [--no-plot]
"""
import argparse
import json
import os
from pathlib import Path

import numpy as np
from astropy.table import Table

from keck_etcs.etc import compute

REPO = Path(__file__).resolve().parents[2]
DATA = REPO / 'keck_etcs' / 'data'
THRU = DATA / 'mosfire' / 'throughput'


def era_files(band):
    return sorted(f for f in THRU.glob(f'mosfire_thru_{band}_*.ecsv') if 'provisional' not in f.name)


def standards(band):
    t = Table.read(THRU / 'standards.ecsv', format='ascii.ecsv')
    t = t[np.array([str(f) == band for f in t['filter']])]
    t.sort('date')
    return t


def flag_of(row):
    f = row['flag']
    return '' if np.ma.is_masked(f) or f is None else str(f)


def used(row):
    f = flag_of(row)
    return not any(k in f for k in ('excluded', 'narrow'))


def report_eras(band):
    print(f'\n== Era throughput files ({band}) ==')
    out = []
    for f in era_files(band):
        t = Table.read(f, format='ascii.ecsv')
        m = t.meta
        win = m.get('common_window_A') or m.get('COMMON_WINDOW')
        if win is not None:
            sel = (t['wave'] >= win[0]) & (t['wave'] <= win[1])
        else:
            sel = np.ones(len(t), bool)
        med = float(np.nanmedian(t['thru_median'][sel]))
        nstd = int(np.nanmax(t['n_std']))
        print(f'{f.name:34s} {t["wave"][0]:.0f}-{t["wave"][-1]:.0f} A  median {med:.3f}  '
              f'n_std<= {nstd:2d}  calib {m.get("calib_version", "?")}')
        out.append((f, t))
    return out


def report_standards(band, st):
    print(f'\n== Standards in standards.ecsv ({band}): {len(st)} rows, '
          f'{sum(used(r) for r in st)} used ==')
    for r in st:
        print(f'{r["date"]}  {str(r["standard"]):14s} {str(r["std_class"]):4s} slit {float(r["slit_width"]):4.1f}"  '
              f'thru {float(r["thru_median_common"]):.3f}  {flag_of(r)}')


def report_compute(band):
    ex = REPO / 'examples' / f'{band}_point.json'
    inp = json.loads(ex.read_text())
    o = compute(inp)
    s, sat = o['summary'], o['saturation']
    print(f'\n== compute({ex.relative_to(REPO)}) ==')
    print(f'calib {o["meta"]["calib_version"]}, era {o["meta"]["era"]}, keck_etcs {o["meta"]["keck_etcs_version"]}')
    print(f'S/N per pixel (band median) {s["snr_pixel_median"]:.3f}, per resel {s["snr_resel_median"]:.3f}')
    print(f'saturation: flag {sat["flag"]}, peak {sat["peak_adu_per_frame"]:.0f} ADU at {sat["wave_A"]:.0f} A, '
          f'frac_pix_nonlinear_1pct {sat["frac_pix_nonlinear_1pct"]}')
    for w in o['warnings']:
        print('  warning:', w)
    return o


def report_data_root(band):
    root = Path(os.path.expanduser(os.environ.get('KECK_ETCS_DATA', '~/Projects/PypeIt/keck-etcs-data')))
    if not root.is_dir():
        print(f'\n(no data root at {root}: validation and XTcalc comparison skipped)')
        return None
    print(f'\n== From the data root {root} ==')
    vals = sorted(root.glob(f'mosfire/*/{band}/validation/validation_*_summary.json'))
    for v in vals:
        d = json.loads(v.read_text())
        print(f'validation {v.relative_to(root)}')
        print(f'  ratio ETC/measured: {json.dumps(d.get("ratio_etc_over_measured"))}')
        print(f'  criterion: {json.dumps(d.get("criterion"))}')
        print(f'  figure: {v.with_name(v.name.replace("_summary.json", ".png"))}')
    if not vals:
        print(f'no validation summary for {band}')
    xt = root / 'external' / 'xtcalc' / 'comparison' / f'xtcalc_comparison_{band}.ecsv'
    if xt.exists():
        t = Table.read(xt, format='ascii.ecsv')
        print(f'XTcalc comparison {xt.name}: columns {t.colnames}')
        t.pprint(max_lines=40, max_width=200)
    return vals


def plot(band, eras, st, o, outdir):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(2, 2, figsize=(13, 9))
    a = ax[0, 0]
    for r in st:
        f = THRU / str(r['thru_curve_file']) if not np.ma.is_masked(r['thru_curve_file']) else None
        if f is None or not f.exists():
            f = THRU / 'standards' / f'{r["standard"]}_{str(r["date"]).replace("-", "")}_{band}.ecsv'
        if f.exists():
            c = Table.read(f, format='ascii.ecsv')
            a.plot(c['wave'], c['thru'], lw=0.5, color='0.7' if used(r) else 'tab:red', alpha=0.6)
    for (f, t), col in zip(eras, ('tab:blue', 'tab:green', 'tab:purple')):
        a.plot(t['wave'], t['thru_median'], color=col, lw=2, label=f.stem.replace('mosfire_thru_', ''))
        a.fill_between(t['wave'], t['thru_median'] - t['thru_mad'], t['thru_median'] + t['thru_mad'],
                       color=col, alpha=0.2)
    a.set(xlabel='wavelength (A)', ylabel='filter-free throughput', ylim=(0, 0.6),
          title=f'(a) {band} era curves; grey = standards used, red = excluded/narrow')
    a.legend(fontsize=8)

    a = ax[0, 1]
    from astropy.time import Time
    yr = Time([str(d) for d in st['date']]).decimalyear
    th = np.array(st['thru_median_common'], float)
    u = np.array([used(r) for r in st])
    a.plot(yr[u], th[u], 'o', label='used')
    a.plot(yr[~u], th[~u], 'x', color='tab:red', label='excluded / narrow')
    a.set(xlabel='year', ylabel='thru_median_common', title='(b) per-standard throughput')
    a.legend(fontsize=8)

    a = ax[1, 0]
    sx = DATA / 'sky' / f'mosfire_sky_excess_{band}.ecsv'
    if sx.exists():
        t = Table.read(sx, format='ascii.ecsv')
        a.errorbar(t['wave_A'], t['excess'], t['excess_err'], fmt='o-', ms=3)
        a.plot(t['wave_A'], t['measured_floor'], '.', label='measured floor')
        a.plot(t['wave_A'], t['model_floor'], '.', label='Gemini floor')
        a.legend(fontsize=8)
        a.set(xlabel='wavelength (A)', ylabel='Gemini units', title=f'(c) {sx.name}')
    else:
        a.text(0.5, 0.5, f'no sky-excess curve for {band}', ha='center', transform=a.transAxes)

    a = ax[1, 1]
    w = np.asarray(o['wave_A'])
    a.plot(w, o['snr_pixel'], lw=0.6, label='S/N per pixel')
    a.set(xlabel='wavelength (A)', ylabel='S/N per pixel',
          title=f'(d) examples/{band}_point.json: median S/N {o["summary"]["snr_pixel_median"]:.2f}')
    b = a.twinx()
    b.semilogy(w, o['sky_e'], color='0.6', lw=0.4, label='sky_e')
    b.semilogy(w, np.maximum(o['thermal_e'], 1e-3), color='tab:orange', lw=0.8, label='thermal_e') \
        if 'thermal_e' in o else None
    b.set_ylabel('e- per pixel per frame')
    b.legend(fontsize=8, loc='upper right')

    fig.tight_layout()
    outdir.mkdir(parents=True, exist_ok=True)
    png = outdir / f'review_{band}.png'
    fig.savefig(png, dpi=120)
    print(f'\nwrote {png}')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--band', default='H')
    p.add_argument('--outdir', default='.', help='where review_<band>.png goes (default: current directory)')
    p.add_argument('--no-plot', action='store_true')
    a = p.parse_args()
    eras = report_eras(a.band)
    st = standards(a.band)
    report_standards(a.band, st)
    o = report_compute(a.band)
    report_data_root(a.band)
    if not a.no_plot:
        plot(a.band, eras, st, o, Path(a.outdir))


if __name__ == '__main__':
    main()
