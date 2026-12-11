"""Where the 48 m samples of every source lie, over the mosaic of Mars."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from functools import partial

import ipywidgets as widgets
from mars_multisensor_dataset.visualization import mosaic
from mars_multisensor_dataset.visualization.config import MARS_PIXELS

from common.maps import category_map_image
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
