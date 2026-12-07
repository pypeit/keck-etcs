"""A0V standards (design N3, D2; plan S15a): the J-scaled Vega model, classification, the driver's typing.

Every test here reaches PypeIt (its Vega spectrum, 2MASS J response, standard-star archive or the
``reduce_standard.py`` driver, which imports it), so the whole module is skipped where PypeIt is not
installed: the ``etc`` CI job and a plain ``pip install .[test]``. The ``calib`` CI job runs it.
"""
import importlib.util
from pathlib import Path

import numpy as np
import pytest
from astropy.table import Table

pytest.importorskip('pypeit')

from keck_etcs.calib import harvest, standards  # noqa: E402

DRIVER = Path(__file__).resolve().parents[2] / 'scripts' / 'mosfire' / 'reduce_standard.py'
LDS749B = (323.06782305, 0.25447328)


@pytest.fixture(scope='module')
def driver():
    spec = importlib.util.spec_from_file_location('reduce_standard', DRIVER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_vega_synthetic_j_and_round_trip():
    jv = standards.vega_tmass_j()
    assert abs(jv - standards.TMASS_J_VEGA) < 0.05            # +0.024 photon-counting (see the module docstring)
    for j in (5.5, 9.0):
        w, f = standards.a0v_model('J', j)
        assert standards.synthetic_tmass_j(w, f) == pytest.approx(j, abs=1e-9)
        assert standards.v_equivalent(j) == pytest.approx(standards.VEGA_V + j - jv)


def test_model_equals_pypeit_vega_standard_at_v_equivalent():
    from pypeit.core.standard import VegaStandard
    j = 8.5
    s = VegaStandard(standards.v_equivalent(j))
    w, f = standards.a0v_model('J', j)
    pw, pf = np.asarray(s.wave, float).ravel(), np.asarray(s.flux, float).ravel()
    np.testing.assert_allclose(pf, np.interp(pw, w, f) * 1e17, rtol=1e-10)


def test_classify():
    a = standards.classify(*LDS749B)
    assert a['std_class'] == 'archive' and a['name'] == 'LDS749B' and a['archive'] == 'calspec'
    assert standards.classify(*LDS749B, std_class='A0V')['std_class'] == 'archive'   # a measured spectrum wins
    assert standards.classify(10.0, 10.0, std_class='A0V')['std_class'] == 'A0V'
    assert standards.classify(None, None, sptype='A0V')['std_class'] == 'A0V'
    assert standards.classify(10.0, 10.0)['std_class'] == 'unknown'


def test_sens_par_insertion():
    base = '# header\n[sensfunc]\n  algorithm = IR\n  [[IR]]\n    tell_npca = 3\n'
    text, rec = standards.write_sens_par(base, 7.25)
    lines = text.splitlines()
    i = lines.index('[sensfunc]')
    assert lines[i + 1] == '  star_type = A0' and lines[i + 2].startswith('  star_mag = ')
    assert float(lines[i + 2].split('=')[1]) == pytest.approx(rec['v_equivalent'], abs=1e-5)
    assert text.count('star_type') == 1 and '[[IR]]' in text


def test_harvest_std_class():
    assert harvest.std_class_of('lds749b_stisnic_008.fits.gz') == 'WD'
    assert harvest.std_class_of(None, {'j_2mass': 7.0}) == 'A0V'
    assert harvest.std_class_of(None) == 'unknown'
    assert harvest.std_class_of('vega_tspectool_vacuum.dat') == 'A0V'


def test_driver_frame_typing(driver):
    sky = {'AXESTAT': 'tracking', 'TARGNAME': 'HIP 12345', 'FLAMP1': 'off', 'FLAMP2': 'off'}
    std = {'std_class': 'A0V', 'ra': 50.0, 'dec': 20.0}
    assert driver.classify({**sky, 'PWSTATA7': 1}, 50.0, 20.0, std) == driver.LAMP_ARC
    assert driver.classify({**sky, 'FLAMP1': 'on'}, 50.0, 20.0, std) == 'pixelflat,illumflat,trace'
    assert driver.classify(sky, 50.0, 20.0 + 30 / 3600, std) == 'standard'
    assert driver.classify(sky, 50.0, 20.0 + 120 / 3600, std) == 'arc,science,tilt'
    assert driver.classify(sky, 50.0, 20.0, None) == 'arc,science,tilt'
    assert driver.classify(sky, *LDS749B, None) == 'standard'
    assert driver.separation_arcsec(10, 0, 10, 1 / 60) == pytest.approx(60.0, rel=1e-9)


def test_driver_long2pos_pairing_uses_pypeit(driver):
    t = Table({'filename': [f'f{i}.fits' for i in range(4)], 'frametype': ['standard'] * 4,
               'dithpat': ['long2pos'] * 4, 'dithpos': ['B', 'A', 'B', 'A'], 'dithoff': [-7.0, 7.0, -7.0, 7.0],
               'decker': ['long2pos'] * 4, 'mjd': [1.0, 2.0, 3.0, 4.0],
               'comb_id': [-1] * 4, 'bkg_id': [-1] * 4})
    notes = driver.pair_long2pos(t)
    assert notes == [] and 'setup' not in t.colnames
    assert list(t['comb_id']) == [1, 2, 3, 4]
    assert list(t['bkg_id']) == [2, 1, 4, 3]            # PypeIt's B-A pairs


def test_driver_reads_koa_frame_types(driver, tmp_path):
    from astropy.table import Table as T
    T(rows=[{'file': 'a.fits', 'frame_type': 'oh_arc'}, {'file': 'b.fits', 'frame_type': 'standard'}]).write(
        tmp_path / 'manifest.ecsv', format='ascii.ecsv')
    assert driver.raw_manifest_types(tmp_path) == {'a.fits': 'oh_arc', 'b.fits': 'standard'}
    assert driver.raw_manifest_types(tmp_path / 'none') == {}


def test_driver_flat_typing_without_flamp_cards(driver):
    old = {'AXESTAT': 'not controlling', 'TARGNAME': 'unknown', 'FLATSPEC': 1}
    assert driver.classify(old, 10.0, 10.0, None) == 'pixelflat,illumflat,trace'
    assert driver.classify({**old, 'FLATSPEC': 0}, 10.0, 10.0, None) == 'lampoffflats'
    assert driver.classify({'AXESTAT': 'tracking', 'TARGNAME': 'X', 'FLATSPEC': 1, 'FLAMP1': 'off',
                            'FLAMP2': 'off'}, 10.0, 10.0, None) == 'arc,science,tilt'   # 2022: FLATSPEC=1 on sky


def test_a0v_model_per_band_round_trip():
    """D51: the model is scaled in the band's own 2MASS band; Y/J/J2 in J, H in H, K in Ks."""
    assert [standards.tmass_band(b) for b in ('Y', 'J', 'J2', 'J3', 'H', 'K')] == ['J', 'J', 'J', 'J', 'H', 'K']
    for tb in ('J', 'H', 'K'):
        assert abs(standards.vega_tmass(tb) - standards.TMASS[tb]['vega_mag']) < 0.06, tb
    for band, m in (('H', 7.0), ('K', 6.5), ('Y', 8.0)):
        w, f = standards.a0v_model(band, m)
        assert standards.synthetic_tmass(w, f, standards.tmass_band(band)) == pytest.approx(m, abs=1e-9)
        assert standards.v_equivalent(m, band) == pytest.approx(
            standards.VEGA_V + m - standards.vega_tmass(standards.tmass_band(band)))
    assert standards.jhk_offset_mag('J', 7.0, 7.0) == 0.0
    # an A0V star has Vega's colours: scaling in H or Ks then equals scaling in J to within the colour error
    jv, hv_, kv = (standards.vega_tmass(b) for b in ('J', 'H', 'K'))
    assert standards.jhk_offset_mag('H', 7.0 + (hv_ - jv), 7.0) == pytest.approx(0.0, abs=1e-9)
    text, rec = standards.write_sens_par('[sensfunc]\n', 7.0, band='K', j_mag=7.3)
    assert rec['band_2mass'] == 'K' and rec['a0v_scaled_to'] == '2MASS K' and rec['mag_2mass'] == 7.0
    assert rec['j_2mass'] == 7.3 and rec['a0v_jhk_offset_mag'] == pytest.approx((7.0 - kv) - (7.3 - jv), abs=1e-4)
    assert '2MASS K = 7.0' in text and f"star_mag = {rec['v_equivalent']:.5f}" in text
    _, rj = standards.sens_par_lines(7.0)
    assert rj['band_2mass'] == 'J' and rj['j_2mass'] == 7.0 and rj['a0v_jhk_offset_mag'] == 0.0


def test_band_magnitude_column_and_env(monkeypatch):
    """S24a: the A0V model takes the band's own 2MASS magnitude from the manifest column of that band (D51)."""
    assert [standards.mag_column(b) for b in ('Y', 'J', 'J2', 'H', 'K')] == \
        ['jmag_2mass', 'jmag_2mass', 'jmag_2mass', 'hmag_2mass', 'kmag_2mass']
    env = {'JMAG_2MASS': '6.142', 'HMAG_2MASS': '6.163', 'KMAG_2MASS': ''}
    assert standards.mag_from_env('H', env) == 6.163 and standards.mag_from_env('J', env) == 6.142
    assert standards.mag_from_env('K', env) is None and standards.mag_from_env('Y', {}) is None


def test_driver_standard_record_uses_the_band_magnitude(driver, monkeypatch):
    """The driver's record: --mag, else the band's column, else J for the J group; H and K keep J as the cross-check."""
    import types
    for k in ('STANDARD', 'STD_RA', 'STD_DEC', 'STD_CLASS', 'JMAG_2MASS', 'HMAG_2MASS', 'KMAG_2MASS'):
        monkeypatch.delenv(k, raising=False)
    args = types.SimpleNamespace(std_name='HD79108', std_ra='138.05367', std_dec='3.866978', std_class='A0V',
                                 jmag='6.142', mag=None)
    monkeypatch.setenv('HMAG_2MASS', '6.163')
    rec = driver.standard_record(args, 'H')
    assert rec['std_class'] == 'A0V' and rec['mag_2mass'] == 6.163 and rec['mag_band_2mass'] == 'H'
    assert rec['jmag_2mass'] == 6.142
    rec = driver.standard_record(args, 'J')
    assert rec['mag_2mass'] == 6.142 and rec['mag_band_2mass'] == 'J'
    args.mag = '6.2'
    assert driver.standard_record(args, 'K')['mag_2mass'] == 6.2
    args.mag = None
    with pytest.raises(driver.StageError):
        driver.standard_record(args, 'K')                # no --mag, no $KMAG_2MASS


@pytest.fixture(scope='module')
def builder():
    path = Path(__file__).resolve().parents[2] / 'scripts' / 'mosfire' / 'build_sensfunc.py'
    spec = importlib.util.spec_from_file_location('build_sensfunc', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_build_sensfunc_edge_mask_and_resolution_guess(builder):
    """S24a (D53): the filter-edge mask window and the telluric resolution guess for Y, H and K; J untouched."""
    lo, hi = builder.filter_window('H')
    assert 14600 < lo < 14700 and 18000 < hi < 18150            # the H filter's half-maximum points
    assert builder.filter_window('H', 0.9)[0] > lo
    r07, fwhm07, src = builder.resln_guess('H', 0.7)
    r4, fwhm4, _ = builder.resln_guess('H', 4.0)
    assert 3500 < r07 < 4500 and fwhm07 == pytest.approx(2.5597, abs=1e-3)      # the measured 0.7" row
    assert r4 < r07 / 4 and src.startswith('measured')
    assert builder.EDGE_GROUPS == ('Y', 'H', 'K') and builder.FILTER_MASK_FRAC == 0.5
    text = '[sensfunc]\n  polyorder = 5\n  [[IR]]\n    tell_npca = 3\n'
    out = builder.with_resln(text, {'resln_guess': {'value': 1560.4}})
    assert '    resln_frac_bounds = 0.4, 1.5\n    resln_guess = 1560.4\n    tell_npca = 3' in out
    assert builder.with_resln(text, {'resln_guess': None}) == text
    assert 'resln_guess = 900.0' in builder.with_resln(out, {'resln_guess': {'value': 900.0}})
    man = {'specphot': {'bars': [{'spat_id': None, 'width_arcsec': 0.7},        # an untraced bar (2014-06-01 H)
                                 {'spat_id': 946, 'width_arcsec': 4.0}, {'spat_id': 990, 'width_arcsec': 0.7}]},
           'frames': [{'filename': 'a.fits', 'maskname': 'LONGSLIT-3x0.7'}]}
    assert builder.slit_width_of(man, {'slit': 946, 'frame': 'a.fits'}) == 4.0
    assert builder.slit_width_of(man, {'slit': 1, 'frame': 'a.fits'}) == 0.7
    assert builder.slit_width_of({'frames': [{'filename': 'b.fits'}]}, {'slit': 1, 'frame': 'b.fits'}) is None
    # the arc_fwhm method leaves specphot.bars None (2015-09-17 H, the first H pilot): a wide-bar object is 4.0"
    man = {'specphot': {'bars': None, 'method': 'arc_fwhm', 'wide': [1031]}, 'frames': [{'filename': 'c.fits'}]}
    assert builder.slit_width_of(man, {'slit': 1031, 'frame': 'c.fits', 'wide_slit': True}) == 4.0
    assert builder.slit_width_of(man, {'slit': 990, 'frame': 'c.fits', 'wide_slit': False}) is None


def test_driver_other_mask_calibs_per_type(driver):
    """S24a/S24b: on a long2pos_specphot night another mask's flats or arcs are left out only when the standard's
    mask has its own (2015-09-17 H: two plain-long2pos arcs beside two specphot arcs); when the standard's mask
    has none they are the night's calibrations (2014-11-23 H: all flats and arcs through plain long2pos)."""
    import numpy as np
    flat, arc = 'pixelflat,illumflat,trace', 'arc,tilt'
    # 2015-09-17 like: specphot flats and arcs plus two long2pos arcs -> the two arcs go, the flats stay
    t = Table({'filename': ['f1', 'f2', 'a1', 'a2', 'a3', 'a4', 's1'],
               'frametype': [flat, flat, arc, arc, arc, arc, 'standard'],
               'decker': ['long2pos_specphot'] * 2 + ['long2pos'] * 2 + ['long2pos_specphot'] * 2
                         + ['long2pos_specphot (align)']})
    drop, notes = driver.other_mask_calibs(t)
    assert list(drop) == [False, False, True, True, False, False, False]
    assert len(notes) == 1 and 'arc frame(s) of another mask left out' in notes[0] and 'a1 (long2pos)' in notes[0]
    # 2014-11-23 like: every flat and arc through plain long2pos -> all kept, two notes
    t = Table({'filename': ['f1', 'f2', 'a1', 's1', 's2'], 'frametype': [flat, flat, arc, 'standard', 'standard'],
               'decker': ['long2pos'] * 3 + ['long2pos_specphot (align)'] * 2})
    drop, notes = driver.other_mask_calibs(t)
    assert not drop.any() and len(notes) == 2 and all('kept' in n for n in notes)
    # mixed: own flats but no own arcs -> other flats go, other arcs stay
    t = Table({'filename': ['f1', 'f2', 'a1', 's1'], 'frametype': [flat, flat, arc, 'arc,standard,tilt'],
               'decker': ['long2pos', 'long2pos_specphot', 'long2pos', 'long2pos_specphot']})
    drop, notes = driver.other_mask_calibs(t)
    assert list(drop) == [True, False, False, False] and len(notes) == 2
    # no standard frames: nothing dropped, no notes
    drop, notes = driver.other_mask_calibs(Table({'filename': ['f1'], 'frametype': [flat], 'decker': ['long2pos']}))
    assert not drop.any() and notes == []


def test_driver_bar_slit_edits(driver):
    """S24b: one slit per CSU bar is carved from the trace with the mask geometry (pitch 44, gap 4, bars 20-26
    about CRPIX2 1035): open-CSU flats (2014-11-23), merged bars (2015-09-04), a spurious slit (2016-01-08), and
    a clean trace are left alone."""
    pitch, gap, row = 44.0, 4.0, 1020
    centers = {n: 1035.0 + (23 - n) * pitch for n in range(20, 27)}
    # 2014-11-23: plain long2pos flats, four slits; bar 23 traced 3.6 px below nominal
    r = driver.bar_slit_edits([(6.6, 1007.0), (1010.9, 1051.9), (1055.6, 1183.4), (1186.3, 2033.2)],
                              centers, pitch, gap, row)
    assert r['action'] == 'carve' and r['kept_bars'] == [23] and abs(r['offset_pix'] + 3.6) < 0.6
    assert len(r['rm_slits']) == 3 and len(r['add_slits']) == 6
    assert r['rm_slits'][0] == '1:1020:507' and r['add_slits'][3].endswith(':1183')     # bar 20 ends at the trace
    lo, hi = (int(v) for v in r['add_slits'][2].split(':')[2:])                         # bars 24, 25, 26 in order
    assert abs(lo - (centers[26] - 3.6 - 20)) < 1.5 and hi - lo == 40                   # bar 26 nominal extent
    # clean trace: nothing to do
    clean = [(c - 20.5, c + 20.5) for c in sorted(centers.values())]
    assert driver.bar_slit_edits(clean, centers, pitch, gap, row)['action'] == 'none'
    # a spurious eighth slit over the open CSU is removed, the seven bars kept
    r = driver.bar_slit_edits(clean + [(1186.3, 2033.2)], centers, pitch, gap, row)
    assert r['action'] == 'carve' and r['rm_slits'] == ['1:1020:1610'] and r['add_slits'] == []
    assert sorted(r['kept_bars']) == list(range(20, 27))
    # merged positions (2015-09-04): split into bars
    r = driver.bar_slit_edits([(878.0, 1007.0), (1011.0, 1052.0), (1055.0, 1183.0)], centers, pitch, gap, row)
    assert r['action'] == 'carve' and len(r['add_slits']) == 6 and r['kept_bars'] == [23]
    # an untraced bar (2016-01-08: bar 26 without flat light) is left alone; a spurious slit beside it still goes
    r = driver.bar_slit_edits(clean[1:], centers, pitch, gap, row)
    assert r['action'] == 'none' and r['untraced_bars'] == [26] and sorted(r['kept_bars']) == list(range(20, 26))
    r = driver.bar_slit_edits(clean[1:] + [(1186.3, 2033.2)], centers, pitch, gap, row)
    assert r['action'] == 'carve' and r['rm_slits'] == ['1:1020:1610'] and r['untraced_bars'] == [26]


def test_driver_specphot_bars_by_position(driver, tmp_path):
    """S24a: the long2pos bars are matched to the traced slits by position (PypeIt's matcher), so an untraced bar
    (2014-06-01 H) or a spurious slit (2015-09-17 H) keeps the geometry; the ``(align)`` tag names the same mask."""
    from astropy.io import fits
    from pypeit.spectrographs.keck_mosfire import KeckMOSFIRESpectrograph
    assert driver.mask_of('long2pos_specphot (align)') == 'long2pos_specphot' == driver.mask_of('long2pos_specphot')
    if not hasattr(KeckMOSFIRESpectrograph, 'long2pos_bar_slits'):
        pytest.skip('PypeIt without long2pos_bar_slits')
    bars = [(20, 0.7, 45.554), (21, 4.0, 44.996), (22, 0.7, 44.438), (23, 4.0, 0.0), (24, 0.7, -44.44),
            (25, 4.0, -44.998), (26, 0.7, -45.556)]
    cols = [fits.Column(name='Slit_Number', format='4A', array=[str(b[0]) for b in bars]),
            fits.Column(name='Target_in_Slit', format='10A', array=['pos'] * 7),
            fits.Column(name='Target_Priority', format='6A', array=['10.00'] * 7),
            fits.Column(name='Position_of_Slit', format='8A', array=[str(b[2]) for b in bars]),
            fits.Column(name='Slit_width', format='6A', array=[f'{b[1]:.3f}' for b in bars]),
            fits.Column(name='Target_to_center_of_slit_distance', format='6A', array=['0.000'] * 7)]
    hdr = fits.Header({'MASKNAME': 'long2pos_specphot', 'CRPIX2': 1035, 'PSCALE': 0.1799})
    raw = tmp_path / 'm150917_0247.fits'
    fits.HDUList([fits.PrimaryHDU(header=hdr), fits.BinTableHDU.from_columns(cols, name='Mechanical_Slit_List')]
                 ).writeto(raw)
    # 2015-09-17 H: seven bars and a spurious 847-pixel slit at 1610; the 4.0" bars by position
    rows = [{'slit': s, 'fwhm_pix': f} for s, f in ((903, 2.75), (943, 1.44), (987, 2.77), (1032, 8.29), (1076, 2.75),
                                                     (1120, 1.31), (1164, 2.63), (1610, 2.73))]
    sp = driver.specphot_wide_slits(raw, rows)
    assert sp['method'] == 'geometry' and sp['wide'] == [943, 1032, 1120] and sp['bars_without_slit'] == []
    assert [b['spat_id'] for b in sp['bars']] == [903, 943, 987, 1032, 1076, 1120, 1164]
    assert sp['fwhm_check'] is False                      # the mixed-mask arcs: narrow lines in two 4.0" bars
    # 2014-06-01 H: bar 26 not traced (the masked slit appears as 0)
    rows = [{'slit': s, 'fwhm_pix': f} for s, f in ((0, None), (987, 2.82), (1031, 8.22), (1076, 2.78), (1120, 8.54),
                                                     (1163, 2.67))]
    sp = driver.specphot_wide_slits(raw, rows)
    assert sp['wide'] == [1031, 1120] and sp['bars_without_slit'] == [26, 25] and sp['fwhm_check'] is True
    assert sp['bars'][0]['spat_id'] is None


def test_driver_slitedges_block_omits_empty_keys(driver):
    slitedges_block = driver.slitedges_block
    # 2016-01-08 H: the spurious slit removed, every bar already traced -> no add_slits line at all
    assert slitedges_block({'rm_slits': ['1:1020:1610'], 'add_slits': []}) == '    rm_slits = 1:1020:1610\n'
    # 2014-11-23 H: open-CSU slits removed, bars added back
    assert slitedges_block({'rm_slits': ['1:1020:507', '1:1020:1119'], 'add_slits': ['1:1020:881:920', '1:1020:925:964']}) \
        == '    rm_slits = 1:1020:507; 1:1020:1119\n    add_slits = 1:1020:881:920; 1:1020:925:964\n'
    assert slitedges_block({'rm_slits': [], 'add_slits': []}) == ''


def test_driver_drops_another_stars_koa_standard_frames(driver):
    # S25b (2024-12-24 K): the shared raw/ held HD 21875's K frames, typed standard by an earlier download,
    # beside HD 79108's; frames more than 60" from the night manifest's standard are another star's
    tbl = Table({'filename': ['a.fits', 'b.fits', 'c.fits', 'd.fits'],
                 'ra': [138.0537, 52.73, 138.0540, 52.73], 'dec': [3.867, 9.10, 3.867, 9.10]})
    koa = {'a.fits': 'standard', 'b.fits': 'standard', 'c.fits': 'lamp_arc', 'd.fits': 'dome_flat'}
    std = {'std_class': 'A0V', 'ra': 138.05367, 'dec': 3.866978}
    assert driver.other_star_frames(tbl, koa, std) == {'b.fits'}
    assert driver.other_star_frames(tbl, koa, {'std_class': 'archive', 'ra': None, 'dec': None}) == set()
    assert driver.other_star_frames(tbl, {}, std) == set()


def test_driver_specphot_select_sharp_star_among_broad_residuals(driver):
    """2017-06-15 K (K prompt 3): the star in the 4.0" bars is sharp (2.2-2.3 px, S/N 200) while three
    faint broad objects (4.9-5.2 px, S/N 8-16) dominate the plain median FWHM; the S/N-weighted
    reference keeps the star. A 12-px artefact (2014-06-01 H) still fails the 2x cut."""
    def obj(frame, slit, fwhm, s2n):
        return {'frame': frame, 'frametype': 'standard', 'sign': 'positive', 'slit': slit,
                'fwhm_pix': fwhm, 's2n': s2n}
    objs = [obj('a.fits', 1122, 2.16, 201.6), obj('b.fits', 1166, 4.86, 15.6), obj('c.fits', 1078, 5.21, 12.1),
            obj('d.fits', 946, 2.31, 207.4), obj('e.fits', 990, 5.04, 7.9), obj('d.fits', 946, 12.0, 50.0)]
    rms = {s: 0.1 for s in (902, 946, 990, 1034, 1078, 1122, 1166)}
    frames, ref = driver.specphot_select(objs, [946, 1034, 1122], rms)
    assert frames == ['a.fits', 'd.fits']
    assert 2.0 < ref < 2.5
    assert not objs[-1]['specphot_use']
    assert driver.weighted_median([1.0, 2.0, 10.0], [1.0, 1.0, 0.0]) in (1.0, 2.0)
