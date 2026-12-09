"""ConeQuest's cones read from its metadata, placed by patch and joined."""

from __future__ import annotations

import ast
import csv
import sys
from collections.abc import Sequence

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


def placed_cone_pieces(settings: ConeQuestSettings) -> list[shapely.Geometry]:
    """Return every piece of cone ConeQuest outlines in the region, placed by its patch.

    Args:
        settings: The region, and the dataset its metadata is read from.

    Returns:
        pieces: Each patch's outlines moved from the first patch's place to its own,
            longitudes -180 to 180, every outline no fix gives an area left out.
    """
    path = downloaded_task_file(settings.repository, METADATA_NAME, CONEQUEST_ROOT)
    csv.field_size_limit(sys.maxsize)
    step = PATCH_PIXELS * MOSAIC_PIXEL_DEG
    pieces, patches, unreadable = [], 0, 0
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
            pieces.extend(
                shapely.affinity.translate(
                    shapely.make_valid(one), column * step, -line * step
                )
                for one in parsed
                if one is not None
            )
    print(
        f"conequest: {len(pieces)} outlines on {patches} patches,"
        f" {unreadable} outlines without area skipped",
        flush=True,
    )
    return pieces


def merged_cone_outlines(pieces: Sequence[shapely.Geometry]) -> list[shapely.Polygon]:
    """Return one outline per cone, joining the pieces a patch edge cut apart.

    Args:
        pieces: Every piece of cone, placed on the mosaic.

    Returns:
        outlines: One outline per cone, longitudes -180 to 180.
    """
    gap = MOSAIC_PIXEL_DEG * 0.6
    merged = shapely.union_all([one.buffer(gap) for one in pieces]).buffer(-gap)
    cones = [one for one in shapely.get_parts(merged) if one.geom_type == "Polygon"]
    print(f"conequest: {len(cones)} cones", flush=True)
    return cones
