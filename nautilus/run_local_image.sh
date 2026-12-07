#!/usr/bin/env bash
# Run a command inside the Nautilus image on this workstation, at the image's PypeIt pin, with the
# working tree's keck-etcs code and the local data root (plan S25b).
#
# Usage:
#   bash nautilus/run_local_image.sh [--image TAG] -- python scripts/mosfire/reduce_standard.py 20241224 ...
#
# Why: the local PypeIt checkout is the user's development tree and need not sit at the pin
# (nautilus/pypeit_pin.txt). The image installs PypeIt at the pin, so a reduction or sensfunc fit run
# here is "at the pin" without touching that checkout. The working tree is mounted read-only at /work
# and put first on PYTHONPATH (it shadows the image's installed keck_etcs, so uncommitted changes are
# used); $KECK_ETCS_DATA is mounted read-write at the same path. The container runs as root (the
# image's astropy and PypeIt caches under /opt/cache are root-only), and every root-owned file under
# the data root is handed back to the calling user when the command ends. Extra environment (BAND,
# STANDARD, STD_CLASS, ...) is passed with KEY=VALUE arguments before the "--". The telluric grid is
# resolved once before the command: PypeIt moves it from the download cache into the package on first
# use, and parallel pypeit_sensfunc processes (sensfunc_perturbation_test.py --jobs) race on that move.
set -euo pipefail
REPO=$(cd "$(dirname "$0")/.." && pwd)
IMAGE=gitlab-registry.nrp-nautilus.io/profx/keck-etcs:$(sed -n 's/.*keck-etcs:\([0-9.]*\)".*/\1/p' "$REPO/nautilus/night_job.yaml" | head -1)
ENVS=()
while [ $# -gt 0 ] && [ "$1" != "--" ]; do
  case "$1" in
    --image) IMAGE=gitlab-registry.nrp-nautilus.io/profx/keck-etcs:$2; shift 2;;
    *=*) ENVS+=(-e "$1"); shift;;
    *) echo "unknown argument $1 (KEY=VALUE, --image TAG, then -- COMMAND)"; exit 2;;
  esac
done
[ "${1:-}" = "--" ] && shift
DATA=${KECK_ETCS_DATA:-$(conda run -n pypeit14b python -c "from keck_etcs import paths; print(paths.data_root())")}
DATA=$(readlink -f "$DATA")
echo "image=$IMAGE data=$DATA" >&2
exec docker run --rm -e MPLCONFIGDIR=/tmp/mpl -e OWNER="$(id -u):$(id -g)" \
  -e PYTHONPATH=/work -e KECK_ETCS_DATA="$DATA" -e KECK_ETCS_IMAGE="$IMAGE" -e OMP_NUM_THREADS=4 "${ENVS[@]}" \
  -v "$REPO":/work:ro -v "$DATA":"$DATA" -w /work "$IMAGE" \
  bash -c 'python -c "from pypeit.io import dataPaths; dataPaths.telgrid.get_file_path(\"TellPCA_3000_26000_R10000.fits\", to_pkg=\"move\")" > /dev/null; "$@"; rc=$?; find "$KECK_ETCS_DATA" -xdev -user 0 -exec chown "$OWNER" {} + ; exit $rc' run "$@"
