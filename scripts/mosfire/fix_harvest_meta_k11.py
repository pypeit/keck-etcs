#!/usr/bin/env python
"""K-11 (a): repair the two pre-existing ``verify_harvest.py`` failures (data only; no number moves).

Usage:
    conda run -n pypeit14b python scripts/mosfire/fix_harvest_meta_k11.py [--apply]

1. Curve files whose ``meta['row']`` disagrees with their ``standards.ecsv`` row in a non-numeric
   bookkeeping column (the pre-suffix ``thru_curve_file`` of the H curves harvested before the band
   suffix): ``meta['row'][col]`` is set to the table value. Only the columns in ``REWRITABLE`` are
   touched; any other disagreement is printed and left alone.
2. Locally reduced rows (``image`` = ``local``) with a blank ``job_name`` get ``job_name = local``, in
   the table and in their curve's ``meta['row']``.

Without ``--apply`` it prints what it would change (a dry run). With ``--apply`` it rewrites the
curves and the table and updates ``index.yaml`` (``harvest_sens.write_index``-style sha and created).
Other ``verify_harvest.py`` findings (for example a row with blank ``sampmode``) are reported, not fixed.
"""
import argparse
import datetime
import hashlib
from pathlib import Path

import numpy as np
import yaml
from astropy.table import Table

from keck_etcs.calib import harvest as hv
from keck_etcs.instruments.base import DATA_DIR

TABLE = DATA_DIR / 'mosfire' / 'throughput' / 'standards.ecsv'
INDEX = DATA_DIR / 'index.yaml'
REWRITABLE = ('thru_curve_file', 'job_name')
TOL = 1e-6


def value(r, c):
    return None if np.ma.is_masked(r[c]) else r[c]


def close(a, b):
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, (int, float, np.integer, np.floating)) and not isinstance(a, bool):
        return abs(float(a) - float(b)) <= TOL * max(1.0, abs(float(b)))
    return str(a) == str(b)


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--apply', action='store_true')
    a = p.parse_args()
    t = Table.read(TABLE, format='ascii.ecsv')
    jobs = [str(x) if not np.ma.is_masked(x) else '' for x in t['job_name']]
    table_changed, curves = False, []
    for i, r in enumerate(t):
        cf = TABLE.parent / str(r['thru_curve_file'])
        curve = Table.read(cf, format='ascii.ecsv')
        mrow = dict(curve.meta['row'])
        changes, others = {}, []
        if str(r['image']) == 'local' and jobs[i].strip() == '':
            jobs[i] = 'local'
            table_changed = True
            changes['job_name'] = 'local'
        for c in t.colnames:
            if c == 'flag' or c not in mrow:
                continue
            tv = jobs[i] if c == 'job_name' else value(r, c)
            if not close(mrow.get(c), tv):
                (changes.__setitem__(c, tv) if c in REWRITABLE else others.append(c))
        if changes or others:
            key = f"{r['standard']} {r['date']} {r['filter']}"
            print(f"{key}: {cf.name}: set {({c: (mrow.get(c), v) for c, v in changes.items()})}"
                  + (f'; NOT touched, differs in {others}' if others else ''))
        if changes:
            for c, v in changes.items():
                mrow[c] = None if v is None else str(v) if c in REWRITABLE else v
            curve.meta['row'] = mrow
            curves.append((cf, curve))
    print(f'{len(curves)} curve file(s) to rewrite; table job_name changes: {table_changed}')
    if not a.apply:
        print('dry run; --apply to write')
        return 0
    for cf, curve in curves:
        curve.write(cf, format='ascii.ecsv', overwrite=True)
    if table_changed:
        from astropy.table import Column
        t.replace_column('job_name', Column(jobs, name='job_name'))
        t.write(TABLE, format='ascii.ecsv', overwrite=True)
        idx = yaml.safe_load(INDEX.read_text())
        rel = str(TABLE.relative_to(DATA_DIR))
        e = idx['files'][rel]
        e['sha256'] = hashlib.sha256(TABLE.read_bytes()).hexdigest()
        e['created'] = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        header = ''.join(l + '\n' for l in INDEX.read_text().splitlines() if l.startswith('#'))
        INDEX.write_text(header + yaml.safe_dump(idx, sort_keys=False, width=100))
    print('written')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
