"""One fetched CTX observation calibrated as the training build, and its samples cut."""

from __future__ import annotations

import shutil
from collections.abc import Sequence

import numpy as np
from mars_multisensor_dataset.building.configs import ctx
from mars_multisensor_dataset.building.models.settings import Preprocessing
from mars_multisensor_dataset.building.preprocessing.common.models.position import (
    split_blocks,
)
from mars_multisensor_dataset.building.preprocessing.ctx.models.observation import (
    CtxObservation,
)
from mars_multisensor_dataset.building.preprocessing.ctx.models.sample import BLANK
from mars_multisensor_dataset.building.preprocessing.ctx.normalize import (
    normalized_pixels,
)
from mars_multisensor_dataset.building.preprocessing.ctx.pool import WITHIN
from mars_multisensor_dataset.building.preprocessing.ctx.read import read_observation

from mars_bench.coarser.building.project import projected_sample_counts
from mars_bench.coarser.models import CoarserSample, SampleObservation


def standardised_pooled_sample(
    counts: np.ndarray, observation: CtxObservation
) -> SampleObservation:
    """Return one projected sample standardised by its observation and averaged to 48 m.

    Args:
        counts: The sample's calibrated counts at 6 m, blank where nothing was measured.
        observation: The observation it was cut from, whose statistics and pool apply.

    Returns:
        sample: The standardised sample, on blocks of the observation's pool a side.
    """
    measured = counts != BLANK
    standardised = normalized_pixels(counts, measured, observation.statistics)
    count = split_blocks(measured, observation.pool).sum(axis=WITHIN, dtype=np.float32)
    values = split_blocks(standardised, observation.pool).sum(axis=WITHIN) / np.maximum(
        count, 1
    )
    return SampleObservation(
        values.astype(np.float16),
        count > 0,
        ctx.PIXEL_RESOLUTION_M * observation.pool,
    )


def calibrated_samples(
    pdsid: str,
    samples: Sequence[CoarserSample],
    side_m: float,
    preprocessing: Preprocessing,
) -> list[SampleObservation]:
    """Calibrate one fetched observation and cut every sample it is kept for.

    Args:
        pdsid: The observation, as ODE names it.
        samples: The samples it is kept for.
        side_m: The side of every sample in metres.
        preprocessing: The training build's reader settings, of which CTX reads its own.

    Returns:
        observations: Each sample as the observation saw it, in the samples' order.

    Raises:
        RuntimeError: When an ISIS application fails.
    """
    observation = read_observation(pdsid.lower(), preprocessing)
    try:
        return [
            standardised_pooled_sample(
                projected_sample_counts(observation, one, side_m), observation
            )
            for one in samples
        ]
    finally:
        shutil.rmtree(observation.cube.parent, ignore_errors=True)
