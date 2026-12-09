# Keck/MOSFIRE K-band throughput, thermal background and exposure-time calculator: report

*2026-12-09. J. Xavier Prochaska and Claude (Opus 5.5).*

*Versions: keck_etcs 0.2.13; K products `mosfire-2026.10-dev` (they join the
Y/H/K calibration tag `mosfire-YYYY.MM` at the release step, S27); reductions
on Nautilus images 0.2.11-0.2.13 (PypeIt `etc-fixes` pins `5cb039c` and
`486a92e`).*

*Companions:*

- the J-band and H-band reports, whose structure this one follows:
  [J-band results](results.md), [H-band results](results_H.md);
- the design and its decisions: `docs/keck_mosfire_design.md`, section 9
  (other bands), 9.5 (the thermal term, D60) and 9.8 (definition of done);
- the release record: `CHANGES.md`;
- the WMKO interface: `docs/wmko_api_note.md`;
- the operator guide: `nautilus/README.md`;
- the work log: `claude_prompts/keck_mosfire/keck_mosfire_prompt_K.md`.

*Figures in `reports/figures/mosfire_K_*.png` and every table below are made
by `scripts/mosfire/make_report_K.py`. The trend figure in `docs/figures/`
comes from `plot_throughput_trend.py --group K`, and the thermal figure from
`thermal_defaults.py --png`.*

## Summary

- **Throughput.** We measured MOSFIRE's end-to-end K-band throughput
  (telescope + spectrograph + detector, filter divided out) from 53 KOA
  standard-star nights in 2014-2024 plus two reference nights. We reduced
  all of them with PypeIt.
  - 38 standards enter the era curves: 16 in 2012-04..2016-09 and 22 in
    2017-02..2025-02.
  - The median filter-free throughput over 19800-23700 A is **0.317 and
    0.319** in the two eras. There is no K standard after 2025-04 yet, so
    that era uses the 2017-2025 curve, with a warning.
  - There is no era-to-era change and no trend within an era (+0.1 +- 0.1
    percent per year in 2017-2025). The scatter between standards is 2.4
    and 1.2 percent.
  - The curves are **12-13 percent below** XTcalc's 2012 K efficiency (with
    XTcalc's own mirror reflectance, 0.95^2).
- **Thermal background (D60), new in K.** The telescope and dome emit as a
  grey body, `eps_eff x P_ph(lambda, T)`, with T the header `TUBETEMP`.
  - Fitted on our own frames, eps_eff is **0.240** (2012-2016, 6 nights)
    and **0.212** (2017-2025, 12 nights). The default T is **1.42 C**, the
    median `TUBETEMP` of 475 on-sky K frames.
  - eps_eff does not correlate with `TUBETEMP` (-0.001 +- 0.004 per K). It
    does scatter by **14 percent** from night to night at fixed temperature.
  - In the default K prediction the thermal term is 65 percent of the sky
    in the median, and 78 percent at 2.30-2.40 um.
- **Validation.** On the z = 7.5 quasar J1342+0928 (2021-04-18, 46 x 179 s
  ABBA, 0.7" slit, K = 20.16 AB), the ETC predicts **1.049** of PypeIt's
  measured S/N over the band and **1.048** between OH lines. The thermal
  continuum at 2.30-2.40 um comes out at **1.089** of the prediction at the
  night's `TUBETEMP`. All three pass (criteria 20, 10 and 30 percent).
- **Sky continuum.** Between the OH lines, after the thermal term, the K sky
  is **1.11 Gemini units above the Gemini model** in the band median: the
  non-thermal excess. It is part of every K prediction (D61).
- **XTcalc.** keck_etcs predicts 0.41 of XTcalc's S/N through a 0.7" slit
  and 0.50 through 1.0". The largest steps are the slit and aperture loss
  that XTcalc omits (x0.56-0.68) and the extraction pixels (x0.81). The sky
  steps nearly cancel: Gemini alone x1.94, the excess x0.78, the thermal
  term x0.62.
- **Main open systematics:**
  - eps_eff's 14 percent night-to-night scatter, which no header predicts;
  - the sky-excess curve rests on one night;
  - the 2025-04.. era has no K standard;
  - the only white dwarf on a wide slit is Feige 110 (2014);
  - the K monitor's OH-line ratios are biased high by the thermal
    continuum (section 4).

## 1. Data and method

The method is the J and H method (design sections 4, 5 and 9). What differs
in K is listed here.

**Sample.** The KOA census (`scripts/koa/search_mosfire_standards.py
--filters J Y H K`, 2026-10-27) found:

| K census | Count |
|---|---|
| Candidate rows / nights | 722 / 414 |
| Usable wide-slit (>= 3") rows / nights | 77 / 60 |
| of which reducible nights (a wavelength calibrator on the night) | 55 |
| White dwarf / archive / A0V rows (usable wide) | 1 / 1 / 75 |
| Distinct stars (usable wide) | 40 |
| Reducible nights per era, 2012-16 / 2017-25 / 2025- | 19 / 36 / 0 |
| Nights with a white dwarf and an A0V star, both on wide slits | 0 |

As in H, the sample is almost entirely A0V stars in the 4" bars of
`long2pos_specphot`, and most nights carry Ne/Ar arcs. Every reducible night
was reduced: a pilot of 4 nights on image 0.2.11, batch 1 (52 nights) on
0.2.12, and a sweep of 2 on 0.2.13. Most K standards are taken at dawn or
dusk: 33 of 55 nights have only twilight frames for the sky continuum.

**Reference nights** (dev suite, design 9.4): `longslit_3x0.7_K` (HIP
17971, 2012-11-28, 0.7") gives the sensfunc parameters, the footprint and
the LSF. `K_long` (Per-emb 25, 2019-10-13, 1.5", 2 x 119 s) gives the first
thermal fit and the 1.5" LSF. The validation night 2021-04-18 has P330E on
the 1" slit. The narrow-slit standards are recorded but take no part in the
curves (`narrow`).

**Reduction.** One night per Kubernetes pod on Nautilus, on a pinned image
(design 4.8). K brought four fixes, three in the driver and one in PypeIt:

- PypeIt's IR sensfunc ignored a non-default hydrogen-mask width. It now
  passes `hydrogen_mask_wid` (PypeIt `5cb039c`, Q&A K-7), so the K file's
  30 A Br gamma mask takes effect.
- **A wrong-star trap.** On a night with two K standards, the driver
  trusted KOA's `standard` type and fluxed HD 21875 with HD 79108's Ks (a
  throughput of 0.087). It now leaves out KOA `standard` frames more than
  60" from the night's standard.
- **Frame selection in the 4" bars** now uses the S/N-weighted median FWHM,
  so a sharp star among broad residuals is kept (2017-06-15 had been
  `no trace`).
- **The long2pos wavelength transfer** computed its dispersion from line
  pairs that included duplicates (the same line taken from both
  neighbours). That gave 0 A/pix and an infinite RMS, which crashed
  2022-03-13. The dispersion now uses distinct lines only (PypeIt
  `486a92e`).

Of the 55 nights, 53 pass the gates (spec1d present, wavelength RMS, finite
zero point, throughput 0.5-1.6x XTcalc's 2012 median). Two are data
failures:

- 2017-02-13: the star is in none of the 12 standard frames (peaks of at
  most 19 ADU).
- 2019-06-15: the night has no `long2pos_specphot` flats, and the borrowed
  `long2pos` flats light only the central bar.

One more night passes the gates but is mostly off target:

- 2016-01-08: the star is off the slit in 4 of 6 frames. The one frame used
  reads 19 percent low, and the 3-MAD rule removes it (Q&A K-9 (a): no new
  gate).

**Sensfunc parameters (D53).** The polynomial order and the number of
telluric PCA components were chosen by test
(`sensfunc_perturbation_test.py --band K`). The rule is the lowest value
whose zero point is stable to 1 percent under 1e-5 input perturbations and
differs from the next value up by less than 1 percent rms over the common
window (2 percent within 100 A of its edges).

| Night | polyorder 4 (stability / next / edge) | 5 | 6 | tell_npca 3 / 4 / 5 | Chosen |
|---|---|---|---|---|---|
| HIP 17971, 2012-11-28, 0.7" | 0.11 / 0.21 / 0.19 % PASS | PASS | FAIL (edge 6.1 %) | PASS / PASS / PASS | 4, 3 |
| HD 79108, 2024-12-24, 4" bars | 0.37 / 0.82 / 1.53 % PASS | FAIL (next 1.7 %) | FAIL | PASS / FAIL / PASS | 4, 3 |

K needs one more PCA component than H (3 against 2), for the CO2 bands at
2.01 and 2.06 um and the water at both edges.

**Flux models.** White dwarfs use CALSPEC. A0V stars use Vega scaled to
their **2MASS Ks** (D51). On the pilot, the A0V zero point of HD 79108
(0.3114) agrees with the white dwarf Feige 110 (0.3115) to 0.1 percent.

**Brackett gamma (D52).** Unlike H, Br gamma leaves a residual against the
Vega model: line-to-continuum rms 2.29 and 1.93 at +-10 A. A 30 A mask
lowers that a little (2.11, 1.56) and moves the zero point by 0.2 percent
rms. The K file sets `hydrogen_mask_wid = 30`.

**Combine.** As in H: per era, the pixel-wise median of the filter-free
curves, with A0V and white-dwarf rows used where the filter is >= 0.9 of
its peak. Rows are left out whole if they are non-linear (raw peak above
26k ADU), taken through a narrow slit, or more than 3 MAD from the era
median over 19800-23700 A (one fresh pass, Q&A H-5).

**Footprint and LSF** (design 9.2, 9.5). The centred long slit sees
**19535.9-23991.1 A** at 2.1850 A/pix (`longslit_3x0.7_K`; `K_long` gives
19529.7-23957.1 A, a 35 A spread at the red end). So about 680 A of the
19215-24046 A filter band fall off the detector. The OH line FWHM through
0.7" is **2.614 px** (5.65 A, R 3803; 5 clean lines), and through 1.5"
**5.370 px** (R 1850; 17 lines). Against the J quadrature rule in pixels
that is -0.5 and +2.3 percent. Other slit widths use the rule, with a
warning.

## 2. The standards

| Date | Star | Class | Mask | Read | t [s] | Airmass | PWV [mm] | zp_mid | thru_common | Era | Flag |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2012-11-28 | HIP17971 | A0V | LONGSLIT-3x0.7 | CDS | 2.9 | 1.02 | 0.5* | 19.14 | 0.235 | 2012-04..2016-09 | narrow |
| 2014-02-13 | HD114381 | A0V | LONGSLIT-15x4 | CDS | 24.7 | 1.04 | 2.1 | 19.00 | 0.209 | 2012-04..2016-09 | excluded_3mad |
| 2014-05-14 | HD95126 | A0V | long2pos_specphot 4" | CDS | 7.3 | 1.11 | 1.4 | 19.46 | 0.321 | 2012-04..2016-09 | - |
| 2014-06-01 | Feige110 | WD | long2pos_specphot 4" | CDS | 59.6 | 1.41 | 1.5 | 19.42 | 0.312 | 2012-04..2016-09 | - |
| 2014-06-06 | HD189920 | A0V | long2pos_specphot 4" | CDS | 7.3 | 1.01 | 0.9* | 18.96 | 0.203 | 2012-04..2016-09 | excluded_3mad |
| 2014-10-05 | 55Dra | A0V | long2pos_specphot 4" | CDS | 2.9 | 1.44 | 5.1* | 19.50 | 0.338 | 2012-04..2016-09 | - |
| 2014-11-23 | HD95126 | A0V | long2pos_specphot 4" | CDS | 4.4 | 1.15 | 0.7* | 19.37 | 0.296 | 2012-04..2016-09 | - |
| 2015-04-28 | HD159008 | A0V | long2pos_specphot 4" | CDS | 2.9 | 1.23 | 0.6* | 19.50 | 0.334 | 2012-04..2016-09 | - |
| 2015-09-04 | HD18571 | A0V | long2pos_specphot 4" | CDS | 4.4 | 1.09 | 9.5* | 19.47 | 0.327 | 2012-04..2016-09 | - |
| 2015-09-17 | HD154921 | A0V | long2pos_specphot 4" | CDS | 5.8 | 1.38 | 3.0 | 19.44 | 0.318 | 2012-04..2016-09 | - |
| 2015-10-22 | HD54601 | A0V | long2pos_specphot 4" | CDS | 4.4 | 1.19 | 1.7 | 19.44 | 0.316 | 2012-04..2016-09 | - |
| 2015-12-30 | HD54601 | A0V | long2pos_specphot 4" | CDS | 8.7 | 1.73 | 0.6* | 19.44 | 0.316 | 2012-04..2016-09 | - |
| 2016-01-07 | HD111744 | A0V | long2pos_specphot 4" | CDS | 18.9 | 1.01 | 1.1 | 19.40 | 0.305 | 2012-04..2016-09 | - |
| 2016-01-08 | HD111744 | A0V | long2pos_specphot 4" | CDS | 11.6 | 1.01 | 1.5 | 19.21 | 0.252 | 2012-04..2016-09 | excluded_3mad |
| 2016-01-23 | HD109055 | A0V | long2pos_specphot 4" | CDS | 8.7 | 1.01 | 1.7 | 19.56 | 0.318 | 2012-04..2016-09 | - |
| 2016-02-26 | HD128039 | A0V | long2pos_specphot 4" | CDS | 18.9 | 1.20 | 0.7* | 19.44 | 0.317 | 2012-04..2016-09 | - |
| 2016-02-27 | HD128039 | A0V | long2pos_specphot 4" | CDS | 8.7 | 1.14 | 0.7* | 19.44 | 0.317 | 2012-04..2016-09 | - |
| 2016-04-15 | HD149595 | A0V | long2pos_specphot 4" | CDS | 4.4 | 1.58 | 0.6* | 19.48 | 0.327 | 2012-04..2016-09 | - |
| 2016-04-16 | HD111744 | A0V | long2pos_specphot 4" | CDS | 8.7 | 1.20 | 1.0 | 19.33 | 0.288 | 2012-04..2016-09 | - |
| 2016-08-28 | HD148968 | A0V | long2pos_specphot 4" | CDS | 1.5 | 1.25 | 3.2 | 19.48 | 0.327 | 2012-04..2016-09 | - |
| 2017-05-04 | HD160512 | A0V | long2pos_specphot 4" | CDS | 8.7 | 1.38 | 1.5 | 19.44 | 0.314 | 2017-02..2025-02 | - |
| 2017-06-15 | HD133772 | A0V | long2pos_specphot 4" | CDS | 8.7 | 1.22 | 2.6 | 19.43 | 0.312 | 2017-02..2025-02 | excluded_nonlinear |
| 2017-06-16 | HD199006 | A0V | long2pos_specphot 4" | CDS | 8.7 | 1.18 | 1.9 | 19.42 | 0.312 | 2017-02..2025-02 | - |
| 2017-09-08 | HD18571 | A0V | long2pos_specphot 4" | CDS | 4.4 | 1.14 | 2.3 | 19.47 | 0.325 | 2017-02..2025-02 | - |
| 2017-09-10 | HD189920 | A0V | long2pos_specphot 4" | CDS | 8.7 | 1.39 | 4.2 | 19.44 | 0.316 | 2017-02..2025-02 | - |
| 2017-09-11 | HD189411 | A0V | long2pos_specphot 4" | CDS | 8.7 | 1.18 | 5.5* | 19.43 | 0.315 | 2017-02..2025-02 | - |
| 2017-11-24 | HD214828 | A0V | long2pos_specphot 4" | CDS | 8.7 | 1.39 | 0.6* | 19.47 | 0.324 | 2017-02..2025-02 | - |
| 2018-01-09 | HD47944 | A0V | long2pos_specphot 4" | MCDS-1 | 8.7 | 1.46 | 0.5* | 19.32 | 0.289 | 2017-02..2025-02 | excluded_3mad |
| 2019-03-19 | HD121880 | A0V | long2pos_specphot 4" | CDS | 4.4 | 1.49 | 0.8* | 19.44 | 0.316 | 2017-02..2025-02 | - |
| 2019-12-30 | HD18571 | A0V | long2pos_specphot 4" | CDS | 8.7 | 1.22 | 0.6* | 19.45 | 0.319 | 2017-02..2025-02 | - |
| 2020-01-01 | HD19622 | A0V | long2pos_specphot 4" | CDS | 2.9 | 1.42 | 0.8* | 19.50 | 0.331 | 2017-02..2025-02 | excluded_nonlinear |
| 2020-08-12 | HD210501 | A0V | long2pos_specphot 4" | CDS | 8.7 | 1.00 | 4.0 | 19.46 | 0.321 | 2017-02..2025-02 | excluded_nonlinear |
| 2020-11-26 | HD65158 | A0V | long2pos_specphot 4" | CDS | 2.9 | 1.28 | 9.3* | 19.37 | 0.296 | 2017-02..2025-02 | excluded_3mad |
| 2021-01-06 | HD18571 | A0V | long2pos_specphot 4" | CDS | 8.7 | 1.14 | 0.8* | 19.46 | 0.323 | 2017-02..2025-02 | - |
| 2021-04-18 | P330E | WD | LONGSLIT-46x1 | MCDS-16 | 29.1 | 1.18 | 1.8 | 19.13 | 0.235 | 2017-02..2025-02 | narrow |
| 2021-10-01 | HD18571 | A0V | long2pos_specphot 4" | CDS | 8.7 | 1.48 | 2.4 | 19.44 | 0.316 | 2017-02..2025-02 | - |
| 2021-10-27 | HD210501 | A0V | long2pos_specphot 4" | CDS | 4.4 | 1.08 | 2.5 | 19.47 | 0.323 | 2017-02..2025-02 | - |
| 2021-11-12 | HD210501 | A0V | long2pos_specphot 4" | CDS | 1.5 | 1.01 | 1.0* | 19.43 | 0.313 | 2017-02..2025-02 | - |
| 2021-12-18 | HD74721 | A0V | long2pos_specphot 4" | CDS | 5.8 | 1.23 | 2.8 | 19.44 | 0.317 | 2017-02..2025-02 | - |
| 2021-12-26 | HD122945 | A0V | long2pos_specphot 4" | CDS | 8.7 | 1.10 | 0.8* | 19.46 | 0.321 | 2017-02..2025-02 | - |
| 2022-02-23 | HD97516 | A0V | long2pos_specphot 4" | CDS | 8.7 | 1.69 | 0.7* | 19.38 | 0.300 | 2017-02..2025-02 | excluded_3mad |
| 2022-03-12 | HD109055 | A0V | long2pos_specphot 4" | - | 23.3 | 1.06 | 3.5 | 19.49 | 0.329 | 2017-02..2025-02 | - |
| 2022-03-13 | HD109055 | A0V | long2pos_specphot 4" | CDS | 8.7 | 1.03 | 1.7 | 19.45 | 0.320 | 2017-02..2025-02 | - |
| 2022-03-24 | HD74721 | A0V | long2pos_specphot 4" | CDS | 8.7 | 1.04 | 6.4* | 19.03 | 0.211 | 2017-02..2025-02 | excluded_3mad |
| 2022-03-25 | HD74721 | A0V | long2pos_specphot 4.5" | CDS | 8.7 | 1.05 | 3.9 | 19.13 | 0.231 | 2017-02..2025-02 | excluded_3mad |
| 2022-04-15 | HD98152 | A0V | long2pos_specphot 4" | CDS | 8.7 | 1.31 | 4.7 | 19.45 | 0.319 | 2017-02..2025-02 | - |
| 2023-01-13 | HD109055 | A0V | long2pos_specphot 4" | CDS | 18.9 | 1.02 | 1.4 | 19.48 | 0.327 | 2017-02..2025-02 | - |
| 2023-02-05 | HD109055 | A0V | long2pos_specphot 4" | CDS | 7.3 | 1.04 | 3.7 | 19.42 | 0.311 | 2017-02..2025-02 | - |
| 2023-05-12 | V*AIDra | A0V | long2pos_specphot 4" | CDS | 4.4 | 1.46 | 2.4 | 19.48 | 0.326 | 2017-02..2025-02 | excluded_nonlinear |
| 2024-02-02 | HD18571 | A0V | long2pos_specphot 4" | CDS | 8.7 | 1.06 | 0.6* | 19.46 | 0.321 | 2017-02..2025-02 | - |
| 2024-09-11 | HD18571 | A0V | long2pos_specphot 4" | CDS | 18.9 | 1.16 | 1.9 | 19.50 | 0.331 | 2017-02..2025-02 | excluded_nonlinear |
| 2024-11-10 | HD24000 | A0V | long2pos_specphot 4" | CDS | 29.1 | 1.98 | 1.9 | 19.44 | 0.322 | 2017-02..2025-02 | excluded_nonlinear |
| 2024-12-24 | HD79108 | A0V | long2pos_specphot 4" | CDS | 1.5 | 1.53 | 0.9* | 19.43 | 0.311 | 2017-02..2025-02 | - |
| 2024-12-27 | HD21875 | A0V | long2pos_specphot 4" | CDS | 8.7 | 1.51 | 1.1 | 19.46 | 0.323 | 2017-02..2025-02 | - |
| 2024-12-30 | HD21875 | A0V | long2pos_specphot 4" | CDS | 13.1 | 1.46 | 1.4 | 19.44 | 0.318 | 2017-02..2025-02 | excluded_nonlinear |

How to read the table:

- **`thru_common`** is the median filter-free throughput over 19800-23700 A.
- **`zp_mid`** is the zero point at 21500 A, filter included.
- **Read:** every long2pos standard is CDS; `MCDS-1` (2018-01-09) reads out
  as CDS. The 2022-03-12 row has blank `sampmode` and `numreads` (shown as
  -); this is a bookkeeping gap, no number depends on it (section 9).
- **PWV:** a `*` marks a telluric fit outside the Gemini grid
  (`pwv_extrapolated`). In K the water bands are inside the window, so the
  PWV fit is constrained (no `pwv_weak`).
- **Left out of the curves (17 of 55 rows):**
  - 7 `excluded_nonlinear`: A0V frames above 26k ADU. As in H, they do not
    read low (0.312-0.331);
  - 8 `excluded_3mad`, 9-36 percent low. Pointing (2016-01-08, see section
    1), transparency, and two consecutive low nights, 2022-03-24 and
    03-25. Those two are also the two lowest thermal nights (section 5);
    no cause is known;
  - 2 `narrow`: the two narrow-slit reference standards, where slit loss
    enters.
- **A shape outlier.** HD 109055 2016-01-23 has a normal band median
  (0.318) but a wrong shape: 0.03 at 1.95 um and 0.38 at 2.1 um (Figure 1,
  the solid blue curve rising from zero). The same night's thermal fit was
  the 0.80 outlier. The 3-MAD rule tests band medians only, so the row takes
  part. It does not matter: leaving out any one standard
  (`era_curve_leave_one_out.py --group K`) changes the 2012-2016 curve by at
  most 0.35 percent and the 2017-2025 curve by at most 0.15 percent.

## 3. Throughput

![K era curves and per-standard curves](figures/mosfire_K_era_throughput.png)

*Figure 1.* Top: the filter-free K era curves (pixel-wise median, shaded by
the MAD), XTcalc's 2012 K efficiency on our aperture (x 0.95^2 x 75/72.37,
with the K filter divided out), the K half-power band and the common
window. Bottom: every K standard's harvested curve before the combine cuts.
Dotted curves take no part in the era curves.

![K throughput against date](../docs/figures/mosfire_throughput_trend_K.png)

*Figure 2.* `zp_mid` (top) and `thru_common` (bottom) against date, with the
era medians. Open symbols take no part in the curves.

| Era | n | thru_common median | MAD | slope [%/yr] | Curve range [A] |
|---|---|---|---|---|---|
| 2012-04..2016-09 | 16 | 0.317 | 2.4 % | -0.6 +- 1.5 | 19360-23923 |
| 2017-02..2025-02 | 22 | 0.319 | 1.2 % | +0.1 +- 0.1 | 19360-23923 |
| 2025-04.. | 0 | - | - | - | (2017-2025 curve, with a warning) |

**Findings.**

- **No era-to-era change.** The two era medians differ by 0.6 percent. As in
  J and H, the 2017 collimator repair left no detectable step in K.
- **No trend within an era.** In 2017-2025 the slope is +0.1 +- 0.1 percent
  per year over eight years, the tightest of the three bands. Residual
  correlations of `thru_common` (era medians removed) are 0.4 sigma with
  airmass, 0.7 sigma with exposure time and **1.6 sigma with PWV** (r =
  +0.27, 38 rows).
- **The H PWV correlation is not confirmed.** H gave 2.1 sigma, with a PWV
  constrained only at the band edges, and the H report asked that it be
  re-tested in K. Here the water bands are inside the window, the sample
  is larger, and the correlation is weaker.
- **The A0V model works in K.** The one wide-slit white dwarf, Feige 110
  2014-06-01, gives `zp_mid` 19.416. The 37 used A0V rows give 19.33-19.56
  (median 19.45, 3 percent brighter). On the pilot, HD 79108 and Feige 110
  agree in throughput to 0.1 percent.
- **The band edges.** The era curves cover 19360-23923 A. Over the last
  68 A of the ETC window (23923-23991 A), `compute` holds the edge value and
  says so.

**Against XTcalc.** Our era curves times the K filter are **12-13 percent
below** XTcalc's 2012 K efficiency on our aperture: 0.874 (2012-2016) and
0.879 (2017-2025) in the median over 19526-23923 A, and 0.82-0.93 in 250 A
bins. This uses XTcalc's own K mirror reflectance (`KMRef` 0.95^2). H gave
-9 to -10 percent and J -2.9 percent. As in H, our data cannot tell whether
the 2012 commissioning efficiency was optimistic or the mirrors have aged:
the two eras are equal.

## 4. Calibration monitor

`calib_monitor.ecsv` has **19978 K rows on 56 nights** (28836 rows in all
bands). They cover the spatial FWHM, the dome-flat rate, OH line widths and
fluxes, and, new in K, the sky continuum at 2.30-2.40 um, its thermal fit
(`thermal_eps_eff`) and `tube_temp_C` on every on-sky row. The K monitor
lines were frozen at S25b: **20412.305 and 21956.035 A**
(`monitor_lines_K.ecsv`). Rule 5 keeps one line per sub-window, and the
passing lines cluster blueward of 2.2 um. Four lines pass rules 1-4, and
the user kept the 2 (Q&A K-10).

![K monitor](figures/mosfire_K_monitor.png)

*Figure 3.* (a) Night-median spatial FWHM of the K standards: 0.33-1.62",
median 0.57". (b) The dome-flat rate at the three zero-point nodes, night
medians. As in J and H, lamp power and mask differ between nights, so the
outliers are not optics. (c) The OH line flux above the atmosphere over the
Gemini model, per non-twilight frame. (d) The night thermal eps_eff with
its error and the era defaults. The validation night (red) takes no part in
the defaults.

**Reading (c): the K OH ratios are biased high.** The monitor's OH ratio is
the *total* flux in a fixed +-1.5 FWHM window, over the Gemini model in the
same window. That is right in J and H. In K the window also holds the
thermal continuum and the non-thermal excess, which the Gemini model lacks,
so the ratio runs high: night medians 0.7-3.7, median 1.84. On the
validation night the monitor gives 1.50 and 2.42 at the two lines, while
the validation's sky measurement gives 0.99 and 1.02 at the same lines
(section 7). The redder line is more biased, as the thermal term grows to
the red. **The K monitor's OH ratio is therefore not a usable `sky_scale`
until its window subtracts the continuum** (or the model gains the thermal
term and the excess). The ETC does not read the monitor, and its default
`sky_scale` stays 1.0. As in H, the negative values (2024-12-24) come from
1.45 s CDS frames and their electronic pedestal.

## 5. The thermal background (D60)

![eps_eff against TUBETEMP](../docs/figures/mosfire_thermal_eps_K.png)

*Figure 4.* The fitted eps_eff per night against the night's median
`TUBETEMP`, by era, with the era defaults (dotted). Open symbols are the
nights the 3-MAD rule leaves out.

**Model.** `B_th(lambda) = eps_eff x P_ph(lambda, T)` in Gemini units,
added to the sky outside the `sky_scale` bracket and not attenuated by the
atmosphere. eps_eff is referred to above the telescope, and T is the header
`TUBETEMP` (the only warm-structure temperature MOSFIRE records). The ETC
input is `ambient_temp_C`.

**Measurement** (`fit_thermal_continuum.py`, `monitor.thermal_fit`). Per
frame, the 10th-percentile floor of the raw sky per 100 A bin over
2.30-2.40 um, converted above the instrument with the era T_sys, minus the
Gemini floor, is fitted with eps_eff at the night's median `TUBETEMP`.

- Frames in twilight (Sun above -18 deg) and frames whose floor noise
  exceeds a third of the default term (`noise_limited`: the 1.45-3 s
  long2pos frames) are left out. That leaves **21 of 55 nights fitted**:
  33 nights are twilight-only and 1 is noise-limited.
- The pods converted the floor with the provisional XTcalc curve, because
  the K era curves did not exist yet. The rows were re-expressed with the
  era curve, a factor of 1.04-1.18 (`retsys_thermal_rows.py`). On
  2022-03-13 this agrees with a recomputation from the raw frames to 1
  percent.
- The validation nights (2020-12-09, 2021-04-18) are left out of the
  defaults, so section 7's continuum check tests values that night did not
  set.

| Era | nights fitted | kept | eps_eff | MAD | excluded (3 MAD) | TUBETEMP (night median of kept) |
|---|---|---|---|---|---|---|
| 2012-2016 | 7 | 6 | **0.240** | 0.028 | 20160123 (0.802) | -0.62 C |
| 2017-2025 | 14 | 12 | **0.212** | 0.023 | 20200101 (0.303), 20220325 (0.113) | +0.66 C |
| 2025-on | 0 | - | 0.212 (the 2017-2025 value) | - | - | - |

**Findings.**

- **No temperature dependence beyond the Planck function.** Pooled with the
  era offsets removed, eps_eff against `TUBETEMP` has a slope of -0.0011 +-
  0.0035 per K (r = -0.07, p = 0.77, 18 nights). So holding T at `TUBETEMP`
  is not contradicted: the grey body's own temperature dependence is
  enough.
- **But eps_eff is not constant.** At fixed `TUBETEMP` it scatters by 0.032
  (14 percent), and one kept night, 2022-03-24 (0.134), lies outside the
  3-MAD band. No header card predicts this scatter. It sets the floor of
  any thermal prediction, and the schema and the WMKO note say so.
- **Why 0.21-0.24 and not XTcalc's 0.15.** Our frames with XTcalc's T_sys
  give about 0.19. Our measured K throughput, 12 percent below XTcalc's,
  raises that by the same factor. The fitted term with the Gemini model
  reproduces XTcalc's measured May-2012 K sky to within about 10 percent
  (section 8).
- **Sensitivity of the defaults.** With 2021-04-18 (0.253) in the sample,
  the one-pass clip would keep 2020-01-01 and drop 2022-03-24, and the
  2017-2025 value would move to 0.234. That is inside the stated spread,
  but it shows how much the defaults rest on a few nights.

**The default temperature.** `ambient_temp_C` defaults to **1.42 C**, the
median `TUBETEMP` of the 475 on-sky frames of 55 K nights. The 5-95 percent
range is -2.5 to +3.7 C, and the full range -5.5 to +4.9 C. The term
changes by about 8.4 percent per degree:

| ambient_temp_C | S/N per pixel (K = 20 AB, defaults) | thermal / sky (median) | thermal / sky (2.30-2.40 um) |
|---|---|---|---|
| -5.5 | 1.778 | 0.50 | 0.66 |
| -2.5 | 1.664 | 0.57 | 0.72 |
| default (1.42) | 1.524 | 0.65 | 0.78 |
| +3.7 | 1.455 | 0.69 | 0.81 |
| +4.9 | 1.410 | 0.71 | 0.82 |

So the temperature alone moves the band-median S/N of a faint K source by
-7 to +17 percent over the observed range. The 14 percent eps_eff scatter
moves the thermal term by as much again.

## 6. Sky continuum between the OH lines (D61)

![K sky excess](figures/mosfire_K_sky_excess.png)

*Figure 5.* `keck_etcs/data/sky/mosfire_sky_excess_K.ecsv`: the excess of the
measured sky over the model (Gemini plus the night's thermal term), as the
10th-percentile floor per 100 A (blue, with its error), together with the
measured floor and the model floor, in Gemini units. The y axis is linear
below 2 and logarithmic above.

**Measurement** (`scripts/mosfire/measure_sky_excess.py --band K`).

- **Data:** frames of 60 s and longer. That means 52 x 179 s science frames
  of the validation night 2021-04-18 (0.7" long slit, dark) and 2 x 119 s
  frames of Per-emb 25 on 2019-10-13 (1.5", Moon full): 54 frames, 9.35 x
  10^6 column-seconds. Every extracted object is masked. The standards'
  1.5-29 s long2pos frames cannot measure the floor (as in H).
- **Method:** as in H, with one addition. The thermal term is in the model
  before the floors are taken, so the curve is the *non-thermal* excess.
  Each night's term uses that night's own fitted eps_eff (0.253 and 0.222)
  at each frame's `TUBETEMP` (`--thermal-eps night`).
- **Why the night's own eps_eff.** The defaults were fitted on the same
  2.30-2.40 um floor. With the night's own value the curve is about zero
  there by construction, and holds only what the grey body does not
  explain. With the era default, the validation night's +19 percent of
  thermal emission would stay in the curve, and `compute` would add it on
  every night.

**Result.** The excess is **1.11 +- 0.02 Gemini units** in the band median
(split-half error). The two nights agree: 0.9 and 0.8. It is largest at
1.96-2.00 um and 2.10-2.12 um (2-3 units) and scatters about zero above
2.28 um (-1 to +2.6 per bin). That is about H's level (1.00), the Maihara
continuum. As in H, part of the per-bin structure may be OH wings beyond a
Gaussian LSF. `compute` adds the curve inside the `sky_scale` bracket for
every K prediction; the thermal term stays outside it. The curve's meta
says `thermal_subtracted: true`, so `compute` uses it as it is. H's curve
lacks the flag, because it was measured as the whole sky minus Gemini, so
`compute` subtracts the default thermal term from it to avoid counting the
term twice.

## 7. Validation on J1342+0928 (2021-04-18)

![J1342 validation](figures/mosfire_K_validation.png)

*Figure 6.* Top: S/N per pixel of the 46-frame coadd, measured (PypeIt) and
predicted (ETC). Middle: the ratio in 50 A bins, for all pixels and between
OH lines. Bottom: the sky measured from the raw frames against the model.

**Setup.**

- **Target:** the z = 7.54 quasar J1342+0928 (Hennawi program), one of two
  K validation points in the KOA census (S23c). The other, J0313-1806 on
  2020-12-09, cannot be reduced: its only K flats are lamp-on dome flats
  through a 23" slit (`LONGSLIT-3x0.7`), the lamp is not in the header, and
  the science and standard used the 46" slits
  (`check_night_flats.py`).
- **Observations:** 0.7" long slit, 46 x 178.9 s ABBA (frames 0152-0197),
  MCDS-16, airmass 1.08, PWV 1.79 mm (the standard's fit), `TUBETEMP`
  -1.0 C.
- **Two objects in the slit.** A star 20" from the quasar and about 2.5 mag
  brighter was put on the slit with it. `validate_j0841.py --object
  faintest` takes the quasar. The seeing comes from the star (`--seeing-from
  brightest`): 0.365", growing from 0.34" to 0.6" over the sequence. In the
  last two frames (0198-0199) only the star was extracted, so they are left
  out.
- **Reduction:** the whole night in a pod on image 0.2.13 (`--findobj-snr
  10`), including the 46 science frames.
- **Fluxing:** P330E through the 1" slit gives an end-to-end 0.235 against
  the era's 0.319 (slit loss; better than H's off-centre GD153 at 0.52).
  The night's sensfunc is raised to the 2017-2025 era curve (`--sens-scale
  era`: factor 1.35, 2.5 percent rms), so the signal side rests on the
  standards' throughput. The noise side is independent (design 6.1).
- **ETC input:** the fluxed coadd, divided by the ETC's own atmospheric
  transmission and slit fraction, then smoothed. Intrinsic K = 20.16 AB;
  `ambient_temp_C` = the night's -1.0 C.
- **Script:** `scripts/mosfire/validate_j0841.py --band K --date 20210418
  --target z7_J1342+0928o --standard P330E --sens-scale era --object
  faintest --seeing-from brightest --frames m210418_0152 ... m210418_0197`.

| Quantity | Without the excess curve | With it (shipped) |
|---|---|---|
| Median S/N per pixel, 19536-23991 A | measured 9.85; ETC 12.33 | measured 9.85; ETC 10.80 |
| ETC / measured S/N, band (criterion 20 %) | 1.160 | **1.049** |
| ETC / measured S/N, between OH lines (criterion 10 %) | 1.201 | **1.048** |
| ETC / measured S/N, per frame (median, range) | 1.10 (0.93-1.35) | 0.98 (0.82-1.17) |
| Signal, ETC / measured | 1.019 | 1.019 |
| Sky, measured / model, OH lines | 1.002 | 0.983 |
| Sky, measured / model, between lines | 1.619 | 1.153 |
| With `sky_scale` = the night's interline ratio: band / interline | 1.085 / 1.133 | 1.018 / 1.018 |
| Thermal floor 2.30-2.40 um, measured / ETC at -1.0 C (criterion 30 %) | 1.141 | **1.089** |
| The same at the default 1.42 C | 0.956 | 0.919 |
| OH centroids, measured - Gemini | -0.38 A (47 lines) | -0.39 A (39 lines) |

**Reading.**

- **The ETC passes, close to unity.** With the excess curve it predicts 5
  percent more S/N than measured, over the band and between the OH lines
  alike. The signal agrees to 2 percent, so the test is of the noise side.
  Most of what remains is the sky between the lines, 15 percent brighter
  than the model on this night. With the night's own level the ratios are
  1.02.
- **The thermal continuum** is 9 percent above the prediction at the
  night's temperature. That is consistent with the night's own eps_eff
  (0.253) against the default (0.212), given that the thermal term is 83
  percent of the predicted floor there. At the default temperature the
  ETC would be 8 percent high instead. Both are well inside 30 percent and
  inside the 14 percent night-to-night scatter of section 5.
- **What is independent.** The excess curve comes mostly from these frames,
  so the between-line agreement is partly by construction (as in H). The
  band criterion, the OH lines and the thermal floor are the tests; the
  thermal defaults exclude this night.
- **The faint-source regime.** The quasar reaches 1.7 per pixel per frame,
  so the sky, the thermal term and the read noise dominate: this is the
  noise model in its K setting. Unlike H's validation night, this night's
  OH lines were at the Gemini mean (0.98-1.00).
- **The coadd, not the frames in quadrature.** The coadd's S/N (9.85) is the
  measurement. The frames combined in quadrature give 11.47, but that
  statistic is biased high by about sqrt(1 + 1/SNR_frame^2) when a frame's
  S/N per pixel is near 1 (1.15-1.2 here, under 1 percent for H). In a clean
  window the coadd's ivar is 0.96 of the sum of the frames' ivar. Both
  quote errors 5-10 percent above their pixel scatter
  (`check_coadd_noise.py`).
- **Aperture.** The best `aperture.length_fwhm` is 2.86 (band 1.000)
  against the default 1.5 (1.049). The ratio is flat near unity, so this
  night does not constrain the aperture.
- **Wavelengths.** OH centroids sit 0.39 A (0.18 px) blue of the Gemini
  grid, consistent with N5 in a third band.

## 8. Comparison with XTcalc

`scripts/mosfire/compare_xtcalc.py --band K` runs the line-by-line port of
XTcalc v2.0 on XTcalc's own K files (see `docs/XTcalc_bug.md`). It passes
the PDF's K worked example (S/N 8.85 against 9.10). XTcalc has **no thermal
term**: its May-2012 measured MOSFIRE K sky holds the thermal emission. So
our attribution has explicit steps for the excess (D61) and the thermal
term (D60).

![XTcalc comparison](figures/mosfire_K_xtcalc_comparison.png)

*Figure 7.* Median S/N per pixel against K (AB): XTcalc as coded, XTcalc's
true band median, and keck_etcs. Flat f_nu, 4 x 120 s MCDS-16 ABBA, 0.7"
seeing; keck_etcs at airmass 1.2, PWV 1.6 mm, the 2017-02..2025-02 curve,
the K excess, the default thermal term and the default aperture.

| K (AB) | 0.7": XTcalc | true median | keck_etcs | ratio | 1.0": XTcalc | true median | keck_etcs | ratio |
|---|---|---|---|---|---|---|---|---|
| 17 | 50.19 | 50.25 | 22.75 | 0.453 | 42.82 | 43.13 | 22.91 | 0.535 |
| 18 | 22.06 | 22.20 | 9.42 | 0.427 | 18.40 | 18.46 | 9.39 | 0.511 |
| 19 | 9.201 | 9.254 | 3.804 | 0.414 | 7.550 | 7.583 | 3.788 | 0.502 |
| 20 | 3.732 | 3.757 | 1.524 | 0.408 | 3.040 | 3.061 | 1.515 | 0.498 |
| 21 | 1.496 | 1.508 | 0.608 | 0.406 | 1.216 | 1.227 | 0.605 | 0.497 |
| 22 | 0.597 | 0.602 | 0.242 | 0.406 | 0.485 | 0.490 | 0.241 | 0.497 |
| 23 | 0.238 | 0.240 | 0.097 | 0.406 | 0.193 | 0.195 | 0.096 | 0.496 |

**Attribution** (0.7" slit; the factor is each step's S/N over the step
before; K = 17 / 20 / 23):

| Step | Change | Factor |
|---|---|---|
| 1 | XTcalc band-median quirk removed | 1.001 / 1.007 / 1.009 |
| 2 | Area 75 -> 72.37 m^2, AB zero point 48.59 -> 48.6 | 0.974 / 0.973 / 0.973 |
| 3 | Throughput: XTcalc 2012 -> our 2017-2025 curve x K filter | 0.907 / 0.921 / 0.923 |
| 4-5 | Atmosphere: Gemini grid at airmass 1.0; airmass 1.0 -> 1.2 | 1.000; 0.993 / 0.989 / 0.985 |
| 6 | Sky: MOSFIRE 2012 measured -> Gemini model | 1.467 / 1.941 / 2.014 |
| 7 | Sky: + continuum excess (D61) | 0.907 / 0.778 / 0.762 |
| 8 | Sky: + thermal grey body (D60, eps_eff 0.212 at 1.42 C) | 0.721 / 0.616 / 0.606 |
| 9 | Read noise 3.75 -> 5.8 e-; dark 0.005 -> 0.008 | 0.985 / 0.977 / 0.979 |
| 10 | Extraction pixels theta/0.18" = 3.89 -> 6 | 0.848 / 0.809 / 0.806 |
| 11 | Slit x aperture loss: none -> Moffat 0.561 | 0.585 / 0.563 / 0.561 |
| 12 | Sampling and LSF: XTcalc's 2.1 A and R 3620 -> 2.1850 A, our measured LSF, the K window | 1.102 / 1.106 / 1.106 |
| 13 | `compute` against the step-12 engine | 1.000 |

**Reading.**

- **No quirk in K.** XTcalc's band-median indexing error costs under 1
  percent in K (5-9 percent in H, 34-74 percent in J).
- **The omitted losses dominate.** keck_etcs gives 0.41 of XTcalc through
  0.7", nearly independent of magnitude. The largest single step is the
  slit and aperture loss XTcalc omits (x0.56). The extraction pixels
  (x0.81) and the throughput (x0.92) follow.
- **The sky steps cancel to 7 percent.** Replacing XTcalc's measured 2012
  sky with the Gemini model alone would raise the S/N at K = 20 by x1.94;
  the excess and the thermal term bring it back down (x0.78 x0.62). Net
  x0.93: our full K sky is 7 percent brighter, in S/N, than XTcalc's 2012
  measurement. Fitted on our own frames, the model reproduces an
  independent measurement of the K sky to that level.
- **The chain closes** on `compute` to better than 0.01 percent.

## 9. What the ETC predicts

![ETC example](figures/mosfire_K_etc_example.png)

*Figure 8.* Left: `compute` for a K = 20 AB point source with the defaults
(0.7" slit and seeing, 4 x 120 s ABBA MCDS-16, airmass 1.2, PWV 1.6 mm,
`ambient_temp_C` 1.42, latest era): S/N per pixel, and the source, sky and
thermal electrons per pixel (the thermal term is part of the sky). Right:
the exposure per frame for S/N 5 per resolution element in 8 frames, K
beside H and J.

| Era (K = 20 AB, defaults) | S/N per pixel | S/N per resel |
|---|---|---|
| 2012-04..2016-09 (eps_eff 0.240) | 1.48 | 2.39 |
| 2017-02..2025-02 (eps_eff 0.212) | 1.52 | 2.46 |
| 2025-04.. (2017-2025 curve and eps_eff) | 1.52 | 2.46 |

- **K against H and J.** At 20 AB, K gives 1.52 per pixel against H's 3.56
  and J's 4.47. For S/N 5 per resolution element in 8 frames, K needs about
  1.6x H's exposure at 18-19 AB, 4x at 20 AB and 6-7x at 22-23 AB (Figure 8,
  right). The thermal background, rising to the red and two thirds of the
  sky, is what makes the difference.
- **The red half of K is thermal-limited.** In the default case the thermal
  term is 65 percent of the sky in the median and up to 94 percent at the
  red edge. Section 5's table shows what `ambient_temp_C` does.
- **Saturation (D62).** The default K case is not near non-linearity: the
  brightest pixel, on the 20412 A OH line, reaches 8.7k ADU in 120 s, and
  `frac_pix_nonlinear_1pct` = 0. The brightest K OH line (2.001 um) reaches
  26k ADU in about 7 minutes through 0.7".
- **Warnings in every default K output:** the 2025-04.. era uses the
  2017-2025 curve, and the throughput is held constant over 23923-23991 A.
  No thermal or excess warning remains.

## 10. Limitations and open items

- **eps_eff scatter.** 14 percent night to night at fixed `TUBETEMP`, with
  no header to predict it. A user with a measured K sky can set
  `sky_scale` (for the non-thermal part) but has no input for eps_eff yet.
  The two lowest nights (2022-03-24, 03-25) are also the two lowest
  throughput nights, which suggests a common cause (dust, mirror state)
  worth following up with the observatory.
- **Sky excess from one night.** 52 of the 54 frames are from 2021-04-18. A
  second K night with >= 60 s narrow-slit frames would test the 1.11-unit
  level and the per-bin structure.
- **K monitor OH ratios.** The fixed-window OH flux includes the thermal
  continuum, so the K ratios are biased high (section 4). The window should
  subtract a continuum in K, or the model should include the thermal term
  and the excess.
- **Short-frame pedestal in the monitor** (as in H): the 1.45 s CDS frames
  give negative OH ratios.
- **No 2025-04.. K standard,** and only one wide-slit white dwarf (Feige
  110, 2014). The 2017-2025 era rests on A0V stars alone.
- **Throughput 12-13 percent below XTcalc's 2012 K efficiency.** Not
  explained; the eras show no decline between 2014 and 2024.
- **Census flats.** The validation census counted flats without checking
  the lamp state or the mask, so 2020-12-09 looked reducible. MOSFIRE dome
  flats do not record the lamp in the header.
- **Bookkeeping:** the 2022-03-12 row has blank `sampmode` and `numreads`
  (`verify_harvest.py` check 1). No number depends on them; the cause in the
  0.2.12 harvest is not yet traced.

## 11. Provenance

- **Products** (`mosfire-2026.10-dev`, registered in
  `keck_etcs/data/index.yaml`):
  - `keck_etcs/data/mosfire/throughput/mosfire_thru_K_{2012-2016,2017-2025}.ecsv`;
  - the K rows of `standards.ecsv` and their curves
    `throughput/standards/*_K.ecsv`;
  - `sky/mosfire_sky_excess_K.ecsv`;
  - `monitor/monitor_lines_K.ecsv` and `monitor/thermal_defaults_K.json`;
  - `pypeit_par/keck_mosfire_K.sens`;
  - the K rows of `lsf_measurements.ecsv` and of `calib_monitor.ecsv`;
  - `THERMAL` in `keck_etcs/instruments/mosfire.py`.

  They take the calibration tag at the Y/H/K release (S27).
- **Reductions behind the 55 rows:**

  | Image | PypeIt | Rows | Used in the curves |
  |---|---|---|---|
  | 0.2.11 (pilot) | `5cb039c` | 3 | 2 |
  | 0.2.12 (batch 1) | `5cb039c` | 48 | 34 |
  | 0.2.13 (sweep, validation) | `486a92e` | 3 | 2 |
  | local (reference, in the 0.2.6 image's PypeIt) | `b0447b7` | 1 | 0 |

  Every row carries its image, digest, PypeIt SHA and keck-etcs SHA. The
  digests are in `nautilus/README.md`, section 3.
- **Validation record:** `$KECK_ETCS_DATA/mosfire/20210418/K/validation/`
  (with the excess curve) and `validation_S25c_no_excess/` (without it).
  They are on the workstation only, not on the bucket or in git.
- **Checks** (2026-12-09): `pytest keck_etcs/tests` 162 passed;
  `scripts/check_docs.py` ALL CHECKS PASS; `regen_regression_fixtures.py`:
  `reference_K.json` is the K fixture (`examples/K_point.json`, S/N 1.524
  per pixel). `verify_harvest.py` fails on one row only (the blank
  `sampmode` above). Q&A K-11 (a) repaired the two older failures (17 H
  curve metas and `job_name = local`).

## 12. Milestone status (design 9.8, K)

| Item | Status | Evidence |
|---|---|---|
| 1. Throughput trend table and plot, >= 10 KOA wide-slit standards over >= 2 eras | **Met** (pending the release tag) | 38 standards in the curves over two eras, medians 0.317 and 0.319, inside 0.16-0.51; section 3, Figures 1-2 |
| 2. `compute()` for K with examples, fixture, XTcalc comparison and the thermal term | **Met** | `examples/K_point.json`, `reference_K.json`; section 8; per-era thermal defaults with their spread (section 5) |
| 3. One validation night within 20 percent; the 2.30-2.40 um continuum within 30 percent | **Met** | 1.049 over the band, 1.048 between OH lines, thermal floor 1.089 (section 7) |
| 4. K footprint, LSF and monitor lines measured with provenance | **Met** | footprint 19535.9-23991.1 A; LSF 2.614 px at 0.7" and 5.370 px at 1.5" (`lsf_measurements.ecsv`); `monitor_lines_K.ecsv` |
| 5. Sky-excess curve measured | **Met** (one night) | `mosfire_sky_excess_K.ecsv`, 1.11 +- 0.02 units, thermal term subtracted (section 6) |
| 6. Design document as built for K | **Met** | design 9.5 (S25c paragraphs) and 9.8 "K as built" |
