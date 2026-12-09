"""Points drawn over the mosaic of Mars, one colour and one key entry per group."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

import ipywidgets as widgets
from mars_multisensor_dataset.visualization import mosaic, panels
from matplotlib.lines import Line2D


def category_map_image(
    image: bytes,
    title: str,
    groups: Mapping[str, tuple[Sequence[float], Sequence[float]]],
    marker: float,
) -> widgets.Image:
    """Draw every group's points over the mosaic of Mars, one colour per group.

    Args:
        image: The mosaic of the whole planet, as fetched.
        title: What the map is titled.
        groups: Each group's longitudes and latitudes, by what its key entry says.
        marker: The size every point is drawn at.

    Returns:
        map: The map, rendered.
    """
    figure, axis = mosaic.mars_board(image, title)
    colours = panels.colours(list(groups))
    for name, (lon, lat) in groups.items():
        axis.scatter(
            lon,
            lat,
            s=marker,
            color=colours[name],
            linewidth=0,
            transform=mosaic.LONLAT,
        )
    panels.key_beside(
        figure,
        [
            Line2D([], [], marker="o", linestyle="", color=colour, label=name)
            for name, colour in colours.items()
        ],
    )
    return panels.rendered(figure)
