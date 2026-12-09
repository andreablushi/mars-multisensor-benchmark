"""What the SWIM ice maps come to on every tile, over the mosaic of Mars."""

from __future__ import annotations

from collections.abc import Sequence
from functools import partial

import ipywidgets as widgets
import numpy as np
from mars_multisensor_dataset.visualization import mosaic
from mars_multisensor_dataset.visualization.config import MARS_PIXELS

from common.maps import category_map_image
from ice_consistency.models import IceLabel
from ice_consistency.visualization import config


def ice_category_of_tile(label: IceLabel) -> str:
    """Return which depths one tile is icy at, as the key names it.

    Args:
        label: The ice SWIM finds under the tile.

    Returns:
        category: One of `config.CATEGORIES`.
    """
    shallow, deep = label.ice_1_5m, label.ice_5m
    return config.CATEGORIES[
        0 if shallow and deep else 1 if shallow else 2 if deep else 3
    ]


def ice_category_map_widget(labels: Sequence[IceLabel]) -> widgets.Widget:
    """Map every labelled tile at its centre, coloured by the depths it is icy at.

    Args:
        labels: Every tile the SWIM maps labelled.

    Returns:
        map: The map, drawn once the mosaic is fetched.
    """
    return mosaic.fetched(
        mosaic.MARS, partial(ice_category_map_image, labels), MARS_PIXELS
    )


def ice_category_map_image(labels: Sequence[IceLabel], image: bytes) -> widgets.Image:
    """Draw every labelled tile over the mosaic of Mars, one colour per category.

    Args:
        labels: Every tile the SWIM maps labelled.
        image: The mosaic of the whole planet, as fetched.

    Returns:
        map: The map, rendered.
    """
    categories = np.array([ice_category_of_tile(label) for label in labels])
    lon = np.array([label.centre_lon for label in labels])
    lat = np.array([label.centre_lat for label in labels])
    groups = {}
    for name in config.CATEGORIES:
        held = categories == name
        groups[f"{name} ({held.sum():,})"] = (lon[held], lat[held])
    return category_map_image(
        image, f"{len(labels):,} tiles labelled", groups, config.TILE_MARKER
    )
