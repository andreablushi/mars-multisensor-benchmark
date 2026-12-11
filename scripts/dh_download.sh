#!/usr/bin/env bash
set -euo pipefail

# The project is read from this repo's platform config, the version from the dataset's
configs="$(dirname "$0")/../configs"
project="$(sed -n 's/^project: *//p' "$configs/digitalhub.yaml")"

usage() {
    cat <<'TEXT'
usage: dh_download.sh [name ...]

Brings down what the benchmark published under data/<version>, the version set in
the dataset's configs/version.yaml. With no name, ice-consistency and the lava flow
labels come down, never a build.

  ice-consistency     the SWIM maps and every ice label  -> data/<version>/ice_consistency
  lavaflow-labels     the candidate list and verdicts    -> data/<version>/lavaflow
  lavaflow-candidates every candidate crop               -> data/<version>/lavaflow/candidates
  lavaflow-dataset    the reviewed crops                 -> data/<version>/lavaflow/dataset
  mars-bench-coarser  ConeQuest and DoMars16k at 48 m    -> data/<version>/mars_bench/coarser
TEXT
}

if [[ ${1-} == -h || ${1-} == --help ]]; then
    usage
    exit 0
fi

(($#)) || set -- ice-consistency lavaflow-labels

for name in "$@"; do
    case "$name" in
        ice-consistency) call='store.download_published_folder(project, store.ICE_CONSISTENCY, store.ARTIFACTS[store.ICE_CONSISTENCY])' ;;
        lavaflow-labels) call='store.download_published_folder(project, store.LAVAFLOW, configs.LAVAFLOW_ROOT, [configs.LAVAFLOW_LABELS_NAME, configs.LAVAFLOW_VERDICTS_PATH.name])' ;;
        lavaflow-candidates) call='store.download_published_folder(project, store.LAVAFLOW, configs.CANDIDATES_ROOT, subfolder="candidates")' ;;
        lavaflow-dataset) call='store.download_published_folder(project, store.LAVAFLOW, configs.DATASET_ROOT, subfolder="dataset")' ;;
        mars-bench-coarser) call='from mars_bench.configs import MARS_BENCH_ROOT; from mars_bench.coarser.configs import COARSER_ROOT
store.download_published_folder(project, store.MARS_BENCH, COARSER_ROOT, subfolder=COARSER_ROOT.relative_to(MARS_BENCH_ROOT).as_posix())' ;;
        *)
            echo "nothing is published under \`$name\`" >&2
            usage >&2
            exit 1
            ;;
    esac
    (cd "$(dirname "$0")" && uv run --group digitalhub python -c \
        "import sys, digitalhub as dh; from dhub import store; from lavaflow import configs
project = dh.get_or_create_project(sys.argv[1]); $call" "$project")
done
