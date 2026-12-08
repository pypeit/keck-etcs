# keck-etcs on Nautilus: operator guide

How the PypeIt reductions behind the keck-etcs calibrations run on the NRP
Nautilus cluster, and how to operate them. The design is in
`docs/keck_mosfire_design.md` (4.8; D30-D39). The work logs are under
`claude_prompts/keck_mosfire/`.

The ETC itself never touches Nautilus or S3: its products ship in git
(`keck_etcs/data/`).

Contents:

1. Namespace, bucket, credentials
2. Bucket layout and the local mirror
3. Image: build and push
4. The PypeIt pin
5. kubectl idioms and the credentials test
6. Reducing a batch of nights
7. Sweeping failures
8. Syncing products back
9. Backup
10. Cutting a calibration release

## 1. Namespace, bucket, credentials

- **Namespace:** `pypeit`; `kubectl` context `nautilus`.
- **Bucket:** `s3://keck-etcs` on Nautilus S3 (Ceph RGW), path-style
  addressing.
  - Endpoint from outside the cluster: `https://s3-west.nrp-nautilus.io`.
  - Endpoint inside it: `http://rook-ceph-rgw-nautiluss3.rook`.
  - Scripts read the endpoint from `ENDPOINT_URL`; `KECK_ETCS_BUCKET`
    overrides the bucket name.
- **The bucket is private** (D32). Only the owner's keys can list, read or
  write it, and anonymous requests get HTTP 403. Nothing in it is shared by
  URL. WMKO and collaborators get the products through the ECSV and FITS
  files committed to git.
- **Local credentials:** an AWS profile holding the Nautilus keys, selected
  with `AWS_PROFILE` (default `default`), or `AWS_ACCESS_KEY_ID` and
  `AWS_SECRET_ACCESS_KEY` in the environment. There is no anonymous
  fallback.
- **In-pod credentials:** a Secret in `pypeit`, mounted, never copied, at
  `/root/.aws/credentials` (`subPath: credentials`), with `HOME=/root`.
  Manifests take its name from `KECK_ETCS_S3_SECRET`:
  - `prp-s3-credentials`, the default: the namespace's existing S3 secret,
    verified to read and write `keck-etcs` (S1b);
  - `keck-etcs-s3-credentials`, the fallback (section 5).
- **No secret value ever appears in this repository,** in a log, or in a
  pod's output. `kubectl get secrets` lists names only; never use `-o yaml`.
- **Widening bucket access** (optional, not done): if WMKO or collaborators
  ever need the S3 products directly, the options are a read policy for
  named users or pre-signed URLs. Not needed while the products ship in git.

## 2. Bucket layout and the local mirror

```
s3://keck-etcs/
  mosfire/<YYYYMMDD>/raw/*.fits, manifest.ecsv     # KOA frames + per-frame manifest (sha256, SAMPMODE, ...); every band of the night
  mosfire/<YYYYMMDD>/<band>/...                     # Y, H, K products (redux, sens, harvest, run_manifest.json, run.log, gates.json,
                                                    #   pypeit_pin_check.json, pod.log, reference/), one set per band (design D55, S23d)
  mosfire/<YYYYMMDD>/redux/<night>.pypeit           # J, J2, J3 products stay at the night level (below)
  mosfire/<YYYYMMDD>/redux/Calibrations/            # WaveCalib*, Flat*, Edges*, Tilts*
  mosfire/<YYYYMMDD>/redux/Science/spec1d_*.fits    # spec1d always; spec2d only when SPEC2D=1
  mosfire/<YYYYMMDD>/redux/QA/                      # PypeIt QA PNGs
  mosfire/<YYYYMMDD>/sens/                          # sensfuncs (per frame and coadd), telluric QA
  mosfire/<YYYYMMDD>/harvest/                       # <std>_<date>_row.ecsv, <std>_<date>.ecsv, <night>_monitor.ecsv
  mosfire/<YYYYMMDD>/run_manifest.json, run.log, pod.log, gates.json, pypeit_pin_check.json
  manifests/nights_<batch>.csv                      # night manifests that drive the Indexed Jobs
  runs/<job_name>/status/<index>_<night>.ecsv       # one status row per pod
  runs/<job_name>/download_status/                  # KOA download Job status rows
```

`$KECK_ETCS_DATA` (default `~/Projects/PypeIt/keck-etcs-data`) is the
local mirror, with the same layout. `keck_etcs.paths.night_dir()` and
`s3_prefix()` build the local path and the bucket key from the same parts;
both take `band=` (`night_dir('mosfire', date, band='H')` is
`mosfire/<date>/H`, `night_dir(..., 'raw', band='H')` the shared
`mosfire/<date>/raw`). The scripts that work on one night
(`reduce_standard.py`, `build_sensfunc.py`, `gates.py`, `harvest_sens.py`,
`measure_lsf.py`, `stage_reference.py`, `verify_nights.py`) take `--band`,
defaulting to `$BAND` (then `$FILTER`), which the Job exports from the
manifest's `band` column.
`$KECK_ETCS_DATA/external/` (the XTcalc tarball) is local only.

`scripts/nautilus/s3_sync.py` (boto3) is the local access path. It is
idempotent by key and size:

```
python scripts/nautilus/s3_sync.py ls   mosfire/20220409/raw
python scripts/nautilus/s3_sync.py push mosfire/20220409/raw [--dry-run] [--jobs 8]
python scripts/nautilus/s3_sync.py pull mosfire/20220409 --include 'sens/*' 'harvest/*' [--force] [--dry-run]
python scripts/nautilus/s3_sync.py pull mosfire/20220409 --calibs      # also Calibrations/WaveCalib*
```

`AccessDenied`, invalid keys and a missing profile all exit with status 3
and name the credential source.

## 3. Image: build and push

`gitlab-registry.nrp-nautilus.io/profx/keck-etcs` is public, so pods need
no `imagePullSecret`. Build it on the Linux workstation (the laptop has no
Docker), from a clean keck-etcs work tree:

```
bash nautilus/build_image.sh            # build only
bash nautilus/build_image.sh --push     # build and push <version> and latest
```

- **Tag:** `keck_etcs.__version__`. Bump it in `keck_etcs/__init__.py`
  before every build that should be distinguishable.
- **`--push` refuses a dirty work tree,** so every pushed tag maps to a
  keck-etcs commit.
- **Contents:**
  - PypeIt at the pin (section 4);
  - keck_etcs with its data;
  - the PypeIt cache in `/opt/cache/pypeit` (MOSFIRE GitHub data, and the
    TellPCA grid checked against `telluric_grid.sha256`);
  - `KECK_ETCS_GIT_SHAS` (PypeIt and keck-etcs SHAs) as ENV and label.
- **Build guards:**
  - the PypeIt version ends with the pin's short SHA;
  - the TellPCA grid is in the cache;
  - `run_pypeit --help` and `pypeit_sensfunc --help` run;
  - `import keck_etcs.calib.harvest` works;
  - no SHA in `KECK_ETCS_GIT_SHAS` is `unknown`.
- **Registry login.** `--push` logs in through its own Docker config,
  `PUSH_DOCKER_CONFIG` (default `~/.docker-keck-etcs`). A deploy token is
  per project, and one Docker config holds one login per host. One-time
  setup, by the user:

  ```
  mkdir -p ~/.docker-keck-etcs
  printf '%s' '<token>' | DOCKER_CONFIG=~/.docker-keck-etcs docker login \
      gitlab-registry.nrp-nautilus.io -u 'gitlab+deploy-token-1383' --password-stdin
  ```

  The token itself stays with the user.
- **Registry hangs:** if a push stalls for more than about 10 minutes, on
  "Waiting" or at the manifest step, interrupt it and push again (or
  `DOCKER_CONFIG=~/.docker-keck-etcs docker push <image>:<tag>`). Layers
  already uploaded are skipped.
- **Check the push** with `docker manifest inspect <image>:<tag>`; `:latest`
  must show the new digest.
- **After a push,** record the tag in the table below and point the three
  Job manifests at it:
  - `night_job.yaml`, `validate_job.yaml`, `koa_download_job.yaml`;
  - in each: the `image:` line, the digest comment and
    `KECK_ETCS_IMAGE`;
  - then run `python nautilus/validate_manifests.py`.

| tag | PypeIt pin (`etc-fixes`) | keck-etcs | digest | notes |
|---|---|---|---|---|
| 0.2.11 | `5cb039c4ffce0e81fa77bb02c1f35d5a5b38fcb8` | `412c2ca` | `sha256:fe594ac0db341598d9ad3ef25c396033da8b90b5b5dbdc53848ddab2aa721932` | S25a/S25b K: the thermal term and the K monitor (`tube_temp_C`, `sky_continuum`, `thermal_fit`, `noise_limited`); `keck_mosfire_K.sens` (polyorder 4, tell_npca 3, `hydrogen_mask_wid` 30); the driver drops another star's KOA `standard` frames; PypeIt `IRSensFunc` passes `hydrogen_mask_wid` (Q&A K-7); the narrow-slit path of S24b (`--findobj-snr`, advisory `thru_median` gate, `narrow` rows out of the combine). |
| 0.2.12 | `5cb039c4ffce0e81fa77bb02c1f35d5a5b38fcb8` | `f595fc5` | `sha256:24e1d2a7bd65089810d6bfac3c3bdec19ab8fe7983b8c7f8db4b5d053e7ef135` | S25b part 2 (K pilot): long2pos_specphot frame selection by the S/N-weighted median FWHM (`specphot_select`; 2017-06-15 K was `no trace`); `thermal_fit` writes a `twilight` night row; K monitor lines frozen (20412.305, 21956.035 A); night Job memory 20Gi. |
| 0.2.13 | `486a92e6b7fb4dc2619f220b1bc8ae918207303f` | `747ce2e` | `sha256:d86bc69b780f96e949ee661138ec43fe9f1811b2b9e20f5bf59ab78a27bc63a9` | S25c K batch 1 sweep: PypeIt `transfer_wavecal` dispersion from distinct lines only (`long2pos_line_dispersion`; 2022-03-13 K crashed on an infinite RMS). **Current** |
| 0.2.10 | `54e68d7767acee2f9ca4ee8d0f36c4f890bb8b38` | `6a51d43` | `sha256:672a59c4e70c30e9cf0f23adf4d6efdef67fc894ee5ea8e9be7dd7d806075a2f` | S24b H sweep-1 fixes: PypeIt `read_slit_list` reads the `*_Slit_List` ASCII tables of a frame whose table bytes are shifted into the FITS padding (2016-01-06); the driver leaves an empty `add_slits` key out of the `[[slitedges]]` block (an empty line crashed `run_pypeit`, 2016-01-08); `backup_products.py` covers the band directories. |
| 0.2.9 | `b8a6a19cc5e8a54899ea318065a41333c8ef7163` | `c3e6df6` | `sha256:6e0c5801a3c83f20adddcc407a779a3a46db8521c6f529b063e0eea52b28f34a` | S24b H batch-1 sweep fixes: PypeIt `arc.fit_arcspec` skips a fit window under three pixels (a spurious slit's empty arc crashed `run_pypeit`, 2016-01-08); another mask's flats or arcs are left out only when the standard's mask has its own (19 nights: calibrations through plain `long2pos`); one slit per CSU bar carved from the trace by the mask geometry (`bar_slit_edits`; open-CSU flats, spurious slits); band-suffixed curve files. Ran H sweep 1 (16 of 19). |
| 0.2.8 | `5e92ff9416105763b1aae2ee39bde1fa8321c919` | `78e2058` | `sha256:780dbaf68d96c8b650599a00932750abb26511fdf9031c1d2b1a6fbcefdd51ef` | S24a H pilot fixes: PypeIt `long2pos_match_bars`/`long2pos_bar_slits` (bars matched to slits by position in `transfer_wavecal`, a bar keeps the better fit); calibration frames of another CSU mask left out on specphot nights; H monitor lines frozen; OH fluxes in the 0.7" bars of long2pos frames. Ran H batch 1 (16 of 35 indexes). |
| 0.2.7 | `b0447b74ea01ac0ba8496817afaa336e573791c0` | `c5c8e53` | `sha256:46e80edaf6eef0469530dae0d57fd756a8d6de64d221bbf873e2e07a16509dc2` | S24a: H sensfunc settings (`keck_mosfire_H.sens`, polyorder 4, tell_npca 2); A0V model scaled to the band's own 2MASS magnitude (D51, `--mag`, `HMAG_2MASS`/`KMAG_2MASS`); filter-edge mask and LSF `resln_guess` for Y/H/K sensfuncs; `nights_pilot_H.csv`; the H pilot ran on this push. Re-pushed 2026-10-31 at `bf0b499` with the same pin, `sha256:e6c69cb7ffd438aebffcd95069542a80c921075d63181cff438b538dbdb76a79` (no PypeIt change). |
| 0.2.6 | `b0447b74ea01ac0ba8496817afaa336e573791c0` | `d34a000` | `sha256:c9e01c3415afe8d5b5739e022c90600ebc7aa809275a9d89a4120dca49cc3f92` | pin moved to `etc-fixes` `b0447b7`: read noise from `SAMPMODE`/`NUMREADS` (S17) and `SLITRANGE` from product headers for `pypeit_sensfunc` on short long slits (S23d); per-band layout `mosfire/<night>/<band>/`, `--band`, `GATES_REFERENCE=auto`; H/K reference reductions. |
| 0.2.5 | `bc18a3ba46d1d331da0875424c63999e578a4937` | `10a469f` | `sha256:69591fcbdb595ca0b24438f9b4cf803d0ad48dedbe36141a8d211e3b3a4daed4` | `construct_basename` fix (`/` in KOA target names); long2pos bar split; S15b sweep. |
| 0.2.4 | `fb6fb62c46383b09c5c13f1edcad97d3367fa0cd` | `58d5652` | `sha256:258e52f474676199e52a9a3969861445c542fcc6790940792e9de5ccac31d13b` | harvest `excluded_nonlinear` flag; S15b batch 1 |
| 0.2.3 | `fb6fb62c46383b09c5c13f1edcad97d3367fa0cd` | `fdfb1d7` | `sha256:99cc0d6379326b165270eba073a8b12ac716d71965a406781fe8a9293da42adf` | 4" bar wavelength transfer (`transfer_wavecal`), specphot object filter; S15a pilot |
| 0.2.2 | `fb4790520e4ccd49d39d42ed8438a614f307030b` | `09e9eee` | `sha256:920bd25f80483fe1c47ae70605bbd299229e6ecb593ca29f31fe5ebdfd746138` | long2pos bars, OH-arc cap (`MAX_OH_ARCS`), align-box fix, frozen monitor lines |
| 0.2.1 | `8017f47997d6417d797be6d0a0358d7acb8918b5` | `31488fa` | `sha256:1a8e82918c8a517089cbdf87a6c2ea9cc06345c9c9d4e8a21ae081925ed3cce3` | first pilot run |
| 0.2.0 | `8017f47997d6417d797be6d0a0358d7acb8918b5` | `8ab7cb9` | `sha256:aa538854d3b807696821f1df89bafff31ee325176576d60663df1ed7f291d978` | KOA download Job (`scripts/koa/`); S14b batch 1 downloads |
| 0.1.6 | `8017f47997d6417d797be6d0a0358d7acb8918b5` | `b2883b6` | `sha256:0c5e88fd838e24f9e658be3a01ffee276d80546df772a9da19da9c0ce912a357` | 2022-04-09 products of S10/S11 (LDS749B, J0841 validation) |
| 0.1.5 | `8017f47997d6417d797be6d0a0358d7acb8918b5` | `8678043` | `sha256:f3da5d0430e0af8c3826e45a702636c3ae818cf47dac0521333db1090e99bb01` | in-pod harvest; S6 closed (2026-10-04) |
| 0.1.4 | `8017f47997d6417d797be6d0a0358d7acb8918b5` | `83ba931` | `sha256:1a1d45f06bffb31dbfb965cbfaa927d011d9cb04f273775e3a48808a9f24cced` | `tell_npca = 3`; first image to pass every S4b gate |
| 0.1.3 | `8017f47997d6417d797be6d0a0358d7acb8918b5` | `d9f6d5f` | `sha256:2635e79f811b77b486fd9cf6243fcd7697d520af169cca52597b60a751ee4e64` | PypeIt `refine_trace` (off for MOSFIRE) |
| 0.1.2 | `275a012dfcb708d4f0eaeebd56d2513083244b24` | `534725e` | `sha256:51f39684e765569099d7f6e0b55668179f1f43ee05d4070546ff0e59ce1ab19c` | band-level `zp_agree` and `spec1d_agree` gates |
| 0.1.1 | `275a012dfcb708d4f0eaeebd56d2513083244b24` | `f211d4d` | `sha256:44faabcd081e96617ebeed3d05ce3b6d67883dab274c8cc17efa16ed36de09df` | S4b helpers (`gates.py`, `status_row.py`) |
| 0.1.0 | `275a012dfcb708d4f0eaeebd56d2513083244b24` | `d4c5871` | `sha256:12793464bc5131985f1289984b7fdb138605861b78abb7e49ecd82400fec7866` | dry-run image (S4a) |

Images are about 2.2 GB.

## 4. The PypeIt pin

- **The pin files:**
  - `pypeit_pin.txt` holds the one PypeIt commit the image installs, as a
    full SHA.
  - `build_image.sh` requires it to be on the history of a branch in
    `PIN_BRANCHES`, default `"develop etc-fixes"`, and warns when that
    branch is not `develop`.
  - `pypeit_pin_allowlist.txt` lists the paths that may differ locally
    without affecting a MOSFIRE J reduction.
- **Today:** the pin is `b0447b7` on PypeIt's `etc-fixes` branch
  (images 0.2.6 and 0.2.7; `bc18a3b` for images 0.2.5 and earlier);
  `5e92ff9` from image 0.2.8 (the long2pos bar matcher, S24a); `b8a6a19`
  (0.2.9); `54e68d7` (0.2.10); `5cb039c` (0.2.11, 0.2.12;
  `hydrogen_mask_wid` reaches the IR sensfunc, Q&A K-7); `486a92e` from
  image 0.2.13 (the long2pos_specphot wavelength transfer's dispersion
  ignores duplicate lines; 2022-03-13 K crashed).
  - That branch is `develop` (`f3a1f1d`) plus the MOSFIRE fixes found while
    reducing:
    - `pypeit_cache_github_data`;
    - `refine_trace`;
    - `get_arc_extract_center`;
    - `alignment_box_rows`;
    - `transfer_wavecal`;
    - `long2pos_bar_widths`;
    - `construct_basename`;
    - the read noise from `SAMPMODE`/`NUMREADS` (S17, `38bb1b7`);
    - `SLITRANGE` from product headers in `config_specific_par`, so that
      `pypeit_sensfunc` works on a short long slit (S23d, `b0447b7`;
      `nautilus/patches/pypeit_mosfire_slitrange_spec1d.patch`);
    - `long2pos_match_bars`/`long2pos_bar_slits`: the long2pos bars matched
      to the traced slits by position, so `transfer_wavecal` works with an
      untraced bar or a spurious slit, and keeps a bar's own fit when the
      transfer is worse (S24a H pilot; image 0.2.8, pending).
  - This is a recorded exception to D31 until `etc-fixes` merges into
    `develop`.
- **`scripts/check_pypeit_pin.py`** checks the local checkout against the
  pin and the allow-list (D35). It writes
  `$KECK_ETCS_DATA/pypeit_pin_check.json`; `--image TAG` also checks the
  image's `KECK_ETCS_GIT_SHAS`. Inside the image it runs in image mode: it
  passes when `KECK_ETCS_GIT_SHAS.pypeit` equals the pin.
- **Moving the pin:**
  1. Edit `pypeit_pin.txt` (one full SHA).
  2. Bump `keck_etcs.__version__`.
  3. Commit, build, push.
  4. Add a row to the table above, and record the new image and pin in the
     next `CHANGES.md` release.
  5. `check_pypeit_pin.py --image <tag>` must pass.

  Any night reduced afterwards carries the new `pypeit_git_sha`. Until the
  local checkout is at the new pin, the local check fails by design.
- **Running at the pin on the workstation (S25b):** when the local PypeIt
  checkout is on another branch, run in the image instead of moving it.
  `bash nautilus/run_local_image.sh [KEY=VALUE ...] -- COMMAND` runs a
  command in the current image with the working tree's keck-etcs (mounted
  read-only, first on `PYTHONPATH`) and the data root mounted read-write;
  it resolves the telluric grid once (parallel `pypeit_sensfunc` runs
  otherwise race on PypeIt's first-use move) and hands root-owned outputs
  back to the user. `bash nautilus/run_night_local.sh MANIFEST INDEX
  [--monitor]` runs one manifest row's pod steps that way (reduce,
  sensfunc, gates, harvest, monitor; nothing pushed). The raw frames must
  already be local.

## 5. kubectl idioms and the credentials test

Every manifest's header has its delete, apply and follow lines:

```
kubectl -n pypeit delete pod keck-etcs-inspect --ignore-not-found
kubectl apply -f nautilus/inspect_pod.yaml
kubectl -n pypeit logs -f keck-etcs-inspect
```

Other useful commands:

```
kubectl -n pypeit get pods -l app=keck-etcs                 # role=night, validate, koa-download, inspect
kubectl -n pypeit describe pod <pod>                         # scheduling, mount and OOM errors
kubectl -n pypeit get job <job> -o jsonpath='{.status}'      # failedIndexes, completedIndexes
kubectl -n pypeit get secrets                                # names only; never -o yaml
kubectl apply --dry-run=server -f <manifest>                 # validate without creating
```

- **Another secret:** apply through `sed`:
  `sed "s/prp-s3-credentials/$KECK_ETCS_S3_SECRET/" <manifest> | kubectl apply -f -`.
- **Helper files** reach pods as ConfigMaps:
  `kubectl -n pypeit create configmap <name> --from-file=<files> --dry-run=client -o yaml | kubectl apply -f -`.
  Anything over the 1 MiB limit goes to S3.

**Credentials test (`inspect_pod.yaml`).** A throwaway `python:3.12-slim`
pod that mounts the secret, installs boto3 and lists `s3://keck-etcs/`
through the in-cluster endpoint.

- It prints the object count and the keys under `mosfire/20220409/raw/`
  (17: 16 frames plus `manifest.ecsv`).
- It prints `ACCESS_RESULT OK` or `ACCESS_RESULT <code>`, and ends with
  `INSPECT_DONE`.
- **If the default secret fails the test,** create a dedicated one from a
  credentials file that holds only a `[default]` section with the Nautilus
  keys:

  ```
  kubectl -n pypeit create secret generic keck-etcs-s3-credentials \
      --from-file=credentials=<file with only [default]>
  export KECK_ETCS_S3_SECRET=keck-etcs-s3-credentials
  ```

  Then re-run the test through the `sed` line above.

## 6. Reducing a batch of nights

**1. Write the night manifest.** Create
`nautilus/manifests/nights_<batch>.csv`, with columns `night, instrument,
s3_prefix, standard, slit, spec2d, notes` and the optional `std_class,
jmag_2mass, hmag_2mass, kmag_2mass, std_ra, std_dec, filter, band`, from
the KOA search (`scripts/koa/make_night_manifest.py`). One row per (night,
band): a night observed in several bands is several rows, and `s3_prefix`
is the band's product prefix (`mosfire/<night>` for J, J2, J3;
`mosfire/<night>/<band>` for Y, H, K; design D55). The pod exports every
column upper-cased; an A0V standard's model is scaled to the band's own
2MASS magnitude (`JMAG_2MASS` for Y and the J group, `HMAG_2MASS` for H,
`KMAG_2MASS` for K; design D51, plan S24a), so the A0V rows of a band
need that column. Pilots per band: `make_night_manifest.py pilot` (J,
`nights_pilot.csv`) and `pilot --band H` (`nights_pilot_H.csv`, 4 nights:
the H white dwarf, the brightest 2017-2025 A0V, a 2012-2016 A0V and a
second 2017-2025 A0V; the K and Y docs reuse the rules). A band's batch
is the generic path with the band as a filter: `make_night_manifest.py
batch1_H --band H --usable-wide` (S24b: the 35 reducible public wide-slit
H nights of a usable class, one row per night, the pilot nights included
since done nights skip). Push it to `s3://keck-etcs/manifests/`.

**2. Download the raw frames** (`koa_download_job.yaml`, D37):

```
kubectl -n pypeit create configmap keck-etcs-koa-nights \
  --from-file=nights.csv=nautilus/manifests/nights_<batch>.csv --dry-run=client -o yaml | kubectl apply -f -
# set spec.completions to the number of rows, then
kubectl -n pypeit delete job keck-etcs-koa-download --ignore-not-found
kubectl apply -f nautilus/koa_download_job.yaml
kubectl -n pypeit logs -f job/keck-etcs-koa-download          # DOWNLOAD_DONE per pod
python scripts/koa/download_mosfire_night.py --collect keck-etcs-koa-download --to-s3
```

- Parallelism is 2, for politeness to KOA.
- "No standard" and "no calibs" end a pod successfully after its status
  row; download failures are retried.
- The local fallback is the same script with `--to-s3` on the
  workstation.
- Each (night, band) row fetches its band's standard, flats and arcs into
  the night's shared `raw/` and merges them into `raw/manifest.ecsv` by
  KOA id, so a two-band night is two rows and one raw directory.

**3. Reduce** (`night_job.yaml`, D33):

```
kubectl -n pypeit create configmap keck-etcs-nights \
  --from-file=nights.csv=nautilus/manifests/nights_<batch>.csv --dry-run=client -o yaml | kubectl apply -f -
# set spec.completions to the number of rows, then
kubectl -n pypeit delete job keck-etcs-nights --ignore-not-found
kubectl apply -f nautilus/night_job.yaml
kubectl -n pypeit get pods -l app=keck-etcs,role=night
kubectl -n pypeit logs <pod>                                   # NIGHT_DONE per pod
```

What a night pod does (`night_job.yaml` and `validate_job.yaml` share one
script block; `python nautilus/validate_manifests.py` checks the YAML,
`bash -n`, and that the two blocks are identical):

1. Prints a PROVENANCE block: image tag and digest, `KECK_ETCS_GIT_SHAS`,
   the versions, the pin, the job, index, pod and node.
2. Reads its row (`JOB_COMPLETION_INDEX`) of the manifest mounted at
   `/opt/manifest/nights.csv`.
3. Skips the night if `s3://keck-etcs/<s3_prefix>/run_manifest.json`
   exists, unless `REPLACE=1`. Products are always pushed with `--force`,
   so a re-reduction replaces same-size stale files.
4. Runs, in order:
   - `reduce_standard.py <night> --scratch /scratch --s3-pull`: the pin
     check in image mode, `pypeit_setup`, patching the pypeit file (standard
     typing, nod pairs, the `long2pos_specphot` bar carve, OH-arc cap),
     `run_pypeit` and QA;
   - `build_sensfunc.py`: per-frame and coadd sensfuncs with the packaged
     `.sens`;
   - `gates.py`;
   - the harvest: the per-standard row, the curve and
     `<night>_monitor.ecsv`.
5. Pushes the products, with `run_manifest.json` last, so a half-pushed
   night is not skipped later.
6. Writes and pushes its status row
   (`runs/<job>/status/<index>_<night>.ecsv`) and prints `NIGHT_DONE`.

**Exit codes and retries.**

- **0, success:** the gates pass and the push completed.
- **2, data outcome:** `no calibs`, `setup failed`, `no trace`,
  `sens failed`, `gate failed` or `pin check failed`. The
  `podFailurePolicy` turns it into `FailIndex`: recorded, not retried,
  and the other indexes keep running.
- **1, infrastructure:** `pull failed`, `push failed`, `reduce failed` or
  an OOM kill. Retried once per index (`backoffLimitPerIndex: 1`).
- **Evictions and preemptions** (`DisruptionTarget`) are ignored and rerun.

Re-applying a whole Job resumes it, because finished nights skip
themselves.

**Resources.** Each pod requests cpu 4, memory 16Gi and 30Gi ephemeral
storage (60Gi limit), with `OMP_NUM_THREADS=4`, a 6 h deadline and
parallelism 4. Measured so far:

- PypeIt is about one core;
- peak memory 5.8-13.6 GiB (a SPEC2D night with 36 science frames reaches
  11.2 GiB with the OH-arc cap; it was OOM-killed at 16 GiB without it);
- scratch up to 8 GB;
- wall-clock 5-80 min per night, varying by about 2x between nodes.

The header of `night_job.yaml` keeps the table. Each pod's `USAGE` line
and `run_manifest.json` `pod_usage` record the actual values.

**Dry run** (`validate_job.yaml`: each row of a dry-run manifest against
its own reference `s3://keck-etcs/<s3_prefix>/reference` (`GATES_REFERENCE=auto`),
`backoffLimit: 0`; needed after any change to the reduction). The J dry
run is 2022-04-09 (`nights_dryrun.csv`); since S23d the H and K dry runs
are the 2012-11-28 reference night of design D56 (`nights_dryrun_HK.csv`,
two rows; set `spec.completions` to 2). KOA holds no H or K flats for that
night, so its raw directory is the dev suite's (the 2012-11-28 standard
frames with the 2013-10-15 dome flats), pushed from the workstation, and
the references are the local reductions in the pinned image:

```
python scripts/nautilus/stage_reference.py 20220409 --push                     # J
python scripts/nautilus/s3_sync.py push mosfire/20121128/raw                  # H and K: the dev-suite frames
python scripts/nautilus/stage_reference.py 20121128 --band H --push
python scripts/nautilus/stage_reference.py 20121128 --band K --push
kubectl -n pypeit create configmap keck-etcs-nights-dryrun \
  --from-file=nights.csv=nautilus/manifests/nights_dryrun_HK.csv --dry-run=client -o yaml | kubectl apply -f -
kubectl -n pypeit delete job keck-etcs-validate --ignore-not-found
kubectl apply -f nautilus/validate_job.yaml                                    # completions: 2
kubectl -n pypeit logs -f job/keck-etcs-validate                 # GATES: PASS ... NIGHT_DONE, per pod
```

Outcome of the H and K dry run (2026-10-30, image 0.2.6, pin `b0447b7`):
both pods `GATES: PASS` (8 gates each, `ref_pin` included), products
identical to the staged references (spec1d counts ratio 1.000000, zero
point to 0.02 percent, S/N to 0.01 percent), about 9 min wall clock, 1.3 GB
scratch and 3.7 GiB peak memory per pod; the logs are under
`$KECK_ETCS_DATA/runs/keck-etcs-validate/logs/`.

Outcome of the H pilot (2026-10-31, `nights_pilot_H.csv`, image 0.2.7,
`night_job.yaml` with 4 completions at parallelism 4; both ConfigMaps must
be re-created from the manifest first, or the Jobs silently run the
ConfigMaps' previous manifest, which is what the first launch did): the two
2017-2025 A0V nights passed in the pods (2024-12-24 HD 79108 in 332 s,
2017-06-15 HD 133772 in 830 s; 8.2 GiB peak each, 0.7-1.4 GB scratch); the
white dwarf 2014-06-01 (Feige 110) failed `no trace` and 2015-09-17
(HD 159008) `sens failed`, both from the long2pos bar geometry: one slit
count differs from the seven bars (an untraced bar; a spurious slit), so
PypeIt's `transfer_wavecal` gave up and the 4" bars kept their own poor
fits. Fixed in PypeIt (bars matched to slits by position) and in
`reduce_standard.py` (calibration frames of another CSU mask left out:
2015-09-17 had two Ne/Ar arcs through the plain `long2pos` mask); both
nights then passed in image 0.2.8 (853 and 1535 s, 7.9 and 12.5 GiB
peak); every H pilot night is `success` with passed gates.

**H batch 1 (S24b, 2026-11-02, image 0.2.8):** 35 rows
(`nights_batch1_H.csv`), 16 indexes `success` (4 pilot skips, 12 new
nights, 9 to 36 minutes each, 6.2 to 14.9 GiB peak) and 19 failed in under
a minute: 18 `no calibs` ("no lamp-on flats with filter H") and one
`reduce failed`. On those nights every flat and Ne/Ar arc was taken through
the plain `long2pos` mask while the standard sits on `long2pos_specphot`,
and the S24a rule above dropped them all; the two masks have the same bar
centres (`Mechanical_Slit_List`, only the 0.7"/4.0" widths differ), so
`reduce_standard.py other_mask_calibs` now drops another mask's flats, or
arcs, only when the standard's mask has its own. Those flats illuminate the
whole CSU (every bar open), so the slit trace gives four slits for seven
bars: `bar_slit_edits` carves one slit per bar from the trace with the mask
geometry (`rm_slits`/`add_slits`; merged bars split, open CSU beyond the
bars dropped, a spurious slit removed). The `reduce failed` night
(2016-01-08) crashed PypeIt in `arc.fit_arcspec` on a spurious slit whose
arc FWHM measured 0.3 px (a Gaussian fit of one pixel); fixed on
`etc-fixes` (`b8a6a19`, fit windows under three pixels skipped). Both
re-run locally with the fixes: 2014-11-23 and 2016-01-08 `success`, gates
PASS, median throughput 0.33. The 19 nights are swept with image 0.2.9
(`sweep_batch1_H.csv`).

**H sweep 1 (S24b, image 0.2.9, Job `keck-etcs-nights-sweep1`, 79 min):**
16 of 19 `success` (gates PASS, median throughput 0.25-0.36; the carve
applied on every night), 3 exhausted. 2016-01-08 (`reduce failed`): the
carve removed the spurious slit with nothing to add back and the driver
wrote an empty `add_slits =` line, which PypeIt parses as one empty item
(`int('')`); `slitedges_block` now leaves an empty key out. 2016-01-06
(`reduce failed`): every frame of the night has its `*_Slit_List` ASCII
tables shifted one 80-byte card into the FITS data block, so the bar numbers
read blank or `0` and the carve found no bar; PypeIt `etc-fixes` `54e68d7`
(`read_slit_list`) re-reads the rows from the raw block. The night is still
unusable: its "standard" frames are `MIRA PMFM 350` defocused
mirror-alignment exposures (`no trace` locally). 2016-05-30 (`gate failed`,
throughput 0.04): the star in a 4" bar in 1 of 16 frames, 12 frames with no
object (clouds). Two low nights are weather or the star: 2016-01-07
(HD111744, 0.245; the same star and airmass give 0.33 the next night) and
2016-05-01 (V* V836 Cyg, a variable star, 0.248); both lie below
median - 3 MAD of their era and `combine_throughput.py` flags them
`excluded_3mad`. Image 0.2.10 (pin `54e68d7`, the driver fix) re-runs
2016-01-08 as sweep 2 (`sweep2_H.csv`, 1 night).

The gates read their windows from the instrument module
(`keck_etcs.instruments.mosfire.gate_windows`): the band group's common
window for the zero point, its middle third for the `OPT_COUNTS`
fidelity, and the throughput range 0.5-1.6x XTcalc's 2012 median (Y
0.12-0.38, H 0.17-0.54, K 0.16-0.51); J keeps its S4b windows and
0.15-0.45.

## 7. Sweeping failures

```
python nautilus/night_failures.py keck-etcs-nights        # per-night status + nautilus/manifests/sweep_<job>.csv
python nautilus/status_table.py                            # per-night/band table from run_manifest.json (store-only)
```

- `night_failures.py` reads every status row of the Job and keeps each
  night's **latest** row, by `time`. Older rows under the same Job name,
  such as a pilot's, do not count. Rows are keyed by (night, band): a Job
  name reused across bands (the H batch under `keck-etcs-nights` after the
  J batches, S24b) keeps the other bands' rows.
- It writes a sweep manifest of the nights whose latest status is not
  `success`. `--manifest nautilus/manifests/<batch>.csv` restricts the
  sweep to that batch's (night, band) rows, in its order, and `--retry-data`
  retries the data failures too (after a driver change; S24b batch 1:
  `python nautilus/night_failures.py keck-etcs-nights --manifest
  nautilus/manifests/nights_batch1_H.csv --retry-data --out
  nautilus/manifests/sweep_batch1_H.csv`, 19 nights).
- **Run the sweep** under a new Job name with the sweep manifest as its
  ConfigMap and `completions` = its rows, without editing the tracked
  `night_job.yaml`:

  ```
  kubectl -n pypeit create configmap keck-etcs-nights-sweep1 \
    --from-file=nights.csv=nautilus/manifests/sweep_batch1_H.csv --dry-run=client -o yaml | kubectl apply -f -
  sed 's/^  name: keck-etcs-nights$/  name: keck-etcs-nights-sweep1/; s/configMap: {name: keck-etcs-nights}/configMap: {name: keck-etcs-nights-sweep1}/; s/^  completions: 35 /  completions: 19 /' \
    nautilus/night_job.yaml | kubectl apply -f -
  ```

  (`JOB_NAME` follows the Job's name, so the status rows land under
  `runs/keck-etcs-nights-sweep1/status/`; the raw frames are already on
  the bucket, so no download Job is needed.) Sweep 2 (image 0.2.10,
  `sweep2_H.csv`) is the same with `sweep1` -> `sweep2` in both names and
  `completions: 1`.
- **A validation night (S24b, design 9.7; H: 2022-01-11, GD153 through the
  1" long slit, J1532+2237 8 x 179 s, `nights_validation_H.csv` from
  `make_night_manifest.py validation --band H`).** Its raw frames are not on
  the bucket, so it takes the two Jobs: the download Job with the manifest
  as the ConfigMap (`keck-etcs-koa-nights`, `completions: 1`; `spec2d = 1`
  makes the downloader take the program's science frames, section 6), then
  a night Job under its own name with the same manifest (`completions: 1`;
  the row's `spec2d` sets `SPEC2D=1`, so the pod pushes `spec2d_*` too,
  about 25 min and 8 GB of scratch, and passes `--findobj-snr 10` to
  `reduce_standard.py`: PypeIt's default object-finding threshold, since the
  standards' `snr_thresh = 80` finds no quasar in a 179 s frame). A
  narrow-slit standard measures slit loss, not throughput: `gates.py` makes
  `thru_median` advisory for it and the harvest flags its row `narrow`
  (`combine` and the trend skip it). Afterwards: `s3_sync.py pull
  mosfire/<night>/<band>` (section 8) and `mosfire/<night>/raw`,
  `verify_nights.py --band H`, `harvest_sens.py harvest <night> --band H
  --standard <name>` and `--merge`, then `validate_j0841.py --band H --date
  <night> --target <target> --standard <name> --sens-scale era` (the night's
  sensfunc raised to the era curve: GD153 sat 0.4" off the slit centre,
  end-to-end 0.17 against the era's 0.33) and `measure_sky_excess.py --band
  H` (the long science frames are what the D61 curve needs; frames under
  60 s are skipped). The 2022-01-11 pod ran on image 0.2.10 before these
  changes: its gate failed on `thru_median` (status row `gate failed`, no
  harvest in the pod), the quasar was re-extracted locally under the
  night's `H_local_sci` directory (the pod's PypeIt file minus its standard
  rows and `[[findobj]]` block, with a copy of the pod's Calibrations) and
  passed to the validation with `--science-dir H_local_sci`; the harvest row
  was made locally from the pod's sensfunc.
- **Diagnose from the S3 artefacts:** `run.log`, `pod.log` and the
  `run_manifest.json` that a failed pod still pushes.
- **Fix the cause:** code, a PypeIt fix on the pinned branch plus a new
  image, or a manifest note.
- A night that fails twice for a data reason (`no calibs`, `no trace`) is
  recorded as such, not retried again.

## 8. Syncing products back

```
python scripts/nautilus/s3_sync.py pull mosfire/<night> --force \
    --include 'sens/*' 'harvest/*' 'redux/Science/spec1d_*' 'redux/*.pypeit' \
    run_manifest.json run.log gates.json pypeit_pin_check.json
python scripts/nautilus/s3_sync.py pull mosfire/<night> --calibs   # WaveCalib* for the LSF/monitor work
python nautilus/verify_nights.py <night> [<night> ...]             # every product sha256 = run_manifest.json
```

- **Why `--force`:** `s3_sync` is idempotent by key and *size*, and two
  reductions of one night give different files of the same size. Use
  `--force` whenever the mirror may hold another reduction.
- Keep the `--include`, so `raw/` and `reference/` are left alone.
- `verify_nights.py` must print ALL OK before the products are harvested or
  merged.

## 9. Backup

Nautilus S3 is not backed up. `scripts/nautilus/backup_products.py` copies
the high-level products (D39, design 4.8.9) with `rclone` from
`nautilus_s3:keck-etcs/` to the Google shared drive `AIOcean:keck-etcs/`.

- **Included, per night:** `sens/**`, `harvest/**`, `run_manifest.json`,
  `run.log`, `pod.log`, `gates.json`, `pypeit_pin_check.json`,
  `redux/*.pypeit`, `redux/Science/spec1d_*` and `raw/manifest.ecsv`,
  at the night level (legacy J/J2 layout) and under every band directory
  `mosfire/<night>/<band>/` (D55; H since S24b). `--prefix` takes
  `mosfire/<night>` (every band) or `mosfire/<night>/H`.
- **Included, at the bucket root:** `manifests/**` and `runs/**`.
- **Excluded:** raw frames, `spec2d_*`, `Calibrations/` and `QA/`.

```
python scripts/nautilus/backup_products.py                          # dry run of the whole set
python scripts/nautilus/backup_products.py --run                    # after every successful batch
python scripts/nautilus/backup_products.py --run --release <calib_version>   # at a release (section 10)
python scripts/nautilus/backup_products.py --check-only
```

- **What `--run` does:** it copies, then runs `rclone check --one-way`, and
  writes a JSON summary to `$KECK_ETCS_DATA/runs/backup/`.
- **Success:** 0 missing, 0 differ, 0 errors (COMPLETE).
- **`--release`:** freezes the contributing nights under
  `AIOcean:keck-etcs/releases/<calib_version>/`.
- The rclone remotes hold the credentials; nothing secret is printed.
- **Last backups:** after S15b batch 1, and the release
  `mosfire-J-2026.10` (801 files, COMPLETE, 2026-10-08).

## 10. Cutting a calibration release

A calibration release is one commit touching only `keck_etcs/data/` and
`CHANGES.md`, tagged `mosfire-YYYY.MM`: one tag for all band groups
(design 5.5, D28, D49; `mosfire-J-YYYY.MM` before `mosfire-2026.10`).
Throughput products are one file per band group and era,
`mosfire_thru_<group>_<era>.ecsv`, each `index.yaml` entry listing the
`bands` it covers.

1. Reduce, sweep, sync back and verify the new nights (sections 6-8), then
   back up the batch (section 9).
2. Merge the harvests:
   `python scripts/mosfire/harvest_sens.py --merge $KECK_ETCS_DATA/mosfire/<night>/harvest ...`.
3. Set `CALIB_VERSION` in `scripts/mosfire/combine_throughput.py` and run
   it. It rebuilds the era curves of every band group that has rows and
   updates their `index.yaml` entries. Then
   `python scripts/mosfire/stamp_release.py <tag>` stamps the tag into
   every other entry (the `provisional-*` placeholders excepted).
4. Run the trend and monitor plots (`plot_throughput_trend.py`,
   `plot_monitor_trends.py`), then `verify_release.py`, which must print
   ALL CHECKS PASS.
5. Run `python scripts/compare_release_outputs.py` (every example and
   fixture, this tree against `git archive HEAD`, the previous release; a
   table of the maximum relative difference per output field). If
   `compute()` outputs change, run
   `scripts/regen_regression_fixtures.py --regen --note "..."`.
6. Write the `CHANGES.md` section:
   - the standards added and excluded;
   - the era medians before and after;
   - the detector-table changes;
   - every image tag with its digest and PypeIt pin, as `verify_release.py`
     prints them.
7. Run `python scripts/check_docs.py`. It checks that `index.yaml`,
   `CHANGES.md`, this table and `meta.calib_version` agree.
8. The user commits (code first, then the release) and tags.
9. Run `backup_products.py --run --release <calib_version>`.
10. After the push, the Read the Docs build of the branch must show the new
    `calib_version` in its banner and in the interactive calculator. Check it
    with `scripts/etc_page_check.py --url
    https://keck-etcs.readthedocs.io/en/<version>/etc.html`; the build logs
    are on readthedocs.org (project `keck-etcs`).
