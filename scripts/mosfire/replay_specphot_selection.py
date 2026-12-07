#!/usr/bin/env python
"""Replay the long2pos_specphot standard-frame selection on every stored run_manifest.json (K prompt 3).

Usage:
    conda run -n pypeit14b python scripts/mosfire/replay_specphot_selection.py [--root $KECK_ETCS_DATA]

For every ``mosfire/<night>/run_manifest.json`` and ``mosfire/<night>/<band>/run_manifest.json`` with a
``specphot`` block (the long2pos_specphot nights of every band), recompute the frames whose star sits in a
4.0" bar from the stored ``objects``, ``specphot.wide`` and ``wave_qa`` with

- the old rule (plain median FWHM of the plausible objects; images up to 0.2.11), and
- the current ``reduce_standard.specphot_select`` (S/N-weighted median),

and print one line per night: the frames each rule selects, the reference FWHM, and whether the
selection changed. The old rule is reproduced here, not imported, so the comparison survives the change.
Parked product directories (names with ``_``, e.g. ``K_local_...``) are skipped.
"""
import argparse
import copy
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reduce_standard import SPECPHOT_RMS_PIX, specphot_select  # noqa: E402

from keck_etcs import paths  # noqa: E402


def old_select(objects, wide, rms):
    cand = [o for o in objects if 'standard' in o['frametype'] and o['sign'] == 'positive'
            and o['fwhm_pix'] is not None]
    med = float(np.median([o['fwhm_pix'] for o in cand])) if cand else None
    best = {}
    for o in cand:
        if not (0.5 * med <= o['fwhm_pix'] <= 2.0 * med):
            continue
        if o['frame'] not in best or (o['s2n'] or 0) > (best[o['frame']]['s2n'] or 0):
            best[o['frame']] = o
    use = [o['frame'] for o in objects if o['slit'] in wide and best.get(o['frame']) is o
           and rms.get(o['slit']) is not None and rms[o['slit']] < SPECPHOT_RMS_PIX]
    return sorted(use), med


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--root', default=None, help='data root (default $KECK_ETCS_DATA)')
    a = p.parse_args()
    root = Path(a.root) if a.root else paths.data_root()
    files = sorted(set((root / 'mosfire').glob('*/run_manifest.json'))
                   | set((root / 'mosfire').glob('*/[A-Z]/run_manifest.json'))
                   | set((root / 'mosfire').glob('*/[A-Z][0-9]/run_manifest.json')))
    n = changed = 0
    for f in files:
        m = json.loads(f.read_text())
        sp = m.get('specphot')
        if not sp or not m.get('objects'):
            continue
        rms = {w['slit']: w['rms_pix'] for w in m.get('wave_qa', [])}
        old, med_old = old_select(m['objects'], sp['wide'], rms)
        new, med_new = specphot_select(copy.deepcopy(m['objects']), sp['wide'], rms)
        n += 1
        diff = old != new
        changed += diff
        label = f.parent.relative_to(root / 'mosfire')
        print(f"{'CHANGED' if diff else 'same   '} {str(label):14s} {m.get('status', '?'):12s} "
              f"ref FWHM {med_old:.2f} -> {med_new:.2f} px; old {len(old)} {old}"
              + (f"; new {len(new)} {new}" if diff else ''))
    print(f'{n} long2pos_specphot manifests, {changed} with a different selection')
    return 0


if __name__ == '__main__':
    sys.exit(main())
