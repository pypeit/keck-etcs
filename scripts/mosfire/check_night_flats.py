"""Check whether a night's flats can calibrate its on-sky frames.

Prints, per raw frame, the cards that decide flat typing (OBJECT,
KOAIMTYP, FLATSPEC, MASKNAME, FILTER, exposure) and, for flats, the
median counts in the slit region. A dome flat whose lamp is not logged in
the header (FLATSPEC = 0, KOAIMTYP = flatlampoff) still shows lamp-on
counts. It then states whether any lamp-on flat shares a mask with each
on-sky mask. Written for 20201209 (S25c), whose only K flats were taken
through LONGSLIT-3x0.7 while the science and GD153 used 46" slits.

Usage:
    python scripts/mosfire/check_night_flats.py RAW_DIR [--on-counts 2000]
"""
import argparse
import glob
import os

import numpy as np
from astropy.io import fits

KEYS = ('OBJECT', 'KOAIMTYP', 'FLATSPEC', 'MASKNAME', 'FILTER', 'TRUITIME')


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('raw_dir')
    p.add_argument('--on-counts', type=float, default=2000.,
                   help='median counts above which a flat counts as lamp-on')
    a = p.parse_args()

    on_masks, sky_masks = {}, {}
    for f in sorted(glob.glob(os.path.join(a.raw_dir, '*.fits*'))):
        h = fits.getheader(f)
        cards = {k: h.get(k) for k in KEYS}
        line = os.path.basename(f) + ' ' + ' '.join(f'{k}={v}' for k, v in cards.items())
        is_flat = 'flat' in str(cards['KOAIMTYP']).lower() or 'flat' in str(cards['OBJECT']).lower()
        if is_flat:
            med = float(np.median(fits.getdata(f).astype(float)[900:1150, 200:1800]))
            lamp_on = med > a.on_counts
            line += f'  median={med:.0f} -> lamp {"ON" if lamp_on else "off"}'
            if lamp_on:
                on_masks.setdefault((cards['MASKNAME'], cards['FILTER']), []).append(os.path.basename(f))
        elif cards['KOAIMTYP'] == 'object':
            sky_masks.setdefault((cards['MASKNAME'], cards['FILTER']), []).append(os.path.basename(f))
        print(line)

    print('\nlamp-on flats by (mask, filter):')
    for k, v in on_masks.items():
        print(f'  {k}: {len(v)}')
    print('on-sky frames by (mask, filter), and a matching lamp-on flat?')
    for k, v in sky_masks.items():
        print(f'  {k}: {len(v)} frames; matching flats: {len(on_masks.get(k, []))}')


if __name__ == '__main__':
    main()
