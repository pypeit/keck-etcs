#!/usr/bin/env python
"""How much each used standard moves its era curve: leave-one-out over the combine (K report, 2026-12-09).

Usage:
    conda run -n pypeit14b python scripts/mosfire/era_curve_leave_one_out.py --group K [--top 5]

The era curves are the pixel-wise median of the used standards (design 4.5); D22's 3-MAD rule tests
each standard's *band median* only, so a standard with a normal band median and a wrong shape (for
example HD 109055 2016-01-23 in K: 0.03 at 1.95 um, 0.38 at 2.1 um) takes part. For each era this
re-runs ``combine.combine_era`` with one used row left out at a time (the rule re-applied, as the
combine would) and prints the largest change of ``thru_median`` relative to the shipped curve over the
group's common window, and at the zero-point nodes. Nothing is written.
"""
import argparse

import numpy as np
from astropy.table import Table

from keck_etcs.calib import combine
from keck_etcs.instruments.base import DATA_DIR
from keck_etcs.instruments.mosfire import MOSFIRE

THRU = DATA_DIR / 'mosfire' / 'throughput'


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--group', required=True)
    p.add_argument('--top', type=int, default=5)
    a = p.parse_args()
    rows = Table.read(THRU / 'standards.ecsv', format='ascii.ecsv')
    curves = {str(r['thru_curve_file']): Table.read(THRU / str(r['thru_curve_file']), format='ascii.ecsv')
              for r in rows}
    filters = {}
    for band in {str(b) for b in rows['filter']}:
        f = MOSFIRE.filter_curve(band)
        filters[band] = (f['wave_A'], f['transmission'], tuple(f['meta']['half_power_A']))
    lo, hi = MOSFIRE.common_window(a.group)
    nodes = next(MOSFIRE.bands[b].zp_nodes_A for b in MOSFIRE.group_bands(a.group) if MOSFIRE.bands[b].zp_nodes_A)
    for era in MOSFIRE.eras:
        t0, info = combine.combine_era(rows, curves, era, filters, bands=MOSFIRE.bands, group=a.group)
        if t0 is None:
            continue
        w = np.asarray(t0['wave'], float)
        m0 = np.asarray(t0['thru_median'], float)
        win = (w >= lo) & (w <= hi)
        res = []
        for u in info['used']:
            r = u['row']
            key = (str(r['standard']), str(r['date']), str(r['koa_id']))
            sel = np.array([(str(x['standard']), str(x['date']), str(x['koa_id'])) != key for x in rows])
            t1, _ = combine.combine_era(rows[sel], curves, era, filters, bands=MOSFIRE.bands, group=a.group)
            m1 = np.interp(w, np.asarray(t1['wave'], float), np.asarray(t1['thru_median'], float))
            d = m1[win] / m0[win] - 1
            dn = [float(np.interp(float(n), w, m1) / np.interp(float(n), w, m0) - 1) for n in nodes]
            res.append((float(np.max(np.abs(d))), key[0], key[1], dn))
        res.sort(reverse=True)
        print(f'{a.group} {era.name}: {len(info["used"])} used; largest leave-one-out change of thru_median over '
              f'{lo:.0f}-{hi:.0f} A (and at the nodes {"/".join(str(n) for n in nodes)} A):')
        for mx, star, date, dn in res[:a.top]:
            print(f'  {star:12s} {date}: max {100 * mx:.2f} %; nodes ' + ' / '.join(f'{100 * x:+.2f}' for x in dn) + ' %')


if __name__ == '__main__':
    main()
