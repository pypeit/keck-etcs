#!/usr/bin/env bash
# Run one night-manifest row's pod steps on this workstation, inside the Nautilus image (plan S25b).
#
# Usage:
#   bash nautilus/run_night_local.sh nautilus/manifests/nights_pilot_K.csv INDEX [--image TAG] [--monitor]
#
# The steps of night_job.yaml without the bucket: the row's columns are exported as upper-case
# environment variables (as the pod does), then reduce_standard.py (raw frames already in
# $KECK_ETCS_DATA/mosfire/<night>/raw), build_sensfunc.py, gates.py (no reference: the pilot nights
# have none), harvest_sens.py harvest and, with --monitor, harvest_sens.py monitor. Runs through
# nautilus/run_local_image.sh, so PypeIt is the image's (the pin) and keck-etcs is the working tree.
# Nothing is pushed; the local products are what a pod would push.
set -euo pipefail
REPO=$(cd "$(dirname "$0")/.." && pwd)
MANIFEST=$1; INDEX=$2; shift 2
IMAGE_ARGS=(); MONITOR=0
while [ $# -gt 0 ]; do
  case "$1" in
    --image) IMAGE_ARGS=(--image "$2"); shift 2;;
    --monitor) MONITOR=1; shift;;
    *) echo "unknown argument $1"; exit 2;;
  esac
done
[ -f "$MANIFEST" ] || MANIFEST=$REPO/$MANIFEST
mapfile -t ENVS < <(python3 -c "
import csv, sys
r = list(csv.DictReader(open(sys.argv[1])))[int(sys.argv[2])]
print('\\n'.join(f'{k.upper()}={v}' for k, v in r.items()))
" "$MANIFEST" "$INDEX")
NIGHT=$(printf '%s\n' "${ENVS[@]}" | sed -n 's/^NIGHT=//p'); STANDARD=$(printf '%s\n' "${ENVS[@]}" | sed -n 's/^STANDARD=//p')
echo "row $INDEX: night=$NIGHT standard=$STANDARD" >&2
STEPS="set -e
python scripts/mosfire/reduce_standard.py $NIGHT
python scripts/mosfire/build_sensfunc.py $NIGHT --standard $STANDARD
python nautilus/gates.py $NIGHT --standard $STANDARD --update-manifest --json \"\$KECK_ETCS_DATA/\$S3_PREFIX/gates.json\" || echo GATES_FAILED
python scripts/mosfire/harvest_sens.py harvest $NIGHT --standard $STANDARD"
[ $MONITOR = 1 ] && STEPS="$STEPS
python scripts/mosfire/harvest_sens.py monitor $NIGHT || echo 'WARNING: monitor step failed (D47)'"
exec bash "$REPO/nautilus/run_local_image.sh" "${IMAGE_ARGS[@]}" "${ENVS[@]}" -- bash -c "$STEPS"
