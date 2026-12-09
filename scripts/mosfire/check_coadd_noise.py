"""Check the quoted errors of a validation coadd and its frames against their pixel-to-pixel scatter (S25c).

The validation's measured S/N comes from the coadd's ivar; the frames-in-quadrature S/N from the frames'.
Where both are right they agree (H: 25.8 against 26.2). This script measures, over a spectral window
free of strong sky lines, chi = (f - running median of f) * sqrt(ivar), whose robust standard deviation
(1.4826 MAD) is 1 when the quoted errors are right (the running median removes the source's shape; a
21-pixel window costs about 2.5 percent of the noise, ignored).

Usage:
    python scripts/mosfire/check_coadd_noise.py VALIDATION_DIR [--window 22700 23300]
"""
import argparse
import glob
import os

import numpy as np
from scipy.ndimage import median_filter


def chi_sigma(w, f, iv, m, lo, hi, size=21):
    sel = m & (iv > 0) & (w > lo) & (w < hi) & np.isfinite(f)
    if sel.sum() < 50:
        return np.nan, int(sel.sum())
    fs = f[sel]
    resid = fs - median_filter(fs, size=size, mode='nearest')
    chi = resid * np.sqrt(iv[sel])
    return float(1.4826 * np.median(np.abs(chi - np.median(chi)))), int(sel.sum())


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('vdir')
    p.add_argument('--window', nargs=2, type=float, default=[22700.0, 23300.0])
    a = p.parse_args()
    from pypeit.onespec import OneSpec
    from pypeit.specobjs import SpecObjs
    lo, hi = a.window
    coadd = sorted(glob.glob(os.path.join(a.vdir, '*_coadd_*.fits')))[0]
    c = OneSpec.from_file(coadd)
    s, n = chi_sigma(np.asarray(c.wave, float), np.asarray(c.flux, float), np.asarray(c.ivar, float),
                     np.asarray(c.mask, bool), lo, hi)
    print(f'coadd {os.path.basename(coadd)}: robust sigma of chi {s:.3f} over {n} pixels ({lo:.0f}-{hi:.0f} A)')
    vals = []
    for f in sorted(glob.glob(os.path.join(a.vdir, 'work', 'spec1d_*.fits'))):
        so = SpecObjs.from_fitsfile(f, chk_version=False)
        snr = [np.nanmedian(o['OPT_COUNTS'] * np.sqrt(np.clip(o['OPT_COUNTS_IVAR'], 0, None))) for o in so]
        o = so[int(np.argmin(snr))]
        sg, _ = chi_sigma(np.asarray(o['OPT_WAVE'], float), np.asarray(o['OPT_FLAM'], float),
                          np.asarray(o['OPT_FLAM_IVAR'], float), np.asarray(o['OPT_MASK'], bool), lo, hi)
        vals.append(sg)
    vals = np.array(vals)
    print(f'frames (faintest object): robust sigma of chi median {np.nanmedian(vals):.3f} '
          f'(16-84%: {np.nanpercentile(vals, 16):.3f}-{np.nanpercentile(vals, 84):.3f}; {np.isfinite(vals).sum()} frames)')


if __name__ == '__main__':
    main()
