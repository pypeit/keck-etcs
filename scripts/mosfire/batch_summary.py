#!/usr/bin/env python
"""Per-band summary of the harvested standards rows, for a batch log (K prompt 3).

Usage:
    conda run -n pypeit14b python scripts/mosfire/batch_summary.py --band K [--image 0.2.12] [--rows]

Reads ``keck_etcs/data/mosfire/throughput/standards.ecsv`` and, for the band's rows (optionally only those
whose ``image`` ends with ``:<TAG>``), prints

- with ``--rows``, one line per row: date, standard, class, slit, exptime, airmass, ``thru_median_common``,
  ``zp_mid``, image tag and flag;
- the counts: rows, wide-slit rows (slit >= 3"), and wide-slit rows usable for the era product (no
  ``excluded_*``, ``narrow`` or ``nofilter`` flag; ``combine_throughput.py`` adds ``excluded_3mad`` later);
- per era of ``keck_etcs.instruments.mosfire``: the usable rows, their median ``thru_median_common`` and
  1.4826 MAD (in percent of the median), and the white-dwarf median beside the A0V one.

Read-only; the era products themselves come from ``combine_throughput.py``.
"""
import argparse
import sys

import numpy as np
from astropy.table import Table

from keck_etcs.instruments.base import DATA_DIR
from keck_etcs.instruments.mosfire import MOSFIRE

BAD = ('excluded', 'narrow', 'nofilter')


def usable(row):
    return float(row['slit_width']) >= 3.0 and not any(b in str(row['flag']) for b in BAD)


def stats(v):
    v = np.asarray(v, float)
    if not v.size:
        return '-'
    med = np.median(v)
    mad = 1.4826 * np.median(np.abs(v - med))
    return f'{med:.4f} (MAD {100 * mad / med:.1f}%, n {v.size})'


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--band', required=True)
    p.add_argument('--image', help='only rows from this image tag')
    p.add_argument('--rows', action='store_true')
    a = p.parse_args(argv)
    t = Table.read(DATA_DIR / 'mosfire' / 'throughput' / 'standards.ecsv', format='ascii.ecsv')
    t = t[np.asarray(t['filter']).astype(str) == a.band]
    if a.image:
        t = t[[str(i).endswith(':' + a.image) for i in t['image']]]
    t.sort('date')
    if a.rows:
        for r in t:
            print(f"{r['date']} {str(r['standard']):10s} {str(r['std_class']):4s} {float(r['slit_width']):3.1f}\" "
                  f"t {float(r['exptime']):6.1f} AM {float(r['airmass']):.2f} thru {float(r['thru_median_common']):.4f} "
                  f"zp {float(r['zp_mid']):.3f} {str(r['image']).split(':')[-1]:6s} {r['flag']}")
    wide = [r for r in t if float(r['slit_width']) >= 3.0]
    good = [r for r in t if usable(r)]
    print(f"{a.band}{' image ' + a.image if a.image else ''}: {len(t)} rows, {len(wide)} wide-slit, "
          f"{len(good)} wide-slit usable")
    flags = {}
    for r in t:
        for f in str(r['flag']).split(','):
            flags[f] = flags.get(f, 0) + 1
    print('flags:', dict(sorted(flags.items())))
    for era in MOSFIRE.eras:
        rows = [r for r in good if MOSFIRE.era_for_date(str(r['date']))[0].tag == era.tag]
        a0v = [float(r['thru_median_common']) for r in rows if str(r['std_class']) == 'A0V']
        wd = [float(r['thru_median_common']) for r in rows if str(r['std_class']) == 'WD']
        print(f"era {era.tag}: all {stats([float(r['thru_median_common']) for r in rows])}; "
              f"A0V {stats(a0v)}; WD {stats(wd)}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
