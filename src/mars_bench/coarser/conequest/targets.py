"""The class of every pixel of one ConeQuest image, from its cones' outlines."""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw

from mars_bench.coarser.conequest.models import ConeSegmentationLabel
from mars_bench.models import IGNORED


def cone_mask(label: ConeSegmentationLabel, side: int, pixel_m: float) -> np.ndarray:
    """Return the class of every pixel of one image, its unresolved cones ignored.

    Args:
        label: The outline of every cone reaching into the image.
        side: The image's side in pixels.
        pixel_m: The ground side of one pixel, in metres.

    Returns:
        mask: 1 over a resolved cone, IGNORED over an unresolved one, which wins
            where they overlap, else 0, rows from the north. (H, W)
    """
    mask = Image.new("L", (side, side), 0)
    draw = ImageDraw.Draw(mask)
    east, north = np.asarray(label.outline_east_m), np.asarray(label.outline_north_m)
    bounds = [*label.outline_starts, len(east)]
    outlines = zip(bounds[:-1], bounds[1:], label.resolved, strict=True)
    for start, end, resolved in sorted(outlines, key=lambda one: not one[2]):
        columns = east[start:end] / pixel_m + side / 2 - 0.5
        rows = side / 2 - north[start:end] / pixel_m - 0.5
        draw.polygon(list(zip(columns, rows)), fill=1 if resolved else IGNORED)
    return np.asarray(mask)
