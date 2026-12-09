"""The ConeQuest images laid over its region, and the cones reaching into each."""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np
import shapely
from mars_multisensor_dataset.common.disk import parquet
from mars_multisensor_dataset.common.maths import geodesy

from mars_bench.coarser.conequest.configs import (
    CONEQUEST_ROOT,
    DETECTION,
    DETECTION_NAME,
    SEGMENTATION,
    SEGMENTATION_NAME,
    SUBTILE_DEG,
)
from mars_bench.coarser.conequest.fetch import covering_ctx_scans, merged_cone_outlines
from mars_bench.coarser.conequest.models import (
    ConeDetectionLabel,
    ConeQuestSettings,
    ConeSegmentationLabel,
)
from mars_bench.coarser.configs import SAMPLES, SAMPLES_NAME
from mars_bench.coarser.models import CoarserSample
from mars_bench.coarser.project import (
    metres_from_centre,
    sample_square,
    square_half_spans_deg,
)


def conequest_image_centres(
    settings: ConeQuestSettings, side_m: float
) -> list[tuple[str, float, float]]:
    """Return the centre of every image of a grid laid whole inside the region.

    Args:
        settings: The region the images tile, rows south to north.
        side_m: The side of every image in metres.

    Returns:
        centres: Each image's name, longitude -180 to 180 and latitude.
    """
    _, half_lat = square_half_spans_deg(0.0, side_m)
    rows = math.floor((settings.max_lat - settings.min_lat) / (2 * half_lat))
    south = (settings.max_lat + settings.min_lat) / 2 - rows * half_lat
    centres = []
    for row in range(rows):
        lat = south + (2 * row + 1) * half_lat
        half_lon, _ = square_half_spans_deg(lat, side_m)
        columns = math.floor(settings.span / (2 * half_lon))
        west = settings.west_lon + settings.span / 2 - columns * half_lon
        for column in range(columns):
            lon = float(geodesy.normalise_longitude(west + (2 * column + 1) * half_lon))
            centres.append(
                (f"{settings.region.lower()}_r{row:02d}_c{column:02d}", lon, lat)
            )
    return centres


def cone_labels_of_images(
    samples: Sequence[CoarserSample],
    outlines: Sequence[shapely.Polygon],
    side_m: float,
    min_diameter_m: float,
) -> tuple[list[ConeSegmentationLabel], list[ConeDetectionLabel]]:
    """Return the cones reaching into every image, as outlines and as boxes.

    Args:
        samples: The images.
        outlines: Every cone's outline, longitudes -180 to 180.
        side_m: The side of every image in metres.
        min_diameter_m: The narrowest cone scored, as the diameter of its area.

    Returns:
        segmentation: Each image with the outline of every cone reaching into it.
        detection: Each image with the box of every cone reaching into it.
    """
    found = shapely.STRtree(outlines)
    segmentation, detection = [], []
    for sample in samples:
        square = sample_square(sample.centre_lon, sample.centre_lat, side_m)
        placed = [
            shapely.Polygon(
                np.stack(
                    metres_from_centre(
                        sample.centre_lon, sample.centre_lat, *outlines[at].exterior.xy
                    ),
                    -1,
                )
            )
            for at in found.query(square, predicate="intersects")
        ]
        resolved = tuple(
            2 * math.sqrt(one.area / math.pi) >= min_diameter_m for one in placed
        )
        vertices = [np.asarray(one.exterior.coords) for one in placed]
        starts = np.cumsum([0, *(len(one) for one in vertices)])[:-1]
        joined = np.concatenate(vertices) if vertices else np.empty((0, 2))
        bounds = np.array([one.bounds for one in placed]).reshape(-1, 4)
        subtile = (
            f"E{math.floor(sample.centre_lon / SUBTILE_DEG) * SUBTILE_DEG:+04d}"
            f"_N{math.floor(sample.centre_lat / SUBTILE_DEG) * SUBTILE_DEG:+03d}"
        ).replace("+", "")
        segmentation.append(
            ConeSegmentationLabel(
                sample=sample.sample,
                subtile=subtile,
                outline_east_m=tuple(joined[:, 0].tolist()),
                outline_north_m=tuple(joined[:, 1].tolist()),
                outline_starts=tuple(starts.tolist()),
                resolved=resolved,
            )
        )
        detection.append(
            ConeDetectionLabel(
                sample=sample.sample,
                subtile=subtile,
                west_m=tuple(bounds[:, 0].tolist()),
                east_m=tuple(bounds[:, 2].tolist()),
                south_m=tuple(bounds[:, 1].tolist()),
                north_m=tuple(bounds[:, 3].tolist()),
                resolved=resolved,
            )
        )
    return segmentation, detection


def write_conequest_labels(settings: ConeQuestSettings, side_m: float) -> None:
    """Lay the images over the region, pick their CTX, label their cones, write all.

    Args:
        settings: The region, the cones scored there and the share of CTX covered.
        side_m: The side of every image in metres.
    """
    centres = conequest_image_centres(settings, side_m)
    picked = covering_ctx_scans(
        [sample_square(lon, lat, side_m) for _, lon, lat in centres], settings
    )
    samples = [
        CoarserSample(name, lon, lat, scans)
        for (name, lon, lat), scans in zip(centres, picked, strict=True)
        if scans
    ]
    segmentation, detection = cone_labels_of_images(
        samples, merged_cone_outlines(settings), side_m, settings.min_cone_diameter_m
    )
    parquet.write_rows(samples, SAMPLES, CONEQUEST_ROOT / SAMPLES_NAME)
    parquet.write_rows(segmentation, SEGMENTATION, CONEQUEST_ROOT / SEGMENTATION_NAME)
    parquet.write_rows(detection, DETECTION, CONEQUEST_ROOT / DETECTION_NAME)
    cones = sum(len(one.resolved) for one in segmentation)
    resolved = sum(sum(one.resolved) for one in segmentation)
    print(
        f"conequest: {len(samples)} images, {cones} cones in images,"
        f" {resolved} resolved at 48 m,"
        f" {len({scan for one in samples for scan in one.scans})} CTX scans",
        flush=True,
    )
