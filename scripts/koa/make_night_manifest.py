#!/usr/bin/env python
"""Turn a selection of KOA candidate nights into a Nautilus night manifest (plan S14; design 4.8.4).

Usage:
    conda run -n pypeit14b python scripts/koa/make_night_manifest.py pilot [--band H]
    conda run -n pypeit14b python scripts/koa/make_night_manifest.py dryrun
    conda run -n pypeit14b python scripts/koa/make_night_manifest.py batch1
    conda run -n pypeit14b python scripts/koa/make_night_manifest.py BATCH --nights 20150904 20211027 [...]
    conda run -n pypeit14b python scripts/koa/make_night_manifest.py BATCH --era 2017-02..2025-02 [--usable-wide]

Reads ``keck_etcs/data/mosfire/koa_standards_candidates.ecsv``
(``search_mosfire_standards.py``) and writes
``nautilus/manifests/nights_<BATCH>.csv``: one row per night (one pod per
night) with the columns ``night_job.yaml`` expects (design 4.8.4: ``night,
instrument, s3_prefix, standard, slit, spec2d, notes``) plus the optional
columns the driver reads (plan S15a): ``std_class`` (WD, archive or A0V),
``jmag_2mass``, ``hmag_2mass``, ``kmag_2mass`` (the 2MASS magnitudes of an
A0V star; the band's own one scales its model, design D51, plan S24a),
``std_ra``, ``std_dec`` (degrees), ``filter`` and ``band``
(the band to reduce, the same value twice: ``band`` is the D55 name, exported
to the pod as ``$BAND``; ``filter`` the S14 one). A night observed in several
bands is several rows, one per (night, band), and ``s3_prefix`` is the
band's product prefix (``mosfire/<night>`` for the J group,
``mosfire/<night>/<band>`` for Y, H and K; design D55, plan S23d).
``standard`` has its spaces removed (it names files); ``slit`` is the mask
name.

A night with several candidate rows keeps one: usable classes first (WD,
archive, A0V), then wide slits, then the most frames.

``pilot`` (plan S15a): 3-5 public wide-slit *reducible* nights (flats and a
wavelength calibrator: OH frames for LONGSLIT, long2pos arcs for
long2pos_specphot), never 2022-04-09, picked by fixed rules so that the pilot exercises both mask
types, both standard classes and all eras:

1. a WD on a wide LONGSLIT mask with one filter that night, era
   2017-02..2025-02 (the dry-run path on another night);
2. an A0V on ``long2pos_specphot`` with matching lamp arcs (that mask is
   wavelength-calibrated on the Ne/Ar arcs), era 2017-02..2025-02, for the
   A0V/WD comparison of S15a in the same era;
3. a WD on ``long2pos_specphot`` with lamp arcs in era 2017-02..2025-02:
   white dwarfs on both masks, and a WD/A0V pair on the same mask, filter
   and era as rule 2 for the S15a comparison;
4. a usable wide-slit night in era 2012-04..2016-09 (with arcs if long2pos);
5. a usable wide-slit night in era 2025-04.. .

Within a rule the row with the most flats wins, then the most lamp arcs,
then the latest night.

``pilot --band H`` (plan S24a, H-2; ``nights_pilot_<band>.csv``, the K and
Y docs reuse it) applies the band's rules (:func:`select_pilot_band`),
4 nights where the census allows:

1. the white dwarf on a wide slit with a wavelength calibrator, any era
   (H has one, Feige 110 on 2014-06-01);
2. the **brightest** reducible A0V on ``long2pos_specphot`` with matching
   lamp arcs in era 2017-02..2025-02 (H-3: the D53 polyorder-test night);
3. a reducible wide-slit A0V in era 2012-04..2016-09 (arcs if long2pos),
   most flats first, then the brightest;
4. a second reducible 2017-02..2025-02 A0V on another night and program
   than rule 2, most flats first, then the brightest (the A0V/A0V
   comparison in one era);
5. a usable wide-slit night in era 2025-04.. (none in H).

A named batch with ``--band`` keeps the pilot's row (``nights_pilot_<band>.csv``) for a night the
pilot covers, so one prefix never gets two stars.

``batch1`` (KOA prompt 2): every reducible public wide-slit night, then
reducible Hennawi/Yang/Wang nights, up to 20 nights, 2022-04-09 excluded.

``dryrun`` rewrites ``nights_dryrun.csv`` (2022-04-09,
``spec2d = 1``, the S4b note) with the optional columns; ``dryrun_HK``
writes ``nights_dryrun_HK.csv``, the two rows (H and K) of the 2012-11-28
reference night for the S23d dry runs (:data:`DRYRUN_HK`).
"""
import argparse
import csv
import sys
from pathlib import Path

import numpy as np
from astropy.table import Table

from keck_etcs import paths

REPO = Path(__file__).resolve().parents[2]
CAND = REPO / 'keck_etcs' / 'data' / 'mosfire' / 'koa_standards_candidates.ecsv'
OUTDIR = REPO / 'nautilus' / 'manifests'
COLS = ('night', 'instrument', 's3_prefix', 'standard', 'slit', 'spec2d', 'notes')
OPTIONAL = ('std_class', 'jmag_2mass', 'hmag_2mass', 'kmag_2mass', 'std_ra', 'std_dec', 'filter', 'band')
MAGS = ('jmag_2mass', 'hmag_2mass', 'kmag_2mass')
USABLE = ('WD', 'archive', 'A0V')
CLASS_RANK = {'WD': 0, 'archive': 1, 'A0V': 2, 'other': 3}
DRYRUN_NOTE = 'S4b dry run; reference at mosfire/20220409/reference'
DRYRUN_HK = {'night': '20121128', 'standard': 'HIP17971', 'slit': 'LONGSLIT-3x0.7', 'std_ra': 57.6335, 'std_dec': 29.7446,
             'jmag_2mass': 8.005, 'hmag_2mass': 7.981, 'kmag_2mass': 7.887, 'bands': ('H', 'K')}
"""The S23d dry runs (D56): the dev-suite longslit_3x0.7_H/_K night, HIP 17971 (= HD 24000, A0V; the SIMBAD
name in the candidate table) on the centred 3-bar 0.7" slit, with the 2013-10-15 dome flats the dev suite
pairs it with. KOA holds no H or K flats for 2012-11-28, so the raw frames are the dev-suite ones pushed to
mosfire/20121128/raw/ (shared by both bands), and the references are the local image reductions staged at
mosfire/20121128/{H,K}/reference/ (scripts/nautilus/stage_reference.py --band)."""
BATCH1_SIZE = 20


def best(rows):
    """The row a night keeps: usable class, wide slit, most frames."""
    return sorted(rows, key=lambda r: (CLASS_RANK.get(str(r['std_class']), 9), not bool(r['wide_slit']),
                                       -int(r['n_frames']), str(r['standard'])))[0]


def rank(rows):
    return sorted(rows, key=lambda r: (-int(r['n_flats']), -int(r['n_lamp_arcs']), -int(r['night'])))


def keep_pilot_rows(rows, band):
    """A named batch keeps the pilot's row for a (night, band) the pilot covers (K prompt 3).

    ``best()`` picks the standard with the most frames, which need not be the pilot's: on 2024-12-24 in
    K it is HD 21875 (12 frames), while the pilot reduced HD 79108 (the D53 night). Both rows write
    ``mosfire/<night>/<band>``; the pod skips a night done on the bucket, but after a failed pilot the
    batch would reduce another star into the same prefix. Taking the pilot row keeps one star per prefix.
    """
    if not band:
        return rows
    pilot = OUTDIR / f'nights_pilot_{band}.csv'
    if not pilot.exists():
        return rows
    prow = {(r['night'], r['band']): r for r in csv.DictReader(open(pilot))}
    out = []
    for r in rows:
        p = prow.get((str(r['night']), str(r['band'])))
        if p is not None and p['standard'] != r['standard']:
            print(f"  {r['night']} {r['band']}: pilot row kept ({p['standard']}) instead of {r['standard']}")
            r = {**r, **{k: v for k, v in p.items() if k in r}}
        out.append(r)
    return out


def manifest_row(r, spec2d=0, notes=None):
    """One manifest row for a candidate row: a (night, band); the products' s3_prefix follows design D55
    (``mosfire/<night>`` for J, J2 and J3, ``mosfire/<night>/<band>`` for Y, H and K; the raw frames are
    shared under ``mosfire/<night>/raw``)."""
    band = str(r['filter'])
    mags = {c: ('' if not np.isfinite(float(r[c])) else f'{float(r[c]):.3f}') if c in r.colnames else '' for c in MAGS}
    return {'night': str(r['night']), 'instrument': 'mosfire',
            's3_prefix': paths.s3_prefix('mosfire', str(r['night']), band=band),
            'standard': str(r['standard']).replace(' ', ''), 'slit': str(r['maskname']), 'spec2d': str(spec2d),
            'notes': notes if notes is not None else
            (f"{r['std_class']} {r['std_archive']} {r['std_sptype']}; {r['filter']}; {r['n_frames']} frames; "
             f"flats {r['n_flats']}; lamp arcs {r['n_lamp_arcs']}; prog {r['progid']} {r['progpi']}; era {r['era']}"),
            'std_class': str(r['std_class']), **mags,
            'std_ra': f"{float(r['std_ra']):.6f}", 'std_dec': f"{float(r['std_dec']):.6f}", 'filter': band,
            'band': band}


def band_mag_column(band):
    """The manifest column of the 2MASS magnitude a band's A0V model is scaled to (D51); J for the J group and Y."""
    from keck_etcs.calib.standards import mag_column
    return mag_column(band)


def single_filter_nights(t):
    nf = {}
    for r in t:
        nf.setdefault((str(r['night']), str(r['standard'])), set()).add(str(r['filter']))
    return {k for k, v in nf.items() if len(v) == 1}


def select_pilot(t):
    """The J pilot (plan S15a): J-group rows only, so the selection is reproducible from the all-band census table
    of S23c (``pilot --band`` serves the other bands)."""
    t = t[np.isin(t['filter'], ['J', 'J2', 'J3'])]
    use = t[np.isin(t['std_class'], USABLE) & t['wide_slit'] & t['reducible'] & (t['night'] != '20220409')]
    one = single_filter_nights(t)
    l2p = lambda r: 'long2pos_specphot' in str(r['maskname'])
    rules = [
        ('WD wide LONGSLIT, one filter, 2017-02..2025-02',
         lambda r: r['std_class'] == 'WD' and not l2p(r) and r['era'] == '2017-02..2025-02'
         and (str(r['night']), str(r['standard'])) in one),
        ('A0V long2pos_specphot with lamp arcs, 2017-02..2025-02',
         lambda r: r['std_class'] == 'A0V' and l2p(r) and r['lamp_arcs_match'] and r['era'] == '2017-02..2025-02'),
        ('WD long2pos_specphot with lamp arcs, 2017-02..2025-02 (same mask, filter and era as rule 2)',
         lambda r: r['std_class'] == 'WD' and l2p(r) and r['lamp_arcs_match'] and r['era'] == '2017-02..2025-02'),
        ('usable wide, 2012-04..2016-09 (arcs if long2pos)',
         lambda r: r['era'] == '2012-04..2016-09' and (not l2p(r) or r['lamp_arcs_match'])),
        ('usable wide, 2025-04..',
         lambda r: r['era'] == '2025-04..' and (str(r['night']), str(r['standard'])) in one),
    ]
    picked, why = [], []
    for name, rule in rules:
        cands = [r for r in rank(list(use)) if rule(r) and str(r['night']) not in {str(p['night']) for p in picked}]
        if cands:
            picked.append(cands[0])
            why.append(name)
    return picked, why


def select_pilot_band(t, band):
    """The pilot of a band other than J (plan S24a, H-2; see the module docstring)."""
    magcol = band_mag_column(band)
    use = t[(t['filter'] == band) & np.isin(t['std_class'], USABLE) & t['wide_slit'] & t['reducible']
            & (t['night'] != '20220409')]
    one = single_filter_nights(t)
    l2p = lambda r: 'long2pos_specphot' in str(r['maskname'])
    calib = lambda r: (not l2p(r)) or bool(r['lamp_arcs_match'])
    era1, era2, era3 = '2012-04..2016-09', '2017-02..2025-02', '2025-04..'
    mag = lambda r: float(r[magcol]) if np.isfinite(float(r[magcol])) else 99.0
    by_brightness = lambda rows: sorted(rows, key=lambda r: (mag(r), -int(r['n_flats'])))
    rank_bright = lambda rows: sorted(rows, key=lambda r: (-int(r['n_flats']), mag(r), -int(r['n_lamp_arcs'])))
    rules = [
        (f'WD wide slit with a wavelength calibrator, any era', lambda r: r['std_class'] == 'WD' and calib(r), rank),
        (f'brightest A0V long2pos_specphot with lamp arcs, {era2} (the D53 polyorder-test night, H-3)',
         lambda r: r['std_class'] == 'A0V' and l2p(r) and bool(r['lamp_arcs_match']) and r['era'] == era2, by_brightness),
        (f'A0V wide slit, {era1} (arcs if long2pos), most flats then brightest',
         lambda r: r['std_class'] == 'A0V' and r['era'] == era1 and calib(r), rank_bright),
        (f'second A0V, {era2}, another night and program than rule 2, most flats then brightest',
         lambda r: r['std_class'] == 'A0V' and r['era'] == era2 and calib(r), rank_bright),
        (f'usable wide slit, {era3}', lambda r: r['era'] == era3 and calib(r) and (str(r['night']), str(r['standard'])) in one, rank),
    ]
    picked, why = [], []
    for name, rule, order in rules:
        taken = {str(p['night']) for p in picked}
        progs = {str(p['progid']) for p in picked}
        cands = [r for r in order(list(use)) if rule(r) and str(r['night']) not in taken
                 and not (name.startswith('second A0V') and str(r['progid']) in progs)]
        if cands:
            picked.append(cands[0])
            why.append(name)
    return picked[:4], why[:4]


def select_batch1(t, size=BATCH1_SIZE):
    """KOA prompt 2's first batch: every reducible public wide-slit night, then reducible
    Hennawi/Yang/Wang nights (any slit), up to ``size`` nights; 2022-04-09 excluded (its raw
    frames are already on S3). One row per night (:func:`best`)."""
    red = t[t['reducible'] & np.isin(t['std_class'], USABLE) & (t['night'] != '20220409')]
    by_night = {}
    for r in red:
        by_night.setdefault(str(r['night']), []).append(r)
    wide = sorted(n for n, v in by_night.items() if any(bool(r['wide_slit']) for r in v))
    prio = sorted(n for n, v in by_night.items() if n not in wide and any(bool(r['priority']) for r in v))
    picked, why = [], []
    for n in wide + prio:
        if len(picked) >= size:
            break
        v = by_night[n]
        rows = [r for r in v if bool(r['wide_slit'])] if n in wide else [r for r in v if bool(r['priority'])]
        picked.append(best(rows))
        why.append('wide-slit standard' if n in wide else 'Hennawi/Yang/Wang program')
    return picked, why


def write(rows, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(COLS) + list(OPTIONAL))
        w.writeheader()
        for r in rows:
            w.writerow(r)
    return path


def check(path):
    """Parse as night_job.yaml does (csv.DictReader, upper-cased exports); return the problems."""
    rows = list(csv.DictReader(open(path)))
    probs = [f'missing column {c}' for c in COLS if c not in rows[0]] if rows else ['no rows']
    for i, r in enumerate(rows):
        if not (r['night'].isdigit() and len(r['night']) == 8):
            probs.append(f'row {i}: night {r["night"]!r}')
        band = r.get('band') or r.get('filter') or None
        want = paths.s3_prefix('mosfire', r['night'], band=band) if (r['night'].isdigit() and len(r['night']) == 8) else None
        if r['s3_prefix'] != want:
            probs.append(f'row {i}: s3_prefix {r["s3_prefix"]!r} (expected {want!r} for band {band})')
        if r.get('std_class') == 'A0V' and not (r.get(band_mag_column(band or 'J')) and r.get('std_ra') and r.get('std_dec')):
            probs.append(f'row {i}: A0V without its band magnitude ({band_mag_column(band or "J")}) or coordinates')
        if ' ' in r['standard']:
            probs.append(f'row {i}: space in standard')
    if len({(r['night'], r.get('band') or r.get('filter') or '') for r in rows}) != len(rows):
        probs.append('duplicate (night, band) rows')
    return probs, len(rows)


def main(batch, nights=None, era=None, usable_wide=False, band=None):
    t = Table.read(CAND, format='ascii.ecsv')
    why = None
    if batch == 'dryrun':
        sel = [r for r in t if str(r['night']) == '20220409' and str(r['standard']) == 'LDS749B']
        rows = [manifest_row(sel[0], spec2d=1, notes=DRYRUN_NOTE)]
    elif batch == 'dryrun_HK':
        d = DRYRUN_HK
        rows = []
        for band in d['bands']:
            rows.append({'night': d['night'], 'instrument': 'mosfire',
                         's3_prefix': paths.s3_prefix('mosfire', d['night'], band=band), 'standard': d['standard'],
                         'slit': d['slit'], 'spec2d': '0',
                         'notes': f'S23d dry run (D56): dev-suite longslit_3x0.7_{band} raw frames (standard 2012-11-28, '
                                  f'dome flats 2013-10-15) pushed to mosfire/{d["night"]}/raw; reference at '
                                  f'mosfire/{d["night"]}/{band}/reference',
                         'std_class': 'A0V', **{c: f"{d[c]:.3f}" for c in MAGS}, 'std_ra': f"{d['std_ra']:.6f}",
                         'std_dec': f"{d['std_dec']:.6f}", 'filter': band, 'band': band})
    elif batch == 'pilot':
        picked, why = select_pilot_band(t, band) if band else select_pilot(t)
        rows = [manifest_row(r) for r in picked]
        batch = f'pilot_{band}' if band else batch
    elif batch == 'batch1':
        picked, why = select_batch1(t)
        rows = [manifest_row(r) for r in picked]
    elif batch == 'validation':
        # the validation nights of one band (S24b; find_validation_targets.py writes the J-group file): the
        # night's reducible standard in the band, spec2d = 1, the science targets in the notes
        if not band:
            print('validation needs --band')
            return 2
        val = Table.read(REPO / 'keck_etcs' / 'data' / 'mosfire' / 'koa_validation_targets.ecsv', format='ascii.ecsv')
        val = val[val['validation'] & (val['filter'] == band)]
        rows = []
        for n in sorted({str(x) for x in val['night']}):
            st = [r for r in t if str(r['night']) == n and str(r['filter']) == band and bool(r['reducible'])]
            targets = ','.join(sorted({str(r['target']) for r in val if str(r['night']) == n}))
            row = manifest_row(best(st), spec2d=1)
            row['notes'] = f'validation: {targets}; ' + row['notes']
            rows.append(row)
        batch = f'validation_{band}'
    else:
        sub = t
        if nights:
            sub = sub[np.isin(sub['night'], [str(n) for n in nights])]
        if era:
            sub = sub[sub['era'] == era]
        if band:
            sub = sub[sub['filter'] == band]
        if usable_wide:
            sub = sub[np.isin(sub['std_class'], USABLE) & sub['wide_slit'] & sub['reducible']]
        # one row per (night, band) (D55): a night observed in several bands becomes several rows
        by_night = {}
        for r in sub:
            by_night.setdefault((str(r['night']), str(r['filter'])), []).append(r)
        rows = [manifest_row(best(v)) for _, v in sorted(by_night.items())]
        rows = keep_pilot_rows(rows, band)
    path = write(rows, OUTDIR / f'nights_{batch}.csv')
    probs, n = check(path)
    print(f'wrote {path.relative_to(REPO)}: {n} night(s)')
    for i, r in enumerate(rows):
        mc = band_mag_column(r['band'] or 'J')
        print(f"  {r['night']} {r['standard']:12s} {r['std_class']:7s} {r['slit']:26s} {r['filter']:3s} "
              f"{mc[0].upper()}={r[mc] or '-':>6s}" + (f'   <- {why[i]}' if why else ''))
    print('  manifest check: ' + ('OK (parses with the columns night_job.yaml expects)' if not probs else '; '.join(probs)))
    return 0 if not probs else 1


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('batch', help='pilot, batch1, dryrun, dryrun_HK, or a batch name')
    p.add_argument('--nights', nargs='+')
    p.add_argument('--era')
    p.add_argument('--usable-wide', action='store_true',
                   help='only usable, reducible wide-slit nights (flats and a wavelength calibrator)')
    p.add_argument('--band', help='band: pilot rules per band (nights_pilot_<band>.csv), or a filter on a batch')
    a = p.parse_args()
    sys.exit(main(a.batch, a.nights, a.era, a.usable_wide, a.band))
