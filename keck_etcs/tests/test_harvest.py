"""Unit tests for keck_etcs.calib.harvest helpers that need no data files."""
import numpy as np
import pytest

from keck_etcs.calib import harvest as hv


def test_slit_from_decker():
    assert hv.slit_from_decker('LONGSLIT-46x5') == (5.0, 46.0)
    assert hv.slit_from_decker('LONGSLIT-3x0.7') == (0.7, 3.0)
    assert hv.slit_from_decker('long2pos') == (None, None)


def test_std_class():
    assert hv.std_class_of('lds749b_stisnic_008.fits.gz') == 'WD'
    assert hv.std_class_of('vega_model_J=7.1') == 'A0V'


def test_throughput_curve_grid_and_consistency():
    pytest.importorskip('pypeit')
    wave = np.linspace(11170.3, 12599.7, 700)
    zp = 19.0 + 1e-4 * (wave - 11170.0)
    curve = hv.throughput_curve(wave, zp)
    # common 1 A grid on integer Angstrom, inside the fitted range
    assert curve['wave'][0] == 11171.0 and curve['wave'][-1] == 12599.0
    assert np.all(np.diff(curve['wave']) == 1.0)
    # thru_raw is exactly the recomputed throughput; no filter -> thru masked
    assert np.allclose(curve['thru_raw'], hv.zeropoint_to_throughput(curve['wave'], curve['zeropoint']),
                       rtol=1e-12)
    assert np.all(curve['thru'].mask)
    assert hv.zp_at(curve, 13000.0) is None
    assert hv.zp_at(curve, 12000.0) == pytest.approx(19.0 + 1e-4 * 830.0)


def test_throughput_curve_filter_division():
    pytest.importorskip('pypeit')
    wave = np.linspace(11170.3, 12599.7, 700)
    curve = hv.throughput_curve(wave, np.full(wave.size, 19.0),
                                filter_wave=np.array([11000.0, 13000.0]),
                                filter_trans=np.array([0.5, 0.5]))
    assert not np.any(curve['thru'].mask)
    assert np.allclose(curve['thru'], curve['thru_raw'] / 0.5)


def test_row_table_masks_none():
    row = {c: None for c in hv.ROW_COLUMNS}
    row.update({'standard': 'LDS749B', 'date': '2022-04-09', 'koa_id': 'MF.1', 'zp_lo': 19.6,
                'zp_nodes_A': '12000/12500/13000', 'common_window_A': '11900-12450', 'flag': 'nofilter'})
    t = hv.row_table([row])
    assert list(t.colnames) == list(hv.ROW_COLUMNS)
    assert np.ma.is_masked(t['zp_hi'][0]) and t['zp_lo'][0] == 19.6
    assert str(t['zp_lo'].unit) == 'mag'


def test_standard_peak_adu(tmp_path):
    from astropy.io import fits
    img = np.full((2048, 2048), 100.0, dtype=np.float32)
    img[1000:1006, :] = 40000.0      # a saturated trace at rows 1000-1005
    img[500:506, :] = 9000.0         # a faint one at rows 500-505
    fits.PrimaryHDU(img).writeto(tmp_path / 'a.fits')
    fits.PrimaryHDU(img).writeto(tmp_path / 'b.fits')
    obj = lambda f, s, **kw: {'frame': f, 'sign': 'positive', 'spat_pixpos': s, **kw}
    m = {'objects': [obj('a.fits', 1002.5), obj('b.fits', 502.5)]}
    assert hv.standard_peak_adu(m, ['b.fits'], tmp_path) == pytest.approx(9000.0)
    assert hv.standard_peak_adu(m, ['a.fits', 'b.fits'], tmp_path) == pytest.approx(40000.0)
    assert hv.standard_peak_adu(m, ['missing.fits'], tmp_path) is None
    # long2pos_specphot: only the objects the sensfunc used
    m = {'specphot': {'wide': [1]}, 'objects': [obj('a.fits', 1002.5, specphot_use=False),
                                                obj('b.fits', 502.5, specphot_use=True)]}
    assert hv.standard_peak_adu(m, ['a.fits', 'b.fits'], tmp_path) == pytest.approx(9000.0)


def test_slit_of_night_and_narrow_threshold():
    frames = [{'decker': 'LONGSLIT-46x5'}]
    assert hv.slit_of_night({}, frames) == (5.0, 46.0)
    assert hv.slit_of_night({}, [{'decker': 'LONGSLIT-46x0.7'}])[0] < hv.WIDE_SLIT_ARCSEC
    sp = {'specphot': {'bars': [{'spat_id': 945, 'bar': 25, 'width_arcsec': 4.0},
                                {'spat_id': 902, 'bar': 26, 'width_arcsec': 0.7}]},
          'objects': [{'slit': 945, 'specphot_use': True}, {'slit': 902, 'specphot_use': False}]}
    assert hv.slit_of_night(sp, [{'decker': 'long2pos_specphot'}]) == (4.0, 1.0)
    # bar table missing (arc-FWHM method): a used 4" bar is still a 4" bar
    sp['specphot']['bars'] = None
    assert hv.slit_of_night(sp, [{'decker': 'long2pos_specphot'}]) == (4.0, 1.0)
    assert hv.slit_from_decker('long2pos_specphot') == (None, None)


def test_band_of_and_row_strings():
    from keck_etcs.instruments.mosfire import MOSFIRE
    assert hv.band_of({'instrument': 'keck_mosfire', 'filter': 'J2'}) is MOSFIRE.bands['J2']
    assert hv.band_of({'filter': 'H'}) is MOSFIRE.bands['H']
    assert hv.band_of({'filter': 'J3'}) is None and hv.band_of({'instrument': 'keck_lris', 'filter': 'J'}) is None
    assert hv.zp_nodes_str(MOSFIRE.bands['J'].zp_nodes_A) == '12000/12500/13000'
    assert hv.zp_nodes_str(MOSFIRE.bands['J2'].zp_nodes_A) == '11500/12000/12500'
    assert hv.window_str(MOSFIRE.bands['K'].common_window_A) == '19800-23700'
    assert MOSFIRE.bands['Y'].pwv_weak and MOSFIRE.bands['H'].pwv_weak and not MOSFIRE.bands['K'].pwv_weak


def test_median_in_skips_masked():
    from astropy.table import MaskedColumn, Table
    w = np.arange(11000.0, 13000.0)
    c = Table({'wave': w, 'thru_raw': np.full(w.size, 0.3)})
    c['thru'] = MaskedColumn(np.full(w.size, 0.25), mask=w < 12000)
    assert hv.median_in(c, 11900, 12450, col='thru') == 0.25
    assert hv.median_in(c, 11000, 11500, col='thru') is None
    assert hv.median_in(c, 11000, 11500) == 0.3


def test_shipped_standards_table_has_the_band_neutral_columns():
    # standards.ecsv was migrated to the S23a columns at release mosfire-2026.10 (S23b, D49)
    from pathlib import Path
    from astropy.table import Table
    t = Table.read(Path(hv.__file__).resolve().parents[1] / 'data' / 'mosfire' / 'throughput' / 'standards.ecsv',
                   format='ascii.ecsv')
    assert list(t.colnames) == list(hv.ROW_COLUMNS)
    nodes = {str(f): str(n) for f, n in zip(t['filter'], t['zp_nodes_A'])}
    # per band since S24a (the H pilot rows): the group's nodes and common window (D58)
    # (K since S25b, the K pilot rows)
    assert nodes == {'J': '12000/12500/13000', 'J2': '11500/12000/12500', 'H': '15500/16500/17500',
                     'K': '20500/21500/23000'}
    assert {(str(f), str(w)) for f, w in zip(t['filter'], t['common_window_A'])} == \
        {('J', '11900-12450'), ('J2', '11900-12450'), ('H', '14900-17800'), ('K', '19800-23700')}
    assert not any(np.ma.is_masked(v) for v in t['thru_median_common'])


def test_curve_name_carries_the_band_of_a_multi_band_product():
    """S24b: J-era products keep <standard>_<night>; Y/H/K products (mosfire/<night>/<band>, D55) add _<band>."""
    assert hv.curve_name('HD133772', '20170615', 'mosfire/20170615') == 'HD133772_20170615'
    assert hv.curve_name('HD133772', '20170615', 'mosfire/20170615/H') == 'HD133772_20170615_H'
    assert hv.curve_name('HIP17971', '20121128', None) == 'HIP17971_20121128'
    assert hv.curve_name('GD153', '20250412', 'mosfire/20250412/') == 'GD153_20250412'
