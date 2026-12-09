# Changes

Code versions follow `keck_etcs.__version__`; calibration releases are tagged
`mosfire-YYYY.MM`, one tag for all band groups (design 5.5, D28, D49;
`mosfire-J-YYYY.MM` before `mosfire-2026.10`). A calibration release is one
commit touching only `keck_etcs/data/` and this file, with a section listing
the standards added, the era medians before and after, any detector-table
change, and the image tags (with digests) of the Nautilus reductions that
fed it.

## Code (unreleased, after 0.2.5)

- **K report and harvest bookkeeping (2026-12-09; no new image needed):**
  - `reports/Keck_MOSFIRE_K_report_20261209.md` (new), shown as
    `docs/results_K.md` under "Calibration and validation"; figures from
    `scripts/mosfire/make_report_K.py` (new) in
    `reports/figures/mosfire_K_*.png`.
  - Q&A K-11 (a): `scripts/mosfire/fix_harvest_meta_k11.py` (new) rewrote
    once the curve metas whose `thru_curve_file` or `job_name` disagreed
    with `standards.ecsv` (17 H curves, the 2012-11-28 K curve), and set
    `job_name = local` on the two locally reduced 2012-11-28 rows. No
    number changes. `verify_harvest.py` now fails only on the blank
    `sampmode`/`numreads` of HD 109055 2022-03-12 K.
  - `scripts/mosfire/era_curve_leave_one_out.py` (new): how much each used
    standard moves its era curve (K: at most 0.35 percent).
  - The XTcalc K comparison (`compare_xtcalc.py --band K`, outside git)
    rerun with the K excess curve: keck_etcs/XTcalc 0.408 at 0.7" and
    0.498 at 1.0" (K = 20 AB).

- **K validation and K sky-excess curve (S25c, 2026-12-09; no new image needed):**
  - Validation night 2021-04-18 merged: P330E on the 1" slit (`narrow`,
    0.235; no part in the era curves, which are unchanged), its monitor
    rows re-expressed with the era T_sys and refitted (eps_eff 0.253).
    2020-12-09 cannot be reduced: its only K flats are lamp-on dome flats
    through `LONGSLIT-3x0.7` with the lamp not in the header, while the
    science and GD153 used the 46" slits
    (`scripts/mosfire/check_night_flats.py`, new).
  - `thermal_defaults.py` leaves out the nights of
    `nights_validation_K.csv` (`--validation-manifest`,
    `--no-validation-exclusion`), so the validation tests defaults that
    night did not set; the JSON lists them as `excluded_validation`, and
    the defaults are unchanged. With the night included, the one-pass
    3-MAD clip would swap two nights and move 2017-2025 to 0.234.
  - `validate_j0841.py`: `--object faintest` (the target beside a
    brighter star on the slit), `--seeing-from brightest`, every
    extracted object masked in the measured sky; for K the ETC runs at
    the night's median TUBETEMP and the summary gains `thermal` (the
    2.30-2.40 um floor, 10th percentile per 100 A as the monitor, against
    the ETC at the night's and the default temperature; within 30 percent
    enters the exit code). J and H defaults unchanged.
  - `measure_sky_excess.py --thermal-eps {night,era}` (default `night`):
    the subtracted D60 term uses the night's fitted eps_eff from the
    merged monitor (else the era value), recorded per night in the meta.
  - `sky/mosfire_sky_excess_K.ecsv` (new, `mosfire-2026.10-dev`): 1.11
    Gemini units band median, about zero above 2.28 um; `compute` for K
    uses it and no longer warns. `reference_K.json` regenerated (see
    Regression fixtures).
  - K validation (J1342+0928, 46 x 179 s, 0.7"): ETC/measured 1.049 over
    the band, 1.048 between the OH lines, thermal floor 1.089 (PASS 20,
    10 and 30 percent); 1.160 / 1.201 / 1.141 before the excess curve.
  - `scripts/mosfire/check_coadd_noise.py` (new): quoted errors against
    pixel scatter. The frames-in-quadrature S/N is biased high by about
    sqrt(1 + 1/SNR_frame^2) for faint frames; the criterion uses the
    coadd.
- **K product and thermal defaults (S25c, after the sweep; no new image needed):**
  - K era curves: `mosfire_thru_K_2012-2016.ecsv` and
    `mosfire_thru_K_2017-2025.ecsv` (`mosfire-2026.10-dev`), replacing the
    provisional K curve in `compute`.
  - Trend figure: `mosfire_throughput_trend_K.png`.
  - Tests: Y is now the only band on placeholder throughput.
  - `THERMAL`:
    - per-era `eps_eff`: 0.240 (2012-2016), 0.212 (2017-2025, and the
      fallback);
    - `T_amb` 274.57 K (1.42 C, the median TUBETEMP of the K sample);
    - TUBETEMP range -5.5 to +4.9 C;
    - no longer provisional, so no PROVISIONAL thermal warning in K.
  - The schema and the API note state the spread, including the 14
    percent night-to-night scatter at fixed TUBETEMP.
  - `scripts/mosfire/thermal_defaults.py` (new): per-era eps_eff, the
    TUBETEMP statistics and the correlation, from `calib_monitor.ecsv`.
    Output: `thermal_defaults_K.json` and `mosfire_thermal_eps_K.png`.
  - `scripts/mosfire/retsys_thermal_rows.py` (new): the pods'
    `sky_continuum_above` rows re-expressed with the era T_sys (K-6).
  - `fit_thermal_continuum.py --monitor`: the summary print no longer
    crashes on a night without a value.
  - `measure_sky_excess.py`: `--subtract-thermal` (default on for K)
    puts the D60 term in the model, and writes the meta
    `thermal_subtracted`.
  - `compare_xtcalc.py`: explicit D61-excess and D60-thermal steps in the
    attribution, plus the K tables.
  - Fixtures: `reference_K.json` added; the others regenerated for the
    new thermal constants (see Regression fixtures).
  - Merges: `standards.ecsv` 109 rows (sweep 1: 20191230, 20220313).
    `calib_monitor.ecsv`: K continuum and thermal rows refitted;
    2019-10-13 added.
- **0.2.13 (K batch 1, S25c):** PypeIt pin moved to `etc-fixes` `486a92e`
  (`KeckMOSFIRESpectrograph.long2pos_line_dispersion`: the long2pos_specphot
  wavelength transfer no longer gets a zero dispersion, and an infinite RMS,
  when both 0.7" neighbors identify the same lines; 2022-03-13 K).
  `scripts/mosfire/batch_summary.py` (new); `specphot_frame_census.py`
  handles a night without a bar table; `nautilus/manifests/sweep1_K.csv`.
- **K pilot (S25b part 2, K prompt 2), for image 0.2.12:**
  - `reduce_standard.specphot_select`: the long2pos_specphot reference FWHM
    is the S/N-weighted median of the plausible objects (was the plain
    median, which faint broad residuals pulled to 2x the star's FWHM on
    2017-06-15 K: `no trace`). `replay_specphot_selection.py` replays both
    rules on every stored manifest (53; 2 change).
  - `monitor.thermal_fit`: a night whose continuum frames are all in
    twilight gets a value-less `thermal_eps_eff` night row flagged
    `twilight` (was no row).
  - K monitor lines frozen: 20412.305 and 21956.035 A
    (`monitor/monitor_lines_K.ecsv`).
  - `standards.ecsv` +5 K rows (2012-11-28 reference and the four pilot
    nights); `calib_monitor.ecsv` +1105 K rows.
  - `scripts/mosfire/specphot_frame_census.py` (new): where the star is,
    and how bright, in each long2pos_specphot standard frame.
- **H-band report (H prompt 9):** `reports/Keck_MOSFIRE_H_report_20261207.md`,
  its own docs page `docs/results_H.md` beside the J report; figures and
  tables from `scripts/mosfire/make_report_H.py` (the J report's scripts are
  unchanged). The H validation was rerun on 0.2.11 (0.814 / 0.913; the
  2026-11-03 record kept as `validation_S24b_2026-11-03/`).
- **K sensfunc parameters and the K pilot preparation (S25b; "Other bands"
  part K prompt 2; D51-D53, D60), version 0.2.11:**
  - `keck_etcs/data/pypeit_par/keck_mosfire_K.sens`: polyorder 4,
    tell_npca 3 (the D53 test on HIP 17971 2012-11-28 and HD 79108
    2024-12-24; tables in the header), `hydrogen_mask_wid = 30.0` for Br
    gamma (Q&A K-7: inert up to pin `54e68d7`, where PypeIt's IR fit masked
    +-10 A; in effect from image 0.2.11).
  - **PypeIt pin moved to `etc-fixes` `5cb039c`** (K-7): `IRSensFunc` passes
    `hydrogen_mask_wid` to `telluric.sensfunc_telluric` (test
    `test_sensfunc_ir_hydrogen.py`). Only K sets the width; H, J and Y keep
    the default 10 A and are unchanged.
  - `make_night_manifest.py`: a named batch with `--band` keeps the pilot's
    row for a night the pilot covers (one star per prefix);
    `nights_batch1_K.csv` (55 nights) and `nights_validation_K.csv` (2
    nights). `scripts/etc_page_check.py` case 4 (H in the browser).
  - `scripts/mosfire/reduce_standard.py`: KOA `standard` frames more than
    60" from the night manifest's standard are left out
    (`other_star_frames`; the shared `raw/` of 2024-12-24 held HD 21875's K
    frames beside HD 79108's). `download_mosfire_night.py --standard`
    picks a positional night's row.
  - `keck_etcs/calib/monitor.py`: `binned_floor_sigma` (per-bin floor noise
    in the `sky_continuum_above` cards) and `THERMAL_MIN_SNR` = 3:
    `thermal_fit` leaves out frames whose thermal term at the defaults is
    below 3x the noise; a night of such frames gets a value-less night row
    flagged `noise_limited`.
  - `brackett_mask_check.py --band K --force-ir-width`; new
    `scripts/mosfire/thermal_floor_noise.py`,
    `scripts/mosfire/list_thermal_monitor.py`,
    `nautilus/run_local_image.sh` (a command in the image at the pin with
    the working tree's code) and `nautilus/run_night_local.sh` (one manifest
    row's pod steps locally).
  - `nautilus/manifests/nights_pilot_K.csv` (4 nights); the night and KOA
    download Jobs at 4 completions.
- **The K thermal background (S25a; "Other bands" part K prompt 1; D60):**
  - `keck_etcs/core/sky.py`: `planck_photons`, `thermal_background`
    (`eps_eff * P_ph(lam, T)` in Gemini units; the 2012 K excess to 5
    percent); `sky_background(..., thermal=)` adds it outside the
    `sky_scale` bracket.
  - `keck_etcs/instruments/mosfire.py`: `THERMAL` (`eps_eff` 0.15,
    `T_amb_K` 275.15, `eps_eff_by_era` empty, provisional; the
    `ambient_temp_C` range -3.4..4.9 C) and `TUBETEMP_C`;
    `Instrument.thermal_params(era)`; monitor config
    `sky_continuum_windows` (K: 23000-24000 A).
  - Schema: input `ambient_temp_C` (-10..20 C or null, every band), output
    `thermal_e` (electrons, part of `sky_e`). `compute` removes the default
    term from an excess curve not flagged `thermal_subtracted` (H) before
    adding the requested one, so H is unchanged at the default T; warnings
    for a provisional term where it is appreciable, an `ambient_temp_C` with
    no appreciable effect, or one outside the `TUBETEMP` range.
  - `keck_etcs/calib/monitor.py`: column `tube_temp_C` on every on-sky row
    (header `TUBETEMP`); K metrics `sky_continuum`, `sky_continuum_above`
    (`sky_continuum`, the D61 raw-frame floor per 100 A over 2.30-2.40 um);
    `thermal_eps_eff` (per frame and night) and `thermal_fit_resid`
    (`thermal_fit`, T held at the night's median `TUBETEMP`).
  - `scripts/mosfire/fit_thermal_continuum.py --monitor` (the per-night fit
    from the monitor and harvest, written into the monitor file);
    `check_thermal_reference.py`, `thermal_fixture_impact.py` (new).
  - Regression fixtures regenerated (see below); WMKO note lists the two
    fields.

- **H batch 1 and its sweep fixes (S24b; "Other bands" part H prompt 6,
  batch 1):**
  - `nautilus/manifests/nights_batch1_H.csv` (`make_night_manifest.py
    batch1_H --band H --usable-wide`): the 35 reducible public wide-slit H
    nights of usable class (Feige 110 and 34 A0V nights, all
    `long2pos_specphot` with lamp arcs; the four pilot nights skip as done).
    Ran in image 0.2.8: 12 new nights `success`, gates PASS (median
    throughput 0.30-0.36 through the 4" bars), 19 failed.
  - `scripts/mosfire/reduce_standard.py`: `other_mask_calibs` drops
    another CSU mask's flats, or arcs, only when the standard's mask has
    its own (18 nights `no calibs`: every flat and Ne/Ar arc through the
    plain `long2pos` mask, whose bars have the specphot mask's centres and
    0.7" widths); `bar_slit_edits` carves one slit per CSU bar from the
    edge trace with the mask geometry (`rm_slits`/`add_slits`): merged
    bars split, open CSU beyond the bars dropped (the plain-`long2pos`
    flats illuminate every bar), spurious slits removed, untraced bars
    left alone. 2014-11-23 and 2016-01-08 re-run locally: `success`, gates
    PASS, 0.33.
  - PypeIt `etc-fixes` `b8a6a19`: `arc.fit_arcspec` skips a fit window
    under three pixels and catches `TypeError`/`ValueError` (2016-01-08: a
    spurious slit's arc FWHM measured 0.3 px and `curve_fit` on one pixel
    crashed `run_pypeit`); `test_fit_arcspec_tiny_fwhm`. Image 0.2.9 is
    built on this pin for the sweep (`sweep_batch1_H.csv`, 19 nights).
  - Sweep 1 (image 0.2.9, 19 nights, 79 min): 16 `success` merged (gates
    PASS; H rows 33, 24 usable wide-slit over 2 eras, era medians 0.326 and
    0.329), 3 failed: 2016-01-08 and 2016-01-06 `reduce failed` (below),
    2016-05-30 `gate failed` (throughput 0.04, clouds). 2016-01-07 (0.245,
    weather) and 2016-05-01 (V* V836 Cyg, variable, 0.248) are 3-MAD
    outliers of era 1, 2017-11-05 (HD74721, 0.289) of era 2. Image 0.2.10
    (pin `54e68d7`, digest `672a59c4...`) is pushed for sweep 2 (`sweep2_H.csv`: 2016-01-08).
  - Sweep 1 fixes: `scripts/mosfire/reduce_standard.py`
    `slitedges_block` leaves an empty `rm_slits`/`add_slits` key out of the
    `[[slitedges]]` block (an empty `add_slits =` line is parsed by PypeIt
    as one empty item and `int('')` crashed `run_pypeit`; 2016-01-08: the
    spurious slit removed, nothing to add). PypeIt `etc-fixes`
    `read_slit_list` (`keck_mosfire.py`, used by `long2pos_bar_widths` and
    `get_slitmask`) reads the `*_Slit_List` ASCII tables tolerantly: in
    every frame of 2016-01-06 the table bytes sit one 80-byte card into the
    data block, so the parsed bar numbers were blank or `0`; the rows are
    re-read from the raw block at the shift where the most rows parse
    (`test_read_slit_list_shifted`). `scripts/mosfire/dump_csu_bars.py`
    prints the lists and, with `--raw`, the raw bytes. 2016-01-06 itself has
    no standard: its six "standard" frames are `MIRA PMFM 350` defocused
    mirror-alignment exposures (`no trace`).
  - `scripts/nautilus/backup_products.py` backs up the band directories
    too (`mosfire/<night>/<band>/`, D55): before S24b its filters only
    knew the night level, so no H product had reached the backup; adds
    `pod.log`, `gates.json`, `pypeit_pin_check.json` to the set;
    `--prefix mosfire/<night>/H`; `--release` uses the rows' `s3_prefix`
    (band kept). `test_backup_products.py`.
  - `keck_etcs.calib.harvest.curve_name`: a multi-band product's curve
    file is `<standard>_<night>_<band>.ecsv` (D55). The J and H rows of
    one night shared `<standard>_<night>.ecsv`, and the H merges of S24a
    and this batch had overwritten three committed J curves (Feige 110
    2014-06-01, HD 133772 2017-06-15 in the repository; *55 Dra 2014-10-05
    and HD 74721 2016-04-17 in the work tree); restored from the J
    harvests, the five pilot H curves renamed with `_H`, stale unreferenced
    curves removed by `harvest_sens.py --merge`, which also keeps the table
    row when the same harvest is merged again and fills missing band
    metrics from the curve (`heal_band_metrics`; rows harvested before
    S23a). The 20170615 J monitor rows (51), dropped by the night-keyed
    monitor merge before S24a, restored.
  - H product (S24b, after sweep 1): `combine_throughput.py --group H --dev`
    writes `mosfire_thru_H_2012-2016.ecsv` (8 standards, 3 `excluded_3mad`:
    HIP 17971 2012-11-28 on the 0.7" slit, HD 111744 2016-01-07, V* V836
    Cyg 2016-05-01) and `mosfire_thru_H_2017-2025.ecsv` (13 standards, 1
    excluded: HD 74721 2017-11-05), band medians 0.326 and 0.329 over
    14900-17800 A, stamped `mosfire-2026.10-dev` until the Y/H/K release;
    no H standard after 2025-04 yet, so that era falls back to 2017-2025
    with a warning. `--group` builds one group without rewriting the
    released J files; `--dev` is the `<tag>-dev` convention of
    `check_docs.py`. `compute` for H now runs on measured throughput
    (`test_h_throughput_from_its_era_curves`); Y and K stay provisional.
  - `plot_throughput_trend.py --group H`: the trend of one band group
    (per-band common window, markers per band, `mosfire_throughput_trend_H.png`);
    the J output is unchanged (before, the H rows leaked into the J
    statistics). H after the sweep-2 merge: era medians 0.334 and 0.329,
    MAD 1.6 and 1.9 percent, slopes -0.3 +- 1.7 and -0.0 +- 0.3 percent per
    year (7 and 10 standards); residuals against PWV 1.5 sigma, airmass
    0.5 sigma.
  - `saturation.frac_pix_nonlinear_1pct` (D62): the fraction of spectral
    pixels whose brightest spatial pixel exceeds 26k ADU in one frame, in
    `snr.saturation_peak`, the output schema, the field reference and the
    WMKO note; the regression fixtures regenerated for the new key (J, J2
    and line numbers unchanged) and `reference_H.json` added
    (`examples/H_point.json`).
  - Sky continuum excess (D61): `Instrument.sky_excess(band)` reads
    `sky/mosfire_sky_excess_<band>.ecsv` when it exists;
    `sky.sky_background(..., excess=)` adds it inside the `sky_scale`
    bracket; `compute` warns for H and K (`Band.sky_excess_warn`) while the
    band has no curve. `scripts/mosfire/measure_sky_excess.py --band`
    measures the curve from our frames: raw-frame sky per slit (the 0.7"
    bars of a long2pos mask, or the one long slit), the frame's CDS
    pedestal from the raw reference pixels (the closed bars beside a slit
    carry about 2 e-/s of light and are not the pedestal; kept as
    `closed_bar_e_per_s`), 10th-percentile floors per 100 A of the
    exposure-weighted stack against the stacked Gemini model, Moon altitude,
    illumination and separation per frame (`--moon-cut` is the Y rule);
    frames shorter than `--min-texp` (60 s) are skipped (percentile noise
    bias; the long2pos bars beside a bright A0V read +4 units of scattered
    starlight in 7-25 s frames). **H curve shipped**
    (`sky/mosfire_sky_excess_H.ecsv`, `mosfire-2026.10-dev`): 1.00 +- 0.01
    Gemini units over 14660-17970 A (measured floor 1.51, Gemini 0.46) from
    the 8 x 179 s long-slit frames of 2022-01-11; a 13 ADU pedestal offset
    would lower it by 0.2 (meta). `compute` for H adds it; the D61 warning
    is gone for H.
  - `compare_xtcalc.py --band H`: the XTcalc comparison per band
    (`xtcalc_comparison_H.ecsv`); XTcalc's extrapolated transmission is
    clipped at zero (negative beyond the H file's edges; the J tables
    regenerated: XTcalc side identical, keck-etcs S/N 0.5-1.8 % above the
    2026-10-05 tables from the rebuilt J product). H, flat f_nu,
    4 x 120 s MCDS-16: ours/XTcalc 0.70 (0.7" slit) and 0.81-0.86 (1.0"),
    the largest steps the sky (XTcalc's 2012 MOSFIRE sky is brighter than
    Gemini: x1.6-1.8 at H = 20-23) and the slit and aperture loss (x0.56-0.69).
  - `validate_j0841.py --band --date --target --standard --frames`: the
    6.1 method on any band's validation night (`config`: the science
    frames from the run manifest, the night's sensfunc, the band window
    as the criterion range, slit width and reads from the headers; outputs
    `validation_<target>_*`); the S11 case is the default and unchanged.
    `make_night_manifest.py validation --band H` writes
    `nights_validation_H.csv` (2022-01-11, GD153 1", J1532+2237, `spec2d
    = 1`) for the download and night Jobs (nautilus README section 7).
  - **H validation night done** (design 9.7, 9.8 item 3): J1532+2237,
    2022-01-11, 8 x 179 s ABBA MCDS-16 through the 1" long slit, seeing
    0.93", intrinsic H 18.22 AB. ETC/measured S/N per pixel 0.81 over
    14660-17970 A and 0.91 between the OH lines (PASS 20 and 10 percent);
    signal 1.02. The night's OH lines are at 0.29 of the Gemini mean
    (pre-dawn frames) and the inter-line sky at 0.81; with that sky scale
    the ratios are 0.88 and 0.97. The standard GD153 sat off the centre of
    the 1" slit (every frame: telluric shift -2 pixels, end-to-end
    throughput 0.17 against the era's 0.33, model and CALSPEC agree to
    0.3 percent), so `validate_j0841.py --sens-scale era` raises the
    night's sensfunc to the era curve (factor 1.90, rms 4 percent over the
    window; `scaled_sens`), and `--science-dir H_local_sci` takes the
    quasar spec1d from a local re-extraction with PypeIt's default
    `snr_thresh` (the pod's 80 found no object in the 179 s frames).
  - Pipeline changes from that night: `combine_era` skips rows flagged
    `narrow` (a narrow-slit standard measures slit loss; a stale
    `excluded_3mad` on such a row is dropped by `combine_throughput.py`);
    `plot_throughput_trend.py` skips them too; `gates.py` makes
    `thru_median` advisory for a narrow-slit standard; `reduce_standard.py
    --findobj-snr` and the night Job passes `--findobj-snr 10` for a
    `spec2d = 1` row; `harvest_sens.py --merge` of 2016-01-08 (sweep 2,
    HD111744 4" bar) and 2022-01-11 (GD153, flagged `pwv_weak,narrow`).
  - The 3-MAD rule (D22) is one fresh pass per combine (Q&A H-5,
    2026-11-04): `combine_era` lets a row flagged `excluded_3mad` by an
    earlier run take part again (`takes_part`) and `combine_throughput.py`
    recomputes the flag for the groups it builds (cleared where the row
    passes now; the other groups' rows keep theirs). The sticky flag of
    S23b ratcheted: an excluded row left the next run's statistics, the
    survivors' MAD shrank and each rerun clipped more, 8 of the 25
    wide-slit H rows after two reruns (MAD 1.6-1.9 percent) against 3 in
    one pass (HD 111744 2016-01-07 at 0.245, V* V836 Cyg 2016-05-01 at
    0.248, HD 74721 2017-11-05 at 0.289, all 12-25 percent low; MAD 3.1-3.8
    percent). `scripts/mosfire/scan_clip_rule.py` compares the variants (3
    MAD once or iterated, 5 MAD, a percent floor, low side only) from
    `thru_median_common` alone. H era files rebuilt: 9 and 13 standards
    (were 7 and 10), band medians 0.334 and 0.329 unchanged, 2017-2025
    curve +0.14 percent; `reference_H.json` regenerated; `meta` gains
    `band_median_clip_ref` (the pre-clip median) beside `band_median_era`
    (now the median of the standards used). The J files, built under the
    sticky rule, are left as released until the next J release.
  - `nautilus/night_failures.py --manifest --retry-data`, rows keyed by
    (night, band); `nautilus/status_table.py` `band` column;
    `check_standards_table.py` keyed by (night, band), bands not yet
    harvested (K reference) listed instead of failing, a locally harvested
    row's empty `job_name` accepted.
  - `standards.ecsv`: 37 rows (17 H: 11 usable wide-slit A0V/WD over the
    two eras); `calib_monitor.ecsv` 5916 rows. Tests 138 passed (the bar
    matcher test skips while the installed PypeIt is not on `etc-fixes`).
- **H sensfunc parameters, the A0V model in H, the H pilot (S24a; D51,
  D53; "Other bands" part H prompt 5):**
  - `scripts/mosfire/sensfunc_perturbation_test.py --polyorders 4 5 6 8
    --tell-npca 2 3 4 5 --band H --jobs N`: the D53 parameter test (the
    1e-5 perturbation stability, the rms difference to the next value up
    over the band's common window and within 100 A of its edges; the
    lowest value passing 1, 1 and 2 percent is chosen; tables and JSON).
    **H: polyorder 4, tell_npca 2** (`keck_mosfire_H.sens`, tables in its
    header; design 9.3) on `longslit_3x0.7_H` (HIP 17971, 0.7") and the
    brightest 2017-2025 `long2pos_specphot` A0V night, HD 79108
    2024-12-24 (downloaded and reduced locally at the pin; gates PASS,
    median throughput 0.32 through the 4" bar).
  - `scripts/mosfire/build_sensfunc.py`, for Y, H and K (J keeps PypeIt's
    defaults so the released J products stay reproducible): the
    **filter-edge mask** (spec1d copies with `OPT_MASK`/`BOX_MASK` false
    where the band's filter transmission is below half its peak, before
    the per-frame fits and the coadd) and the **telluric resolution
    guess** (`[[IR]] resln_guess` from the band's LSF rule at the smaller
    of the slit width and the star's spatial FWHM). Both came out of the
    test: a star in an off-centre 4" bar sees 300 A beyond the filter's
    half-maximum, where the steep zero point pulls a low-order polynomial
    off by 10-30 percent inside the window, and PypeIt's sampling-based
    resolution guess (R about 3300, bounded to 0.6-1.4x) pins a 4"-bar fit
    at its lower bound. `sens/<NAME>_<DATE>_sens_setup.json` records both.
  - The A0V model takes the band's own 2MASS magnitude (D51): the night
    manifests carry `hmag_2mass` and `kmag_2mass` beside `jmag_2mass`
    (`make_night_manifest.py`, `status_row.py`, `night_failures.py`), the
    pod exports them, `reduce_standard.py --mag` and `build_sensfunc.py
    --mag` default to the band's column (`standards.mag_column`), `--jmag`
    stays the J cross-check; `run_manifest.json` `standard` gains
    `mag_2mass` and `mag_band_2mass`.
  - `make_night_manifest.py pilot --band H` writes
    `nautilus/manifests/nights_pilot_H.csv` (H-2: the H white dwarf
    Feige 110 2014-06-01, the brightest 2017-2025 A0V HD 79108 2024-12-24,
    HD 159008 2015-09-17, HD 133772 2017-06-15); `night_job.yaml`
    `completions: 4`. `check_std_peaks.py --band`; `check_pypeit_pin.py
    --image` takes a bare tag.
  - **The H pilot's fixes** (after the 0.2.7 run; the H white dwarf night
    2014-06-01 failed `no trace`, 2015-09-17 `sens failed`):
    - PypeIt (`etc-fixes`, pin to move with image 0.2.8):
      `KeckMOSFIRESpectrograph.long2pos_match_bars`/`long2pos_bar_slits`
      match the seven long2pos bars to the traced slits by position (bar
      23 at `CRPIX2`, one CSU pitch of 44 pixels per bar; unit test on the
      three observed layouts); `transfer_wavecal` uses it instead of
      requiring one slit per bar, so an untraced bar (2014-06-01 H: bar
      26, and the posC 4" bar whose own fit had failed) or a spurious slit
      (2015-09-17 H: 847 pixels above the mask) no longer leaves every 4"
      bar with its own poor fit; a bar keeps its own fit when the
      transferred one is worse.
    - `reduce_standard.py`: `specphot_wide_slits` uses the same matcher
      (`bars_without_slit` recorded; the arc-FWHM rule stays the fallback);
      on a long2pos_specphot night, calibration frames of another CSU mask
      are left out (2015-09-17: two of the four Ne/Ar arcs were taken
      through the plain `long2pos` mask, whose bars 21 and 25 are 0.7"
      wide, so the combined arc mixed narrow and wide lines in two 4" bars).
      `build_sensfunc.slit_width_of` survives a bar without a slit.
    - `select_monitor_lines.py --band`: per-band products (D55), the band's
      dispersion for the isolation window, rule 1 over the nights with OH
      arcs only (a Ne/Ar lamp night identifies no OH line), rule 3 from the
      narrowest slit of the first night.
  - **H pilot results** (2026-10-31; `nautilus/README.md` section 11):
    2024-12-24 HD 79108 and 2017-06-15 HD 133772 passed in the 0.2.7 pods
    (median H throughput 0.318 and 0.323 through 4" bars); 2014-06-01
    Feige 110 (4 wide-bar frames, 0.322) and 2015-09-17 HD 159008 (3
    frames, 0.305) passed in the 0.2.8 pods with the fixes above. The A0V zero points at 16500 A are within 0.05 mag of the white
    dwarf's (D2: HD 159008 -0.052, HD 133772 +0.001, HD 79108 -0.012 mag).
    `standards.ecsv` gains the five H rows (the 2012-11-28 reference
    HIP 17971 at 0.7", 0.238, included); `calib_monitor.ecsv` their monitor
    rows, now replaced per night *and band* by the merge (a J and an H
    reduction of 2014-06-01 coexist).
  - **H monitor lines frozen** (D45; `monitor_lines_H.ecsv`, four OH lines
    15240.8, 15654.8, 16234.9, 16903.5 A, `MONITOR` of
    `keck_etcs/instruments/mosfire.py`): rule 1 on the one night with OH
    arcs (the long2pos_specphot pilot nights are Ne/Ar-calibrated), rule 3
    from the reference's 0.7" slit. `monitor.line_fluxes` measures a
    long2pos frame's OH lines in its 0.7" bars (`bar_widths` from the run
    manifest; it failed on the slit width of such a frame before).
  - **Image 0.2.7**
    (`sha256:46e80edaf6eef0469530dae0d57fd756a8d6de64d221bbf873e2e07a16509dc2`,
    keck-etcs `c5c8e53`, PypeIt pin unchanged at `b0447b7`) ran the pilot;
    the 2012-11-28 H and K references were rebuilt with the final settings
    and re-staged, so a 0.2.6 pod would fail `zp_agree`. The tag was
    re-pushed on 2026-10-31 at keck-etcs `bf0b499` with the same pin
    (`sha256:e6c69cb7ffd438aebffcd95069542a80c921075d63181cff438b538dbdb76a79`),
    without the PypeIt bar matcher. **Image 0.2.8**
    (`sha256:780dbaf68d96c8b650599a00932750abb26511fdf9031c1d2b1a6fbcefdd51ef`,
    keck-etcs `78e2058`, PypeIt pin `5e92ff9`, the matcher commit on
    `etc-fixes`) is the one to rerun the two nights with.

- **Reference reductions, footprints, multi-band layout and gates (S23d;
  D52, D55, D56, D59, D60; "Other bands" part H prompt 4):**
  - the dev-suite reference nights `longslit_3x0.7_H`, `longslit_3x0.7_K`,
    `K_long` and `long2pos1_H` reduced with `reduce_standard.py` inside the
    0.2.5 image (PypeIt at the pin; the `pypeit14b` checkout is on another
    branch), with the current repository mounted. The **H and K
    footprints** are measured and frozen (`H_FOOTPRINT_A` 14650.5-17970.7 A,
    1.6284 A/pix; `K_FOOTPRINT_A` 19535.9-23991.1 A, 2.1850 A/pix; the
    K_long night gives 19529.7-23957.1 A), the LSF rows for H and K at 0.7"
    (2.560 and 2.613 pix, against the J rule's 2.627) and K at 1.5" (5.370
    against 5.249) are in `lsf_measurements.ecsv` (columns `ref_wave_A`,
    `fwhm_A_ref`, `R_ref` replace the J-specific `fwhm_A_1250`, `R_1250`),
    and the first K thermal-continuum fits exist (`scripts/mosfire/fit_thermal_continuum.py`:
    `eps_eff` 0.47 on 2012-11-28 at 1.6 C and 0.23 on 2019-10-13 at 4.8 C
    against the provisional XTcalc throughput, with a spectral shape
    flatter than a 275 K grey body; D60 to be revisited in part K).
  - **PypeIt defect at the pin** (`nautilus/patches/pypeit_mosfire_slitrange_spec1d.patch`):
    `pypeit_sensfunc` crashes on a spec1d of a short long slit
    (`LONGSLIT-3x0.7`) because `config_specific_par` splits a `slitrange`
    that the spec1d header cannot yield; the patch reads the header's
    `SLITRANGE` card. Committed on `etc-fixes` as `b0447b7` (on top of the
    S17 read-noise fix `38bb1b7`) and pinned by **image 0.2.6**
    (`sha256:c9e01c3415afe8d5b5739e022c90600ebc7aa809275a9d89a4120dca49cc3f92`,
    keck-etcs `d34a000`); the reference reductions and sensfuncs above
    were rerun in it, so the staged H and K references carry the new pin.
    The 0.2.6 image is the first with the CDS read noise of 21 e- (S17).
  - **D52 check:** PypeIt's IR algorithm does not use `hydrogen_mask_wid`
    (only UVIS does), and the Vega model leaves no Brackett residual on
    HIP 17971 in H (`scripts/mosfire/brackett_mask_check.py`: data-minus-fit
    rms 0.019 mag at Br10-18 against 0.018 in the continuum), so the H and
    K `.sens` files (`keck_mosfire_{H,K}.sens`, provisional: polyorder 5,
    `tell_npca` 3) carry no mask line.
  - **Layout (D55):** `keck_etcs.paths.night_dir`/`s3_prefix` take `band`;
    Y, H and K products live under `mosfire/<night>/<band>/`, the raw
    frames are shared, J is unchanged. `reduce_standard.py` (also:
    standards as their own OH arcs when no other on-sky frame exists;
    lamp-calibrated `long2pos`; PypeIt's object-finding defaults on
    `long2pos`; `pypeit_setup` run in `redux/`), `build_sensfunc.py`
    (per-band `.sens`), `gates.py` (windows and throughput range from
    `mosfire.gate_windows`), `harvest_sens.py`, `measure_lsf.py`,
    `stage_reference.py`, `verify_nights.py`, `status_table.py` and the
    status rows take `--band`/`$BAND`. Manifests gain a `band` column, one
    row per (night, band) (`make_night_manifest.py`; `nights_dryrun_HK.csv`
    for the 2012-11-28 H and K dry runs); `download_mosfire_night.py`
    merges a night's bands into one `raw/manifest.ecsv` (`--bands`);
    `validate_job.yaml` gates each row against its own reference
    (`GATES_REFERENCE=auto`). New `scripts/mosfire/measure_footprint.py`.

- **KOA census per band (S23c; D50; "Other bands" part H prompt 3):**
  `scripts/koa/search_mosfire_standards.py --filters` (band groups `Y`,
  `J` = J/J2/J3, `H`, `K`, or KOA filter names; default `J` reproduces the
  S14 census from its cache) queries KOA once per group, records 2MASS H
  and Ks beside J for every A0V star (`hmag_2mass`, `kmag_2mass`; D51),
  and writes all bands into the one table
  `keck_etcs/data/mosfire/koa_standards_candidates.ecsv` (a `filter`
  column; instrument-neutral columns and `meta`, H-1). The report adds a
  per-band block (candidate nights, usable wide-slit nights, WD / archive
  / A0V, era coverage, nights holding both a white dwarf and an A0V star
  for D52) and recomputes the design 9.2 TAP counts from the cached
  frames. `scripts/koa/find_validation_targets.py` reads every cached
  band, reports per band whether the Hennawi/Yang/Wang nights carry a
  same-night wide-slit standard, names the design 9.7 dev-suite fallbacks,
  and keeps `nights_validation.csv` to the J group until the multi-band
  manifests of S23d. The J rows of the census are unchanged.
  `check_docs.py` lists products rebuilt after a release (`<tag>-dev`)
  instead of failing on them.

- **Band-neutral refactor, part 2 (S23b; D49; "Other bands" part H
  prompt 2):** throughput products are named per band group,
  `mosfire_thru_<group>_<era>.ecsv` (`Instrument.throughput_pattern` must
  carry `{group}`; the S23a `legacy_throughput_group` stop-gap is gone),
  and one tag covers all groups (`mosfire-YYYY.MM`). New scripts:
  `scripts/mosfire/migrate_standards_table.py` (one-off: the J table's
  `zp_1200/1250/1300`, `thru_median_1117_*` columns recomputed from the
  committed curves as `zp_lo/mid/hi`, `thru_median_common`),
  `scripts/mosfire/stamp_release.py` (stamps a release tag into every
  non-provisional `index.yaml` entry) and `scripts/compare_release_outputs.py`
  (`compute()` on every example and fixture in this tree and in an old
  release tree, a table of the maximum relative difference per output
  field). `combine_throughput.py` writes one file per group and era with
  `bands` in the file `meta` and the `index.yaml` entry;
  `combine.combine_era` reports rows an earlier run flagged
  `excluded_3mad` as excluded again (a rerun reproduces the `meta`).
  `verify_release.py` checks every group (names, `bands`, `compute` per
  band, XTcalc per group, `zp_mid` against airmass); `verify_harvest.py`
  accepts the pin of any image in the operator guide, compares the curve
  `meta.row` without the combine-time flag, and re-harvests with the
  night's filter; `check_docs.py` accepts both tag forms and checks the
  per-group names. The trend and report scripts read `zp_mid`. The build
  scripts' development tag is `mosfire-2026.10-dev`.

- **Band-neutral refactor, part 1 (S23a; design 9, D49-D59; "Other bands"
  part H prompt 1):** the ETC and the calibration code no longer hard-code
  J. `Band` gains `group`, `order`, `zp_nodes_A`, `common_window_A`,
  `pwv_window_A`, `pwv_weak`, `edge_trim_frac`, `a0v_min_wave_A`, `lsf`
  and `footprint_provisional`; the MOSFIRE module defines **Y, H and K**
  (Y footprint measured on the dev suite's `Y_long`; H and K nominal and
  flagged provisional); `band` accepts `Y`, `J`, `J2`, `H`, `K`. A band
  group without a reduced standard runs on a **provisional placeholder**
  curve (`mosfire_thru_<group>_provisional.ecsv`, XTcalc 2012 efficiency
  with the filter divided out, `calib_version = provisional-xtcalc-2012`,
  `scripts/mosfire/build_provisional_throughput.py`) and every provisional
  item (footprint, LSF rule, throughput) is a `PROVISIONAL` warning.
  Harvest rows carry `zp_lo`, `zp_mid`, `zp_hi`, `thru_median_common`,
  `zp_nodes_A`, `common_window_A` instead of `zp_1200/1250/1300` and
  `thru_median_1117_1260/1250` (the committed J table is regenerated under
  the new names at the next release, S23b); `combine_era` and `trend` read
  the common window, edge trim and A0V cut per band from the instrument
  module (J values unchanged); `standards.a0v_model(band, mag)` scales the
  Vega model to the band's own 2MASS magnitude (J, H, Ks; D51) and records
  the J/band offset; `lsf_fwhm_pix(slit, band)` prefers measured rows of the
  band's group. J outputs are unchanged (regression fixtures identical).
  New examples `Y_point`, `H_point`, `K_point`.

- **Packaging (S18):**
  - `install_requires` is now what `keck_etcs.core` and `keck_etcs.etc`
    import: numpy, scipy, astropy, jsonschema and pyyaml;
  - PypeIt, matplotlib, IPython and boto3 move to the `calib` extra, and
    pytest to `test`;
  - `package_data` now also ships the per-standard curves
    (`keck_etcs/data/mosfire/throughput/standards/`), so a wheel holds all
    40 files of `keck_etcs/data/`.
- **PypeIt (S17):** `KeckMOSFIRESpectrograph.get_detector_par` takes
  `ronoise` from `SAMPMODE`/`NUMREADS` (Keck table; CDS 21 e-, was 5.8 for
  every frame).
  - Committed on `etc-fixes` as `38bb1b747d55a5b9205cbeb62734b0e870223990`;
    the patch is `nautilus/patches/pypeit_mosfire_ronoise.patch`.
  - Pinned by image 0.2.6 (S23d; pin `b0447b7` includes it). No released
    product uses it yet.
  - A CDS lamp-off flat pair gives 21.4 e- (`measure_read_noise.py`).
- **Docs (S18):**
  - `README.md` usage;
  - `nautilus/README.md` as the operator guide;
  - `docs/wmko_api_note.md`;
  - the design document "as built" (v0.5);
  - `scripts/check_docs.py`, which checks that the docs agree.
- **Continuous integration (PR #2):** `.github/workflows/ci.yml` with
  three jobs: the ETC without PypeIt on Python 3.11-3.14 (tests, the CLI
  on `examples/`, `scripts/check_docs.py`); the calibration pipeline with
  PypeIt installed at `nautilus/pypeit_pin.txt`; and the Sphinx build with
  warnings as errors plus `scripts/check_docs_build.py`.
  `keck_etcs/tests/test_standards.py` now skips without PypeIt instead of
  failing.
- **Developer docs (PR #2):** `docs/developer/calculations.md` (the
  calibration and ETC chains, equation by equation, with the PypeIt code
  each step uses) and `docs/developer/testing.md` (the suite and CI).

## Calibration releases

### mosfire-2026.10 (2026-10-27, plan S23b; J-only: the mosfire-J-2026.10 products under the per-group names and columns)

**No number changed.** Design D49 (Q50, Q68) organises the throughput
products by band group (grating order) and uses one calibration tag per
release for all groups. This release carries the J products of
`mosfire-J-2026.10`, from the same 20 standards with the same exclusions,
under the new names and columns, before any Y, H or K product exists, so
the rename is not held under the H and K timeline. The Y, H and K
placeholders (`mosfire_thru_{Y,H,K}_provisional.ecsv`, `calib_version =
provisional-xtcalc-2012`) are registered but are not part of the release.

**Era curves** (`keck_etcs/data/mosfire/throughput/mosfire_thru_J_<era>.ecsv`,
were `mosfire_thru_<era>.ecsv`; `scripts/mosfire/combine_throughput.py`
per group): pixel-wise identical to the mosfire-J-2026.10 files
(`wave`, `thru_median`, `thru_mad`, `n_std` differ by 0; same standards and
exclusions in `meta`). The `meta` gains `band_group`, `bands` and
`common_window_A`; the `index.yaml` entries carry `bands: [J, J2]`.

| Era | Standards used | Range [A] | Curve median 11900-12450 A | Before |
|---|---|---|---|---|
| 2012-04..2016-09 | 4 | 11633-13457 | 0.257 | 0.257 |
| 2017-02..2025-02 | 9 | 11172-13457 | 0.255 | 0.255 |
| 2025-04.. | 1 | 11171-12462 | 0.270 | 0.270 |

**Standards table** (`standards.ecsv`, 20 rows, 14 in the era curves):
the columns `zp_1200`, `zp_1250`, `zp_1300`, `thru_median_1117_1260` and
`thru_median_1117_1250` are replaced by `zp_lo`, `zp_mid`, `zp_hi` (the
zero point at the band's own nodes, `zp_nodes_A`: J 12000/12500/13000 A,
J2 11500/12000/12500 A) and `thru_median_common` (median of the
filter-free curve over `common_window_A` = 11900-12450 A, the quantity the
trend analysis calls `thru_common`). The values were recomputed from the
committed curves with the harvest's own functions
(`scripts/mosfire/migrate_standards_table.py`; the synced in-pod harvest
files carry the old columns and a local re-harvest could not reproduce
every `excluded_nonlinear` flag without all raw frames): for every J row
`zp_lo/mid/hi` equal the old `zp_1200/1250/1300` exactly, and for every J2
row `zp_mid` and `zp_hi` the old `zp_1200` and `zp_1250`. Every other
column is unchanged; each curve's `meta.row` carries the new columns.

**Standards added:** none. **Excluded:** as mosfire-J-2026.10 (four
nonlinear nights; 55 Dra 2014-10-05 and GD153 2025-01-25 by 3 MAD).

**Method changes:** none. **Detector table:** unchanged.

**Regression** (`scripts/compare_release_outputs.py` against `git archive`
of the mosfire-J-2026.10 tree; the table is in the part-H prompt log of
2026-10-27): `compute()` on the six examples and three fixtures. The six
J/J2 inputs agree on all 36 output fields with a largest relative
difference of 0; the only text differences are `meta.calib_version` and
the renamed file inside one warning. The Y, H and K examples have no
counterpart in the old release. The regression fixtures were regenerated
for the tag and that warning (same numbers).

**Checks:** `scripts/mosfire/verify_release.py` ALL CHECKS PASS (2012-2016
x J filter against XTcalc 2012: -2.9 percent; `zp_mid` against airmass in
J: 1.88 sigma); `scripts/mosfire/verify_harvest.py --reharvest` on LDS749B
2022-04-09: PASS; `scripts/check_docs.py` ALL CHECKS PASS.

**Reductions used** (image | digest | PypeIt pin; unchanged):

- `keck-etcs:0.1.6` | sha256:0c5e88fd838e24f9e658be3a01ffee276d80546df772a9da19da9c0ce912a357 | 8017f47997d6417d797be6d0a0358d7acb8918b5
- `keck-etcs:0.2.2` | sha256:920bd25f80483fe1c47ae70605bbd299229e6ecb593ca29f31fe5ebdfd746138 | fb4790520e4ccd49d39d42ed8438a614f307030b
- `keck-etcs:0.2.3` | sha256:99cc0d6379326b165270eba073a8b12ac716d71965a406781fe8a9293da42adf | fb6fb62c46383b09c5c13f1edcad97d3367fa0cd
- `keck-etcs:0.2.4` | sha256:258e52f474676199e52a9a3969861445c542fcc6790940792e9de5ccac31d13b | fb6fb62c46383b09c5c13f1edcad97d3367fa0cd
- `keck-etcs:0.2.5` | sha256:69591fcbdb595ca0b24438f9b4cf803d0ad48dedbe36141a8d211e3b3a4daed4 | bc18a3ba46d1d331da0875424c63999e578a4937

All images are under `gitlab-registry.nrp-nautilus.io/profx/`.

### mosfire-J-2026.10 (2026-10-08, plan S16; first release)

**Era curves** (`keck_etcs/data/mosfire/throughput/mosfire_thru_<era>.ecsv`,
`scripts/mosfire/combine_throughput.py`; filter-free, pixel-wise median):

| Era | Standards used | Range [A] | Curve median 11900-12450 A | Before |
|---|---|---|---|---|
| 2012-04..2016-09 | 4 | 11633-13457 | 0.257 | none (used 2017-2025) |
| 2017-02..2025-02 | 9 | 11172-13457 | 0.255 | 0.273 (LDS749B only, S10) |
| 2025-04.. | 1 | 11171-12462 | 0.270 | none (used 2017-2025) |

- 2017-02..2025-02 at 11600 / 12000 / 12400 A: 0.186 / 0.244 / 0.273 before,
  0.185 / 0.251 / 0.264 now; it now also covers 12462-13457 A.
- The ETC (`compute`) completes an era's curve over the band window from
  the nearest era that measured the rest, scaled by the median ratio over
  11900-12450 A (`Instrument.throughput_for_window`; 2025-04.. over J:
  12462-13457 A from 2017-2025 x 1.024; 2012-2016 over J2: 11172-11633 A
  x 1.005).
- The default (latest) era is now 2025-04.., one standard.

**Standards added:** 15 nights over S15a-S15b (`standards.ecsv` now has 20
rows; 14 enter the era curves).

- 2012-04..2016-09: Feige110 2014-06-01, HD95126 2014-11-23, HD18571
  2015-09-04, HD54601 2015-10-22.
- 2017-02..2025-02: HD74721 2017-11-05 and 2017-11-06, HD65158 2020-11-26,
  HD21379 2021-09-30, HD210501 2021-10-27, Feige110 2024-07-21, GD153
  2024-12-29 (J) and 2024-12-30 (J2), with LDS749B 2022-04-09 (S10).
- 2025-04..: GD153 2025-07-23.
- **Excluded:**
  - by the 26k ADU nonlinearity flag (harvest): HD159008 2015-04-28,
    HD74721 2016-04-17, HD133772 2017-06-15, HD21379 2021-09-28;
  - by 3 MAD on 11900-12450 A (D22): 55 Dra 2014-10-05 (0.196, J = 6.2 in
    1.45 s frames) and GD153 2025-01-25 (0.285; the J2 nights sit about
    5 percent above J, below).

**Method changes** (S16; Q&A S16-1 to S16-3):

- J rows only where the J filter is >= 0.9 of its peak; A0V rows only
  redward of 11900 A (`combine.EDGE_TRIM_FRAC`, `A0V_MIN_WAVE`). Reasons:
  - the J curve of the same white dwarf falls below its J2 curve by
    10 percent at 11650 A (the tabulated J cut-on is too high);
  - every A0V curve is depressed blueward of about 11900 A.
- The 3-MAD exclusion compares nights over 11900-12450 A, inside both
  filters.
- **D25 LSF:** `FWHM = sqrt((w / 0.292)^2 + 1.08^2)` pix (was
  `max(w / 0.277, 2.2)`); +3.9 percent at 0.7", -0.6 percent at 1.0"
  (measured 1" widths still take precedence).
- **D14 `sky_scale`:** unchanged (1.0); OH lines over Gemini per night
  0.43-0.91 (median 0.82), continuum not monitored.

**Known systematics:**

- J/J2 offset of about 5 percent in 11900-12450 A (filter curves agree
  with the measured J2/J ratio to 3-9 percent).
- The J cut-on and A0V blue depression above.
- 55 Dra low but unflagged.
- `zp_1250` against airmass in J: 1.9 sigma (limit 2).
- 2012-2016 x J filter is 2.9 percent below XTcalc's 2012 curve
  (x 75 / 72.37 m^2; -13 to +13 percent in 250 A bins).
  - *Corrected 2026-10-09.* The release first gave +3.6 percent. That
    compared our filter-free curve with XTcalc's efficiency, which includes
    the filter (`verify_release.py`, check 2).

**Detector table:** unchanged.

**Validation against this release** (S18, 2026-10-09;
`scripts/mosfire/validate_j0841.py` on the unchanged 0.1.6 products):

- J0841+3814 2022-04-09, ETC/measured S/N: 0.982 over the band and 0.990
  between OH lines. Both pass (20 and 10 percent); they were 0.996 and 1.003
  with the S10 curve.
- XTcalc comparison (`compare_xtcalc.py`): ratios 0.895-1.013 (0.7") and
  1.078-1.291 (1.0"); they were 0.891-1.005 and 1.067-1.271.

**Reductions used** (image | digest | PypeIt pin):

- `keck-etcs:0.1.6` | sha256:0c5e88fd838e24f9e658be3a01ffee276d80546df772a9da19da9c0ce912a357 | 8017f47997d6417d797be6d0a0358d7acb8918b5
- `keck-etcs:0.2.2` | sha256:920bd25f80483fe1c47ae70605bbd299229e6ecb593ca29f31fe5ebdfd746138 | fb4790520e4ccd49d39d42ed8438a614f307030b
- `keck-etcs:0.2.3` | sha256:99cc0d6379326b165270eba073a8b12ac716d71965a406781fe8a9293da42adf | fb6fb62c46383b09c5c13f1edcad97d3367fa0cd
- `keck-etcs:0.2.4` | sha256:258e52f474676199e52a9a3969861445c542fcc6790940792e9de5ccac31d13b | fb6fb62c46383b09c5c13f1edcad97d3367fa0cd
- `keck-etcs:0.2.5` | sha256:69591fcbdb595ca0b24438f9b4cf803d0ad48dedbe36141a8d211e3b3a4daed4 | bc18a3ba46d1d331da0875424c63999e578a4937

All images are under `gitlab-registry.nrp-nautilus.io/profx/`. Checks:
`scripts/mosfire/verify_release.py` (ALL CHECKS PASS).

### mosfire-J-2026.10-dev (development products, not a release)

- 2026-10-05 (S10): first per-era throughput,
  `keck_etcs/data/mosfire/throughput/mosfire_thru_2017-2025.ecsv` (era
  2017-02..2025-02), from one standard: LDS749B on 2022-04-09 (J2, 5" slit,
  MF.20220409.55932+MF.20220409.56084), reduced in-pod with image
  `gitlab-registry.nrp-nautilus.io/profx/keck-etcs:0.1.6`
  (`sha256:0c5e88fd838e24f9e658be3a01ffee276d80546df772a9da19da9c0ce912a357`,
  keck-etcs `b2883b6`), PypeIt pin `8017f47997d6417d797be6d0a0358d7acb8918b5`.
  It covers 11172-12462 A (J2 half-power band); band median 0.227
  (filter-free). Eras 2012-04..2016-09 and 2025-04.. have no standards yet
  and use it with a warning. It replaces the provisional XTcalc 2012 curve
  (`provisional-xtcalc-2012`, part 3 S9), which is removed.

## Regression fixtures

- 2026-12-09: regression fixtures regenerated (keck_etcs 0.2.13, throughput mosfire-2026.10, mosfire-2026.10-dev): S25c: the K sky continuum excess (D61, sky/mosfire_sky_excess_K.ecsv: 1.11 Gemini units band median, the night's fitted thermal term subtracted; 54 frames >= 60 s, 52 of them the 2021-04-18 validation night's 179 s science frames) now in compute for K. reference_K.json only: sky_e up by a median 18 percent (1.0-3.2x), snr_pixel median 1.713 -> 1.524 (-11 percent), saturation updated, the no-excess warning gone; signal_e and thermal_e unchanged; J, J2, line and H unchanged
- 2026-12-08: regression fixtures regenerated (keck_etcs 0.2.13, throughput mosfire-2026.10, mosfire-2026.10-dev): S25c: reference_K.json frozen from examples/K_point.json on the K era curves (mosfire_thru_K_2017-2025 for the default date: era 2025-04.. falls back with a warning) and the S25c thermal defaults; no K sky-excess curve yet (it waits for the K validation night); J, J2, line and H unchanged
- 2026-12-08: regression fixtures regenerated (keck_etcs 0.2.13, throughput mosfire-2026.10, mosfire-2026.10-dev): S25c: the K thermal defaults fitted per era (eps_eff 0.240 / 0.212, T_amb 274.57 K from the K sample's median TUBETEMP, was 0.15 / 275.15 K). thermal_e changes 20-33 percent in every fixture; H's sky_e is unchanged (its excess curve holds the thermal part); J and line sky_e move by at most 1.4e-5 at 1.35 um, the S/N medians by under 1e-7 (K-5 (a)).
- 2026-11-04: regression fixtures regenerated (keck_etcs 0.2.10, throughput mosfire-2026.10, mosfire-2026.10-dev): S25a (D60): new output thermal_e and input ambient_temp_C (null) in every fixture; H and J2 otherwise identical (the H excess curve already holds the default thermal term); J and J_line move only at the red end of J by the grey body itself, sky_e up to 4.7e-5 and S/N up to 5e-6 relative at 13.4-13.5 um, medians 3e-8 and 2e-7 (scripts/mosfire/thermal_fixture_impact.py)
- 2026-11-04: regression fixtures regenerated (keck_etcs 0.2.10, throughput mosfire-2026.10, mosfire-2026.10-dev): H era curves rebuilt under the fresh-pass 3-MAD rule (Q&A H-5): 9 and 13 standards instead of 7 and 10, throughput +0.14 percent in 2017-2025
- 2026-11-03: regression fixtures regenerated (keck_etcs 0.2.10, throughput mosfire-2026.10, mosfire-2026.10-dev): S24b: H era curves rebuilt with the merged 2016-01-08 row (7 and 10 standards) and the H sky continuum excess (D61, 1.0 Gemini units from the 2022-01-11 long frames) now in compute; J, J2 and line fixtures unchanged
- 2026-11-03: regression fixtures regenerated (keck_etcs 0.2.10, throughput mosfire-2026.10, mosfire-2026.10-dev): S24b: saturation.frac_pix_nonlinear_1pct added to every output (D62; the J, J2 and line numbers are unchanged, only the new key) and the H fixture reference_H.json frozen from examples/H_point.json on the H era curves (no sky-excess curve yet)
- 2026-10-27: regression fixtures regenerated (keck_etcs 0.2.5, throughput mosfire-2026.10): S23b release mosfire-2026.10 (J-only, D49): same numbers; calib_version tag and the throughput file name in one warning changed (mosfire_thru_2025-on.ecsv -> mosfire_thru_J_2025-on.ecsv); compare_release_outputs.py against mosfire-J-2026.10: largest relative difference 0
- 2026-10-08: regression fixtures regenerated (keck_etcs 0.2.5, throughput mosfire-J-2026.10): S16 first calibration release mosfire-J-2026.10: era curves for 2012-04..2016-09, 2017-02..2025-02 and 2025-04.. from 14 standards (combine cuts S16-1(b): J rows T >= 0.9 peak, A0V rows >= 11900 A; 3-MAD on 11900-12450 A); the default (latest) era is now 2025-04.., completed over J from 2017-2025 (Instrument.throughput_for_window); D25 LSF quadrature refit sqrt((w/0.292)^2 + 1.08^2) pix (+3.9 percent at 0.7 arcsec)
- 2026-10-04: regression fixtures regenerated (keck_etcs 0.1.6, throughput mosfire-J-2026.10-dev): S10: throughput mosfire_thru_2017-2025.ecsv (mosfire-J-2026.10-dev) replaces provisional-xtcalc-2012; LDS749B 2022-04-09 row from image keck-etcs:0.1.6 (sha256:0c5e88fd...2a357), PypeIt pin 8017f47; era names now 2017-02..2025-02 style
- 2026-10-04: regression fixtures regenerated (keck_etcs 0.1.6, throughput provisional-xtcalc-2012): first freeze (S9): examples J_point, J2_point, J_line against the provisional XTcalc throughput
