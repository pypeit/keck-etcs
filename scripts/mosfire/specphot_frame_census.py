#!/usr/bin/env python
"""Where is the star in each long2pos_specphot standard frame, and how bright? (K prompt 2 diagnostic)

Usage:
    conda run -n pypeit14b python scripts/mosfire/specphot_frame_census.py DATE [DATE ...] --band K
        [--rows 850 1250] [--cols 0.4 0.6]

For each night, reads ``run_manifest.json`` (``<DATE>/<band>/``) and the raw standard frames
(``<DATE>/raw``, local: ``s3_sync.py pull mosfire/<DATE>/raw``). Each frame is collapsed over
the columns ``--cols`` (fractions of the spectral axis, default the central 20 percent) into a
spatial profile over the rows ``--rows`` (the long2pos_specphot bars). The sky is the median of the
profiles of the night's standard frames (the star moves between bars, so the median is free of it).
On the sky-subtracted profile it prints the peak row, the bar it falls in (``specphot.bars`` with
the slit edges from the arc-FWHM slit centres), the peak and the summed flux within +-15 rows per
second of exposure, and the header's AIRMASS, EXPTIME and UTC. A star of constant brightness gives
the same summed flux per second in every 4.0" bar; the 0.7" bars lose light at the slit.

Read-only.
"""
import argparse
import json
import sys

import numpy as np
from astropy.io import fits

from keck_etcs import paths


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('dates', nargs='+')
    ap.add_argument('--band', default='K')
    ap.add_argument('--rows', nargs=2, type=int, default=[850, 1250])
    ap.add_argument('--cols', nargs=2, type=float, default=[0.4, 0.6])
    a = ap.parse_args(argv)
    r0, r1 = a.rows
    for date in a.dates:
        night = paths.night_dir('mosfire', date, band=a.band)
        rawdir = paths.night_dir('mosfire', date) / 'raw'
        m = json.loads((night / 'run_manifest.json').read_text())
        sp = m.get('specphot') or {}
        width = {b['spat_id']: b['width_arcsec'] for b in (sp.get('bars') or []) if b['spat_id'] is not None}
        frames = [f for f in m['frames'] if 'standard' in f['frametype']]
        prof, hdr = {}, {}
        for f in frames:
            raw = rawdir / f['filename']
            if not raw.exists():
                print(f"{date} {f['filename']}: raw frame not local")
                continue
            d = fits.getdata(raw).astype(float)
            n = d.shape[1]
            prof[f['filename']] = np.median(d[r0:r1, int(a.cols[0] * n):int(a.cols[1] * n)], axis=1)
            hdr[f['filename']] = fits.getheader(raw)
        if not prof:
            continue
        sky = np.median(np.array(list(prof.values())), axis=0)
        print(f"== {date} {a.band} {m['standard']['name']} (K={m['standard'].get('mag_2mass')}) "
              f"status {m['status']}; sensfunc frames {sp.get('standard_frames_wide')}")
        for name, p in prof.items():
            h = hdr[name]
            q = p - sky
            k = int(np.argmax(q))
            row = r0 + k
            slit = min(width, key=lambda s: abs(s - row)) if width else None
            texp = float(h.get('TRUITIME') or h.get('EXPTIME') or np.nan)
            tot = q[max(0, k - 15):k + 16].sum()
            noise = 1.4826 * np.median(np.abs(q - np.median(q)))
            print(f"  {name} UTC {h.get('UTC', '?')[:8]} AM {h.get('AIRMASS', np.nan):.3f} t {texp:6.2f} s  "
                  f"peak row {row} (slit {slit}, {width.get(slit, '?')}\")  peak {q[k]:8.1f}  "
                  f"sum/s {tot / texp:9.1f}  peak/noise {q[k] / noise if noise else np.nan:6.1f}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
