#!/usr/bin/env python
"""Figures and tables for the MOSFIRE H-band report (``reports/Keck_MOSFIRE_H_report_20261207.md``).

The H counterpart of ``make_report_figures.py`` plus ``report_tables.py`` (the J report's scripts,
left unchanged so the J report stays reproducible). Written for H prompt 9 (2026-12-07).

Usage:
    conda run -n pypeit14b python scripts/mosfire/make_report_H.py [--outdir reports/figures] [--tables-only]

Writes into ``--outdir`` (each figure is the report's figure of the same number):

1. ``mosfire_H_era_throughput.png``: the H era curves (``thru_median`` with the ``thru_mad`` band), XTcalc's
   2012 H efficiency on our aperture (``Heff.sm.dat`` x 0.94^2 x 75 / 72.37, XTcalc's H reflectance; H filter divided out inside its
   half-power band), the H half-power band and the common window; below, every H standard's harvested
   filter-free curve, coloured by era, dotted for rows the combine leaves out (``excluded_*``, ``narrow``).
2. (``docs/figures/mosfire_throughput_trend_H.png`` from ``plot_throughput_trend.py --group H``; not made here.)
3. ``mosfire_H_monitor.png``: the H calibration monitor: standards' spatial FWHM (night medians), the
   dome-flat rate at the four flat nodes, and the OH line flux above the atmosphere over the Gemini model
   (an empirical ``sky_scale``; non-twilight frames), all against date.
4. ``mosfire_H_sky_excess.png``: ``keck_etcs/data/sky/mosfire_sky_excess_H.ecsv`` (D61): the excess with its
   error, the measured floor and the Gemini model's floor, in Gemini units.
5. ``mosfire_H_validation.png``: a copy of ``validate_j0841.py``'s figure for J1532+2237 (2022-01-11), from
   ``$KECK_ETCS_DATA/mosfire/20220111/H/validation/validation_j1532p2237.png``.
6. ``mosfire_H_xtcalc_comparison.png``: median S/N per pixel against H (AB) for the 0.7" and 1.0" slits from
   ``compare_xtcalc.py --band H`` (``$KECK_ETCS_DATA/external/xtcalc/comparison/xtcalc_comparison_H.ecsv``).
7. ``mosfire_H_etc_example.png``: ``compute`` for an H = 20 AB point source with the schema defaults
   (S/N per pixel; source, sky and thermal electrons), and the exposure per frame for S/N 5 per resolution
   element in 8 frames against magnitude, H beside J.

Prints the report's Markdown tables: the H standards; per-era statistics of ``thru_median_common`` with the
residual correlations; the ETC predictions per era; the XTcalc comparison and attribution; the monitor
summary; the validation summary.
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from astropy.table import Table

from keck_etcs import etc, paths
from keck_etcs.calib import trend
from keck_etcs.calib.harvest import EFF_APERTURE
from keck_etcs.instruments.base import DATA_DIR
from keck_etcs.instruments.mosfire import MOSFIRE

REPO = Path(__file__).resolve().parents[2]
THRU = DATA_DIR / 'mosfire' / 'throughput'
BAND = 'H'
ERA_COLORS = {'2012-04..2016-09': 'tab:blue', '2017-02..2025-02': 'tab:green', '2025-04..': 'tab:red'}
ERA_DATE = {'2012-04..2016-09': '2014-06-01', '2017-02..2025-02': '2020-01-01', '2025-04..': '2025-08-01'}
VALIDATION = Path('mosfire') / '20220111' / 'H' / 'validation'
KMREF_H = 0.94
"""XTcalc's Keck mirror reflectance in H (``Hstat`` in ``XTcalc.pro``; 0.89 in J; ``compare_xtcalc.STAT``)."""


def h_rows():
    t = Table.read(THRU / 'standards.ecsv', format='ascii.ecsv')
    t = t[np.array([str(f) == BAND for f in t['filter']])]
    t.sort('date')
    return t


def flag_str(r):
    f = r['flag']
    return '' if np.ma.is_masked(f) else str(f)


def used(r):
    f = flag_str(r)
    return 'excluded' not in f and 'narrow' not in f


def era_name(date):
    return getattr(trend.era_of(str(date), MOSFIRE.eras), 'name', '-')


def h_eras():
    """The eras that have an H era file."""
    return [e for e in MOSFIRE.eras if (DATA_DIR / MOSFIRE.throughput_file(e, group=BAND)).exists()]


def half_power(band):
    f = Table.read(DATA_DIR / MOSFIRE.bands[band].filter_file, format='ascii.ecsv')
    w, t = np.asarray(f['wave_A'], float), np.asarray(f['transmission'], float)
    above = w[t >= 0.5 * t.max()]
    return above.min(), above.max()


def curve_file(r):
    f = THRU / 'standards' / Path(str(r['thru_curve_file'])).name
    return f if f.exists() else None


# ---------------------------------------------------------------- figures

def fig_era(out, rows):
    win = MOSFIRE.bands[BAND].common_window_A
    fig, (a, b) = plt.subplots(2, 1, figsize=(9, 8), sharex=True)
    for era in h_eras():
        t = Table.read(DATA_DIR / MOSFIRE.throughput_file(era, group=BAND), format='ascii.ecsv')
        w, m, d = (np.asarray(t[c], float) for c in ('wave', 'thru_median', 'thru_mad'))
        c = ERA_COLORS[era.name]
        a.plot(w, m, color=c, lw=1.2, label=f"{era.name} ({len(t.meta['standards'])} std)")
        ok = np.isfinite(d)
        a.fill_between(w[ok], (m - d)[ok], (m + d)[ok], color=c, alpha=0.2, lw=0)
    xf = paths.data_root() / 'external' / 'xtcalc' / 'XTcalc_dir' / 'MosfireSpecEff' / 'Heff.sm.dat'
    if xf.exists():
        xw, xe = np.loadtxt(xf, unpack=True)
        fc = MOSFIRE.filter_curve(BAND)
        fh = np.interp(xw, fc['wave_A'], fc['transmission'], left=0.0, right=0.0)
        inside = fh >= 0.5 * fc['transmission'].max()
        xff = np.where(inside, np.clip(xe, 0, None) * KMREF_H ** 2 * 75.0 / EFF_APERTURE / np.where(inside, fh, 1),
                       np.nan)
        a.plot(xw, xff, 'k--', lw=1, label='XTcalc 2012 / H filter (x 0.94$^2$ x 75/72.37)')
    lo, hi = half_power(BAND)
    a.annotate('', xy=(lo, 0.15), xytext=(hi, 0.15), arrowprops=dict(arrowstyle='<->', color='gray'))
    a.text(0.5 * (lo + hi), 0.156, 'H half-power', ha='center', fontsize=8, color='gray')
    a.axvspan(*win, color='gold', alpha=0.15, lw=0, label=f'common window {win[0]:.0f}-{win[1]:.0f} A')
    a.set_ylabel('filter-free throughput')
    a.set_ylim(0, 0.5)
    a.legend(fontsize=8, loc='lower center', ncol=2)
    a.set_title('MOSFIRE H system throughput (telescope + spectrograph + detector), mosfire-2026.10-dev',
                fontsize=10)
    n = 0
    for r in rows:
        f = curve_file(r)
        if f is None:
            continue
        c = Table.read(f, format='ascii.ecsv')
        w = np.asarray(c['wave'], float)
        th = np.ma.filled(np.ma.asarray(c['thru'], float), np.nan)
        u = used(r)
        b.plot(w, th, color=ERA_COLORS.get(era_name(r['date']), 'gray'), lw=0.6,
               ls='-' if u else ':', alpha=0.9 if u else 0.6)
        n += 1
    for name in ERA_COLORS:
        if name in [e.name for e in h_eras()]:
            b.plot([], [], color=ERA_COLORS[name], label=name)
    b.plot([], [], color='gray', ls=':', label='left out (nonlinear, 3 MAD, narrow slit)')
    b.set_ylim(0, 0.5)
    b.set_xlim(14400, 18300)
    b.set_xlabel('vacuum wavelength (A)')
    b.set_ylabel('per-standard throughput')
    b.legend(fontsize=8, loc='lower center', ncol=2)
    b.set_title(f'{n} H standard-star rows, filter divided out (before the combine cuts of design 4.5)',
                fontsize=10)
    fig.tight_layout()
    fig.savefig(out, dpi=120)
    plt.close(fig)


def monitor_h():
    t = Table.read(DATA_DIR / 'mosfire' / 'monitor' / 'calib_monitor.ecsv', format='ascii.ecsv')
    return t[np.array([str(f) == BAND for f in t['filter']])]


def sky_ratio_rows(m):
    """Per-frame OH flux above the atmosphere over the Gemini model (the monitor's empirical sky_scale)."""
    s = m[(m['metric'] == 'line_flux_above')]
    flags = np.array([str(f) for f in s['flag']])
    keep = np.array(['sum' in f and 'twilight' not in f for f in flags])
    s = s[keep]
    v = np.array(s['value'], float) / np.array(s['err'], float)
    return s, v


def fig_monitor(out, m):
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.3))
    a = ax[0]
    s = m[m['metric'] == 'fwhm_scalar_arcsec']
    nights = sorted(set(str(n) for n in s['night']))
    yr = [trend.decimal_year(f'{n[:4]}-{n[4:6]}-{n[6:]}') for n in nights]
    med = [np.nanmedian(np.array(s['value'][s['night'] == n], float)) for n in nights]
    a.plot(yr, med, 'o')
    a.set(xlabel='year', ylabel='FWHM (arcsec, night median)', title='(a) standards\' spatial FWHM')
    a.grid(alpha=0.3)
    a = ax[1]
    s = m[m['metric'] == 'flat_rate']
    for w in [float(x) for x in MOSFIRE.bands[BAND].zp_nodes_A]:
        sw = s[np.isclose(np.array(s['wave_A'], float), w)]
        ns = sorted(set(str(n) for n in sw['night']))
        a.plot([trend.decimal_year(f'{n[:4]}-{n[4:6]}-{n[6:]}') for n in ns],
               [np.nanmedian(np.array(sw['value'][sw['night'] == n], float)) for n in ns], 'o', ms=4,
               label=f'{w:.0f} A')
    a.set(xlabel='year', ylabel='flat rate (e-/s/pix, night median)',
          title='(b) dome-flat rate at the zero-point nodes')
    a.legend(fontsize=7)
    a.grid(alpha=0.3)
    a = ax[2]
    s, v = sky_ratio_rows(m)
    yr = [trend.decimal_year(f'{str(n)[:4]}-{str(n)[4:6]}-{str(n)[6:]}') for n in s['night']]
    a.plot(yr, v, '.', alpha=0.6)
    a.axhline(1, color='k', lw=0.5)
    a.set(xlabel='year', ylabel='OH flux / Gemini model', title='(c) OH lines over Gemini (non-twilight frames)')
    a.text(0.02, 0.03, 'values < 0: 1.45 s CDS standard frames', transform=a.transAxes, fontsize=7, color='gray')
    a.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out, dpi=120)
    plt.close(fig)


def fig_sky_excess(out):
    t = Table.read(DATA_DIR / 'sky' / f'mosfire_sky_excess_{BAND}.ecsv', format='ascii.ecsv')
    fig, a = plt.subplots(figsize=(9, 4.3))
    a.errorbar(t['wave_A'], t['excess'], t['excess_err'], fmt='o-', ms=3, label='excess (shipped curve)')
    a.plot(t['wave_A'], t['measured_floor'], 's', ms=3, label='measured floor')
    a.plot(t['wave_A'], t['model_floor'], '^', ms=3, label='Gemini model floor')
    a.axhline(float(np.median(t['excess'])), color='tab:blue', ls=':', lw=0.8,
              label=f"band median {np.median(t['excess']):.2f}")
    a.set(xlabel='vacuum wavelength (A)', ylabel='photons/s/arcsec$^2$/nm/m$^2$ (Gemini units)',
          title='H sky continuum excess over the Gemini model, 10th-percentile floors per 100 A (D61)')
    a.legend(fontsize=8)
    a.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out, dpi=120)
    plt.close(fig)


def xtcalc_table():
    return Table.read(paths.data_root() / 'external' / 'xtcalc' / 'comparison' / f'xtcalc_comparison_{BAND}.ecsv',
                      format='ascii.ecsv')


def fig_xtcalc(out):
    t = xtcalc_table()
    fig, axes = plt.subplots(2, 2, figsize=(10, 6.5), sharex=True, gridspec_kw={'height_ratios': [2, 1]})
    for j, slit in enumerate((0.7, 1.0)):
        s = np.isclose(t['slit_arcsec'], slit)
        m = np.asarray(t['mag_ab'][s], float)
        a, r = axes[0, j], axes[1, j]
        a.semilogy(m, t['snr_xtcalc'][s], 'o-', label='XTcalc as coded')
        a.semilogy(m, t['snr_xtcalc_plain_median'][s], 's--', label='XTcalc, true band median')
        a.semilogy(m, t['snr_keck_etcs'][s], 'D-', label='keck_etcs (mosfire-2026.10-dev)')
        a.set_title(f'H, {slit}" slit, 0.7" seeing, 4 x 120 s ABBA MCDS-16', fontsize=10)
        a.set_ylabel('median S/N per pixel')
        a.grid(alpha=0.3)
        r.plot(m, t['ratio_ours_over_xtcalc'][s], 'D-', color='tab:green', label='keck_etcs / XTcalc as coded')
        r.plot(m, np.asarray(t['snr_keck_etcs'][s]) / np.asarray(t['snr_xtcalc_plain_median'][s]), 's--',
               color='tab:orange', label='keck_etcs / XTcalc true median')
        r.axhline(1, color='k', lw=0.5)
        r.set_xlabel('H (AB)')
        r.set_ylabel('ratio')
        r.grid(alpha=0.3)
    axes[0, 0].legend(fontsize=8)
    axes[1, 0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out, dpi=120)
    plt.close(fig)


def fig_example(out):
    o = etc.compute({'band': BAND, 'source': {'mag': 20.0}})
    w = np.asarray(o['wave_A'])
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.5), gridspec_kw={'width_ratios': [3, 2]})
    a.plot(w, o['snr_pixel'], color='k', lw=0.6, label='S/N per pixel')
    a.axhline(o['summary']['snr_pixel_median'], color='tab:orange',
              label=f"band median {o['summary']['snr_pixel_median']:.2f}")
    a.set_xlabel('vacuum wavelength (A)')
    a.set_ylabel('S/N per pixel (4 frames)')
    a2 = a.twinx()
    a2.semilogy(w, o['sky_e'], color='tab:blue', lw=0.4, alpha=0.6, label='sky e-')
    a2.semilogy(w, o['signal_e'], color='tab:red', lw=0.8, alpha=0.8, label='source e-')
    a2.semilogy(w, np.maximum(o['thermal_e'], 1e-3), color='tab:brown', lw=0.8, label='thermal e- (in sky)')
    a2.set_ylabel('electrons per pixel in the aperture (4 frames)')
    h1, l1 = a.get_legend_handles_labels()
    h2, l2 = a2.get_legend_handles_labels()
    a.legend(h1 + h2, l1 + l2, fontsize=8, loc='upper left')
    a.set_title(f"H = 20 AB point source, 0.7\" slit and seeing, 4 x 120 s ABBA, era {o['meta']['era']}",
                fontsize=10)
    mags = np.arange(18.0, 23.01, 0.5)
    for band, c in ((BAND, 'tab:orange'), ('J', 'tab:green')):
        ts = [etc.compute({'band': band, 'source': {'mag': float(m)}, 'n_frames': 8, 'target_snr': 5,
                           'snr_reference': 'resel'})['summary']['exptime_s'] for m in mags]
        b.semilogy(mags, ts, 'o-', color=c, label=band)
    b.axhline(1.455, color='gray', ls=':', lw=0.8)
    b.axhline(3600, color='gray', ls=':', lw=0.8)
    b.set_xlabel('magnitude (AB)')
    b.set_ylabel('exposure per frame (s)')
    b.set_title('S/N 5 per resolution element (band median), 8 frames', fontsize=10)
    b.legend(fontsize=8)
    b.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out, dpi=120)
    plt.close(fig)


# ---------------------------------------------------------------- tables

def table_standards(rows):
    print('| Date | Star | Class | Mask | Read | t [s] | Airmass | PWV [mm] | zp_mid | thru_common | Era | Flag |')
    print('|---|---|---|---|---|---|---|---|---|---|---|---|')
    for r in rows:
        read = 'CDS' if int(r['sampmode']) == 2 else f"MCDS-{int(r['numreads'])}"
        flag = ', '.join(f for f in flag_str(r).split(',') if f not in ('ok', 'pwv_extrapolated', 'pwv_weak')) or '-'
        mask = (f"long2pos_specphot {float(r['slit_width']):g}\"" if float(r['slit_length']) <= 1
                else f"LONGSLIT-{int(r['slit_length'])}x{float(r['slit_width']):g}")
        pwv = f"{float(r['pwv_fit']):.1f}" + ('*' if 'pwv_extrapolated' in flag_str(r) else '')
        zp = r['zp_mid']
        zp = f'{float(zp):.2f}' if not np.ma.is_masked(zp) and np.isfinite(float(zp)) else '-'
        print(f"| {r['date']} | {str(r['standard']).lstrip('*')} | {r['std_class']} | {mask} | {read} | "
              f"{float(r['exptime']):.1f} | {float(r['airmass']):.2f} | {pwv} | {zp} | "
              f"{float(r['thru_median_common']):.3f} | {era_name(r['date'])} | {flag} |")
    print()


def table_eras(rows):
    u = np.array([used(r) for r in rows])
    dates = [str(d) for d in np.asarray(rows['date'])[u]]
    vals = np.asarray(rows['thru_median_common'], float)[u]
    print('| Era | n | thru_common median | MAD | slope [%/yr] | Curve range [A] |')
    print('|---|---|---|---|---|---|')
    for s in trend.era_stats(dates, vals, MOSFIRE.eras):
        if s['n'] == 0:
            print(f"| {s['era']} | 0 | - | - | - | (2017-2025 curve used, with a warning) |")
            continue
        era = next(e for e in MOSFIRE.eras if e.name == s['era'])
        t = Table.read(DATA_DIR / MOSFIRE.throughput_file(era, group=BAND), format='ascii.ecsv')
        slope = '-' if s['slope_pct_yr'] is None else f"{s['slope_pct_yr']:+.1f} +- {s['slope_err']:.1f}"
        print(f"| {s['era']} | {s['n']} | {s['median']:.3f} | {s['mad_pct']:.1f} % | {slope} | "
              f"{t['wave'][0]:.0f}-{t['wave'][-1]:.0f} |")
    print()
    eras = [era_name(d) for d in dates]
    for col in ('airmass', 'pwv_fit', 'exptime'):
        x = np.asarray(rows[col], float)[u]
        c = trend.correlation(x, vals, by_era=eras)
        print(f"residual thru_common vs {col}: n {c['n']}, r {c['r']:+.2f}, {c['sigma']:.1f} sigma")
    zp = np.ma.filled(np.ma.asarray(rows['zp_mid'], float), np.nan)
    cls = np.array([str(c) for c in rows['std_class']])
    for k in ('WD', 'A0V'):
        s = u & (cls == k)
        print(f"zp_mid {k} (used): {', '.join(f'{z:.3f}' for z in zp[s])}")
    print()


def table_etc():
    print('| Era (H = 20 AB, defaults) | S/N per pixel | S/N per resel | warnings |')
    print('|---|---|---|---|')
    for era in MOSFIRE.eras:
        o = etc.compute({'band': BAND, 'source': {'mag': 20.0}, 'throughput': {'date': ERA_DATE[era.name]}})
        print(f"| {era.name} | {o['summary']['snr_pixel_median']:.2f} | {o['summary']['snr_resel_median']:.2f} | "
              f"{len(o['warnings'])} |")
    o = etc.compute({'band': BAND, 'source': {'mag': 20.0}})
    print()
    print('defaults, latest era: ' + '; '.join(o['warnings']))
    print(f"saturation: {o['saturation']}")
    print(f"thermal_e / sky_e median {np.median(np.asarray(o['thermal_e']) / np.asarray(o['sky_e'])):.2e}, "
          f"max {np.max(np.asarray(o['thermal_e']) / np.asarray(o['sky_e'])):.3f}")
    print()


def table_xtcalc():
    t = xtcalc_table()
    print('| H (AB) | 0.7": XTcalc | true median | keck_etcs | ratio | 1.0": XTcalc | true median | keck_etcs | ratio |')
    print('|---|---|---|---|---|---|---|---|---|')
    for mag in sorted(set(float(m) for m in t['mag_ab'])):
        cells = []
        for slit in (0.7, 1.0):
            r = t[np.isclose(t['slit_arcsec'], slit) & np.isclose(t['mag_ab'], mag)][0]
            fmt = (lambda v: f'{v:.3f}') if r['snr_xtcalc'] < 10 else (lambda v: f'{v:.2f}')
            cells += [fmt(r['snr_xtcalc']), fmt(r['snr_xtcalc_plain_median']), fmt(r['snr_keck_etcs']),
                      f"{r['ratio_ours_over_xtcalc']:.3f}"]
        print(f'| {mag:.0f} | ' + ' | '.join(cells) + ' |')
    print()
    a = Table.read(paths.data_root() / 'external' / 'xtcalc' / 'comparison' / f'xtcalc_attribution_{BAND}.ecsv',
                   format='ascii.ecsv')
    print('| Step | Change | Factor (H = 17 / 20 / 23, 0.7") |')
    print('|---|---|---|')
    s = a[np.isclose(a['slit_arcsec'], 0.7)]
    for step in sorted(set(int(x) for x in s['step'])):
        if step == 0:
            continue
        rr = [s[(s['step'] == step) & np.isclose(s['mag_ab'], m)][0] for m in (17.0, 20.0, 23.0)]
        print(f"| {step} | {rr[0]['change']} | " + ' / '.join(f"{r['factor']:.3f}" for r in rr) + ' |')
    print()


def table_monitor(m):
    print(f'monitor: {len(m)} H rows on {len(set(str(n) for n in m["night"]))} nights')
    for met in ('fwhm_scalar_arcsec', 'flat_rate', 'line_flux'):
        v = np.array(m['value'][m['metric'] == met], float)
        print(f'  {met}: {v.size} rows, median {np.nanmedian(v):.3g}, 16-84 % {np.nanpercentile(v, 16):.3g}-'
              f'{np.nanpercentile(v, 84):.3g}')
    s, v = sky_ratio_rows(m)
    nights = sorted(set(str(n) for n in s['night']))
    per = [float(np.nanmedian(v[np.array([str(x) == n for x in s['night']])])) for n in nights]
    print(f'  OH flux / Gemini (non-twilight sum rows): {v.size} frames on {len(nights)} nights; '
          f'night medians {", ".join(f"{n}:{p:.2f}" for n, p in zip(nights, per))}; median {np.median(per):.2f}')
    flagged = [str(f) for f in m['flag'] if 'trend_3mad' in str(f)]
    print(f'  trend_3mad rows: {len(flagged)}')
    print()


def table_validation():
    root = paths.data_root()
    for d in ('validation_S24b_2026-11-03', 'validation'):
        f = root / VALIDATION.parent / d / 'validation_j1532p2237_summary.json'
        if not f.exists():
            continue
        s = json.loads(f.read_text())
        r, sk = s['ratio_etc_over_measured'], s['sky']
        print(f"{d}: keck_etcs {s['keck_etcs_version']}, measured {s['measured']['snr_coadd_median']:.2f} "
              f"(frames {s['measured']['snr_frames_median']:.2f}), ETC {s['etc']['snr_pixel_median']:.2f}; "
              f"band {r['band']:.3f}, interline {r['interline']:.3f}, per frame "
              f"{', '.join(f'{x:.2f}' for x in r['per_frame'])}; signal {s['signal_ratio_etc_over_measured']:.3f}; "
              f"sky lines {sk['ratio_lines_meas_over_gemini']:.3f}, interline {sk['ratio_interline_meas_over_gemini']:.3f}"
              f" (sky_scale {sk['with_sky_scale_interline']['sky_scale']:.3f}: band "
              f"{sk['with_sky_scale_interline']['band']:.3f}, interline {sk['with_sky_scale_interline']['interline']:.3f});"
              f" aperture {s['effective_aperture']['length_fwhm']}; N5 "
              f"{s['n5_oh_centroid_offset_meas_minus_gemini']['median_offset_A']:+.3f} A; "
              f"seeing {s['measured']['seeing_arcsec']:.2f}\"; H {s['measured']['mag_ab_intrinsic']:.2f} AB; "
              f"sens scale {s['provenance']['sens_scale']['factor']:.3f} "
              f"(rms {100 * s['provenance']['sens_scale']['factor_rms_over_window']:.1f} %)")
    print()


def table_xtcalc_throughput():
    """Era curve x H filter against XTcalc's 2012 H efficiency on our aperture (as verify_release.py check 2 for J)."""
    xf = paths.data_root() / 'external' / 'xtcalc' / 'XTcalc_dir' / 'MosfireSpecEff' / 'Heff.sm.dat'
    if not xf.exists():
        return
    xw, xe = np.loadtxt(xf, unpack=True)
    xe = np.clip(xe, 0, None) * KMREF_H ** 2 * 75.0 / EFF_APERTURE
    fc = MOSFIRE.filter_curve(BAND)
    lo, hi = half_power(BAND)
    for era in h_eras():
        t = Table.read(DATA_DIR / MOSFIRE.throughput_file(era, group=BAND), format='ascii.ecsv')
        w = np.asarray(t['wave'], float)
        ours = np.asarray(t['thru_median'], float) * np.interp(w, fc['wave_A'], fc['transmission'])
        x = np.interp(w, xw, xe, left=np.nan, right=np.nan)
        sel = (w >= max(lo, w[0])) & (w <= min(hi, xw.max())) & np.isfinite(x) & (x > 0)
        r = ours[sel] / x[sel]
        edges = np.arange(w[sel][0], w[sel][-1] + 250, 250)
        bins = [np.median(r[(w[sel] >= e) & (w[sel] < e + 250)]) for e in edges[:-1]
                if ((w[sel] >= e) & (w[sel] < e + 250)).sum() > 50]
        print(f"{era.name}: ours x H filter / XTcalc 2012 over {w[sel][0]:.0f}-{w[sel][-1]:.0f} A: median "
              f"{np.median(r):.3f}; 250 A bins {min(bins):.3f}-{max(bins):.3f}")
    print()


def table_provenance(rows):
    print('| Image | PypeIt | rows | used in the curves |')
    print('|---|---|---|---|')
    keys = {}
    for r in rows:
        img = str(r['image']).split(':')[-1] if not np.ma.is_masked(r['image']) and str(r['image']) else 'local'
        pin = str(r['pypeit_git_sha'])[:7] if not np.ma.is_masked(r['pypeit_git_sha']) else '-'
        k = keys.setdefault((img, pin), [0, 0])
        k[0] += 1
        k[1] += int(used(r))
    for (img, pin), (n, u) in sorted(keys.items()):
        print(f'| {img} | `{pin}` | {n} | {u} |')
    print()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--outdir', default=str(REPO / 'reports' / 'figures'))
    p.add_argument('--tables-only', action='store_true')
    args = p.parse_args()
    rows = h_rows()
    m = monitor_h()
    table_standards(rows)
    table_eras(rows)
    table_etc()
    table_xtcalc()
    table_monitor(m)
    table_validation()
    table_provenance(rows)
    table_xtcalc_throughput()
    if args.tables_only:
        return 0
    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)
    fig_era(out / 'mosfire_H_era_throughput.png', rows)
    fig_monitor(out / 'mosfire_H_monitor.png', m)
    fig_sky_excess(out / 'mosfire_H_sky_excess.png')
    shutil.copy2(paths.data_root() / VALIDATION / 'validation_j1532p2237.png', out / 'mosfire_H_validation.png')
    fig_xtcalc(out / 'mosfire_H_xtcalc_comparison.png')
    fig_example(out / 'mosfire_H_etc_example.png')
    for f in sorted(out.glob('mosfire_H_*.png')):
        print(f'wrote {f.relative_to(REPO) if f.is_relative_to(REPO) else f}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
