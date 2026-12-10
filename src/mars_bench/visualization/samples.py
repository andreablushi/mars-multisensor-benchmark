"""Where the 48 m samples of every source lie, over the mosaic of Mars."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from functools import partial
from pathlib import Path

import ipywidgets as widgets
import numpy as np
from mars_multisensor_dataset.visualization import mosaic
from mars_multisensor_dataset.visualization.config import MARS_PIXELS
from matplotlib.axes import Axes

from common.maps import category_map_image
from mars_bench.coarser.building.artifacts import (
    gap_filled_sample_observation,
    read_sample_observations,
)
from mars_bench.coarser.models import CoarserSample
from mars_bench.visualization import config


def sample_map_widget(
    sources: Mapping[str, Sequence[CoarserSample]],
) -> widgets.Widget:
    """Map every sample of every source at its centre, one colour per source.

    Args:
        sources: Every sample of each source, by the source's name.

    Returns:
        map: The map, drawn once the mosaic is fetched.
    """
    return mosaic.fetched(mosaic.MARS, partial(sample_map_image, sources), MARS_PIXELS)


def sample_map_image(
    sources: Mapping[str, Sequence[CoarserSample]], image: bytes
) -> widgets.Image:
    """Draw every sample over the mosaic of Mars, one colour per source.

    Args:
        sources: Every sample of each source, by the source's name.
        image: The mosaic of the whole planet, as fetched.

    Returns:
        map: The map, rendered.
    """
    return category_map_image(
        image,
        f"{sum(len(samples) for samples in sources.values()):,} samples at 48 m",
        {
            f"{config.SOURCES[name]} ({len(samples):,})": (
                [one.centre_lon for one in samples],
                [one.centre_lat for one in samples],
            )
            for name, samples in sources.items()
        },
        config.SAMPLE_MARKER,
    )


def shown_sample(
    axis: Axes, root: Path, sample: CoarserSample, side_m: float
) -> str | None:
    """Draw one built sample in grey, in metres from its centre, north up.

    Args:
        axis: The axis it is drawn on.
        root: The build's root, holding a file per CTX observation.
        sample: The sample drawn, its observations filling each other's gaps.
        side_m: The sample's side in metres.

    Returns:
        pdsids: The observations drawn, or None when none of the sample's is on disk.
    """
    observations = read_sample_observations(root, sample)
    if not observations:
        return None
    observation = gap_filled_sample_observation(observations)
    shown = np.where(
        observation.measured, observation.values.astype(np.float32), np.nan
    )
    low, high = np.nanpercentile(shown, config.STRETCH)
    half = side_m / 2
    axis.imshow(
        shown,
        cmap="gray",
        vmin=low,
        vmax=high,
        extent=(-half, half, -half, half),
        interpolation="nearest",
    )
    axis.set_xlim(-half, half)
    axis.set_ylim(-half, half)
    axis.set_xlabel("East of centre (m)")
    axis.set_ylabel("North of centre (m)")
    return " + ".join(observations)
