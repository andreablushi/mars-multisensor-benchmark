"""ConeQuest's cones read from its metadata, and the CTX scans covering its images."""

from __future__ import annotations

import ast
import csv
import sys
from collections.abc import Sequence

import httpx
import shapely
import shapely.affinity
from mars_multisensor_dataset.analysis.config import analysis_settings
from mars_multisensor_dataset.analysis.metadata.fetchers.products import every_product
from mars_multisensor_dataset.building.configs import ctx
from mars_multisensor_dataset.common.fetch import ode
from mars_multisensor_dataset.common.fetch.http import REQUEST_TIMEOUT, TLS_CONTEXT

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


def merged_cone_outlines(settings: ConeQuestSettings) -> list[shapely.Polygon]:
    """Return every cone ConeQuest outlines in the region, joined across its patches.

    Args:
        settings: The region, and the dataset its metadata is read from.

    Returns:
        outlines: One outline per cone, longitudes -180 to 180, every outline no fix
            gives an area left out.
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
    gap = MOSAIC_PIXEL_DEG * 0.6
    merged = shapely.union_all([one.buffer(gap) for one in pieces]).buffer(-gap)
    cones = [one for one in shapely.get_parts(merged) if one.geom_type == "Polygon"]
    print(
        f"conequest: {len(cones)} cones from {len(pieces)} outlines"
        f" on {patches} patches, {unreadable} outlines without area skipped",
        flush=True,
    )
    return cones


def covering_ctx_scans(
    squares: Sequence[shapely.Polygon], settings: ConeQuestSettings
) -> list[tuple[str, ...]]:
    """Return for each image the fewest daytime CTX scans covering enough of it.

    Args:
        squares: Every image's ground, longitudes -180 to 180.
        settings: The region all of them lie in, and the share to cover.

    Returns:
        scans: Each image's scans, picked widest reach first, or none where every
            scan together covers less than the share.
    """
    params = {
        **ode.PRODUCT_QUERY,
        **ctx.ODE,
        "pt": ctx.PRODUCT_TYPE,
        "minlat": str(settings.min_lat),
        "maxlat": str(settings.max_lat),
        "westernlon": str(settings.west_lon),
        "easternlon": str(settings.east_lon),
        "loc": "f",
    }
    with httpx.Client(verify=TLS_CONTEXT, timeout=REQUEST_TIMEOUT) as client:
        products = every_product(client, params, "opm")
    night = analysis_settings().criteria.solar_zenith[ctx.LAYOUT.instrument]
    lit = [
        (item["pdsid"], shapely.from_wkt(item["Footprint_C0_geometry"]))
        for item in products
        if float(item.get("Incidence_angle", night)) < night
    ]
    found = shapely.STRtree([footprint for _, footprint in lit])
    picked = []
    for square in squares:
        offered = [lit[at] for at in found.query(square)]
        left, taken = square, []
        while offered and 1 - left.area / square.area < settings.ctx_share:
            pdsid, widest = max(offered, key=lambda one: one[1].intersection(left).area)
            if widest.intersection(left).is_empty:
                break
            taken.append(pdsid)
            left = left.difference(widest)
            offered = [one for one in offered if one[0] != pdsid]
        covered = 1 - left.area / square.area >= settings.ctx_share
        picked.append(tuple(taken) if covered else ())
    print(
        f"conequest: {len(lit)} daytime CTX scans,"
        f" {sum(map(bool, picked))} of {len(squares)} images covered",
        flush=True,
    )
    return picked
