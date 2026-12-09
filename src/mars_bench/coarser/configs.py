"""Where the 48 m sources are written, and the files every one of them holds."""

from __future__ import annotations

from pathlib import Path

from mars_multisensor_dataset.common.disk import parquet

from mars_bench.coarser.models import CoarserSample
from mars_bench.configs import MARS_BENCH_ROOT

COARSER_ROOT = MARS_BENCH_ROOT / "coarser"
SAMPLES_NAME = "samples.parquet"
SAMPLES = parquet.schema_of(CoarserSample)
DATASET_FOLDER = "dataset"
OBSERVATION_SUFFIX = ".h5"


def observation_samples_path(root: Path, pdsid: str) -> Path:
    """Return where one CTX observation's samples are written under a build's root."""
    return root / f"{pdsid.lower()}{OBSERVATION_SUFFIX}"
