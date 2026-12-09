# keck_etcs: exposure time calculators for the Keck spectrographs

`keck_etcs` predicts signal, noise, S/N and saturation for Keck spectroscopy.
Its throughputs, sky and detector terms come from real, reduced data: standard
stars that we reduce ourselves with [PypeIt](https://github.com/pypeit/PypeIt),
the Gemini Maunakea sky models, and Keck's measured detector values. The
first instrument is **Keck/MOSFIRE long-slit spectroscopy: J and J2, H, and now K**
(the [J-band report](results.md), the [H-band report](results_H.md) and the
[K-band report](results_K.md)).

The calculator is a Python library with one JSON-in, JSON-out call,
`keck_etcs.etc.compute`, and a command-line wrapper. W. M. Keck Observatory
will host the observatory's web front end; these pages document the library,
its calibration and its validation.

```{toctree}
:caption: Using the ETC
:maxdepth: 2

etc
getting_started
examples
wmko_api_note
field_reference
api/index
```

```{toctree}
:caption: Calibration and validation
:maxdepth: 2

results
results_H
results_K
changes
citing
```

```{toctree}
:caption: Developer
:maxdepth: 1

developer/calculations
developer/testing
keck_mosfire_design
developer/nautilus
keck_mosfire_implementation
XTcalc_bug
XTcalc_HOWTO
```
