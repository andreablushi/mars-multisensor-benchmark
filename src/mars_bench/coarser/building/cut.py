"""One fetched CTX observation calibrated, its samples cut as the dataset cuts tiles."""

from __future__ import annotations

import math
import shutil
from collections.abc import Sequence

import numpy as np
from mars_multisensor_dataset.building.configs import ctx
from mars_multisensor_dataset.building.metadata.acquisition_info import (
    label_acquisition,
)
from mars_multisensor_dataset.building.models.settings import Preprocessing
from mars_multisensor_dataset.building.preprocessing.ctx.crop import crop
from mars_multisensor_dataset.building.preprocessing.ctx.models.observation import (
    CtxObservation,
)
from mars_multisensor_dataset.building.preprocessing.ctx.read import read_observation
from mars_multisensor_dataset.common.maths.geodesy import TURN, longitude_stretch
from mars_multisensor_dataset.common.models.tile import Tile

from mars_bench.coarser.configs import pixel_degrees
from mars_bench.coarser.models import CoarserSample, SampleObservation


def cut_sample(
    observation: CtxObservation, lon: float, lat: float, side_pixels: int
) -> SampleObservation:
    """Return the ground around a point, cut from an observation as a dataset tile is.

    Args:
        observation: The calibrated observation.
        lon: The longitude of the point, in degrees.
        lat: The latitude of the point, in degrees.
        side_pixels: The sample's side in pooled pixels.

    Returns:
        sample: The sample, the point in the middle of pixel `side_pixels // 2`.

    Raises:
        RuntimeError: When an ISIS application fails.
    """
    half, step = side_pixels // 2, pixel_degrees(observation.pool)
    up = (half + 0.5) * step
    across = (math.ceil(half / longitude_stretch(lat)) + 0.5) * step
    tile = Tile(0, 0, lat - up, lat + up, (lon - across) % TURN, (lon + across) % TURN)
    held = crop(observation, tile)
    window = tuple(
        slice(start := int(np.abs(axis).argmin()), start + side_pixels)
        for axis in (held.position.north, held.position.east)
    )
    return SampleObservation(
        np.pad(held.image, half)[window].astype(np.float16),
        np.pad(held.measured_ground, half)[window],
        ctx.PIXEL_RESOLUTION_M * observation.pool,
        {
            name: value
            for name, value in label_acquisition(held.label).items()
            if value is not None
        },
    )


def cut_samples(
    pdsid: str,
    samples: Sequence[CoarserSample],
    side_pixels: int,
    preprocessing: Preprocessing,
) -> list[SampleObservation]:
    """Calibrate one fetched observation and cut every sample it is kept for.

    Args:
        pdsid: The observation, as ODE names it.
        samples: The samples it is kept for.
        side_pixels: The side of every sample in pooled pixels.
        preprocessing: The training build's reader settings, of which CTX reads its own.

    Returns:
        observations: Each sample as the observation saw it, in the samples' order.

    Raises:
        RuntimeError: When an ISIS application fails.
    """
    observation = read_observation(pdsid.lower(), preprocessing)
    try:
        return [
            cut_sample(observation, one.centre_lon, one.centre_lat, side_pixels)
            for one in samples
        ]
    finally:
        shutil.rmtree(observation.cube.parent, ignore_errors=True)
