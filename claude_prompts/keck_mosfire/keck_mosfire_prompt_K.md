# Keck MOSFIRE implementation, part K: the K band and the thermal background (Phase 7, S25)

## Goals

Build the K band of the MOSFIRE ETC on the band-neutral code of part H
(`keck_mosfire_prompt_H.md`, S23-S24). This doc is plan step **S25**
(`docs/keck_mosfire_implementation.md` v0.5):

1. **K sensfunc parameters** by the measured polyorder test (design D53),
   the A0V model scaled to 2MASS Ks (D51), Br gamma masked at 30 A (D52).
2. **The thermal background term** (D60): a grey body `eps_eff *
   Planck(T_amb)` added to the sky, the ambient temperature from the
   header card `TUBETEMP`, the monitor columns and the per-night fit, the
   ETC input `ambient_temp_C` and output `thermal_e`.
3. **The K time series** on Nautilus (pilot, batches, harvest, throughput
   product, trend, the K sky-excess curve), the K examples, fixtures and
   XTcalc comparison, and the K validation night including the thermal
   continuum.

Part H must be complete (S23 and S24 logged, the J-only tag cut). The Y
doc (`keck_mosfire_prompt_Y.md`) follows and holds the final release.

## Context

- **Design and decisions:** `docs/keck_mosfire_design.md` v0.7, section 9
  (9.2 facts, 9.5 P13 for the thermal term, 9.6 monitor), D48-D62, and
  the Q&A Q60, Q65 (thermal and `TUBETEMP`), Q61/Q66 (excess curve) in
  `keck_mosfire_prompts.md`.
- **K facts (9.2):** order 3, 2.169 A/pix, filter 19215-24046 A (2227
  pix, wider than the detector: the centred long slit sees about
  19540-23970 A, measured in S23d and frozen in `BANDS`), AB-Vega 1.845,
  86 OH lines (sparse beyond 2.3 um), Ne 59 and Ar 20 lines for lamp
  nights, XTcalc 2012 median throughput 0.317 (gate 0.16-0.51), mirror
  reflectivity 0.95 per surface in XTcalc. Nodes 2.05/2.15/2.30 um, common
  window 1.98-2.37 um, PWV windows 1.95-2.00 and 2.38-2.40 um (water; the
  CO2 bands at 2.01 and 2.06 um are not water). The brightest OH line
  (2.001 um) reaches 26k ADU in about 7 min through a 0.7" slit. KOA: 72
  `long2pos_specphot` nights with star-like names, 372 on any long-slit
  mask. CALSPEC white dwarfs are faint in K (GD153 Ks ~ 14.1), so the A0V
  series dominates.
- **The thermal term (9.5 P13 = D60; `scripts/mosfire/survey_other_bands.py`
  section 4):** the May-2012 MOSFIRE K sky (XTcalc
  `MosfireSkySpec/Ksky_cal_pA.sav`) exceeds the Gemini model smoothed to
  the 0.7" LSF by 2.7 / 5.2 / 9.1 / 12.8 / 21 ph/s/arcsec^2/nm/m^2 at
  2.15 / 2.25 / 2.30 / 2.35 / 2.40 um, i.e. a 275 K grey body with
  `eps_eff` 0.15 / 0.12 / 0.14 / 0.13 / 0.15 (flat); the fit moves to 0.09
  at 280 K and 0.21 at 270 K. The term is

  ```
  B_th(lam) = eps_eff * P_ph(lam, T_amb)        [ph/s/arcsec^2/nm/m^2]
  P_ph      = 2 c / lam^4 / (exp(h c / (lam k T)) - 1) * (arcsec^2 in sr) * 1e-9
  B_eff     = sky_scale * [B_gemini + E_band] + B_th      (5.3.8; B_th before T_sys, not attenuated by T_atm)
  ```

  `eps_eff` is referred to above the telescope (it absorbs the mirrors'
  transmission). Defaults `eps_eff = 0.15`, `T_amb = 275 K`; the term is
  negligible outside K (at 1.80 um, 0.05 against a continuum of 0.4) and
  `thermal_e` is reported for every band.
- **`TUBETEMP` (Q65, D60):** every MOSFIRE frame we hold carries
  `TUBETEMP` ("tube temperature", degrees C): 238 frames on 30 nights,
  2012-09-10 to 2025-07-23, median 1.6 C, range -3.4 to +4.9 C, per-night
  spread usually below 0.5 K (`scripts/mosfire/inspect_raw_headers.py
  --stat TUBETEMP --by-night`). No dome or mirror temperature card exists;
  the dewar cards `DWRTMP1-8` are the cold instrument. The night's median
  `TUBETEMP` is held fixed while `eps_eff` is fitted (the two are
  degenerate, about 50 percent in `eps_eff` per 5 K). The ETC default for
  `ambient_temp_C` is the median `TUBETEMP` of the K throughput sample
  (2 C provisionally); the documentation states the spread (-3.4 to +4.9 C
  moves the term by about -40 to +35 percent). If the fitted per-night
  `eps_eff` correlates with `TUBETEMP`, the model is wrong and T belongs
  to something else (the instrument's warm window), to be reported, not
  forced.
- **What part H left for K:** `BANDS['K']` with the measured footprint and
  provisional LSF; `MONITOR['K']` without frozen lines;
  `fit_thermal_continuum.py` (S23d) with the 2012 and 2019 `eps_eff`
  values from `longslit_3x0.7_K` and `K_long`; a provisional
  `keck_mosfire_K.sens`; `measure_sky_excess.py --band`; the `--polyorders`
  mode of `sensfunc_perturbation_test.py`; `a0v_model(band, mag)`;
  manifests with `band`; `validate_j0841.py` generalised; the K dry run
  passed on 2012-11-28.
- **Monitor (9.6):** every on-sky row in every band gains `tube_temp_C`;
  K adds `sky_continuum` (e-/s/arcsec^2/A at the detector and the same
  above the instrument) over 2.30-2.40 um per frame. Rows are flags, not
  gates (D47).
- **Validation (9.7):** one K night at 20 percent with the 6.1 method,
  plus the thermal continuum at 2.30-2.40 um within 30 percent;
  `find_validation_targets.py` (S23c) says whether a quasar night has a
  same-night wide-slit standard; the fallback is Per-emb 25 (2019-10-13,
  `K_long`, a bright embedded source: good for the continuum, not for the
  faint-source regime).
- **Rules (CLAUDE.md and the plan):** the user runs git; Python via
  `conda run -n pypeit14b`; calculations are scripts on disk; nothing
  under `KECK_ETCS_DATA` is committed; provenance `meta` on every data
  file; no secret value anywhere; image pushes and Jobs beyond the pilot
  are confirmed with the user; PypeIt defects go to a PypeIt branch; each
  prompt ends with a Log entry below.

## Prompts

1. **S25a: the thermal term in the ETC and the monitor.** Add the Planck
   term to `keck_etcs/core/sky.py` (`thermal_background(wave_A, eps_eff,
   T_K)` in Gemini units, unit-tested against the 275 K numbers above to
   5 percent), the instrument-module constants `THERMAL = {'eps_eff':
   0.15, 'T_amb_K': 275.15, 'provenance': ...}`, the input
   `ambient_temp_C` (float or null, -10..20, K only in effect; null = the
   default) in `keck_etcs/schema/etc_input.json`, the output `thermal_e`
   (electrons per spectral pixel from the term; zero outside K to within
   the 1.80 um estimate) in `etc_output.json`, the 5.3.8 sum in `etc.py`
   (before `T_sys`, not attenuated by `T_atm`, outside the `sky_scale`
   bracket), and the warnings. In `keck_etcs/calib/monitor.py` add
   `tube_temp_C` to every on-sky row (from `TUBETEMP`) and the K metric
   `sky_continuum` over 2.30-2.40 um (10th percentile of PypeIt's sky
   model per frame, converted with the night's `T_sys` as the excess curve
   is); extend `fit_thermal_continuum.py` to take a night's harvest and
   monitor rows, hold T at the night's median `TUBETEMP`, fit `eps_eff`
   alone, and write `eps_eff`, `tube_temp_C` and the fit residual into the
   night's monitor file. Verify: `pytest` passes; the J, J2 and H fixtures
   are unchanged (`regen_regression_fixtures.py` report mode); `compute()`
   with `band = K` returns a finite `thermal_e` that reproduces the 2012
   and 2019 reference continua within 30 percent at the default
   constants; `check_docs.py` passes once the WMKO note lists the two new
   fields. Log your work.

2. **S25b: the K sensfunc parameters, the A0V model in Ks, the pilot.**
   Run the polyorder test (`sensfunc_perturbation_test.py --polyorders 4
   5 6 8`) on `longslit_3x0.7_K` and on the first wide-slit K standard
   from the census; K may need `tell_npca` above 3 for the CO2 bands and
   the water at both edges, so test 3, 4 and 5 as well. Write
   `keck_etcs/data/pypeit_par/keck_mosfire_K.sens` (lowest passing order,
   `hydrogen_mask_wid = 30` for Br gamma 2.166 um, the result table in the
   header). The A0V model is scaled to 2MASS Ks (`a0v_model('K', ks)`;
   PypeIt's `TMASS-K` curve, half-maximum 2.028-2.299 um) with the J-scaled
   value as the cross-check column. Write `nautilus/manifests/nights_pilot_K.csv`
   (3-5 wide-slit nights across eras, at least one WD if the census has
   one bright enough), ask the user to rebuild and push the image, and with
   the go-ahead run the pilot. Sync, harvest, merge; freeze the K monitor
   lines (`select_monitor_lines.py --band K`, including Ne/Ar lines for
   lamp nights) and re-run the monitor step for the pilot. Verify: as
   S24a, plus: every pilot night has `tube_temp_C`, `sky_continuum` and a
   fitted `eps_eff` in its monitor file, and the pilot's `eps_eff` values
   are listed against `TUBETEMP`. Log your work with the polyorder and
   `tell_npca` tables, the status table and the image tag/digest/pin.

3. **S25c: K batches, product, the thermal defaults, the excess curve,
   validation.** Batches as part H (Indexed Jobs, sweeps, backup, sync,
   merge; launches confirmed; one log entry per batch). Then
   `mosfire_thru_K_<era>.ecsv`, the trend table and plot, and the thermal
   defaults: the era median `eps_eff` and the sample median `TUBETEMP`
   written into the instrument module with provenance (the `ambient_temp_C`
   default and its documented spread), plus the `eps_eff`-against-`TUBETEMP`
   correlation (slope, scatter) reported; if `eps_eff` is not constant at
   fixed `TUBETEMP` to within the 3-MAD rule, say so in the design and
   keep the ETC's spread statement honest. The K sky-excess curve
   `sky/mosfire_sky_excess_K.ecsv` from all non-twilight frames with the
   thermal term subtracted first (so the curve is the non-thermal
   excess), `examples/K_point.json` as a fixture, `compare_xtcalc.py` for
   K (XTcalc's own K thermal handling noted), and the K validation night
   (20 percent on the object S/N; the 2.30-2.40 um continuum within 30
   percent; Per-emb 25 as the fallback). Verify: >= 10 wide-slit standards
   over >= 2 eras; era medians within 0.16-0.51; the other bands' fixtures
   unchanged; validation PASS or analysed; `check_docs.py` passes. Log
   your work, batch by batch, then the product, the thermal defaults, the
   curve, the validation and the 9.8 checklist lines for K.

4.  Our work on the K-band is complete.  Please create a report on it
that mirrors the J-band and H-band reports.  Have it be distinct from the J-band and H-band reports, i.e. a separate link on the readthedocs site.
Include figures. 
Note that I have now answered K-9, K-10 and K-11.
Use Opus 5.5.  Log your work.

## Q&A

Please answer with ">A." lines before prompt 1 is run (a default is
proposed for each):

- **K-1. One `eps_eff` for all eras, or one per era.** The mirrors'
  emissivity changes with recoating. (a) one value per era (the J eras,
  D6), with the ETC using the era of the requested date, as it does for
  throughput (recommended); (b) one value overall.
>A. Yes, let us use one value per era.
- **K-2. `ambient_temp_C` for the other bands.** The term is computed for
  every band and is negligible outside K. (a) accept the input for every
  band and report `thermal_e` everywhere (recommended: one code path, no
  band special-casing); (b) reject it outside K with a schema error.
>A. Yes, report `thermal_e` everywhere.
- **K-3. Pilot size.** (a) 4 nights, `parallelism` 4 (recommended); (b)
  other.
>A. (a) is good

*Note (2026-11-04, prompt 1):* K-1 to K-3 had no answers when prompt 1
ran, so it went ahead on the proposed defaults. K-1 (a): `THERMAL` has an
empty `eps_eff_by_era` that `Instrument.thermal_params(era)` reads before
the single `eps_eff`, so per-era values can be dropped in at S25c. K-2
(a): `ambient_temp_C` is accepted in every band and `thermal_e` is
reported everywhere, with a warning when the term is below 1 percent of
the sky. K-3 is not used before prompt 2. Please confirm or overrule.
*(2026-11-05, prompt 2: the answers above confirm all three defaults and
K-4 to K-6 (a); nothing from prompt 1 changes.)*

Raised by prompt 1 (S25a):

- **K-4. The default `eps_eff` against the reference continua.** At
  the default constants (`eps_eff` 0.15, 2 C), `compute` gives 0.79x
  the measured 2.30-2.40 um floor on 2012-11-28 (PASS at 30 percent)
  and 0.66x on 2019-10-13 (FAIL; 0.80x at that night's TUBETEMP of
  4.8 C). The two nights fit `eps_eff` 0.21 and 0.19 at their own
  TUBETEMP with the provisional XTcalc T_sys. The 2012 night's own
  sensfunc is 0.70x that curve, so with the measured K throughput the
  value becomes about 0.3. (a) Keep 0.15 (marked provisional, warned in
  K) until S25c fits it per era on the measured throughput
  (recommended: nothing is released before then, and the T_sys change
  will move the value anyway). (b) Set a provisional 0.20 now from the
  two nights.
>A. Ok, go with (a)
- **K-5. The J fixtures moved at the 1e-5 level.** The term is computed
  in every band (K-2 a). At the red end of J (13.4-13.5 um) the grey
  body raises `sky_e` by up to 4.7e-5 and lowers S/N by up to 5e-6,
  which is above the 1e-6 regression tolerance. H and J2 are
  identical apart from the two new fields. The fixtures were
  regenerated with a CHANGES.md note. (a) Accept (recommended: it is
  the physics, and it is below anything measurable). (b) Compute the
  term only in K, which gives bit-identical J at the cost of band
  special-casing.
>A. Agreed on (a)
- **K-6. The T_sys of `sky_continuum_above`.** The monitor converts
  with the era curve times the filter, as the D61 excess curve and
  `compute` do, so the fitted `eps_eff` is the one `compute` needs.
  The night's own sensfunc T_sys enters only as a recorded ratio
  (`tsys_night_over_used`; 0.70 on 2012-11-28). (a) Keep it so
  (recommended). (b) Convert with the night's own harvest curve when
  the night has one.
>A. Ok, that sounds fine

Raised by prompt 2 (S25b):

- **K-7. PypeIt's IR sensfunc ignores `hydrogen_mask_wid`.** At the pin
  `54e68d7`, `IRSensFunc.compute_zeropoint` passes `mask_hydrogen_lines`
  but not `hydrogen_mask_wid` to `telluric.sensfunc_telluric`, which then
  masks +-10 A whatever the `.sens` file says (H and K alike). Forced
  through a wrapper, 30 A lowers the Br gamma residual (2.3x -> 2.1x and
  1.9x -> 1.6x the continuum rms) and moves the K zero point by 0.2
  percent rms (0.6 percent at most). `keck_mosfire_K.sens` says 30 A. (a)
  Fix it in PypeIt `etc-fixes` (one keyword in `sensfunc.py`), moving the
  pin with the next image after the pilot; only K changes, since no other
  `.sens` file sets the width (recommended: a defect by the CLAUDE.md
  rule, and the effect is far below the batch-to-batch scatter, so the
  pilot need not wait). (b) Fix it now, before the pilot: a pin move and
  a PypeIt commit before the 0.2.11 build. (c) Leave it, and drop the
  line from the `.sens` file.
>A. Yes, fix it on the `etc-fixes` branch. I am on that now

- **K-8. eps_eff on nights with only short standard frames.** A 1.45 s
  CDS frame cannot measure the 2.30-2.40 um continuum: the thermal term
  at the defaults is 1-2x the floor noise, and the fitted eps_eff comes out
  negative (HD 79108: -0.10). `thermal_fit` now leaves out frames below
  3x and gives such a night a value-less `noise_limited` row. Most K
  standards are long2pos A0V stars at 1.5-3 s, so most pilot and batch
  nights will carry no eps_eff, and S25b's "a fitted eps_eff on every
  pilot night" cannot hold. (a) Accept `noise_limited` there, and take the
  per-era eps_eff (S25c) from the nights whose frames qualify (the
  2012-11-28 and 2019-10-13 references, plus any batch night with long
  K frames); if S25c finds fewer than about 3 per era, add a download
  option for up to 4 long (>= 60 s) narrow-slit K frames of the night,
  with their own mask's flats, used only by the monitor (recommended). (b)
  Add that download option now, before the pilot.
>A. Go with (a)

Raised by prompt 2 part 2 (S25b; none blocks batch 1, which runs on the
proposed defaults):

- **K-9. A long2pos_specphot night with one usable 4" frame.** 2016-01-08
  (HD 111744) reads 19 percent low: the star is off the slit in 4 of 6
  frames (`specphot_frame_census.py`), and the one frame used may be
  partly off. The gates pass it. (a) No new gate: rely on the 3-MAD rule
  in `combine_throughput.py`, and report the single-frame nights in the
  batch log (recommended: a post-hoc rule, no rerun; one good frame is
  usually fine). (b) Flag rows with fewer than 2 wide frames
  (`single_frame`) and leave them out of the combine.
>A. Agreed with your recommendation
- **K-10. Two K monitor lines.** Rule 5 keeps 20412.305 and 21956.035 A.
  Four lines pass rules 1-4, but they pair up in two sub-windows. (a) Keep
  the 2 by the rule (recommended: frozen by the documented rule; the
  sky_scale median is over frames as well as lines). (b) Take all 4.
>A. Keep the 2
- **K-11. The pre-existing `verify_harvest.py` failures.** (1) 17 H curve
  files keep the pre-suffix `thru_curve_file` in `meta['row']`; (2)
  `job_name` is blank on locally reduced rows. (a) Rewrite the 17 metas
  once (a data-only change, no numbers move), and let local rows carry
  `job_name = local` (recommended). (b) Leave them.
>A. Agreed with your recommendation

## Logging

The "Logs" section will record Claude's work. Please use the following
format:

### <Date> (Short summary of the work)

<Detailed description of the work and what you learned>

## Logs

### 2026-11-04 (Prompt #1 / S25a: the thermal term in the ETC and the monitor; the reference check at the default constants FAILS on 2019-10-13)

K-1 to K-3 were unanswered, so this ran on the proposed defaults (see the
note under the Q&A). New questions: K-4, K-5 and K-6.

**ETC.**
- `keck_etcs/core/sky.py`: `planck_photons(wave_A, T_K)` and
  `thermal_background(wave_A, eps_eff, T_K)` in Gemini units.
  `sky_background(..., thermal=)` adds the term after the `sky_scale`
  bracket. The unit test reproduces the 2012 K excess (2.7 / 5.2 / 9.1 /
  12.8 / 21 at the design's `eps_eff` and 275 K) to 1-3.4 percent, and
  0.048 at 1.80 um.
- `mosfire.py`: `THERMAL = {'eps_eff': 0.15, 'T_amb_K': 275.15,
  'eps_eff_by_era': {}, 'provisional': True, 'T_amb_range_C': (-3.4, 4.9),
  'provenance': ...}` and `TUBETEMP_C`. `Instrument.thermal` and
  `thermal_params(era)` are in `base.py`.
- Schema: the input `ambient_temp_C` (number or null, -10..20, default
  null) and the output `thermal_e` (required). `etc.compute` evaluates
  `B_th` on the fine grid at `ambient_temp_C` (or the default T) and adds
  it outside `sky_scale`, before `T_sys`, with no `T_atm`. It is
  LSF-convolved with the sky and reported as `thermal_e`, which is part
  of `sky_e`. Warnings: `PROVISIONAL thermal background` when the term is
  at least 1 percent of the median sky (K only); `ambient_temp_C has no
  appreciable effect in <band>`; `ambient_temp_C` outside the TUBETEMP
  range.
- **The H excess already holds the thermal term.** S24b measured
  `mosfire_sky_excess_H.ecsv` as the whole sky minus Gemini. Adding
  `B_th` on top would double-count the red edge of H, where the term is
  4 percent of the sky. So an excess curve whose meta lacks
  `thermal_subtracted: true` has the default term subtracted before the
  requested one is added. At the default T the H sky is unchanged; a
  warmer tube adds only the difference (`test_h_excess_keeps_its_thermal_part`).
  The S25c K curve must be written with `thermal_subtracted: true`.
- Thermal share of the median sky at the defaults: Y 2e-10, J 2e-7, J2
  4e-8, H 8e-4 (4.4 percent at 17970 A), K 0.72 (0.97 maximum).

**Monitor.**
- `keck_etcs/calib/monitor.py`:
  - A column `tube_temp_C` in `ROW_COLUMNS`/`FLOAT_COLS`.
    `monitor_night` fills it on every row of an on-sky frame from the raw
    header (`tube_temps`).
  - `sky_continuum()` gives, per frame and 100 A bin over
    `sky_continuum_windows['K'] = (23000, 24000)`, the 10th-percentile
    floor with the D61 raw-frame method of `measure_sky_excess.py`:
    PypeIt raw processing, minus the reference-pixel pedestal
    (`reference_pedestal`), flat-divided, the central slit rows with
    objects masked, and the narrowest bars on long2pos.
    `sky_continuum` is in e-/s/arcsec^2/A. `sky_continuum_above` is in
    photon/(s arcsec2 nm m2), converted with the era T_sys times the
    filter (`band_tsys`, as the excess curve does), with the Gemini
    floor in `err`.
  - `thermal_fit()` holds T at the night's median `TUBETEMP` (one value
    per frame) and fits `eps_eff` per frame by least squares through
    zero, taking the median over frames. It returns `thermal_eps_eff`
    rows per frame and for the night (err = 1.4826 MAD, cards with the
    per-bin residuals, the value at the default T and the T_sys ratio)
    and `thermal_fit_resid` (rms fractional). Twilight rows are dropped.
    `monitor_night` runs both for K, inside `guarded`.
- `fit_thermal_continuum.py --monitor DATE [--band K]` refits from the
  night's monitor file and harvest (T_sys ratio night/used). It replaces
  the thermal rows in `<night>/harvest/<DATE>_monitor.ecsv`. The script
  now imports `planck_photons` from core; its raw-frame S23d mode is
  unchanged.
- Run locally on both K reference nights (`harvest_sens.py monitor DATE
  --band K`, 0 `monitor_failed`; then `--monitor`). The 2012-11-28
  sensfunc was harvested locally into its `K/harvest/` only, with no
  merge, so the ratio path ran.

  | Night | Frames | TUBETEMP | eps_eff at T (per frame) | at 2 C | residual | T_sys night/XTcalc |
  |---|---|---|---|---|---|---|
  | 2012-11-28 | 4 x 2.9 s, 0.7" | 1.59 C | 0.206 +- 0.058 (0.08, 0.27, 0.22, 0.19) | 0.198 | 12 % | 0.70 |
  | 2019-10-13 | 2 x 119 s + 2 x 2.9 s, 1.5" | 4.79 C | 0.193 +- 0.015 (0.18, 0.18, 0.20, 0.21) | 0.240 | 4.5 % | (no sens) |

  With the pedestal subtracted, the 2012 floors at 2.30-2.40 um drop from S23d's 25-41
  to 14-30 units: S23d's flat ~20 component was the pedestal. The 2019
  long frames are unchanged.

**Verify.**
- `pytest`: 153 passed, 1 skipped. New tests: the core thermal numbers,
  the term outside `sky_scale`, `test_thermal_background_d60`, the H
  excess handling, the schema range, and in the monitor the column,
  `binned_floor` and the `thermal_fit` recovery. `test_stare_versus_abba`
  now checks that `sky_scale` scales `sky_e - thermal_e` only.
- Fixtures (`regen_regression_fixtures.py` report mode, then
  `scripts/mosfire/thermal_fixture_impact.py`): **H and J2 unchanged**
  apart from the new `thermal_e` and `meta.inputs.ambient_temp_C`. **J and
  J_line change at the red end of J** (sky_e up to 4.7e-5, S/N up to 5e-6
  relative at 13.4-13.5 um, medians 3e-8 and 2e-7). That is the grey body
  itself, above the 1e-6 tolerance (K-5). Regenerated with
  `--regen --note`; the CHANGES.md line says this.
- `scripts/mosfire/check_thermal_reference.py` (new): `compute(K)` at
  each night's slit, airmass and 1.6 mm, its sky turned back into
  Gemini units with the output throughput, and 10th-percentile floors
  per 100 A over 2.30-2.40 um against the measured floors:

  | Night | source | defaults (0.15, 2 C) | at the night's TUBETEMP |
  |---|---|---|---|
  | 2012-11-28 | monitor rows (pedestal-subtracted) | 0.79 PASS | 0.77 PASS |
  | 2019-10-13 | monitor rows | **0.66 FAIL** | 0.80 PASS |
  | 2012-11-28 | S23d thermal files (`--source s23d`) | 0.53 FAIL | 0.51 FAIL |
  | 2019-10-13 | S23d thermal files | 0.62 FAIL | 0.75 PASS |

  `thermal_e` is finite and positive. The criterion holds for 2012 on the
  method of record but not for 2019 at the default constants: the
  default `eps_eff` 0.15 is low (K-4). The `--json` output is at
  `$KECK_ETCS_DATA/mosfire/thermal_reference_check.json`.
- `check_docs.py` passes. The WMKO note lists `ambient_temp_C` and
  `thermal_e` (plus the new warnings, and that `sky_scale` does not scale
  the thermal term).
- Design 9.5 has an S25a paragraph; CHANGES.md has an S25a entry.

**What I learned about the repository.**
- The regression tolerance (1e-6) catches even a 1e-5 physical term at a
  band edge, so "computed in every band" and "fixtures unchanged" cannot
  both hold literally for J.
- A shipped sky-excess curve encodes how it was measured. A new additive
  sky component needs a meta flag (`thermal_subtracted`), or it is
  counted twice.
- The S23d K thermal numbers predate the reference-pixel pedestal fix of
  S24b (2026-11-03). The monitor rows are now the method of record.
- `fit_thermal_continuum.py --monitor` adds the `tube_temp_C` column to
  an older monitor file before stacking, because merged monitor tables
  from before S25a lack it. `harvest_sens.py --merge` vstacks them with
  masked values.

### 2026-11-05 (Prompt #2 / S25b, part 1: the K sensfunc parameters measured, the K pilot manifest; a wrong-star trap and a noise-limited thermal fit fixed; pilot BLOCKED on the 0.2.11 image)

Session on Claude Opus 5.5. The user's answers confirm K-1 to K-6 as run in
prompt 1 (noted under the Q&A). New questions: K-7 and K-8.

**Running at the pin.** The local PypeIt checkout is on the user's
`speed_up_arcfit` branch (7e7ec61, without `etc-fixes`), not the pin
`54e68d7`. Rather than touch it, everything below ran inside image 0.2.10
(PypeIt at the pin) with the working tree's code:
`nautilus/run_local_image.sh` (new; runs as root, because the image's
`/opt/cache` is root-only, then chowns outputs back; resolves the telluric
grid once, because parallel `pypeit_sensfunc` runs race on PypeIt's
first-use move of it out of the cache) and `nautilus/run_night_local.sh`
(new; one manifest row's pod steps without the bucket).

**The D53 test** (`sensfunc_perturbation_test.py --band K --polyorders 4 5
6 8 --tell-npca 3 4 5 6 --jobs 8`; outputs under
`mosfire/<night>/K/sens/polyorder_test/`):

| Night | polyorder 4 (stab / next rms / edge rms) | 5 | 6 | tell_npca 3 / 4 / 5 | chosen |
|---|---|---|---|---|---|
| 2012-11-28 HIP 17971, 0.7" | 0.11 / 0.21 / 0.19 % PASS | PASS | FAIL (edge 6.1 %) | PASS / PASS / PASS | 4, 3 |
| 2024-12-24 HD 79108, 4" bars | 0.37 / 0.82 / 1.53 % PASS | FAIL (next 1.7 %) | FAIL | PASS / FAIL (stab 1.2 %) / PASS | 4, 3 |

`keck_etcs/data/pypeit_par/keck_mosfire_K.sens`: **polyorder 4, tell_npca
3**, both tables in the header. The CO2 bands and the edge water do not
need more PCA components. Median throughput 0.221 (HIP 17971, 0.7" with
slit losses) and 0.291 (HD 79108, 4").

**Br gamma.** At the pin PypeIt's `IRSensFunc` does not pass
`hydrogen_mask_wid` to `sensfunc_telluric`, so every IR fit masks +-10 A
(H too; the S23d "moot" verdict measured 10 A only). `brackett_mask_check.py`
now takes `--band K` (Br gamma, the only Brackett line in 1.98-2.37 um)
and `--force-ir-width` (a `python -c` wrapper that patches the width into
the call; PypeIt untouched):

| Night | line/continuum rms at 10 A | at 30 A | zero point 10 - 30 A |
|---|---|---|---|
| 2012-11-28 | 2.29 | 2.11 | 0.25 % rms, 0.57 % max |
| 2024-12-24 | 1.93 | 1.56 | 0.21 % rms, 0.42 % max |

Unlike H, Br gamma leaves a residual; 30 A helps a little and barely moves
the fitted curve. The `.sens` file says `hydrogen_mask_wid = 30.0`, inert
until PypeIt passes it (K-7).

**HD 79108 in K and the wrong-star trap.** `download_mosfire_night.py
20241224 --bands K` (positional mode) took the night's K row with the most
frames, **HD 21875** (12 frames), not HD 79108 (6). The shared `raw/manifest.ecsv`
typed them `standard`, the driver trusted it, and the sensfunc used HD
79108's Ks 6.119 for HD 21875 (Ks 7.445): median throughput 0.087, gate
FAIL (x 10^(0.4 x 1.326) = 0.30, a normal value). Fixes:
- `reduce_standard.py`: `other_star_frames` leaves out KOA `standard`
  frames more than 60" from the night manifest's standard, with a note
  (test `test_driver_drops_another_stars_koa_standard_frames`);
- `download_mosfire_night.py --standard NAME` for positional nights.
A pod downloads by manifest row and was never exposed. The HD 79108
frames were then fetched with `--manifest nights_pilot_K.csv --index 1`
(6 frames), the failed products parked as
`mosfire/20241224/K_HD21875_wrongmag/`, and the rerun dropped HD 21875's 12
frames: gates PASS, 2 frames in 4" bars (RMS 0.14/0.20 px), raw peaks
11.7-12.5k ADU (linear), 7 min wall (run_pypeit 350 s), 0.291 with the final
file, zp_mid 19.426.

**The thermal fit on standard frames.** HD 79108's monitor gave eps_eff
-0.10 +- 0.12: a 1.45 s CDS frame's 10th-percentile floor is noise. The
monitor now records a robust floor noise per bin (`binned_floor_sigma`,
in the `sky_continuum_above` cards); `scripts/mosfire/thermal_floor_noise.py`
(new) tabulates the default thermal term over it:

| Frames | texp, slit | B_th / floor noise | eps_eff per frame |
|---|---|---|---|
| 2019-10-13 | 119 s and 2.9 s, 1.5" | 12-23 | 0.18-0.21 |
| 2012-11-28 | 2.9 s, 0.7" | 3.1-3.5 | 0.08-0.27 |
| 2024-12-24 | 1.45 s, 0.7" bars | 1.0-2.0 | -0.23 to +0.05 |

`THERMAL_MIN_SNR` = 3: `thermal_fit` leaves out frames below it (row value
None, flag `noise_limited`), and a night with none gets a value-less night
row with that flag (test `test_thermal_fit_leaves_out_noise_limited_frames`).
Rerun in the image (`scripts/mosfire/list_thermal_monitor.py`, new):

| Night | on-sky rows with tube_temp_C | sky_continuum rows | eps_eff | TUBETEMP | resid |
|---|---|---|---|---|---|
| 2012-11-28 | all | 40 | 0.209 +- 0.058 | 1.59 C | 12 % |
| 2019-10-13 | all | 40 | 0.193 +- 0.015 | 4.79 C | 4.5 % |
| 2024-12-24 | all | 60 | - (`noise_limited`) | 0.24 C | - |

(2012 moves from 0.206 to 0.209 because the monitor now runs at the pin.)
Most K pilot and batch nights are 1.5-3 s long2pos A0V frames, so most
will be `noise_limited` (K-8).

**Pilot manifest** (`make_night_manifest.py pilot --band K`,
`nautilus/manifests/nights_pilot_K.csv`, K-3 a): Feige 110 2014-06-01 (the
only K white dwarf on a wide slit), HD 79108 2024-12-24 (the D53 night),
HD 111744 2016-01-08 (2012-2016 A0V, 78 flats), HD 133772 2017-06-15
(second 2017-2025 A0V). `night_job.yaml` and `koa_download_job.yaml` at 4
completions; parallelism 4 (H pilot peaks 7.9-12.5 GiB on 16 Gi). Test
`test_manifests_parse_like_the_night_job[nights_pilot_K.csv]`.

**References and version.** The 2012-11-28 K sensfunc was rebuilt with the
final file in the image (gates PASS, 0.2209, zp_mid 19.136) and re-staged
locally (`stage_reference.py 20121128 --band K`, not pushed). Version
**0.2.11** (`__init__`, `CITATION.cff`, `README.md`).

**Verification so far:** `pytest keck_etcs/tests` 156 passed, 1 skipped
(the long2pos matcher test: the local PypeIt lacks `etc-fixes`);
`validate_manifests.py` MANIFESTS OK; `check_docs.py` ALL CHECKS PASS.
Design 9.3 has the S25b paragraph; CHANGES has the entry; the nautilus
README describes the two local runners.

**For the user, before the pilot (outward-facing):**
1. commit (S25a and this part);
2. `bash nautilus/build_image.sh --push` for **0.2.11** (new `.sens`, the
   driver fix, the S25a and S25b monitor code; pin unchanged `54e68d7`),
   and give me the digest: I then update the three Job manifests and the
   README table;
3. `python scripts/nautilus/stage_reference.py 20121128 --band K --push`
   (the re-staged K reference);
4. optionally `python scripts/nautilus/s3_sync.py push mosfire/20241224/raw`
   (HD 79108's K frames are local; spares one KOA download);
5. the go-ahead for the pilot: re-create both ConfigMaps from
   `nights_pilot_K.csv` (a stale ConfigMap reruns the previous batch,
   S24a), the KOA download Job (4 rows), then the night Job (4 completions,
   parallelism 4). Then I sync, harvest, merge, freeze the K monitor lines
   and write part 2.

**Learned about the repository:** the night's `raw/` (and its
`manifest.ecsv`) is shared across bands and selections, and the driver
promoted any frame it typed `standard`, so a second standard of the same
band on the same night was a silent flux-scale error. PypeIt parameters
can be silently inert per algorithm (`hydrogen_mask_wid` under IR). The
thermal continuum is measurable only on frames of several seconds or more
through narrow slits; the 1.5-3 s long2pos standards that dominate K
measure throughput, not the thermal term.

### 2026-12-07 (Prompt #3 / S25c, part 0: BLOCKED, since prompt 2's pilot never ran; K batch-1 and validation manifests prepared; batches keep the pilot's row)

Session on Claude Opus 5.5. Answers read: K-7 (a), the user is fixing
`hydrogen_mask_wid` in PypeIt `etc-fixes`; K-8 (a), accept `noise_limited`.
Neither needs code here: K-8 (a) is how `thermal_fit` already behaves since
prompt 2.

- **State found.** Prompt 2 stopped at "pilot BLOCKED on the 0.2.11 image",
  and it still is. Image 0.2.11 is not built: the newest local image is
  0.2.10, the Job manifests and the README's "Current" row say 0.2.10, and
  the pin is still `54e68d7`. Three of the four pilot nights (20140601,
  20160108, 20170615) have no K products. 20241224/K holds only prompt 2's
  local run. The K-7 fix is not yet on `etc-fixes`: `IRSensFunc.compute_zeropoint`
  (`pypeit/sensfunc.py` ~l. 1016) still omits `hydrogen_mask_wid`, and the
  checkout is clean at `54e68d7`. S25c needs the batch products for every
  step (era files, thermal defaults, excess curve, validation), so nothing
  of S25c proper was run.
- **Prepared (no cluster contact):**
  - `make_night_manifest.py batch1_K --band K --usable-wide` writes
    `nautilus/manifests/nights_batch1_K.csv`: 55 nights, every reducible
    public wide-slit K night of usable class, 2014-02-13 to 2024-12-30. Feige
    110 is the only WD; one row (20140213) is a 4" `LONGSLIT-15x4`, the rest
    `long2pos_specphot`; it includes the four pilot nights, which the pod
    skips once they are done on the bucket. That is 20 more nights than H's
    batch 1 (35).
  - `make_night_manifest.py validation --band K` writes
    `nights_validation_K.csv`: 2020-12-09 GD153 (WD) for J0313-1806 and
    2021-04-18 P330E (`archive`, CALSPEC `p330e_stiswfcnic_006` in PypeIt)
    for J1342+0928. Both are `LONGSLIT-46x1` with `spec2d = 1`, no lamp arcs
    (OH solution) and no 2MASS magnitudes (not needed for archive or WD
    models).
  - **A manifest-level wrong-star trap, fixed.** `best()` picked HD 21875 (12
    frames) for 2024-12-24, while the pilot reduces HD 79108 (the D53 night).
    Both write `mosfire/20241224/K`. After a failed pilot the batch would put
    a second star into that prefix. `keep_pilot_rows()` now makes a named
    batch with `--band` take the pilot row for any (night, band) the pilot
    covers. `nights_batch1_H.csv` regenerates byte-identical.
- **Checks:** `nautilus/validate_manifests.py` MANIFESTS OK; pytest 157
  passed (the long2pos skip is gone: the checkout is now on `etc-fixes`).
- **Learned:** the pod's skip-if-done rule protects a pilot night from a
  batch row only when the pilot succeeded. Night selection must therefore
  agree across manifests, not only inside one. Both K validation nights,
  like H's, rest on narrow-slit standards, so they take the narrow path
  (advisory gate, `--findobj-snr 10`, `--sens-scale era`).

**For the user, in order (outward-facing steps are yours):**
1. Finish and commit the K-7 fix on `etc-fixes`. Then I move the pin and
   rerun `check_pypeit_pin.py`, so 0.2.11 is built once with the fix and the
   pilot and batches share one pin (otherwise the pin moves at the next
   image, per K-7 (a)).
2. Commit; `bash nautilus/build_image.sh --push` for 0.2.11; send me the
   digest (Job manifests and README table).
3. `stage_reference.py 20121128 --band K --push`; optionally push
   `mosfire/20241224/raw`.
4. Go-ahead for the pilot (`nights_pilot_K.csv`: ConfigMaps, download Job,
   night Job at 4/4). Then the rest of prompt 2 (sync, harvest, merge,
   freeze the K monitor lines), then batch 1 from `nights_batch1_K.csv`
   (55 nights, launch confirmed), then the K validation nights.

### 2026-12-07 (K-7 applied in PypeIt `etc-fixes`; the pin move waits for the user's commit)

Session on Claude Opus 5.5. The previous entry assumed the user was writing
the K-7 fix; they asked me to apply it.

- **PypeIt** (`/home/xavier/Projects/PypeIt/PypeIt`, a symlink to
  `/mnt/tank/Astronomy/PypeIt/PypeIt`, branch `etc-fixes` at `54e68d7`,
  uncommitted):
  - `pypeit/sensfunc.py` `IRSensFunc.compute_zeropoint` now passes
    `hydrogen_mask_wid=self.par['hydrogen_mask_wid']` to
    `telluric.sensfunc_telluric`, as `UVISSensFunc` already does. The
    parameter's default (10 A) equals the function's hard-coded default, so
    nothing changes for anyone who does not set it, and no spectrograph
    default sets it.
  - New test `pypeit/tests/test_sensfunc_ir_hydrogen.py`: monkeypatched
    `sensfunc_telluric`, widths 10 and 30. It passes with the fix; without
    it, the `hydrogen_mask_wid` lookup fails.
- **Here:** comments only. `keck_mosfire_K.sens`: the 30 A takes effect from
  the first image on a pin with the fix. `keck_mosfire_H.sens`: it sets no
  width, so the fix leaves H unchanged. pytest 157 passed against the
  patched checkout.
- **Next:** the user commits and pushes `etc-fixes`. Then I write the new SHA
  into `nautilus/pypeit_pin.txt`, run `scripts/check_pypeit_pin.py`, and
  update the README pin; then image 0.2.11 is built (prompt 3, step 2).

### 2026-12-07 (Pin moved to `etc-fixes` `5cb039c` for image 0.2.11; build handed to the user)

Session on Claude Opus 5.5. The user committed and pushed the K-7 fix
(`5cb039c4ffce0e81fa77bb02c1f35d5a5b38fcb8` "30Ang fix" on
`origin/etc-fixes`: `sensfunc.py` +1 line, `test_sensfunc_ir_hydrogen.py`).

- `nautilus/pypeit_pin.txt` is now `5cb039c4ff...`. `check_pypeit_pin.py`:
  local checkout at the pin, 0 differing files, PASS.
- Version stays **0.2.11**: prompt 2 bumped it, and no image with that tag
  was ever built or pushed, so the README's "bump `__version__`" step is
  already done.
- Pin recorded in the README's section 4 "Today", in the design's
  `etc-fixes` commit list, and in the CHANGES.md 0.2.11 entry. That entry
  also gains the K-7 effect (K only), the batch/pilot row rule, the two K
  manifests and the H browser case of `etc_page_check.py`.
- Checks: pytest 157 passed; `validate_manifests.py` MANIFESTS OK;
  `check_docs.py` FAILED `['pin']` only: "README current image 0.2.10, pin
  54e68d7; pypeit_pin.txt 5cb039c". That is expected between the pin move
  and the push. It clears once the 0.2.11 row (digest) is added as
  **Current** and the three Job manifests point at 0.2.11.
- Learned: `build_image.sh` checks the pin against a treeless clone of the
  PypeIt remote, so the pin must be pushed (it is). A dirty keck-etcs tree
  records `<sha>-dirty` in the image: commit before the build.

### 2026-12-07 (Image 0.2.11 pushed and recorded; Job manifests repointed; pilot ready to launch)

Session on Claude Opus 5.5. The user built and pushed
`gitlab-registry.nrp-nautilus.io/profx/keck-etcs:0.2.11`, digest
`sha256:fe594ac0db341598d9ad3ef25c396033da8b90b5b5dbdc53848ddab2aa721932`,
from the clean commit `412c2ca`.

- `check_pypeit_pin.py --image 0.2.11`: PASS. The image's
  `KECK_ETCS_GIT_SHAS` is `{"pypeit": "5cb039c4ff...", "keck_etcs":
  "412c2ca"}` (not dirty).
- `night_job.yaml`, `validate_job.yaml`, `koa_download_job.yaml`: `image:`,
  the digest comment, `KECK_ETCS_IMAGE` and `KECK_ETCS_IMAGE_DIGEST` now
  point at 0.2.11. Both Jobs are still at 4 completions
  (`nights_pilot_K.csv`).
- `nautilus/README.md` table: the 0.2.11 row is **Current**; 0.2.10's
  marker is removed.
- Checks: `check_docs.py` ALL CHECKS PASS (the `pin` failure of the previous
  entry is cleared); `validate_manifests.py` MANIFESTS OK.
- Next: the user commits, stages the K reference, and launches the K pilot
  (download Job, then night Job, both from `nights_pilot_K.csv`). Then I
  sync, verify the 0.2.11 digest and pin `5cb039c` in each
  `run_manifest.json`, harvest, merge, freeze the K monitor lines, and
  write prompt 2 part 2.

### 2026-12-07 (Prompt #2 / S25b, part 2: K pilot run, verified, merged; K monitor lines frozen; eps_eff against TUBETEMP; a selection fix for 0.2.12)

Session on Claude Opus 5.5. The K pilot (`nights_pilot_K.csv`) ran on image
**0.2.11**, digest
`sha256:fe594ac0db341598d9ad3ef25c396033da8b90b5b5dbdc53848ddab2aa721932`,
PypeIt pin **`5cb039c`** (`etc-fixes`, K-7), keck_etcs `412c2ca`: 3 nights
succeeded, 2017-06-15 failed with `no trace` (exit 13). Pod logs are in
`$KECK_ETCS_DATA/runs/keck-etcs-nights/logs/20261207_pilot_K_index{0..3}.log`.

**The 2017-06-15 failure and the fix.** HD 133772 (HIP 73939) is in the 4"
bars in frames 0385 and 0388 (FWHM 2.2-2.3 px, S/N about 200). But the
long2pos_specphot plausibility cut (0.5-2x the median FWHM) used a plain
median of 4.86 px, pulled up by faint broad residuals, and dropped the
star. `reduce_standard.specphot_select` (new, factored out of the driver)
now takes the **S/N-weighted median**. Test:
`test_driver_specphot_select_sharp_star_among_broad_residuals`.
`scripts/mosfire/replay_specphot_selection.py` (new) replays both rules on
the 53 stored manifests with a specphot block. 2 change: 2017-06-15 K
(0 -> 2 frames) and 2016-05-30 H (a clouded, gate-failed night, +1 frame).
Local rerun (`run_night_local.sh nights_pilot_K.csv 3 --monitor`, image
0.2.11, working tree mounted): success, gates PASS, 379 s. The pod
products are parked as `20170615/K_pod_0.2.11_failed`. Note: the local
manifest records keck_etcs `412c2ca` with `keck_etcs_git_dirty` None,
although the mounted tree was uncommitted. The local runner does not see
the working tree's state. This row is to be replaced by the pod rerun on
0.2.12 (the bucket still has `no trace`).

**Verify.** `nautilus/verify_nights.py 20140601 20241224 20160108 --band K
--digest sha256:fe594ac0... --pin 5cb039c...`: ALL OK. Digest and pin
match; every product matches its sha256; the harvest rows exist.
`status_table.py` (bucket): the three nights `success`, 0.2.11/`5cb039c`,
gates True; 2017-06-15 K `no trace` until 0.2.12.
`verify_monitor.py` is J-only (it checks the S13 LSF rows) and was not
used, as in the H pilot.

**Status table:**

| Night | Standard | Run | Gates | Wall [s] | Peak [GiB] | Frames in 4" bars | thru_median | thru_common | zp_mid | Flag |
|---|---|---|---|---|---|---|---|---|---|---|
| 20121128 | HIP 17971 (A0V, ref.) | local (prompt 1) | PASS | | | 0.7" slit | | 0.235 | 19.136 | pwv_extrapolated, narrow |
| 20140601 | Feige 110 (WD) | pod 0.2.11 | PASS | 612 | 7.3 | 2 | 0.292 | 0.3115 | 19.416 | ok |
| 20160108 | HD 111744 (A0V) | pod 0.2.11 | PASS | 923 | **15.2** | 1 | 0.236 | 0.252 | 19.208 | ok |
| 20170615 | HD 133772 (A0V) | local 0.2.11 + fix | PASS | 379 | | 2 | 0.292 | 0.3121 | 19.427 | excluded_nonlinear |
| 20241224 | HD 79108 (A0V) | pod 0.2.11 | PASS | 918 | 8.5 | 2 | 0.291 | 0.3114 | 19.428 | pwv_extrapolated |

- **A0V against WD:** the A0V K zero point (HD 79108, 0.3114) agrees with
  Feige 110 (0.3115) within 0.1 percent, so D51 (A0V model scaled to 2MASS
  Ks) holds in K, well inside 20 percent.
- **2017-06-15 is nonlinear:** `check_std_peaks.py --band K` gives a raw
  p99.9 of 40.0k and 40.7k ADU (limit 26k), so the harvest flags it
  `excluded_nonlinear` and it stays out of the era products. Its 0.312
  still agrees with the others. The other nights peak at 5.9-12.3k.
- **2016-01-08 is 19 percent low because of pointing, not throughput.**
  `scripts/mosfire/specphot_frame_census.py` (new; sky-subtracted spatial
  profiles of each standard frame) shows the star **absent** from frames
  0569-0571 (peak/noise below 11; no star in any bar) and barely present
  in 0574 (1 percent of 0572's flux). The telescope put the star in the
  bars along the slit, but across the slit width it was outside for 4 of 6
  frames. The one frame used (0572) may be partly off its 4" bar too:
  0572/0573 (4" over 0.7") = 2.5, against 1.7 on 2014-06-01. Twilight (Sun
  above -18 deg, 06:22 HST) rules out clouds as the only cause. The gates
  pass it (one 4" frame suffices). The 3-MAD rule in `combine_throughput`
  should exclude it at prompt 3. A gate of at least 2 wide frames would
  have caught it; that is a question for prompt 3.
- **Memory:** 2016-01-08 peaked at 15.2 GiB of the night Job's 16 Gi limit
  (95 percent; 77 raw files). Raise the request/limit (e.g. 20Gi) before
  K batch 1, or expect OOM retries.

**K monitor lines frozen.** `select_monitor_lines.py 20121128 20140601
20160108 20170615 20241224 --band K --nlines 5`. The four pilot nights are
Ne/Ar-calibrated (4-7 percent of identified lines on OH wavelengths) and
are left out of rule 1; the 2012-11-28 reference decides it. Their on-sky
frames carry the measured OH lines, and their line-width rows come from
the Ne/Ar arcs (`line_lists`). Results:
- 144 OH_R24000 lines at least 100 A inside 19536-23991 A;
- rule 1: 15, rule 2: 23, rule 4: 113; all three: 4 (20276.033,
  20412.305, 21802.111, 21956.035; 0.7" raw peak 3.3k ADU, all pass
  rule 3);
- the 4 pair up in sub-windows 1 and 3 (the red half, thermal and water,
  has none), so rule 5 keeps **2: 20412.305 and 21956.035 A**.

File `keck_etcs/data/mosfire/monitor/monitor_lines_K.ecsv`, sha256
`c75dacd8c69044ea5b9b4b29029ea5b6ee41cd308aab996e0be2cbac0afb2fce`.
`MONITOR['monitor_lines']['OH']['K']` is set, and `test_mosfire_config`
checks it. If 2 lines are too few for the sky_scale, the other two passing
lines are an option for the user (a departure from rule 5).

**Thermal term.** `monitor.thermal_fit` wrote no row at all when every
continuum frame was in twilight (2014-06-01 at 04:30 HST, 2016-01-08 at
06:22 HST). It now writes a value-less night row flagged `twilight` (with
TUBETEMP), parallel to K-8's `noise_limited`. Test:
`test_thermal_fit_all_twilight_night_row`. Monitor rerun locally
(`harvest_sens.py monitor DATE --band K`) on the five nights: 182-241
rows, 0 `monitor_failed`. `list_thermal_monitor.py`: every night has
`tube_temp_C` on all rows, 40-60 `sky_continuum` rows and a night
`thermal_eps_eff` row:

| Night | eps_eff | err | TUBETEMP [C] | fit resid | frames | flag |
|---|---|---|---|---|---|---|
| 20121128 | 0.209 | 0.058 | 1.59 | 0.121 | 4 | ok |
| 20140601 | - | - | -1.65 | - | 0 | twilight |
| 20160108 | - | - | 0.76 | - | 0 | twilight |
| 20170615 | 0.179 | 0.053 | 1.69 | 0.295 | 6 | ok |
| 20241224 | - | - | 0.24 | - | 0 | noise_limited (1.45 s frames, K-8) |

Two fitted values (0.21, 0.18) at almost the same TUBETEMP (1.6-1.7 C), so
there is no lever on a T correlation yet (D60); batch 1's night frames are
needed. Both agree within their errors.

**Merge.** `harvest_sens.py --merge` of the five K harvests:
`standards.ecsv` 55 -> 60 rows (the 55 existing rows are unchanged, column
by column against HEAD), five curves `throughput/standards/*_K.ecsv`;
`calib_monitor.ecsv` 8858 -> 9963 rows (+1105 K; every J and H row of
these nights kept); `index.yaml` updated by the merge.

**Checks.** `pytest keck_etcs/tests`: 159 passed (`test_harvest`'s table
test now expects the K nodes 20500/21500/23000 and window 19800-23700).
`check_docs.py`: ALL CHECKS PASS. `verify_harvest.py`: **FAIL**, but not
on the K rows: both failures predate this work.
(a) The 17 H curves' `meta['row']['thru_curve_file']` still has the
pre-suffix name (`Feige110_20140601.ecsv` against the table's
`..._H.ecsv`), already so at HEAD.
(b) `job_name` is blank on locally reduced rows (the two 2012-11-28
references).
Not fixed here: (a) is a one-off rewrite of the 17 curve metas, (b) a rule
change for local rows. Say if you want either.

**Next (for the user):**
1. Commit (the selection fix, the twilight row, the K lines, the merged
   tables, the new scripts, this log).
2. Raise the night Job's memory to 20Gi (or tell me to) and build/push
   **0.2.12** (the selection fix is in `reduce_standard.py`, which the pod
   runs from the image).
3. Then prompt 3 (S25c): K batch 1 on 0.2.12. It reruns 2017-06-15 (`no
   trace` on the bucket) and replaces the local row.

**Learned about the repository:**
- Rule 5 of the monitor-line selection (one line per equal sub-window) is
  harsh in K: the passing OH lines cluster blueward of 2.2 um.
- Dawn standards are common in K. The thermal fit's twilight exclusion
  needs its own night row, or the night looks unprocessed.
- `run_night_local.sh` records the image's keck_etcs SHA even when the
  mounted working tree is dirty.
- `status_table.py` and `verify_nights.py` live in `nautilus/`, not
  `scripts/`. `verify_nights.py` takes `--band`. `verify_monitor.py` is
  J-only.

### 2026-12-07 (Night Job memory raised to 20Gi; version 0.2.12 for the build)

Session on Claude Opus 5.5. The user committed prompt 2 part 2.
- `nautilus/night_job.yaml`: memory request and limit go from 16Gi to
  **20Gi** (the K pilot's 15.2 GiB on 2016-01-08 was 95 percent of 16Gi).
  The sizing comment gains the K pilot peaks. `validate_job.yaml` stays at
  16Gi (validation nights are lighter). Parallelism stays at 4 (4 x 20Gi).
- `keck_etcs.__version__` is now 0.2.12, with `README.md` (text and CLI
  example) and `CITATION.cff` updated. `check_docs.py` checks both.
- The Job manifests still point at 0.2.11. They move to 0.2.12 once the
  user sends the digest, along with the README section 3 row.
- Checks: `check_docs.py` ALL CHECKS PASS; `validate_manifests.py`
  MANIFESTS OK; pytest 159 passed.

**Learned:** a version bump also has to update the README CLI line and
`CITATION.cff`, or `check_docs.py` fails.

### 2026-12-07 (Image 0.2.12 pushed and recorded; Job manifests repointed)

Session on Claude Opus 5.5. The user built and pushed
`gitlab-registry.nrp-nautilus.io/profx/keck-etcs:0.2.12`, digest
`sha256:24e1d2a7bd65089810d6bfac3c3bdec19ab8fe7983b8c7f8db4b5d053e7ef135`,
from the clean commit `f595fc5`.
- `check_pypeit_pin.py --image 0.2.12`: PASS. The image's
  `KECK_ETCS_GIT_SHAS` is `{"pypeit": "5cb039c4ff...", "keck_etcs":
  "f595fc5"}` (not dirty).
- `night_job.yaml`, `validate_job.yaml`, `koa_download_job.yaml`: `image:`,
  the digest comment, `KECK_ETCS_IMAGE` and `KECK_ETCS_IMAGE_DIGEST` point
  at 0.2.12. Completions stay at 4 (`nights_pilot_K.csv`) until prompt 3
  sets the batch.
- `nautilus/README.md` table: the 0.2.12 row is **Current**; 0.2.11's
  marker is removed.
- Checks: `check_docs.py` ALL CHECKS PASS; `validate_manifests.py`
  MANIFESTS OK.
- Next: the user commits; then prompt 3 (S25c, K batch 1 on 0.2.12,
  which reruns 2017-06-15 K).

### 2026-12-07 (Prompt #3 / S25c, part 1: K batch 1 prepared on image 0.2.12; launch waits for the user)

Session on Claude Opus 5.5. Answers checked: K-1 to K-8 are answered and
applied. Prompt 2 part 2 left three questions in its log with no
answer. They are now in the Q&A as **K-9** (single-frame
long2pos_specphot nights), **K-10** (2 or 4 K monitor lines) and **K-11**
(the pre-existing `verify_harvest.py` failures), each with a proposed
default. None blocks batch 1: K-9 (a) and K-10 (a) change nothing before
the combine, and K-11 is data-only.

- **Manifest.** `make_night_manifest.py batch1_K --band K --usable-wide`
  regenerates `nights_batch1_K.csv` byte-identical: 55 nights, 2014-02-13
  to 2024-12-30, with the pilot rows kept (`keep_pilot_rows`). The pod
  skips a night only when its bucket `run_manifest.json` has `status`
  success and passed gates. So 20140601, 20160108 and 20241224 skip, and
  **20170615 reruns** on 0.2.12 (`no trace` on the bucket), replacing the
  local row of part 2. That leaves 52 nights to reduce.
- **Jobs.** `koa_download_job.yaml` and `night_job.yaml`: `completions:
  55`. Parallelism stays at 2 (KOA) and 4 (nights, at 20Gi each). Image
  0.2.12 (`sha256:24e1d2a7...`, pin `5cb039c`, keck_etcs `f595fc5`).
  `validate_manifests.py`: MANIFESTS OK.
- **Expected.** About 15 min and 7-15 GiB per night, so 52 nights at 4 in
  parallel take about 3-4 h of reduction after the downloads.

**For the user (outward steps), in order:**
1. Commit (the Job completions, the Q&A, this log).
2. Optional (README section 6 step 1; the H batches skipped it): copy the
   manifest to `$KECK_ETCS_DATA/manifests/` and run `s3_sync.py push
   manifests`.
3. The download (README section 6, step 2): the ConfigMap
   `keck-etcs-koa-nights` from `nights_batch1_K.csv`, then delete and
   apply `koa_download_job.yaml`. Then `download_mosfire_night.py
   --collect keck-etcs-koa-download --to-s3`.
4. The reduction (step 3): the ConfigMap `keck-etcs-nights` from
   `nights_batch1_K.csv`, then delete and apply `night_job.yaml`.
5. Tell me when it finishes. Then I sync, verify (`verify_nights.py --band
   K --digest sha256:24e1d2a7... --pin 5cb039c...`), sweep the failures
   (section 7), back up, harvest and merge, and log batch 1.

### 2026-12-08 (Prompt #3 / S25c, batch 1: 48 of 52 nights reduced on 0.2.12; four failures diagnosed; a PypeIt fix in the long2pos wavelength transfer; merged)

Session on Claude Opus 5.5. The user launched the night Job from
`nights_batch1_K.csv` (ConfigMap sha256 `1dc1ba4b...` = the manifest).
Image 0.2.12 (`sha256:24e1d2a7...`), pin `5cb039c`, 55 completions,
parallelism 4. Wall time 21 h (mostly queueing; mean pod wall 1006 s,
longest 6741 s on 20170910).

**Outcome.** 48 nights `success`, 3 `skipped` (the pilot nights done on
0.2.11), 4 failed (indexes 19, 29, 30, 42). `verify_nights.py` on the 48:
ALL OK (digest, pin, product sha256, harvest rows). 2017-06-15's first
check failed on stale local sens files from part 2's local run (same size,
so the pull skipped them). Those are parked as
`20170615/K_local_0.2.11_fix`, re-pulled, and now OK; the pod's 0.2.12 row
replaced the local one. Memory peaks were at most **15.0 GiB** (20211027;
then 13.8, 13.2, 10.6), so 20Gi holds. No OOM kill was recorded.

**The four failures:**

| Index | Night | Standard | Status | Cause | Proposed |
|---|---|---|---|---|---|
| 19 | 20170213 | HD 111744 | no trace | the star is in **none** of the 12 standard frames (`specphot_frame_census.py`: peaks at most 19 ADU against 5400 for the same star at the same exposure on 2016-01-08); the telescope never put it in the slits | retire (data) |
| 29 | 20190615 | HD 210501 | no trace | the star is fine (10-12k ADU in both 4" bars, frames 0154 and 0157). The night has no long2pos_specphot flats; the borrowed plain `long2pos` flats light only the central bar (`bar split`: 1 of 7 traced), so no 4" bar has a slit or a flat | retire (no usable calibrations) |
| 30 | 20191230 | HD 18571 | **no status row** | the pod died without writing anything (no products, no run.log); pod and events have expired. Rerun **locally on image 0.2.12** (`run_night_local.sh nights_batch1_K.csv 30 --image 0.2.12`): success, 391 s, **peak 6.9 GiB** (docker stats every 5 s), gates PASS, thru_common 0.3191, `pwv_extrapolated`. So the cause was infrastructure (eviction or node), not memory | sweep |
| 42 | 20220313 | HD 109055 | reduce failed | `run_pypeit` crashed writing the WaveCalib: `inf` is not allowed in a FITS header. **A defect in our `etc-fixes` code** (`KeckMOSFIRESpectrograph.transfer_wavecal`). Bar 25 takes 27 lines from each 0.7" neighbor, the same 27. Sorted by pixel, the two copies of each line are adjacent, so half the consecutive wavelength differences are 0, and the median dispersion is 0. The RMS in pixels is then `inf`; the bar had no fit of its own, so the `inf` fit was kept | fixed in PypeIt; sweep on the next image |

**The PypeIt fix (uncommitted, in `/home/xavier/Projects/PypeIt/PypeIt`
on `etc-fixes`):**
- `pypeit/spectrographs/keck_mosfire.py`: a new
  `KeckMOSFIRESpectrograph.long2pos_line_dispersion(tcent, ids)` takes the
  median over pairs of distinct lines only; `transfer_wavecal` uses it and
  treats a non-finite RMS as a failed transfer, keeping the bar's own fit.
- New test `pypeit/tests/test_mosfire_long2pos_dispersion.py`: the old
  estimate is 0 on a duplicated list, the new one is right, plus the
  degenerate cases. 4 passed with the K-7 test.

Verified on the night itself (`pypeit14b` with the checkout,
`--skip-pin-check`; driver, sensfunc, gates, harvest): success, gates
PASS, bar 25 RMS 0.071 px, standard frames 0367 and 0370 in the 4" bars,
thru_common **0.3192**, `ok`. Side effect: on every two-neighbor bar the
old median included the zero differences, so the dispersion was
underestimated and the transferred fit's RMS in pixels overstated (it
is used only for reporting, the wave_rms gate and the keep-the-better-fit
choice). The fits themselves (in Angstrom) do not change. Batch-1 rows
from 0.2.12 can stay.

**Merge.** `harvest_sens.py --merge` of the 48 harvests: `standards.ecsv`
60 -> **107** rows (47 added, 2017-06-15 replaced); `calib_monitor.ecsv`
9963 -> 25971 rows. The two local reruns (20191230, 20220313) are **not**
merged: they wait for the sweep's pod products.

**K table now** (`scripts/mosfire/batch_summary.py --band K`, new):

- 52 K rows, 51 wide-slit, **44 wide-slit usable** (no `excluded_*`,
  `narrow` or `nofilter`): 19 in 2012-2016 and 25 in 2017-2025. Flags:
  `excluded_nonlinear` 7, `pwv_extrapolated` 23, `ok` 23, `narrow` 1.
- Era medians of `thru_median_common` (before `combine_throughput.py` and
  its 3-MAD rule): **2012-2016 0.3165** (MAD 4.9 percent, n 19; Feige 110
  0.3115, the only WD) and **2017-2025 0.3159** (MAD 2.6 percent, n 25).
  Both are inside 0.16-0.51, and K has no era step, unlike J.
- Low rows that the 3-MAD rule should take out: 20140213 (0.209), 20140606
  (0.203), 20160108 (0.252), 20220324 (0.211), 20220325 (0.231; a 4.5"
  bar). 20160107, the same star the night before, gives 0.305, which
  supports K-9's pointing reading of 20160108.
- S25c's ">= 10 wide-slit standards over >= 2 eras" is met.

**Sweep prepared:** `nautilus/manifests/sweep1_K.csv`, 2 rows (20191230,
20220313). 20170213 and 20190615 are left out as data failures; with
`night_failures.py` they would be retried once more.

**Next (for the user):**
1. Commit the PypeIt fix on `etc-fixes` (`keck_mosfire.py` and the new
   test), then tell me the SHA. I move the pin, rerun
   `check_pypeit_pin.py`, and you build **0.2.13**.
2. Commit here (the merged tables, `sweep1_K.csv`, `batch_summary.py`, the
   census fix, this log).
3. With 0.2.13: the ConfigMap `keck-etcs-nights` from `sweep1_K.csv`,
   `completions: 2` (I set it once 0.2.13 is recorded), then apply the
   night Job. Then I sync, verify, merge, and go on to the product
   (`combine_throughput.py --group K`), the thermal defaults, the excess
   curve and the validation.

**Learned about the repository:**
- A pod that dies outside the script (eviction or node loss) leaves no
  status row, and `night_failures.py` only reports it as "no status row".
  Kubernetes keeps neither pods nor events for a day, so a local rerun on
  the same image is the only diagnosis.
- The long2pos_specphot wavelength transfer was one coincidence away from
  a crash on every night where both neighbors identified the same lines.
- `s3_sync.py pull` skips same-size files, so local products of a rerun
  must be parked before pulling the pod's.

### 2026-12-08 (Pin moved to `etc-fixes` `486a92e` for image 0.2.13; build handed to the user)

Session on Claude Opus 5.5. The user committed the long2pos dispersion fix
(`etc-fixes` `5cb039c..486a92e`) and the batch-1 files here (`d51c5dc`).
- `nautilus/pypeit_pin.txt` = `486a92e6b7fb4dc2619f220b1bc8ae918207303f`;
  `check_pypeit_pin.py` (checkout mode): PASS.
- `nautilus/README.md` pin section, `docs/keck_mosfire_design.md`
  (`etc-fixes` list + "Image 0.2.13 is current"), `CHANGES.md` (0.2.13
  entry) updated; `keck_etcs.__version__` 0.2.13 with `README.md` and
  `CITATION.cff`.
- Checks: pytest 159 passed; `validate_manifests.py` OK; `check_docs.py`
  fails only `pin` (README current image 0.2.12 / `5cb039c` against the
  new pin), as at the 0.2.11 pin move; it clears with the 0.2.13 row.
- Next: the user commits and builds/pushes 0.2.13; I record the digest,
  repoint the Job manifests and set `completions: 2` for `sweep1_K.csv`.

### 2026-12-08 (Image 0.2.13 pushed and recorded; Jobs repointed; the K sweep ready)

Session on Claude Opus 5.5. The user built and pushed
`gitlab-registry.nrp-nautilus.io/profx/keck-etcs:0.2.13`, digest
`sha256:d86bc69b780f96e949ee661138ec43fe9f1811b2b9e20f5bf59ab78a27bc63a9`,
from the clean commit `747ce2e`.
- `check_pypeit_pin.py --image 0.2.13`: PASS; `KECK_ETCS_GIT_SHAS`
  `{"pypeit": "486a92e6b7...", "keck_etcs": "747ce2e"}`.
- `night_job.yaml`, `validate_job.yaml`, `koa_download_job.yaml` point at
  0.2.13 (image, digest comment, `KECK_ETCS_IMAGE`, `KECK_ETCS_IMAGE_DIGEST`).
  `night_job.yaml` `completions: 2` for `sweep1_K.csv` (20191230, 20220313).
- `nautilus/README.md`: the 0.2.13 row is **Current**.
- Checks: `check_docs.py` ALL CHECKS PASS (the `pin` failure cleared);
  `validate_manifests.py` OK.
- Next: the user commits and launches the sweep (ConfigMap
  `keck-etcs-nights` from `sweep1_K.csv`; the raw frames of both nights are
  already on the bucket, so no download Job). Then I sync, verify (digest
  `d86bc69b...`, pin `486a92e`), compare with the local reruns (0.3191,
  0.3192), merge, and go on to the K product.

### 2026-12-08 (Prompt #3 / S25c, sweep 1: 20191230 and 20220313 reduced on 0.2.13, verified, merged; K batches done)

Session on Claude Opus 5.5. The user launched the night Job from
`sweep1_K.csv` on image 0.2.13 (`sha256:d86bc69b...`, pin `486a92e`).
Complete 2/2 in 14 min.

- **Sync.** First, the local products of both nights were parked as
  `<night>/K_local_0.2.12_rerun` (the pull skips same-size files). Then
  `s3_sync.py pull mosfire/<night>/K` and `pull runs/keck-etcs-nights`.
- **Verify.** `verify_nights.py 20191230 20220313 --band K --digest
  sha256:d86bc69b... --pin 486a92e...`: **ALL OK**. Both nights: image
  0.2.13, 7 products match their sha256, one harvest row each.
  - 20191230: wall 671 s, peak 8.1 GiB.
  - 20220313: wall 740 s, peak 8.1 GiB.
- **Against the local reruns** (`thru_median_common`):

  | Night | Pod 0.2.13 | Local | Difference |
  |---|---|---|---|
  | 20191230 | 0.31890 | 0.31906 (image 0.2.12) | -0.05% |
  | 20220313 | 0.32004 | 0.31921 (checkout) | +0.26% |

  The differences come from the PWV fit (0.64 against 0.66 mm, and 1.74
  against 1.46 mm), which is inside the night-to-night scatter.
  20220313's bar-25 transfer now runs in the pod, so the PypeIt fix
  works in the image.
- **Merge.** `harvest_sens.py --merge` of the two harvests:
  `standards.ecsv` 107 -> **109** rows, plus two curves;
  `calib_monitor.ecsv` 25971 -> 26448 rows (+230 and +247);
  `index.yaml` updated.
- **K table** (`batch_summary.py --band K`): 54 rows, 53 wide-slit,
  **46 wide-slit usable**. Era medians before the 3-MAD rule:
  - 2012-2016: **0.3165** (MAD 4.9%, n 19);
  - 2017-2025: **0.3161** (MAD 2.4%, n 27).
- **Checks.** pytest 159 passed; `check_docs.py` ALL CHECKS PASS.
- **Batches.** K batches are done: 46 usable wide-slit rows over two
  eras. 20170213 and 20190615 are retired as data failures (see batch 1).
  The census has no 2025-on K standards, so that era falls back as in H.
  I go on to the product.

### 2026-12-08 (Prompt #3 / S25c: K product, trend and thermal defaults done; K fixture and XTcalc comparison; excess curve and validation wait for the validation nights)

Session on Claude Opus 5.5. K-9, K-10 and K-11 are still unanswered, so
the defaults stand: (a), (a), and K-11 not applied (it is data-only).

**Product.** `combine_throughput.py --group K --dev`:

- `mosfire_thru_K_2012-2016.ecsv`: 16 standards, 3 `excluded_3mad`;
  band median 0.317 over 19800-23700 A.
- `mosfire_thru_K_2017-2025.ecsv`: 22 standards, 5 excluded; 0.319.
- The `excluded_3mad` rows: HD 114381 2014-02-13, HD 189920 2014-06-06,
  HD 111744 2016-01-08 (K-9's pointing night: the 3-MAD rule takes it,
  as K-9 (a) expected), HD 47944 2018-01-09, HD 65158 2020-11-26, HD
  97516 2022-02-23, HD 74721 2022-03-24 and 03-25.
- No 2025-on standard, so that era falls back to 2017-2025 with a
  warning.
- `compute` now uses these curves for K. Tests: K now runs on its era
  curves as H does; Y is the only band left on placeholder throughput.

**Trend.** `plot_throughput_trend.py --group K` writes
`docs/figures/mosfire_throughput_trend_K.png`.

- Era medians of `thru_common`: 0.3174 (n 16, MAD 2.4%) and 0.3191 (n 22,
  MAD 1.2%).
- Slopes: -0.57 +- 1.53 and +0.09 +- 0.14 % per year.
- zp_mid: 19.442 and 19.448.
- Residuals: PWV 1.6 sigma, airmass 0.4 sigma.
- No era step in K.

S25c verify: 38 wide-slit standards in the curves over 2 eras (>= 10);
era medians inside 0.16-0.51.

**Thermal defaults.**

1. **T_sys correction (K-6).** The pods converted `sky_continuum_above`
   with the provisional XTcalc K curve (`cards['tsys']` says so), since
   no K era curve existed yet.
   - `scripts/mosfire/retsys_thermal_rows.py` (new) rescales those rows
     per 100 A bin by T_prov/T_era (filter-free; the filter cancels):
     1.04-1.18, median 1.12. In the last bin the ratio is held at the
     era curves' end (23923 A).
   - Checked against an exact recomputation of 2022-03-13 from the raw
     frames (`harvest_sens.py monitor`): the bins agree within 1%,
     except the last two (1.5% and 5%). The night's eps_eff is 0.250
     against 0.252.
   - 2019-10-13 (not on the bucket; the old harvest is kept as
     `harvest_pre_S25c/`) was recomputed from its raw frames.
   - Every K night was refitted (`fit_thermal_continuum.py --monitor`)
     and merged into `calib_monitor.ecsv` (26448 -> 26630 rows; +182 for
     2019-10-13). Only K `sky_continuum_above` and thermal rows changed;
     `standards.ecsv` was kept byte-identical.
2. **Two of my own mistakes, both repaired before the merge.**
   - The first rescale assigned the longer JSON into ECSV's fixed-width
     `cards` column, which truncated it and lost `floor_sigma` (the
     noise cut). The rows were restored from the merged table and the
     script now edits the column as a list.
   - That restore turned masked `cards` cells into `'0'` (2191 cells);
     they were masked again.
   - A class-by-class diff of `calib_monitor.ecsv` against its
     pre-session state confirms the result.
3. **Bug fix.** `fit_thermal_continuum.py --monitor` crashed in its
   summary print on twilight or noise-limited nights, after writing the
   file. Fixed.
4. **The defaults.** `scripts/mosfire/thermal_defaults.py` (new) reads
   the merged table and writes `mosfire/monitor/thermal_defaults_K.json`
   and `docs/figures/mosfire_thermal_eps_K.png`.
   - 55 nights with a night row: 21 fitted, 33 twilight-only, 1
     noise-limited (20241224).
   - One 3-MAD pass per era (raw MAD, as `combine.py`):
     - **2012-2016: 0.240** (6 of 7 kept; 20160123 at 0.80 excluded);
     - **2017-2025: 0.212** (12 of 14 kept; 20200101 at 0.30 and
       20220325 at 0.11 excluded).
   - The overall median is 0.228. The 2025-on era takes `eps_eff` = 0.212
     (nearest era, as for throughput).
   - **No correlation with TUBETEMP:** -0.001 +- 0.004 per K (0.3 sigma)
     pooled; per era -0.007 +- 0.010 and -0.0005 +- 0.004.
   - **At fixed TUBETEMP, eps_eff scatters by 14%** (0.032).
     2022-03-24 (0.134) lies outside the 3-MAD band about the line. It
     and 03-25 are both low-throughput nights, cause unknown. This is
     stated in the design.
   - **T_amb: 1.42 C**, the median TUBETEMP of the 475 on-sky K frames.
     The 5-95% range is -2.5 to +3.7 C, the full range -5.5 to +4.9 C;
     over those ranges the term moves -28/+20% and -44/+32%, about 8%
     per degree.
5. **Self-consistency.** `THERMAL_MIN_SNR` is referred to `eps_eff`.
   After `eps_eff` went to 0.212 I refitted once more: 2012-11-28 gained
   two frames (0.204 -> 0.239). The 2012-2016 median moved 0.225 ->
   0.240; nothing else changed. A further pass changes nothing, because
   the cut does not use the era values.
6. **Where the values go.** `THERMAL` in `mosfire.py`:
   - `eps_eff_by_era` {2012-04..2016-09: 0.240, 2017-02..2025-02: 0.212};
   - `eps_eff` 0.212; `T_amb_K` 274.57;
   - `T_amb_range_C` (-5.52, 4.86) and `T_amb_p05_p95_C`;
   - `provisional` False, with provenance.

   The schema `ambient_temp_C` description and the WMKO note give the
   spread honestly, including the 14%; the warning list no longer has
   "provisional thermal". `test_thermal_background_d60` was updated.
7. **Fixtures.** They moved through the thermal term (K-2 (a)):
   - `thermal_e` rose 20-33% in J, J2, line and H;
   - H's `sky_e` is identical, because its excess curve holds the
     thermal part;
   - J and line `sky_e` moved by at most 1.4e-5 at 1.35 um, and the S/N
     medians by under 1e-7.

   I regenerated them with a CHANGES note, as K-5 (a) decided. S25c's
   "other bands' fixtures unchanged" therefore holds for every number
   except `thermal_e` and the 1e-5 red-end `sky_e` of J.

**K fixture.** `reference_K.json` from `examples/K_point.json`, added to
`FIXTURES`. K = 20 AB, 0.7", 4 x 120 s: S/N per pixel 1.71. Warnings:
no K excess curve yet; era fallback; throughput held at the edge above
23923 A.

**XTcalc for K.** `compare_xtcalc.py --band K` writes
`xtcalc_{comparison,attribution}_K.ecsv` under
`$KECK_ETCS_DATA/external/xtcalc/comparison/`.

- The PDF worked example still passes (S/N within 10%).
- Ours/XTcalc: 0.46 through 0.7", 0.55 through 1.0".
- XTcalc's K thermal handling: there is no term. Its May-2012 measured
  K sky holds the thermal emission.
- The attribution gained explicit steps "+ continuum excess (D61)" and
  "+ thermal grey body (D60)". At K = 20 through 0.7": Gemini alone x1.94,
  then thermal x0.551, a net x1.07. So the fitted term reproduces
  XTcalc's measured K sky to within about 10%. The large remaining steps
  are the slit and aperture loss (0.56), the extraction pixels (0.81)
  and the throughput (0.92).
- The J and H tables were not regenerated. They will gain the two rows,
  no-ops for J, at their next run.

**K sky-excess curve: machinery done, curve not written.**
`measure_sky_excess.py` adds the D60 grey body (era eps_eff at the
frame's TUBETEMP) to the model when `--subtract-thermal` is set (default
for K), and writes `thermal_subtracted: true` plus the parameters into
the meta, which `etc.py` already honours.

- The K sample has almost no long frames: of the 2194 frames in the K
  run manifests (flats and arcs included), only 2 on-sky
  frames are >= 60 s (Per-emb 25, 2 x 119 s, 2019-10-13). The standards'
  1.5-9 s long2pos frames are what H showed cannot measure the floor.
- Trial on 2019-10-13 (`--no-write`; 1.5" slit, Moon full and 68 deg
  up): the non-thermal excess is about 1 Gemini unit (band median 1.12;
  2.2-4.7 at the blue edge below 2.0 um). At 2.30-2.40 um the thermal
  model matches the 20-40 unit floor within +-1.5 units.
- As in H, the curve should come from the validation night's long
  science frames.

**Validation: waits for the launch.** `nights_validation_K.csv` (20201209
GD153 / z7_J0313-1806, 20210418 P330E / z7_J1342+0928; both 1" long
slit, `spec2d = 1`) is not on the bucket. Both nights need the download
Job, then a night Job (image 0.2.13 has `--findobj-snr` and the advisory
`thru_median` gate for narrow standards). The fallback (Per-emb 25,
2019-10-13) has no K sensfunc of its own.

**9.8 checklist lines for K (the design has "K as built, in part"):**

| Item | Status | Detail |
|---|---|---|
| 1. Trend table and plot | done | 38 standards over 2 eras; medians 0.317 and 0.319; MAD 2.4 and 1.2% |
| 2. compute(), fixture, XTcalc, thermal term | done | `reference_K.json`; ours/XTcalc 0.46-0.55; per-era thermal defaults |
| 3. Validation (20%; 2.30-2.40 um continuum within 30%) | pending | the validation nights |
| 4. Footprint, LSF, monitor lines | done | S23d footprint and 0.7" LSF; K monitor lines frozen in prompt 2 |
| 5. Sky-excess curve | pending | machinery and trial done; warning in place |
| 6. Design "as built" | in part | 9.5 S25c paragraph; 9.8 "K as built, in part" |

**Checks.** pytest 162 passed (3 deselected); `check_docs.py` ALL CHECKS
PASS; `validate_manifests.py` OK; all 5 fixtures unchanged after
regeneration.

**Next (for the user):**
1. Commit.
2. Launch the K validation nights (no image build needed): the download
   Job, `--collect`, then a night Job under its own name. The commands
   are in the session reply, and in README section 7's validation-night
   recipe with K for H and `completions: 2`.
3. Then I sync, verify (0.2.13 digest and pin), harvest the narrow
   standards, run `validate_j0841.py --band K` and the 2.30-2.40 um
   continuum check, run `measure_sky_excess.py --band K` on the long
   frames, regenerate `reference_K.json`, and finish the 9.8 K lines.

**Learned about the repository:**
- ECSV string columns read back fixed-width: editing a cell in place
  truncates silently. Edit as a list and replace the column.
- The thermal noise cut (`THERMAL_MIN_SNR`) depends on the instrument
  default `eps_eff`. Changing the default changes which frames qualify,
  so refit after changing it.
- Most K standards are dawn or dusk frames: 33 of 55 nights have only
  twilight continuum frames.
- `harvest_sens.py --merge` re-orders `standards.ecsv` rows on a re-merge
  (same content), so restore the file to keep a clean diff when only the
  monitor changed.

### 2026-12-09 (Prompt #3 / S25c: K validation nights; the K validation passes; K sky-excess curve shipped; reference_K.json refrozen; prompt 3 complete)

The user launched the KOA download (`keck-etcs-koa-download`, Complete
2/2 in 3 min) and the night Job `keck-etcs-nights-validation-k` (image
0.2.13). It finished Failed 1/2: index 0 (20201209) stopped in 34 s with
`no calibs`, and index 1 (20210418) succeeded in 5571 s with a 14.2 GiB
peak.

**20201209 cannot be reduced** (`scripts/mosfire/check_night_flats.py`,
new). Its 14 K "flats" are dome flats: 0003-0009 are lamp-on (median
about 11300 counts) and 0010-0016 lamp-off (about 100). The dome lamp is
not in the MOSFIRE header (`FLATSPEC = 0`), so KOA tags all 14
`flatlampoff` and PypeIt types them `arc,standard,tilt`; that is
`reduce_standard.py`'s "no lamp-on flats with filter K". More to the
point, all 14 are through `LONGSLIT-3x0.7` (about 23"), while the
J0313-1806 science (4 x 179 s) is through `LONGSLIT-46x0.7` and GD153
through `LONGSLIT-46x1`. No flat matches either, so the night is dropped.
`make_night_manifest.py validation` counted "flats 14" without checking
the lamp state or the mask. One K validation night is required (9.7), so
2021-04-18 carries it.

**Step 1: sync, verify, harvest, merge (user's commit `40b80ac`).**

- `s3_sync.py pull mosfire/20210418/K` (546 files, 10 GB) and
  `pull runs/keck-etcs-nights-validation-k`.
- `verify_nights.py 20210418 --band K --digest sha256:d86bc69b...
  --pin 486a92e...`: ALL OK (7 products match their sha256, one harvest
  row).
- Harvest: P330E (CALSPEC `p330e_stiswfcnic_006`) on the 1" slit, 2 x 29
  s, flag `narrow`, `thru_median_common` 0.235 (era 0.319, ratio 0.74;
  H's off-centre GD153 was 0.52).
- The pod converted the K floor with the provisional XTcalc curve (0.2.13
  predates the K era curves). `retsys_thermal_rows.py 20210418 --refit`:
  540 rows, ratio median 1.116 (1.04-1.17). Night eps_eff 0.223 ->
  **0.253 +- 0.012** (52 frames of 179 s, TUBETEMP -1.0 C).
- `harvest_sens.py --merge`: `standards.ecsv` 109 -> 110,
  `calib_monitor.ecsv` 26630 -> 28836 (every earlier row identical; 71
  rows tied on the sort key swap places).
- `combine_throughput.py --group K --dev` rewrote only timestamps
  (`narrow` rows take no part), so the two era curves and their
  `index.yaml` entries were restored from HEAD.

**Thermal defaults: the validation nights left out (the user's decision).**
With 2021-04-18 in the sample, 2017-2025 moved from 0.212 to 0.234 and
the frame-weighted T_amb from 1.42 to 0.92 C. The night itself is not
the cause: it raises the clip centre, so the one-pass 3-MAD rule keeps
2020-01-01 (0.303) and drops 2022-03-24 (0.134). `thermal_defaults.py`
now leaves out the nights of `nights_validation_K.csv`
(`--validation-manifest`, `--no-validation-exclusion`). Its output
equals the committed JSON exactly, apart from the new
`excluded_validation` key. The design's S25c paragraph records the
sensitivity.

**Step 2: K validation** (`validate_j0841.py`).

- The pod extracted two objects per frame: a star at about 909 px (S/N
  about 13 per pixel per frame, FWHM 0.34") and, 112 px (20") away, the
  quasar (S/N about 1.7, at the slit centre in the A frames). They move
  together through the dithers. The star's S/N falls from 14 to 5.6 and
  its FWHM grows to 0.6" over the sequence. In 0198-0199 only the star
  was extracted.
- New options: `--object faintest` (a frame with fewer than two objects
  stops the run) and `--seeing-from brightest`. Every extracted object
  is now masked in the measured sky.
- For K the ETC runs at the night's median TUBETEMP, and the summary
  gains `thermal`. The J-style between-line mask finds no pixels above
  2.3 um (the ETC sky there is everywhere above 1.25x the band median),
  so the floor is the monitor's: the 10th percentile per 100 A, median
  over the 10 bins. The 30 percent check enters the exit code.
- Defaults (`first`, `target`) leave J and H unchanged; their records
  were not rerun.
- Run: 46 frames (0152-0197), `--sens-scale era` (factor 1.35, rms 2.5
  percent), 0.7" slit (the science mask is `LONGSLIT-46x0.7`; the
  standard used 1"), seeing 0.365", intrinsic K = 20.16 AB, airmass
  1.08, PWV 1.79 mm.

  | | before the excess curve | with it |
  |---|---|---|
  | ETC/measured, band (20%) | 1.160 | **1.049** |
  | ETC/measured, between OH lines (10%) | 1.201 | **1.048** |
  | thermal floor 2.30-2.40 um, meas/ETC at -1.0 C (30%) | 1.141 | **1.089** |
  | same at the default 1.42 C | 0.956 | 0.919 |
  | sky between lines, meas/model | 1.62 | 1.15 |
  | OH lines meas/Gemini | 1.00 | 0.98 |
  | signal ETC/measured | 1.019 | 1.019 |

  The pre-curve record is in `20210418/K/validation_S25c_no_excess/`.
- **The coadd S/N against the frames in quadrature** (9.85 against
  11.47, a 14 percent gap; H had 1.5): `check_coadd_noise.py` (new) shows
  the coadd and the frames both quote errors 5-10 percent above their
  pixel scatter (robust chi sigma 0.90-0.95). In a clean window the
  coadd's ivar is 0.96 of the sum of the frames' ivar, and its S/N
  (13.96) matches the frames combined (13.49 in quadrature of medians,
  14.23 with optimal weights). The gap is the quadrature statistic: a
  sum of squared per-pixel S/N carries each frame's noise squared,
  biased high by about sqrt(1 + 1/SNR_frame^2), 1.15-1.2 at 1.7 per
  frame. The criterion uses the coadd. Noted in the validator docstring.

**Step 3: K sky-excess curve (user's commit `b3d373b`).**
`measure_sky_excess.py --thermal-eps {night,era}` (default `night`)
subtracts the night's own fitted eps_eff from the merged monitor (else
the era value). The defaults were fitted on the same 2.30-2.40 um floor,
so the curve is about zero there by construction. With the era value,
the night's +19 percent would have stayed in the curve and been added
on every night. `sky/mosfire_sky_excess_K.ecsv`:

- band median **1.11** Gemini units (split-half error 0.02; night median
  0.81);
- 54 frames: 52 x 179 s from 2021-04-18 (dark) and 2 x 119 s from
  2019-10-13 (Moon full), per night 0.9 and 0.8;
- 9.35e6 column-seconds; largest at 1.96-2.00 and 2.10-2.12 um (2-3
  units); -1 to +2.6 per bin above 2.28 um;
- eps_eff per night in the meta (0.222, 0.253).

`compute` for K uses it and no longer warns.

**Step 4: `reference_K.json` refrozen** (`regen_regression_fixtures.py
--regen`, note in CHANGES): S/N per pixel 1.713 -> 1.524, `sky_e` up by
a median 18 percent (1.0-3.2x), saturation updated, the no-excess
warning gone. `signal_e` and `thermal_e` are unchanged; J, J2, line and
H are byte-identical.

**Step 5.** CHANGES Code bullet "K validation and K sky-excess curve";
design 9.5 (the validation-night exclusion and its sensitivity) and 9.8
"K as built" (items 1-5; item 1 now counts 55 K rows, 2 `narrow`).

**S25c verify.** 38 wide-slit standards in the K curves over 2 eras
(>= 10 over >= 2); band medians 0.317 and 0.319 (within 0.16-0.51); the
J, J2, line and H fixtures are unchanged by this session; `check_docs.py`
ALL CHECKS PASS; pytest 162 passed (3 deselected);
`validate_manifests.py` MANIFESTS OK.

**9.8 checklist lines for K:**

| Item | Status | Detail |
|---|---|---|
| 1. Trend table and plot | done | 38 standards over 2 eras; medians 0.317 and 0.319; MAD 2.4 and 1.2% |
| 2. compute(), fixture, XTcalc, thermal term | done | `reference_K.json` (1.52 per pixel); ours/XTcalc 0.46-0.55 (before the excess curve); per-era thermal defaults, validation nights excluded |
| 3. Validation (20%; 2.30-2.40 um continuum within 30%) | done | 2021-04-18 J1342+0928: 1.049 band, 1.048 between lines, floor 1.089; 20201209 not reducible (no matching flats) |
| 4. Footprint, LSF, monitor lines | done | S23d footprint and 0.7" LSF; K monitor lines frozen in prompt 2 |
| 5. Sky-excess curve | done | 1.11 Gemini units, night's thermal term subtracted; `compute` uses it |
| 6. Design "as built" | done | 9.5 S25c paragraphs; 9.8 "K as built" |

**For the user:**
1. Commit:
   - `CHANGES.md`
   - `docs/keck_mosfire_design.md`
   - `keck_etcs/tests/data/reference_K.json`
   - this log
2. Not done here: the Sphinx pages (calibration, validation, sky excess,
   XTcalc) still describe H only. For H they were a separate prompt
   (S24c-style). The XTcalc K tables predate the excess curve; rerunning
   `compare_xtcalc.py --band K` would update the sky step.
3. K-9, K-10 and K-11 remain unanswered; their defaults stand.

**Learned about the repository:**
- MOSFIRE dome flats do not record the lamp in the header. KOA's
  `flatlampoff` and PypeIt's typing both follow the header, so a night's
  flat count says nothing about lamp state or mask. The census should
  check both against the science and standard masks.
- Observers sometimes put a brighter reference star on the slit with a
  faint target. The validator's first-object rule then picks the star,
  so check the spec1d object table before validating.
- The frames-in-quadrature S/N is a biased estimator for faint frames.
  The coadd is the measurement.
- The one-pass 3-MAD clip over about 14 nights is order- and
  sample-sensitive: one added night can swap two others and move a
  median by 10 percent (as H-5 found for the throughput rows).
- The thermal defaults and the excess curve must be built on the same
  floor definition; otherwise one double-counts the other.

### 2026-12-09 (Prompt #4: the K-band report, a separate docs page with figures; K-11 (a) applied; prompt 4 complete)

Session on Claude Opus 5.5.

**Answers used.**
- K-9 (a): no new gate for nights with one usable frame. The 3-MAD rule
  handles them (2016-01-08 is `excluded_3mad`); the report names them.
- K-10 (a): the 2 K monitor lines (20412.305, 21956.035 A) stay.
- K-11 (a): applied with `scripts/mosfire/fix_harvest_meta_k11.py` (new;
  dry run by default, `--apply` writes):
  - 18 curve metas rewritten so `meta['row']` matches `standards.ecsv`:
    17 H curves (`thru_curve_file` gains `_H`; HIP17971_H `job_name` too)
    and `HIP17971_20121128_K.ecsv` (`job_name`);
  - `job_name = local` on the two 2012-11-28 rows;
  - `index.yaml` sha256 and time of `standards.ecsv` updated; the header
    comment is kept.
  No number changes. `verify_harvest.py` now fails on one row only: HD
  109055 2022-03-12 K has blank `sampmode` and `numreads` (check 1). The
  raw frames are not local, so the cause in the 0.2.12 harvest is not yet
  traced. Left open, and named in the report.

**Report.**
- `reports/Keck_MOSFIRE_K_report_20261209.md` (new). It follows the H
  report section by section, plus section 5 on the thermal term (D60),
  12 sections in all.
- `docs/results_K.md` (new, an `{include}` stub like `results_H.md`) is
  in the "Calibration and validation" toctree of `docs/index.md`, and the
  intro names the K report.
- Figures: `scripts/mosfire/make_report_K.py` (new, from
  `make_report_H.py`) writes `reports/figures/mosfire_K_{era_throughput,
  monitor,sky_excess,validation,xtcalc_comparison,etc_example}.png` and
  prints every table. The report also uses
  `docs/figures/mosfire_throughput_trend_K.png` and
  `mosfire_thermal_eps_K.png`.
  - The monitor figure has a fourth panel: night eps_eff with the era
    defaults, and the validation night marked.
  - The sky-excess plot uses a symlog axis.
  - The ETC example puts K beside H and J.
- A local Sphinx build (`KECK_ETCS_DOCS_ALLOW_PYPEIT=1`, scratch output)
  renders `results_K.html` with all 8 figures.

**XTcalc K comparison rerun** with the K excess curve
(`compare_xtcalc.py --band K`; outputs under `$KECK_ETCS_DATA`, not in
git). At K = 20 AB, keck_etcs/XTcalc is now 0.408 (0.7") and 0.498
(1.0"); it was 0.459 and 0.555 before the excess curve. The attribution
gains the excess step (x0.78 at K = 20). Gemini alone x1.94, then the
excess x0.78 and the thermal term x0.62, give net x0.93 against XTcalc's
measured 2012 sky.

**Found while writing:**
- **The K monitor's OH ratios are biased high by the thermal continuum.**
  `monitor.line_fluxes` sums the total flux in a fixed window with no
  continuum subtraction (`continuum=False`), and so does the Gemini side.
  In K the window also holds the thermal continuum and the excess, which
  the Gemini model lacks. On 2021-04-18 the monitor gives 1.50 and 2.42 at
  the two lines; the validation's sky measurement gives 0.99 and 1.02 at
  the same lines. The night medians run 0.7-3.7 (median 1.84). J and H are
  unaffected (H's monitor agreed with its validation). Not changed here.
  The report says the K ratio is not a `sky_scale`. The fix is a
  continuum-subtracted window for K, or the thermal term and the excess in
  the model.
- **A shape outlier among the used standards.** HD 109055 2016-01-23 has a
  normal band median (0.318) but 0.03 at 1.95 um. D22 tests band medians
  only. `scripts/mosfire/era_curve_leave_one_out.py` (new) shows that
  leaving out any one used standard moves the 2012-2016 curve by at most
  0.35 percent and the 2017-2025 curve by at most 0.15 percent, so the
  pixel-wise median absorbs it. No change.
- A mistake of mine, recorded for the next band: I first read
  `lsf_measurements.ecsv` with a non-existent `band` column, and nearly
  wrote that the K LSF was provisional. The column is `filter`, and
  `lsf_fwhm_pix(0.7, 'K')` returns the measured 2.6135 px.

**CHANGES:** the entry "K report and harvest bookkeeping".

**Checks:**
- `pytest keck_etcs/tests`: 162 passed.
- `check_docs.py`: ALL CHECKS PASS.
- `validate_manifests.py`: MANIFESTS OK.
- `verify_harvest.py`: FAIL on the one blank `sampmode` row above only.

**For the user to commit:**
- the report: `reports/Keck_MOSFIRE_K_report_20261209.md` and
  `reports/figures/mosfire_K_*.png` (6);
- the docs: `docs/results_K.md` (new) and `docs/index.md`;
- the scripts: `scripts/mosfire/make_report_K.py`,
  `fix_harvest_meta_k11.py` and `era_curve_leave_one_out.py`;
- the K-11 data changes: `keck_etcs/data/index.yaml`,
  `keck_etcs/data/mosfire/throughput/standards.ecsv`, and the 18 curves
  under `throughput/standards/`;
- `CHANGES.md` and this log.

**Learned about the repository:**
- A docs page per band costs two lines: an `{include}` stub with
  `:relative-docs: ../` and `:relative-images:`, plus a toctree entry.
  Report images can live in `reports/figures/` or `docs/figures/`.
- `docs/conf.py` refuses to build when PypeIt is importable;
  `KECK_ETCS_DOCS_ALLOW_PYPEIT=1` allows a local preview in `pypeit14b`.
- Monitor statistics designed in J (total flux in a window) can change
  meaning in a band with a strong continuum. Each monitor quantity should
  be re-checked against an independent measurement when a band is added.
- `lsf_measurements.ecsv` keys bands by `filter`; `standards.ecsv` does
  the same.
