"""Where the 48 m sources are written, and the files every one of them holds."""

from __future__ import annotations

from mars_multisensor_dataset.common.disk import parquet

from mars_bench.coarser.models import CoarserSample
from mars_bench.configs import MARS_BENCH_ROOT

COARSER_ROOT = MARS_BENCH_ROOT / "coarser"
SAMPLES_NAME = "samples.parquet"
SAMPLES = parquet.schema_of(CoarserSample)
DATASET_FOLDER = "dataset"
SCAN_SUFFIX = ".h5"
