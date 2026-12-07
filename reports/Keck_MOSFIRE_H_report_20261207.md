# Keck/MOSFIRE H-band throughput and exposure-time calculator: report

*2026-12-07. J. Xavier Prochaska and Claude (Opus 5.5).*

*Versions: keck_etcs 0.2.11; H products `mosfire-2026.10-dev` (they join the
Y/H/K calibration tag `mosfire-YYYY.MM` at the release step, S27); reductions
on Nautilus images 0.2.7-0.2.10 (PypeIt `etc-fixes` pins
`b0447b7`-`54e68d7`).*

*Companions:*

- the J-band report, whose structure this one follows: [J-band results](results.md);
- the design and its decisions: `docs/keck_mosfire_design.md`, section 9
  (other bands) and 9.8 (definition of done);
- the release record: `CHANGES.md`;
- the WMKO interface: `docs/wmko_api_note.md`;
- the operator guide: `nautilus/README.md`;
- the work log: `claude_prompts/keck_mosfire/keck_mosfire_prompt_H.md`.

*Figures in `reports/figures/mosfire_H_*.png` and every table below are made
by `scripts/mosfire/make_report_H.py`; the trend figure in `docs/figures/` by
`plot_throughput_trend.py --group H`.*

## Summary

- **Throughput.** We measured MOSFIRE's end-to-end H-band throughput
  (telescope + spectrograph + detector, filter divided out) from 33 KOA
  standard-star nights in 2014-2024 plus two reference nights, all reduced
  by us with PypeIt.
  - 22 standards enter the era curves, 9 in 2012-04..2016-09 and 13 in
    2017-02..2025-02.
  - The median filter-free throughput over 14900-17800 A is **0.334 and
    0.329** in the two eras. There is no H standard after 2025-04 yet; that
    era uses the 2017-2025 curve, with a warning.
  - No change from era to era beyond the 2-2.5 percent scatter between
    standards, and no measurable trend within an era (+0.2 +- 0.5 percent
    per year in 2017-2025).
  - The curves are **9-10 percent below** XTcalc's 2012 H efficiency (with
    XTcalc's own mirror reflectance, 0.94^2).
- **Validation.** On the quasar J1532+2237 (2022-01-11, 8 x 179 s ABBA,
  1" slit, H = 18.22 AB), the ETC predicts **0.814** of PypeIt's measured
  S/N over the band and **0.913** between OH lines. Both pass (criteria 20
  and 10 percent). The night's sky was darker than the model (OH lines at
  0.29 of the Gemini mean); with the night's own sky level the ratios are
  0.88 and 0.98.
- **Sky continuum.** Between the OH lines the H sky is **1.0 Gemini unit
  above the Gemini model** (measured floor 1.5, model 0.46): the
  Maihara continuum. This excess is now part of every H prediction (D61).
- **XTcalc.** keck_etcs predicts 0.70 of XTcalc's S/N through a 0.7" slit
  and 0.81-0.86 through 1.0". The largest steps are the slit and aperture
  loss XTcalc omits (x0.56-0.67) and XTcalc's 2012 MOSFIRE sky, which is
  brighter than ours between the lines (x1.2-1.8 the other way).
- **New in the ETC for H:** the saturation fraction
  `saturation.frac_pix_nonlinear_1pct` (D62), the measured H LSF at 0.7",
  the measured H footprint, and the thermal term (D60, at most 4 percent of
  the sky at the red edge of H).
- **Main open systematics:**
  - the sky-excess curve rests on one night;
  - the 2025-04.. era has no H standard;
  - the only white dwarf on a wide slit is Feige 110 (2014); the 2017-2025
    era rests on A0V stars alone;
  - short (1.45 s) CDS frames carry an electronic pedestal that biases any
    sky measurement made on them.

## 1. Data and method

The method is the J method (design sections 4 and 5), generalised per band
(design section 9). What differs in H is listed here.

**Sample.** The KOA census (`scripts/koa/search_mosfire_standards.py
--filters J Y H K`, 2026-10-27) found:

| H census | Count |
|---|---|
| Candidate rows / nights | 758 / 464 |
| Usable wide-slit (>= 3") rows / nights | 87 / 72 |
| of which reducible nights (a wavelength calibrator on the night) | 35 |
| White dwarf / archive / A0V rows (usable wide) | 1 / 1 / 85 |
| Distinct stars (usable wide) | 45 |
| Reducible nights per era, 2012-16 / 2017-25 / 2025- | 16 / 19 / 0 |
| Nights with a white dwarf and an A0V star, both on wide slits | 0 |

So H has twice J's usable sample, but it is almost entirely A0V stars on
`long2pos_specphot`, whose 4" bars carry it. Unlike J, the H and K
long2pos nights usually carry Ne/Ar arcs, which is why the reducible
fraction is high. Every reducible night was reduced.

**Reference nights** (dev suite, design 9.4): `longslit_3x0.7_H` (HIP
17971, 2012-11-28, 0.7") for the sensfunc parameters, the footprint and the
LSF, and the validation night 2022-01-11 (GD153 on the 1" slit). Both are
narrow-slit standards; they are recorded but take no part in the curves
(`narrow`).

**Reduction.** One night per Kubernetes pod on Nautilus, pinned image
(design 4.8). H brought new failure modes, all from the long2pos bar
geometry. They were fixed in PypeIt `etc-fixes` or in the driver
(`reduce_standard.py`):

- the long2pos bars matched to the traced slits by position (bar 23 at
  `CRPIX2`, 44 px per CSU pitch), so an untraced bar or a spurious slit no
  longer stops the 4" bar wavelength transfer (PypeIt `5e92ff9`);
- flats and arcs taken through the plain `long2pos` mask are kept for a
  `long2pos_specphot` standard when the night has no specphot frames (the
  bar centres are identical, only the widths differ); the full-CSU flats
  of 2014-2016 are then carved onto the mask (`bar_slit_edits`);
- a tiny-FWHM arc fit on a spurious slit no longer crashes `run_pypeit`
  (PypeIt `b8a6a19`);
- FITS ASCII slit tables written one 80-byte card late (every frame of
  2016-01-06) are read correctly (PypeIt `54e68d7`);
- `SLITRANGE` is read from product headers, so `pypeit_sensfunc` works on a
  short long slit (PypeIt `b0447b7`).

Of the 35 nights, 33 pass the gates (spec1d present, wavelength RMS, finite
zero point, throughput 0.5-1.6x XTcalc's 2012 median). Two are data
failures: 2016-01-06 (the "standard" frames are defocused mirror-alignment
exposures, `MIRA PMFM`) and 2016-05-30 (clouds; the star appears in 1 of 16
frames).

**Sensfunc parameters (D53).** The polynomial order and the number of
telluric PCA components were chosen by test, not by default
(`sensfunc_perturbation_test.py --band H`): the lowest value whose zero
point is stable to 1 percent under 1e-5 input perturbations and differs
from the next value up by less than 1 percent rms over 14900-17800 A
(2 percent within 100 A of its edges), on HIP 17971 (0.7", S/N 150) and
HD 79108 (2024-12-24, 4" bars, S/N 260).

| Night | polyorder 4 (stability / next / edge) | 5 | 6 | tell_npca 2 / 3 / 4 | Chosen |
|---|---|---|---|---|---|
| HIP 17971, 2012-11-28 | 0.65 / 0.63 / 0.41 % PASS | FAIL | FAIL | PASS / PASS / PASS | 4, 2 |
| HD 79108, 2024-12-24 | 0.30 / 0.92 / 1.01 % PASS | FAIL | FAIL | PASS / PASS / PASS | 4, 2 |

Two per-night settings were needed for a star in an off-centre 4" bar,
whose spectrum runs 300 A past the filter's half-maximum: pixels where the
filter is below half its peak are masked before the fit (the zero point
rises steeply there and a polynomial overshoots by 10-30 percent), and the
telluric resolution guess comes from the LSF rule at the effective slit
width rather than from the pixel sampling.

**Flux models.** White dwarfs with CALSPEC; A0V stars with Vega scaled to
their **2MASS H** (D51), not J as in the J band. On HIP 17971 the H-scaled
model is 0.022 mag brighter than the J-scaled one.

**Brackett lines (D52).** On HIP 17971 the Vega model leaves no residual at
the Brackett lines Br10-18: the zero point minus the fit has rms 0.019 mag
within +-40 A of the lines against 0.018 mag in the continuum. The H
sensfunc therefore keeps PypeIt's default +-10 A hydrogen mask. (PypeIt's
IR sensfunc ignored a non-default width until `etc-fixes` `5cb039c`,
2026-12-07; the H file sets none, so H is unaffected.)

**Combine.** Per era, the pixel-wise median of the filter-free curves
(design 4.5), with A0V and white-dwarf rows used where the filter is >= 0.9
of its peak. Rows are left out whole if they are non-linear (raw peak above
26k ADU), taken through a narrow slit, or more than 3 MAD from the era
median over 14900-17800 A. The 3-MAD test is **one fresh pass per combine
over all wide-slit rows** (Q&A H-5): an earlier sticky rule, which carried
each run's exclusions into the next, had ratcheted the H exclusions from 3
to 8 rows.

**Footprint and LSF** (design 9.2, 9.5). The centred long slit sees
**14650.5-17970.7 A** at 1.6284 A/pix (the nominal 14680-18040 A was 30 A
too narrow at the blue end and 70 A too wide at the red); the ETC window is
14660.9-17970.7 A, so 105 A of the filter band fall off the detector. The
OH line FWHM through 0.7" is **2.560 px** (4.15 A, R 3976; 8 clean lines),
2.6 percent below the J quadrature rule (D25, D59). Other slit widths use
that rule, with a warning.

## 2. The standards

| Date | Star | Class | Mask | Read | t [s] | Airmass | PWV [mm] | zp_mid | thru_common | Era | Flag |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2012-11-28 | HIP17971 | A0V | LONGSLIT-3x0.7 | CDS | 2.9 | 1.02 | 1.0 | 19.47 | 0.238 | 2012-04..2016-09 | narrow |
| 2014-06-01 | Feige110 | WD | long2pos_specphot 4" | CDS | 43.6 | 1.37 | 4.3 | 19.79 | 0.327 | 2012-04..2016-09 | - |
| 2014-06-06 | HD128039 | A0V | long2pos_specphot 4" | CDS | 18.9 | 1.21 | 2.2 | 19.86 | 0.345 | 2012-04..2016-09 | excluded_nonlinear |
| 2014-10-05 | 55Dra | A0V | long2pos_specphot 4" | CDS | 1.5 | 1.44 | 10.0* | 19.87 | 0.361 | 2012-04..2016-09 | - |
| 2014-11-23 | HD95126 | A0V | long2pos_specphot 4" | CDS | 4.4 | 1.16 | 2.0 | 19.82 | 0.334 | 2012-04..2016-09 | - |
| 2015-04-28 | HD159008 | A0V | long2pos_specphot 4" | CDS | 2.9 | 1.22 | 1.3 | 19.88 | 0.351 | 2012-04..2016-09 | excluded_nonlinear |
| 2015-09-04 | HD18571 | A0V | long2pos_specphot 4" | CDS | 4.4 | 1.09 | 10.0* | 19.83 | 0.339 | 2012-04..2016-09 | - |
| 2015-09-17 | HD159008 | A0V | long2pos_specphot 4" | CDS | 2.9 | 1.40 | 2.1 | 19.74 | 0.310 | 2012-04..2016-09 | - |
| 2015-10-22 | HD54601 | A0V | long2pos_specphot 4" | CDS | 4.4 | 1.18 | 2.9 | 19.79 | 0.326 | 2012-04..2016-09 | - |
| 2016-01-07 | HD111744 | A0V | long2pos_specphot 4" | CDS | 14.5 | 1.01 | 10.0* | 19.48 | 0.245 | 2012-04..2016-09 | excluded_3mad |
| 2016-01-08 | HD111744 | A0V | long2pos_specphot 4" | CDS | 8.7 | 1.01 | 2.4 | 19.82 | 0.337 | 2012-04..2016-09 | - |
| 2016-02-26 | HD128039 | A0V | long2pos_specphot 4" | CDS | 18.9 | 1.18 | 1.1 | 19.87 | 0.349 | 2012-04..2016-09 | excluded_nonlinear |
| 2016-04-15 | HD149595 | A0V | long2pos_specphot 4" | CDS | 4.4 | 1.57 | 0.9* | 19.84 | 0.338 | 2012-04..2016-09 | - |
| 2016-04-17 | HD74721 | A0V | long2pos_specphot 4" | CDS | 7.3 | 1.02 | 1.4 | 19.75 | 0.313 | 2012-04..2016-09 | - |
| 2016-05-01 | V*V836Cyg | A0V | long2pos_specphot 4" | CDS | 8.7 | 1.20 | 1.3 | 19.50 | 0.248 | 2012-04..2016-09 | excluded_3mad |
| 2017-04-18 | HD99966 | A0V | long2pos_specphot 4" | CDS | 1.5 | 1.28 | 2.1 | 19.78 | 0.327 | 2017-02..2025-02 | - |
| 2017-05-04 | HD160512 | A0V | long2pos_specphot 4" | CDS | 8.7 | 1.40 | 2.3 | 19.89 | 0.354 | 2017-02..2025-02 | - |
| 2017-06-15 | HD133772 | A0V | long2pos_specphot 4" | CDS | 1.5 | 1.22 | 4.5 | 19.79 | 0.328 | 2017-02..2025-02 | - |
| 2017-09-08 | HD18571 | A0V | long2pos_specphot 4" | CDS | 4.4 | 1.13 | 3.2 | 19.80 | 0.329 | 2017-02..2025-02 | - |
| 2017-11-05 | HD74721 | A0V | long2pos_specphot 4" | CDS | 4.4 | 1.01 | 2.6 | 19.64 | 0.289 | 2017-02..2025-02 | excluded_3mad |
| 2017-11-06 | HD74721 | A0V | long2pos_specphot 4" | CDS | 5.8 | 1.01 | 2.5 | 19.86 | 0.345 | 2017-02..2025-02 | - |
| 2018-01-09 | HD47944 | A0V | long2pos_specphot 4" | MCDS-1 | 8.7 | 1.46 | 1.9 | 19.70 | 0.298 | 2017-02..2025-02 | - |
| 2018-06-02 | BD+252478 | A0V | long2pos_specphot 4" | CDS | 8.7 | 1.01 | 10.0* | 19.75 | 0.317 | 2017-02..2025-02 | - |
| 2019-03-19 | HD121880 | A0V | long2pos_specphot 4" | CDS | 4.4 | 1.48 | 1.6 | 19.87 | 0.349 | 2017-02..2025-02 | excluded_nonlinear |
| 2020-11-26 | HD65158 | A0V | long2pos_specphot 4" | CDS | 2.9 | 1.27 | 10.0* | 19.86 | 0.351 | 2017-02..2025-02 | - |
| 2021-09-30 | HD21379 | A0V | long2pos_specphot 4" | CDS | 1.5 | 1.19 | 2.7 | 19.84 | 0.335 | 2017-02..2025-02 | - |
| 2022-01-11 | GD153 | WD | LONGSLIT-46x1 | MCDS-16 | 59.6 | 1.01 | 3.0 | 19.10 | 0.171 | 2017-02..2025-02 | narrow |
| 2023-02-05 | HD98884 | A0V | long2pos_specphot 4" | CDS | 1.5 | 1.36 | 10.0* | 19.88 | 0.356 | 2017-02..2025-02 | - |
| 2023-04-10 | HD74721 | A0V | long2pos_specphot 4" | CDS | 14.5 | 1.02 | 5.5* | 19.85 | 0.344 | 2017-02..2025-02 | excluded_nonlinear |
| 2024-11-10 | HD24000 | A0V | long2pos_specphot 4" | CDS | 24.7 | 1.87 | 2.1 | 19.79 | 0.331 | 2017-02..2025-02 | excluded_nonlinear |
| 2024-12-24 | HD79108 | A0V | long2pos_specphot 4" | CDS | 1.5 | 1.49 | 2.1 | 19.78 | 0.325 | 2017-02..2025-02 | - |
| 2024-12-26 | HD44128 | A0V | long2pos_specphot 4" | CDS | 7.3 | 1.02 | 1.9 | 19.79 | 0.323 | 2017-02..2025-02 | - |
| 2024-12-27 | HD21875 | A0V | long2pos_specphot 4" | CDS | 4.4 | 1.54 | 1.8 | 19.88 | 0.354 | 2017-02..2025-02 | excluded_nonlinear |
| 2024-12-28 | HD21875 | A0V | long2pos_specphot 4" | CDS | 4.4 | 1.44 | 1.9 | 19.87 | 0.347 | 2017-02..2025-02 | excluded_nonlinear |
| 2024-12-30 | HD21875 | A0V | long2pos_specphot 4" | CDS | 5.8 | 1.49 | 2.6 | 19.83 | 0.338 | 2017-02..2025-02 | - |

How to read the table:

- **`thru_common`** is the median filter-free throughput over 14900-17800 A.
- **`zp_mid`** is the zero point at 16500 A, filter included.
- **Read:** every long2pos standard is CDS (1.45 s minimum frames);
  `MCDS-1` (2018-01-09) is `SAMPMODE` 3 with one read, which reads out as
  CDS.
- **PWV:** a `*` marks a telluric fit outside the Gemini grid
  (`pwv_extrapolated`). Every H row also carries `pwv_weak` (not shown):
  the water bands fall only at the edges of H, so PWV is poorly constrained
  and is a nuisance parameter here.
- **Left out of the curves (13 of 35 rows):**
  - 8 `excluded_nonlinear`: A0V frames above 26k ADU (raw 99.9th
    percentile). Unlike in J, they do *not* read low: 0.331-0.354, against
    the used median of 0.33;
  - 3 `excluded_3mad`, 12-25 percent low: HD 111744 2016-01-07 (the same
    star the next night gives 0.337: transparency), V* V836 Cyg 2016-05-01
    (a variable star: its 2MASS H is not a stable reference), HD 74721
    2017-11-05 (the next night gives 0.345);
  - 2 `narrow`: the two narrow-slit reference standards, where slit loss
    enters (GD153 also sat off the slit centre; section 6).

## 3. Throughput

![H era curves and per-standard curves](figures/mosfire_H_era_throughput.png)

*Figure 1.* Top: the filter-free H era curves (pixel-wise median, shaded by
the MAD), XTcalc's 2012 H efficiency on our aperture (x 0.94^2 x 75/72.37,
with the H filter divided out), the H half-power band and the common
window. Bottom: every H standard's harvested curve before the combine
cuts. Dotted curves take no part in the era curves.

![H throughput against date](../docs/figures/mosfire_throughput_trend_H.png)

*Figure 2.* `zp_mid` (top) and `thru_common` (bottom) against date, with the
era medians. Open symbols take no part in the curves.

| Era | n | thru_common median | MAD | slope [%/yr] | Curve range [A] |
|---|---|---|---|---|---|
| 2012-04..2016-09 | 9 | 0.334 | 2.1 % | -2.4 +- 2.3 (1.9 yr) | 14771-17969 |
| 2017-02..2025-02 | 13 | 0.329 | 2.5 % | +0.2 +- 0.5 | 14771-17969 |
| 2025-04.. | 0 | - | - | - | (2017-2025 curve, with a warning) |

**Findings.**

- **No era-to-era change.** The two era medians differ by 1.5 percent,
  well inside the 2-2.5 percent per-standard scatter. As in J, the 2017
  collimator repair left no detectable step.
- **No trend within an era.** Residual correlations of `thru_common` (era
  medians removed) are 0.6 sigma with airmass, 0.9 sigma with exposure time
  and **2.1 sigma with PWV** (r = +0.45, 22 rows). In H the PWV comes from
  the band edges only (`pwv_weak`), so this is weak evidence. It is the one
  correlation to re-test when K, whose water bands are inside the window,
  is combined.
- **The A0V model works in H.** The one wide-slit white dwarf, Feige 110
  2014-06-01, gives `zp_mid` 19.789. The 21 used A0V nights give 19.70-19.89
  (median 19.82, 3 percent brighter). Within one era the pilot found HD
  159008 2015-09-17 5 percent below Feige 110, and the S15a criterion is 20
  percent. The A0V series carries the 2017-2025 era alone.
- **Non-linear A0V frames are harmless in H, unlike in J.** All eight read
  0-7 percent above the median, none low. They are still left out,
  by rule.
- **The band edges are held constant.** The era curves cover
  14771-17969 A; over the 110 A blueward of that (14661-14771 A), `compute`
  holds the edge value and says so.

**Against XTcalc.** Our era curves times the H filter are **9-10 percent
below** XTcalc's 2012 H efficiency on our aperture: 0.911 (2012-2016) and
0.898 (2017-2025) in the median over 14771-17969 A, 0.85-0.93 in 250 A bins.
This uses XTcalc's own H mirror reflectance (`KMRef` 0.94^2; it is 0.89^2 in
J). It matches step 3 of the S/N attribution in section 7 (x0.92-0.95 in
S/N). In J the same comparison gave -2.9 percent. Whether the 2012
commissioning efficiency was optimistic, or the mirrors have aged since, is
not separable with our data: the 2012-2016 era is only 1.5 percent above
2017-2025.

## 4. Calibration monitor

`calib_monitor.ecsv` has **6402 H rows on 34 nights** (8858 rows in all
bands): spatial FWHM, dome-flat rate, OH line widths and OH line fluxes
(design 4.9). The H monitor lines were frozen at S24a: **15240.788,
15654.833, 16234.899 and 16903.502 A** (`monitor_lines_H.ecsv`). The
reddest sub-window, 17247-17871 A, has no line passing the isolation and
brightness rules. No H row carries `trend_3mad` yet: the flags are set at
the release, which for H is still to come.

![H monitor](figures/mosfire_H_monitor.png)

*Figure 3.* (a) Night-median spatial FWHM of the H standards: 0.41-1.57",
median 0.68". (b) The dome-flat rate at the three zero-point nodes,
night medians. The lamp power and the mask (full-CSU against long2pos
flats) differ between nights, so the outliers on a few nights (2014-10, 2016, 2023) are
not optics. As in J, the flats cannot yet separate lamp ageing from
throughput. (c) The OH line flux above the atmosphere over the Gemini
model, per non-twilight frame (the monitor's empirical `sky_scale`, D14).

**Reading (c).** On the frames of 2.9 s and longer, the OH lines run
0.4-1.3 of the Gemini model (night medians 0.41-1.30). The validation
night's science frames give 0.29 (section 6). As in J, the Gemini model
over-predicts the H OH lines on most nights, and the ratio moves by 2-3x
between nights. The **negative values all come from 1.45 s CDS frames**
(2017-04-18, 2017-06-15, 2023-02-05, 2024-12-24). That is the electronic
pedestal of the shortest CDS frames: about -100 e- per pixel, found while
measuring the sky excess (section 5). The monitor's OH fluxes do not yet
correct for it, so **monitor sky values from 1.45 s frames are not
usable.** The fix (the pedestal from the raw reference pixels, as
`measure_sky_excess.py` does) is an open item. The ETC default `sky_scale`
stays 1.0.

## 5. Sky continuum between the OH lines (D61)

![H sky excess](figures/mosfire_H_sky_excess.png)

*Figure 4.* `keck_etcs/data/sky/mosfire_sky_excess_H.ecsv`: the excess of the
measured sky over the Gemini model, as the 10th-percentile floor per 100 A
(blue, with its error), the measured floor and the model's floor, in Gemini
units (photons/s/arcsec^2/nm/m^2 above the atmosphere).

**Measurement** (`scripts/mosfire/measure_sky_excess.py --band H`).

- **Data:** the 8 x 179 s science frames of the validation night
  2022-01-11, through the 1" long slit (1.45 x 10^6 column-seconds), with
  objects masked. The quasar's trace covers 5 of 125 columns and does not
  move a column median.
- **Method:** the raw sky divided by the flat, the exposure time and the
  era's T_sys; the Gemini model smoothed to the slit's LSF at the frame's
  airmass and the night's PWV; 10th-percentile floors per 100 A; excess =
  measured - model.
- **The CDS pedestal** is taken per frame from the raw frame's
  reference-pixel median times the gain. It is -92 e- at 1.45 s and about 0
  from 2.9 s on. The closed CSU bars beside a slit are *not* the pedestal:
  they read 2 e-/s above it, from a leak or scattered light.

**Result.** The excess is **1.00 +- 0.01 Gemini units** in the band median:
measured floor 1.51 against the model's 0.46. That is the Maihara
continuum, which the Gemini model under-predicts. Per 100 A bin it runs
from 0.4 to 2.8. The peaks near 15450, 16300 and 17300 A coincide with
groups of OH lines, so part of the per-bin structure is probably OH wings
beyond the Gaussian LSF rather than continuum. `compute` adds the curve
inside the `sky_scale` bracket for every H prediction. A 13 ADU error in
the pedestal would lower the band median by 0.2 (recorded in the file's
meta).

**Why not the standards' frames.** The long2pos standards are 1.45-25 s
frames. A 10th percentile of noise is biased low by 1.3 sigma per frame;
the 0.7" bars beside a bright A0V read +4 units of scattered starlight in
7-25 s frames; and 1.45 s frames carry the pedestal. The curve therefore
uses frames of 60 s and longer only (`--min-texp`). In the trial over six
nights with 7-25 s frames, the excess came out 1.9 +- 1.0: consistent, but
no constraint.

**The thermal part.** The curve is the whole sky minus Gemini, so it holds
the thermal term (D60) at the red edge of H, where the term is 4 percent of
the sky. `compute` subtracts the default thermal term from this curve
before adding the requested one, so nothing is counted twice; a warmer
`ambient_temp_C` adds only the difference.

## 6. Validation on J1532+2237 (2022-01-11)

![J1532 validation](figures/mosfire_H_validation.png)

*Figure 5.* Top: S/N per pixel of the 8-frame coadd, measured (PypeIt) and
predicted (ETC). Middle: the ratio in 50 A bins, for all pixels and between
OH lines. Bottom: the sky measured from the raw frames against Gemini x
T_sys.

**Setup.**

- **Target:** the z ~ 7 quasar J1532+2237 (Hennawi program). It is the only
  H validation point in the KOA census (S23c), and the first validation on
  a faint target (J used a bright offset star).
- **Observations:** 1" long slit, 8 x 178.9 s ABBA, MCDS-16, airmass 1.47,
  PWV 3.0 mm, seeing 0.93" (measured from the trace).
- **Reduction:** the night's standard and calibrations in a pod (image
  0.2.10); the 8 science frames re-extracted locally with the pod's
  calibrations (`H_local_sci`), with `--findobj-snr 10`. The default object
  threshold, S/N 80, missed the quasar in every frame.
- **Fluxing: the standard was off the slit centre.** GD153 through the 1"
  slit gives an end-to-end throughput of 0.17, half the era's 0.33, in every
  frame. Its telluric fits carry a wavelength shift of -1.7 to -2.7 px, while
  the OH solution is anchored to the slit centre: the star sat about 0.4"
  off centre. No model corrects that. The night's sensfunc is therefore
  raised to the 2017-2025 era curve (`validate_j0841.py --sens-scale era`:
  factor 1.91, 3.7 percent rms over the band). The signal side of this test
  thus rests on the standards' throughput, and the noise side is
  independent (design 6.1).
- **ETC input:** the fluxed coadd, divided by the ETC's own LSF-convolved
  atmospheric transmission and slit fraction, then smoothed. Intrinsic
  H = 18.22 AB.
- **Script:** `scripts/mosfire/validate_j0841.py --band H --date 20220111
  --target J1532+2237 --standard GD153 --science-dir H_local_sci
  --sens-scale era`.

| Quantity | S24b (2026-11-03; keck_etcs 0.2.10) | This report (keck_etcs 0.2.11) |
|---|---|---|
| Median S/N per pixel, 14661-17971 A | measured 25.77 (frames in quadrature 26.20); ETC 22.55 | measured 25.77; ETC 22.64 |
| ETC / measured S/N, band (criterion 20 %) | 0.812 | **0.814** |
| ETC / measured S/N, between OH lines (criterion 10 %) | 0.909 | **0.913** |
| ETC / measured S/N, per frame | 0.85, 0.81, 0.75, 0.72, 0.77, 0.93, 0.84, 0.95 | the same |
| Signal, ETC / measured | 1.017 | 1.022 |
| Sky, measured / Gemini x T_sys, OH lines | 0.288 | 0.287 |
| Sky, measured / Gemini x T_sys, between lines | 0.811 | 0.803 |
| With `sky_scale` = the night's interline ratio: band / interline | 0.879 / 0.970 | 0.883 / 0.977 |
| OH centroids, measured - Gemini | -0.18 A (65 lines) | -0.18 A |
| `aperture.length_fwhm` for the best ratio (default 1.5) | 1.34 | 1.34 |

The 0.2.11 column is the same measurement run through the shipped H
calibration: the H-5 era curve (+0.14 percent) and the thermal term. The
sky-excess curve was already in the 0.2.10 run.

**Reading.**

- **The ETC passes, conservatively.** It predicts 19 percent less S/N than
  measured over the band and 9 percent less between the OH lines. The
  signal agrees to 2 percent, so the shortfall is on the noise side.
- **The night's sky was dark, and that is most of the difference.** The OH
  lines were at 0.29 of the Gemini mean (frames at 04:56-05:21 HST, late in
  the night, when OH emission has decayed). With the night's own sky level
  as `sky_scale` the ratios become 0.88 and 0.98. The default
  `sky_scale = 1` describes an average night, not this one; section 4 shows
  0.4-1.3 on other nights.
- **What this night constrains.** Unlike the J validation star, this target
  is faint (H = 18.2): the sky and the read noise dominate the variance, so
  the night tests the sky model and the noise bookkeeping, which J could
  not. The per-frame ratios (0.72-0.95) follow the OH sky's evolution
  through the sequence.
- **Aperture.** A 1.34 x FWHM aperture gives the best ratio (band 0.826),
  against 1.88 in J; the default 1.5 changes the ratio by 1 percent.
  The aperture is not the issue.
- **The Gemini grid is consistent with vacuum wavelengths** to 0.2 A (0.1
  px) in H, which confirms N5 in a second band.

## 7. Comparison with XTcalc

`scripts/mosfire/compare_xtcalc.py --band H` runs the line-by-line port of
XTcalc v2.0 on XTcalc's own H files (see `docs/XTcalc_bug.md` for the
band-median quirk). Two H-specific notes: XTcalc's H efficiency file ends at
1.7991 um, inside the band, and its transmission file short of the band
edge. IDL's `interpol` extrapolates linearly there, so the port clips both
at zero (before, the plain band median was NaN for bright sources).

![XTcalc comparison](figures/mosfire_H_xtcalc_comparison.png)

*Figure 6.* Median S/N per pixel against H (AB): XTcalc as coded, XTcalc's
true band median, and keck_etcs. Flat f_nu, 4 x 120 s MCDS-16 ABBA, 0.7"
seeing; keck_etcs at airmass 1.2, PWV 1.6 mm, the 2017-02..2025-02 curve,
the H sky excess and the default aperture.

| H (AB) | 0.7": XTcalc | true median | keck_etcs | ratio | 1.0": XTcalc | true median | keck_etcs | ratio |
|---|---|---|---|---|---|---|---|---|
| 17 | 71.64 | 75.35 | 51.20 | 0.715 | 65.17 | 68.12 | 52.53 | 0.806 |
| 18 | 36.13 | 38.38 | 25.41 | 0.703 | 30.74 | 32.77 | 25.40 | 0.826 |
| 19 | 16.24 | 17.53 | 11.42 | 0.703 | 13.33 | 14.30 | 11.21 | 0.841 |
| 20 | 6.842 | 7.439 | 4.818 | 0.704 | 5.492 | 5.929 | 4.679 | 0.852 |
| 21 | 2.796 | 3.047 | 1.969 | 0.704 | 2.218 | 2.397 | 1.898 | 0.855 |
| 22 | 1.123 | 1.227 | 0.792 | 0.705 | 0.888 | 0.961 | 0.762 | 0.859 |
| 23 | 0.449 | 0.491 | 0.317 | 0.706 | 0.354 | 0.384 | 0.304 | 0.860 |

**Attribution** (0.7" slit; the factor is each step's S/N over the step
before; H = 17 / 20 / 23):

| Step | Change | Factor |
|---|---|---|
| 1 | XTcalc band-median quirk removed | 1.052 / 1.087 / 1.093 |
| 2 | Area 75 -> 72.37 m^2, AB zero point 48.59 -> 48.6 | 0.975 / 0.973 / 0.972 |
| 3 | Throughput: XTcalc 2012 -> our 2017-2025 curve x H filter | 0.945 / 0.920 / 0.928 |
| 4-5 | Atmosphere: Gemini grid at airmass 1.0; airmass 1.0 -> 1.2 | 1.000; 0.997 / 0.993 / 0.991 |
| 6 | Sky: MOSFIRE 2012 measured -> Gemini model + H excess | 1.175 / 1.636 / 1.780 |
| 7 | Read noise 15/sqrt(16) = 3.75 -> 5.8 e- (Keck table); dark 0.005 -> 0.008 | 0.968 / 0.883 / 0.843 |
| 8 | Extraction pixels theta/0.18" = 3.89 -> 6 | 0.945 / 0.831 / 0.807 |
| 9 | Slit x aperture loss: none -> Moffat 0.561 | 0.669 / 0.576 / 0.562 |
| 10 | Sampling and LSF: XTcalc's 1.73 A and R 3660 -> 1.6284 A and our measured LSF | 1.028 / 1.053 / 1.060 |
| 11 | `compute` against the step-10 engine | 1.000 |

**Reading.**

- **The H quirk is small.** XTcalc's band-median indexing error costs only
  5-9 percent in H, against 34-74 percent in J.
- **So in H the omitted losses show directly.** keck_etcs gives 0.70 of
  XTcalc through 0.7", nearly independent of magnitude, mostly because
  XTcalc has no slit or aperture loss (x0.56-0.67) and uses a lower read
  noise and fewer extraction pixels (together x0.68-0.92).
- **The sky works the other way.** XTcalc's May-2012 MOSFIRE sky is
  brighter than our Gemini-plus-excess sky between the lines, by up to
  1.8x in S/N at H = 23. Our excess (section 5) brings the Gemini model
  part of the way to it.
- **Throughput:** -5 to -8 percent in S/N (section 3: our curve is 10
  percent below XTcalc's 2012 efficiency).
- **The chain closes** on `compute` to better than 0.01 percent.

## 8. What the ETC predicts

![ETC example](figures/mosfire_H_etc_example.png)

*Figure 7.* Left: `compute` for an H = 20 AB point source with the defaults
(0.7" slit and seeing, 4 x 120 s ABBA MCDS-16, airmass 1.2, PWV 1.6 mm,
latest era): S/N per pixel, and the source, sky and thermal electrons per
pixel (the thermal term is part of the sky). Right: the exposure per frame
for S/N 5 per resolution element in 8 frames, H beside J.

| Era (H = 20 AB, defaults) | S/N per pixel | S/N per resel |
|---|---|---|
| 2012-04..2016-09 | 3.58 | 5.74 |
| 2017-02..2025-02 | 3.56 | 5.69 |
| 2025-04.. (2017-2025 curve) | 3.56 | 5.69 |

- **H against J.** At 20 AB, H gives 3.56 per pixel against J's 4.47. For
  S/N 5 per resolution element in 8 frames, H needs about the same exposure
  as J up to 19.5 AB, 1.6x J's at 21 AB and 2.2-2.4x at 22-23 AB (Figure 7,
  right): in the sky-limited regime the denser H OH forest and the brighter
  inter-line sky (with the excess) make the difference.
- **Saturation (D62).** The default H case reports `nonlinear_1pct`: the
  brightest pixel, on the 15833 A OH line, reaches 34k ADU in 120 s, and
  `frac_pix_nonlinear_1pct` = 0.002 (0.2 percent of the spectral pixels).
  The flag is real for long H exposures through narrow slits; the fraction
  tells the user how much of the spectrum it affects.
- **Thermal term (D60).** In the H defaults `thermal_e` is 8e-4 of the sky
  in the median and 4.4 percent at 17970 A. `ambient_temp_C` therefore has
  no appreciable effect in H; if it is given, the ETC warns so.
- **Warnings in every default H output:** the 2025-04.. era uses the
  2017-2025 curve; the throughput is held constant over 14661-14771 A; the
  saturation flag.

## 9. Limitations and open items

- **Sky excess from one night.** The curve rests on 8 frames of one late,
  dark night. A second H night with >= 60 s narrow-slit frames would test
  both the level (1.0 units) and the per-bin structure (OH wings or
  continuum).
- **Sky level on an average night.** The validation night's OH lines were
  at 0.29 of the Gemini model; the monitor gives 0.4-1.3 on other nights.
  The ETC's default `sky_scale = 1` errs towards a bright sky, so
  predictions are conservative on dark nights.
- **Short-frame pedestal in the monitor.** The OH fluxes of 1.45 s CDS
  frames are negative (section 4). The monitor should subtract the
  reference-pixel pedestal, as `measure_sky_excess.py` does.
- **No 2025-04.. H standard,** and the 2017-2025 era has no white dwarf on a
  wide slit. A wide-slit white dwarf in H after the 2025 CSU repair would
  close both.
- **Throughput 10 percent below XTcalc's 2012 H efficiency.** Not explained;
  the eras do not show a decline between 2014 and 2024.
- **PWV correlation (2.1 sigma).** Weak, because the H PWV comes from the
  band edges; to be re-tested with K.
- **LSF.** Only 0.7" is measured in H; other widths use the J rule (2.6
  percent off at 0.7").
- **Validation fluxing.** The validation standard sat off the slit centre,
  so the validation's flux scale comes from the era curve, not from the
  night's own standard.

## 10. Provenance

- **Products** (`mosfire-2026.10-dev`, registered in
  `keck_etcs/data/index.yaml`):
  `keck_etcs/data/mosfire/throughput/mosfire_thru_H_{2012-2016,2017-2025}.ecsv`,
  the H rows of `standards.ecsv` and their curves
  `throughput/standards/*_H.ecsv`, `sky/mosfire_sky_excess_H.ecsv`,
  `monitor/monitor_lines_H.ecsv`, `pypeit_par/keck_mosfire_H.sens`, the H
  rows of `lsf_measurements.ecsv` and of `calib_monitor.ecsv`. They take
  the calibration tag at the Y/H/K release (S27).
- **Reductions behind the 35 rows:**

  | Image | PypeIt | Rows | Used in the curves |
  |---|---|---|---|
  | 0.2.7 | `b0447b7` | 2 | 2 |
  | 0.2.8 | `5e92ff9` | 14 | 9 |
  | 0.2.9 | `b8a6a19` | 16 | 10 |
  | 0.2.10 | `54e68d7` | 2 | 1 |
  | local (reference, in the 0.2.6 image's PypeIt) | `b0447b7` | 1 | 0 |

  Every row carries its image, digest, PypeIt SHA and keck-etcs SHA; the
  digests are in `nautilus/README.md`, section 3.
- **Validation record:**
  `$KECK_ETCS_DATA/mosfire/20220111/H/validation/` (this report's run) and
  `validation_S24b_2026-11-03/` (the S24b run). These are on the
  workstation only, not on the bucket or in git.
- **Checks** (2026-12-07): `pytest keck_etcs/tests` 157 passed;
  `scripts/check_docs.py` ALL CHECKS PASS; `regen_regression_fixtures.py`:
  `reference_H.json` is the H fixture (`examples/H_point.json`).
- **Backups:** the H night products are on the Google shared drive under
  `AIOcean:keck-etcs/` (`backup_products.py --run` after S24b); the
  night-level `validation/` and `H_local_sci/` directories are outside the
  backup set.

## 11. Milestone status (design 9.8, H)

| Item | Status | Evidence |
|---|---|---|
| 1. Throughput trend table and plot, >= 10 KOA wide-slit standards over >= 2 eras | **Met** (pending the release tag) | 22 standards in the curves over two eras, medians 0.334 and 0.329, inside 0.17-0.54; section 3, Figures 1-2. The files carry `mosfire-2026.10-dev` until S27. |
| 2. `compute()` for H with examples, fixture and the XTcalc comparison; saturation fraction; docs | **Met** | `examples/H_point.json`, `reference_H.json`; section 7; `saturation.frac_pix_nonlinear_1pct` in the schema and the WMKO note |
| 3. One validation night within 20 percent | **Met** | 0.814 over the band, 0.913 between OH lines (section 6) |
| 4. H footprint, LSF and monitor lines measured with provenance | **Met** | footprint 14650.5-17970.7 A and LSF 2.560 px at 0.7" (WaveCalib file and sha256 in `mosfire.py` and `lsf_measurements.ecsv`); `monitor_lines_H.ecsv` |
| 5. Sky-excess curve measured | **Met** (one night) | `mosfire_sky_excess_H.ecsv`, 1.00 +- 0.01 units (section 5) |
| 6. Design document as built for H | **Met** | design 9.8 "H as built" |
