"""The ConeQuest images laid over its region, and the mask of the cones in each."""

from __future__ import annotations

import io

import numpy as np
import shapely
from mars_multisensor_dataset.building.config import training_settings
from mars_multisensor_dataset.common.maths import geodesy
from PIL import Image

from mars_bench.coarser.artifacts import write_samples
from mars_bench.coarser.conequest.configs import CONEQUEST_ROOT
from mars_bench.coarser.conequest.fetch import fetch_cone_outlines
from mars_bench.coarser.conequest.locate import (
    list_ctx_candidates,
    select_ctx_candidates,
)
from mars_bench.coarser.conequest.models import ConeImage, ConeQuestSettings
from mars_bench.coarser.configs import pixel_degrees


def image_centres(
    settings: ConeQuestSettings, side_deg: float
) -> dict[str, tuple[float, float]]:
    """Return the centre of every image of a grid laid whole inside the region.

    Args:
        settings: The region the images tile, rows south to north.
        side_deg: The side of every image in degrees, up and across.

    Returns:
        centres: Each image's longitude and latitude, by its row and column.
    """
    height = settings.max_lat - settings.min_lat
    rows, columns = int(height / side_deg), int(settings.span / side_deg)
    south = settings.min_lat + (height - rows * side_deg) / 2
    west = settings.west_lon + (settings.span - columns * side_deg) / 2
    return {
        f"{settings.region.lower()}_r{row:02d}_c{column:02d}": (
            float(geodesy.normalise_longitude(west + (column + 0.5) * side_deg)),
            south + (row + 0.5) * side_deg,
        )
        for row in range(rows)
        for column in range(columns)
    }


def cone_mask(
    cones: shapely.Geometry,
    lon: float,
    lat: float,
    side_pixels: int,
    pixel_deg: float,
) -> bytes:
    """Return the mask of the cones around a point, pixel for pixel as its image.

    Args:
        cones: Every cone's ground, longitudes -180 to 180.
        lon: The longitude of the image's centre, the same.
        lat: The latitude of the image's centre, in degrees.
        side_pixels: The image's side in pixels.
        pixel_deg: The degrees one pixel spans.

    Returns:
        mask: A PNG of every pixel's class, 1 over a cone, rows from the north.
    """
    offsets = (np.arange(side_pixels) - side_pixels // 2) * pixel_deg
    held = shapely.contains_xy(cones, *np.meshgrid(lon + offsets, lat - offsets))
    encoded = io.BytesIO()
    Image.fromarray(held.astype(np.uint8)).save(encoded, "PNG")
    return encoded.getvalue()


def label_conequest(settings: ConeQuestSettings, side_pixels: int) -> None:
    """Lay the images over the region, pick their CTX, draw their cones, write all.

    Args:
        settings: The region labelled.
        side_pixels: The side of every image in pixels.
    """
    cones = shapely.union_all(fetch_cone_outlines(settings))
    candidates = list_ctx_candidates(settings)
    pixel_deg = pixel_degrees(training_settings().preprocessing.CTX.pool)
    half_deg = side_pixels * pixel_deg / 2
    images = []
    for name, (lon, lat) in image_centres(settings, 2 * half_deg).items():
        square = shapely.Point(lon, lat).buffer(half_deg, cap_style="square")
        if pdsids := select_ctx_candidates(square, candidates):
            mask = cone_mask(cones, lon, lat, side_pixels, pixel_deg)
            images.append(ConeImage(name, pdsids, lon, lat, mask))
    write_samples(CONEQUEST_ROOT, images)
    print(
        f"conequest: {len(images)} images on"
        f" {len({pdsid for one in images for pdsid in one.pdsids})} CTX observations",
        flush=True,
    )
