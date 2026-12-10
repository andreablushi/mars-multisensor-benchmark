"""One fetched CTX observation calibrated as the training build, and its samples cut."""

from __future__ import annotations

import shutil
from collections.abc import Sequence

import numpy as np
from mars_multisensor_dataset.building.configs import ctx
from mars_multisensor_dataset.building.metadata.acquisition_info import (
    label_acquisition,
)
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
from mars_multisensor_dataset.building.preprocessing.ctx.pool import (
    WITHIN,
    pooled_pixels,
)
from mars_multisensor_dataset.building.preprocessing.ctx.read import read_observation

from mars_bench.coarser.building.project import projected_sample_counts_and_label
from mars_bench.coarser.models import CoarserSample, SampleObservation


def standardised_pooled_sample(
    counts: np.ndarray, label: dict[str, str], observation: CtxObservation
) -> SampleObservation:
    """Return one projected sample standardised by its observation and averaged to 48 m.

    Args:
        counts: The sample's calibrated counts at 6 m, blank where nothing was measured.
        label: Its projected label merged over the observation's, giving its angles.
        observation: The observation it was cut from, whose statistics and pool apply.

    Returns:
        sample: The standardised sample, on blocks of the observation's pool a side.
    """
    measured = counts != BLANK
    standardised = normalized_pixels(counts, measured, observation.statistics)
    return SampleObservation(
        pooled_pixels(standardised, measured, observation.pool).astype(np.float16),
        split_blocks(measured, observation.pool).any(axis=WITHIN),
        ctx.PIXEL_RESOLUTION_M * observation.pool,
        {
            name: value
            for name, value in label_acquisition(label).items()
            if value is not None
        },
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
                *projected_sample_counts_and_label(observation, one, side_m),
                observation,
            )
            for one in samples
        ]
    finally:
        shutil.rmtree(observation.cube.parent, ignore_errors=True)
