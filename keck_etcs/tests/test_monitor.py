"""Unit tests for keck_etcs.calib.monitor helpers that need no data files."""
import numpy as np
import pytest

from keck_etcs.calib import monitor as mo
from keck_etcs.calib import monitor_configs as mc


def test_object_fwhm_uses_core_slit_fraction():
    # the provisional copy is gone; the D26 integral lives in keck_etcs.core.slitloss
    from keck_etcs.core import slitloss
    assert mo.slit_fraction is slitloss.slit_fraction
    assert not hasattr(mo, 'moffat_slit_fraction')


def test_sky_line_fwhm_uses_interim_slope_and_floor():
    assert mo.sky_line_fwhm_A(1.0, 1.3) == pytest.approx(1.0 / 0.277 * 1.3)
    assert mo.sky_line_fwhm_A(0.3, 1.3) == pytest.approx(2.2 * 1.3)   # floor


def test_line_sum_total_and_continuum():
    # one row, flat continuum 2 plus a Gaussian line at 12000 A (0.5 A samples)
    wave = np.linspace(11900.0, 12100.0, 401)
    line = 100.0 / (np.sqrt(2 * np.pi) * 2.0) * np.exp(-0.5 * ((wave - 12000.0) / 2.0) ** 2) * 0.5
    img = (2.0 + line)[:, None]
    waveimg = wave[:, None]
    rows_ok = np.array([True])
    tot, n = mo._line_sum(img, waveimg, rows_ok, 12000.0, 4.7, continuum=False)
    sub, _ = mo._line_sum(img, waveimg, rows_ok, 12000.0, 4.7, continuum=True)
    assert n == 1
    # the flank continuum includes a little of the line's wings: agree to 0.1%
    assert sub[0] == pytest.approx(np.sum(line[np.abs(wave - 12000) <= 1.5 * 4.7]), rel=1e-3)
    assert tot[0] > sub[0]          # the total includes the continuum


def test_monitor_table_dtypes_and_masks():
    rows = [mo.row(night='20220409', metric='flat_rate', value=1.5, n=3, wave_A=11250.0),
            mo.row(night='20220409', metric='monitor_error', flag='monitor_failed')]
    t = mo.monitor_table(rows)
    assert list(t.colnames) == list(mo.TABLE_COLUMNS)
    assert t['value'][0] == 1.5 and np.ma.is_masked(t['value'][1])
    assert t['flag'][1] == 'monitor_failed'


def test_mosfire_config():
    cfg = mc.get_config('keck_mosfire')
    assert cfg['flat_nodes']['J2'] == (11250.0, 11500.0, 11750.0, 12000.0, 12250.0, 12500.0)
    assert len(cfg['flat_nodes']['J']) == 8
    assert 4 <= len(cfg['monitor_lines']['OH']['J2']) <= 6
    # H frozen in S24a: four OH lines inside the H window, the file's chosen list
    h = cfg['monitor_lines']['OH']['H']
    lo, hi = cfg['band_windows']['H']
    assert len(h) == 4 and all(lo + 100 < w < hi - 100 for w in h)
    from astropy.table import Table
    from keck_etcs.instruments.base import DATA_DIR
    t = Table.read(DATA_DIR / 'mosfire' / 'monitor' / 'monitor_lines_H.ecsv', format='ascii.ecsv')
    assert tuple(t.meta['chosen']) == h and t.meta['band'] == 'H'
    # K frozen in S25b (K prompt 2): two OH lines, the file's chosen list
    k = cfg['monitor_lines']['OH']['K']
    lo, hi = cfg['band_windows']['K']
    assert len(k) == 2 and all(lo + 100 < w < hi - 100 for w in k)
    t = Table.read(DATA_DIR / 'mosfire' / 'monitor' / 'monitor_lines_K.ecsv', format='ascii.ecsv')
    assert tuple(t.meta['chosen']) == k and t.meta['band'] == 'K'
    assert cfg['monitor_lines_status'] == 'frozen'
    with pytest.raises(KeyError):
        mc.get_config('keck_lris_red')


def test_tube_temp_column_and_k_continuum_window():
    assert 'tube_temp_C' in mo.ROW_COLUMNS and 'tube_temp_C' in mo.FLOAT_COLS
    t = mo.monitor_table([mo.row(night='20121128', metric='sky_continuum', tube_temp_C=1.6),
                          mo.row(night='20121128', metric='flat_rate')])
    assert t['tube_temp_C'][0] == 1.6 and np.ma.is_masked(t['tube_temp_C'][1])
    assert mc.get_config('keck_mosfire')['sky_continuum_windows'] == {'K': (23000.0, 24000.0)}


def test_binned_floor():
    wave = np.repeat(np.arange(23000.0, 23200.0, 1.0), 1)
    value = np.where(wave < 23100, 5.0, 7.0) + (wave % 10 == 0) * 100.0      # lines on a flat floor
    cen, f = mo.binned_floor(wave, value, 23000.0, 23300.0)
    np.testing.assert_allclose(cen, [23050.0, 23150.0, 23250.0])
    assert f[0] == 5.0 and f[1] == 7.0 and np.isnan(f[2])


def test_thermal_fit_recovers_eps_at_the_night_tubetemp():
    """D60: E = value - err fitted as eps * P(lam, T_tube); residual ~0 for a grey body; twilight dropped."""
    from keck_etcs.core.sky import planck_photons
    cfg = mc.get_config('keck_mosfire')
    bins = np.arange(23050.0, 24000.0, 100.0)
    rows = []
    for k, (frame, tube, eps) in enumerate((('a.fits', 3.0, 0.20), ('b.fits', 3.2, 0.22), ('c.fits', 2.8, 0.18),
                                            ('tw.fits', 3.0, 0.90))):
        for w in bins:
            model = 0.5
            rows.append(mo.row(metric='sky_continuum_above', frame=frame, wave_A=w, err=model, tube_temp_C=tube,
                               value=model + eps * float(planck_photons(w, 3.0 + 273.15)),
                               flag='twilight,err=gemini_model' if frame == 'tw.fits' else 'err=gemini_model'))
    out = mo.thermal_fit(rows, 'K', '20200101', cfg)
    night = [r for r in out if r['metric'] == 'thermal_eps_eff' and r['frame'] == 'night'][0]
    resid = [r for r in out if r['metric'] == 'thermal_fit_resid'][0]
    assert night['value'] == pytest.approx(0.20, rel=1e-6) and night['n'] == 3
    assert night['tube_temp_C'] == pytest.approx(3.0)
    assert resid['value'] < 1e-6
    assert {r['frame'] for r in out if r['metric'] == 'thermal_eps_eff'} == {'a.fits', 'b.fits', 'c.fits', 'night'}
    assert mo.thermal_fit([], 'K', '20200101', cfg) == []


def test_thermal_fit_leaves_out_noise_limited_frames():
    """S25b: a frame whose floor noise exceeds the default thermal term / THERMAL_MIN_SNR is left out; a night
    of such frames only (1.45 s standards) gets a value-less night row flagged noise_limited."""
    import json
    from keck_etcs.core.sky import planck_photons
    cfg = mc.get_config('keck_mosfire')
    bins = np.arange(23050.0, 24000.0, 100.0)
    th = 0.15 * planck_photons(bins, mo.thermal_default_K(cfg))

    def frame_rows(frame, eps, snr):
        return [mo.row(metric='sky_continuum_above', frame=frame, wave_A=w, err=0.5, tube_temp_C=2.0,
                       value=0.5 + eps * float(planck_photons(w, 275.15)), flag='err=gemini_model',
                       cards=json.dumps({'floor_sigma': float(t / snr)})) for w, t in zip(bins, th)]

    out = mo.thermal_fit(frame_rows('good.fits', 0.20, 10.0) + frame_rows('noisy.fits', -0.2, 1.5), 'K', 'n', cfg)
    by = {r['frame']: r for r in out if r['metric'] == 'thermal_eps_eff'}
    assert by['night']['value'] == pytest.approx(0.20, rel=1e-6) and by['night']['n'] == 1
    assert by['noisy.fits']['value'] is None and 'noise_limited' in by['noisy.fits']['flag']
    out = mo.thermal_fit(frame_rows('noisy.fits', -0.2, 1.5), 'K', 'n', cfg)
    night = [r for r in out if r['frame'] == 'night'][0]
    assert night['value'] is None and 'noise_limited' in night['flag']
    assert not [r for r in out if r['metric'] == 'thermal_fit_resid']


def test_thermal_fit_all_twilight_night_row():
    """K prompt 2: standards taken at dawn (every continuum frame in twilight) give no fit, only a value-less
    night row flagged twilight with the night's TUBETEMP (2014-06-01, 2016-01-08)."""
    cfg = mc.get_config('keck_mosfire')
    rows = [mo.row(metric='sky_continuum_above', frame=f, wave_A=w, err=0.5, value=3.0, tube_temp_C=t,
                   flag='twilight,err=gemini_model')
            for f, t in (('a.fits', 1.0), ('b.fits', 2.0)) for w in np.arange(23050.0, 24000.0, 100.0)]
    out = mo.thermal_fit(rows, 'K', 'n', cfg)
    assert len(out) == 1
    night = out[0]
    assert night['metric'] == 'thermal_eps_eff' and night['frame'] == 'night' and night['value'] is None
    assert 'twilight' in night['flag'] and night['n'] == 0
    assert night['tube_temp_C'] == pytest.approx(1.5)
