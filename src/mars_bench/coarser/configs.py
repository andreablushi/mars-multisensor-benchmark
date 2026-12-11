"""Where the 48 m sources are written, and the files every one of them holds."""

from __future__ import annotations

import math
from pathlib import Path

from mars_multisensor_dataset.building.configs import ctx
from mars_multisensor_dataset.common.maths.physics import EQUATORIAL_RADIUS_M

from mars_bench.configs import MARS_BENCH_ROOT

COARSER_ROOT = MARS_BENCH_ROOT / "coarser"
SAMPLES_NAME = "samples.parquet"
DATASET_FOLDER = "dataset"


def pixel_degrees(pool: int) -> float:
    """Return the degrees one pixel spans, up or across, in the dataset's projection.

    Args:
        pool: How many CTX pixels a side one pixel averages.

    Returns:
        degrees: The degrees of latitude or longitude it spans.
    """
    return math.degrees(ctx.PIXEL_RESOLUTION_M * pool / EQUATORIAL_RADIUS_M)


def ctx_observation_path(source_root: Path, pdsid: str) -> Path:
    """Return where the samples cut from one CTX observation are written."""
    return source_root / DATASET_FOLDER / f"{pdsid.lower()}.h5"
