"""ConeQuest's cones read from its metadata, placed by patch."""

from __future__ import annotations

import ast
import csv
import sys

import shapely
import shapely.affinity

from mars_bench.coarser.conequest.configs import (
    CONEQUEST_ROOT,
    METADATA_NAME,
    MOSAIC_PIXEL_DEG,
    OUTLINES_COLUMN,
    PATCH_COLUMN,
    PATCH_INDEX,
    PATCH_PIXELS,
    PATCHES_PER_COLUMN,
    REGION_COLUMN,
)
from mars_bench.coarser.conequest.models import ConeQuestSettings
from mars_bench.fetch import downloaded_task_file


def fetch_cone_outlines(settings: ConeQuestSettings) -> list[shapely.Geometry]:
    """Return every cone ConeQuest outlines in the region, placed by its patch.

    Args:
        settings: The region, and the dataset its metadata is read from.

    Returns:
        outlines: Each patch's cones moved from the first patch's place to its own,
            longitudes -180 to 180, half a pixel wider so a cone two patches share
            meets itself, every outline no fix gives an area left out.
    """
    path = downloaded_task_file(settings.repository, METADATA_NAME, CONEQUEST_ROOT)
    csv.field_size_limit(sys.maxsize)
    step = PATCH_PIXELS * MOSAIC_PIXEL_DEG
    cones, patches, unreadable = [], 0, 0
    with path.open(newline="") as handle:
        for row in csv.DictReader(handle):
            outlines = ast.literal_eval(row[OUTLINES_COLUMN])
            if row[REGION_COLUMN] != settings.region or not outlines:
                continue
            patches += 1
            index = int(PATCH_INDEX.search(row[PATCH_COLUMN]).group(1))
            column, line = divmod(index, PATCHES_PER_COLUMN)
            parsed = [shapely.from_wkt(one, on_invalid="fix") for one in outlines]
            unreadable += parsed.count(None)
            cones.extend(
                shapely.affinity.translate(
                    shapely.make_valid(one).buffer(MOSAIC_PIXEL_DEG / 2),
                    column * step,
                    -line * step,
                )
                for one in parsed
                if one is not None
            )
    print(
        f"conequest: {len(cones)} outlines on {patches} patches,"
        f" {unreadable} outlines without area skipped",
        flush=True,
    )
    return cones
