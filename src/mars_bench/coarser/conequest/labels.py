"""The ConeQuest images laid over its region, and the cones reaching into each."""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np
import shapely
from mars_multisensor_dataset.common.maths import geodesy

from mars_bench.coarser.artifacts import write_coarser_samples
from mars_bench.coarser.conequest.artifacts import write_cone_labels
from mars_bench.coarser.conequest.configs import CONEQUEST_ROOT, SUBTILE_DEG
from mars_bench.coarser.conequest.fetch import merged_cone_outlines, placed_cone_pieces
from mars_bench.coarser.conequest.locate import ctx_covered_images
from mars_bench.coarser.conequest.models import (
    ConeDetectionLabel,
    ConeQuestSettings,
    ConeSegmentationLabel,
)
from mars_bench.coarser.models import CoarserSample
from mars_bench.coarser.square import (
    metres_from_centre,
    sample_square,
    square_half_spans_deg,
)


def conequest_images(settings: ConeQuestSettings, side_m: float) -> list[CoarserSample]:
    """Return every image of a grid laid whole inside the region, without observations.

    Args:
        settings: The region the images tile, rows south to north.
        side_m: The side of every image in metres.

    Returns:
        images: Each image, named by its row and column.
    """
    _, half_lat = square_half_spans_deg(0.0, side_m)
    rows = math.floor((settings.max_lat - settings.min_lat) / (2 * half_lat))
    south = (settings.max_lat + settings.min_lat) / 2 - rows * half_lat
    images = []
    for row in range(rows):
        lat = south + (2 * row + 1) * half_lat
        half_lon, _ = square_half_spans_deg(lat, side_m)
        columns = math.floor(settings.span / (2 * half_lon))
        west = settings.west_lon + settings.span / 2 - columns * half_lon
        for column in range(columns):
            lon = float(geodesy.normalise_longitude(west + (2 * column + 1) * half_lon))
            name = f"{settings.region.lower()}_r{row:02d}_c{column:02d}"
            images.append(CoarserSample(name, lon, lat, ()))
    return images


def conequest_subtile(image: CoarserSample) -> str:
    """Return the mosaic subtile an image's centre lies in, such as "E-046_N12"."""
    return (
        f"E{math.floor(image.centre_lon / SUBTILE_DEG) * SUBTILE_DEG:+04d}"
        f"_N{math.floor(image.centre_lat / SUBTILE_DEG) * SUBTILE_DEG:+03d}"
    ).replace("+", "")


def cones_reaching_image(
    image: CoarserSample,
    outlines: Sequence[shapely.Polygon],
    found: shapely.STRtree,
    side_m: float,
) -> list[shapely.Polygon]:
    """Return every cone reaching into one image, in metres from its centre.

    Args:
        image: The image.
        outlines: Every cone's outline, longitudes -180 to 180.
        found: The tree over the outlines.
        side_m: The side of the image in metres.

    Returns:
        cones: Each cone's outline in metres east and north of the image centre.
    """
    square = sample_square(image.centre_lon, image.centre_lat, side_m)
    return [
        shapely.Polygon(
            np.stack(
                metres_from_centre(
                    image.centre_lon, image.centre_lat, *outlines[at].exterior.xy
                ),
                -1,
            )
        )
        for at in found.query(square, predicate="intersects")
    ]


def cone_segmentation_label(
    image: CoarserSample, cones: Sequence[shapely.Polygon], resolved: tuple[bool, ...]
) -> ConeSegmentationLabel:
    """Return one image's segmentation label: every cone's outline, one after another.

    Args:
        image: The image.
        cones: Each cone's outline in metres from the image centre.
        resolved: Whether each cone is wide enough to be scored at 48 m.

    Returns:
        label: The image's outlines.
    """
    vertices = [np.asarray(one.exterior.coords) for one in cones]
    starts = np.cumsum([0, *(len(one) for one in vertices)])[:-1]
    joined = np.concatenate(vertices) if vertices else np.empty((0, 2))
    return ConeSegmentationLabel(
        sample=image.sample,
        subtile=conequest_subtile(image),
        outline_east_m=tuple(joined[:, 0].tolist()),
        outline_north_m=tuple(joined[:, 1].tolist()),
        outline_starts=tuple(starts.tolist()),
        resolved=resolved,
    )


def cone_detection_label(
    image: CoarserSample, cones: Sequence[shapely.Polygon], resolved: tuple[bool, ...]
) -> ConeDetectionLabel:
    """Return one image's label for detection: every cone's box.

    Args:
        image: The image.
        cones: Each cone's outline in metres from the image centre.
        resolved: Whether each cone is wide enough to be scored at 48 m.

    Returns:
        label: The image's boxes.
    """
    bounds = np.array([one.bounds for one in cones]).reshape(-1, 4)
    return ConeDetectionLabel(
        sample=image.sample,
        subtile=conequest_subtile(image),
        west_m=tuple(bounds[:, 0].tolist()),
        east_m=tuple(bounds[:, 2].tolist()),
        south_m=tuple(bounds[:, 1].tolist()),
        north_m=tuple(bounds[:, 3].tolist()),
        resolved=resolved,
    )


def label_conequest(settings: ConeQuestSettings, side_m: float) -> None:
    """Lay the images over the region, pick their CTX, label their cones, write all.

    Args:
        settings: The region, the cones scored there and the share of CTX covered.
        side_m: The side of every image in metres.
    """
    outlines = merged_cone_outlines(placed_cone_pieces(settings))
    images = ctx_covered_images(conequest_images(settings, side_m), settings, side_m)
    found = shapely.STRtree(outlines)
    segmentation, detection = [], []
    for image in images:
        cones = cones_reaching_image(image, outlines, found, side_m)
        resolved = tuple(
            2 * math.sqrt(one.area / math.pi) >= settings.min_cone_diameter_m
            for one in cones
        )
        segmentation.append(cone_segmentation_label(image, cones, resolved))
        detection.append(cone_detection_label(image, cones, resolved))
    write_coarser_samples(CONEQUEST_ROOT, images)
    write_cone_labels(CONEQUEST_ROOT, segmentation, detection)
    print(
        f"conequest: {len(images)} images,"
        f" {sum(len(one.resolved) for one in segmentation)} cones in images,"
        f" {sum(sum(one.resolved) for one in segmentation)} resolved at 48 m,"
        f" {len({pdsid for one in images for pdsid in one.pdsids})} CTX observations",
        flush=True,
    )
