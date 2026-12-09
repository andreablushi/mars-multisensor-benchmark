"""The daytime CTX observations over ConeQuest's region, and the fewest per image."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace

import httpx
import shapely
from mars_multisensor_dataset.analysis.config import analysis_settings
from mars_multisensor_dataset.analysis.metadata.fetchers.products import every_product
from mars_multisensor_dataset.building.configs import ctx
from mars_multisensor_dataset.common.fetch import ode
from mars_multisensor_dataset.common.fetch.http import REQUEST_TIMEOUT, TLS_CONTEXT

from mars_bench.coarser.conequest.models import ConeQuestSettings
from mars_bench.coarser.models import CoarserSample
from mars_bench.coarser.square import sample_square


def daytime_ctx_footprints(
    settings: ConeQuestSettings,
) -> list[tuple[str, shapely.Polygon]]:
    """Return every CTX observation over the region taken in daylight, as ODE lists it.

    Args:
        settings: The region searched.

    Returns:
        footprints: Each observation's PDS id and footprint, longitudes -180 to 180.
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
    return [
        (item["pdsid"], shapely.from_wkt(item["Footprint_C0_geometry"]))
        for item in products
        if float(item.get("Incidence_angle", night)) < night
    ]


def fewest_covering_pdsids(
    square: shapely.Polygon,
    offered: Sequence[tuple[str, shapely.Polygon]],
    share: float,
) -> tuple[str, ...]:
    """Return the fewest observations covering a share of one square, widest first.

    Args:
        square: The square's ground.
        offered: The PDS id and footprint of every observation reaching it.
        share: The share of the square to cover.

    Returns:
        pdsids: The observations picked, or none when all of them cover less.
    """
    left, taken = square, []
    while offered and 1 - left.area / square.area < share:
        pdsid, widest = max(offered, key=lambda one: one[1].intersection(left).area)
        if widest.intersection(left).is_empty:
            break
        taken.append(pdsid)
        left = left.difference(widest)
        offered = [one for one in offered if one[0] != pdsid]
    return tuple(taken) if 1 - left.area / square.area >= share else ()


def ctx_covered_images(
    images: Sequence[CoarserSample], settings: ConeQuestSettings, side_m: float
) -> list[CoarserSample]:
    """Return the images daytime CTX covers enough of, each with its observations.

    Args:
        images: Every image laid over the region, without observations.
        settings: The region they lie in, and the share to cover.
        side_m: The side of every image in metres.

    Returns:
        covered: The images covered enough, each with the fewest observations doing it.
    """
    footprints = daytime_ctx_footprints(settings)
    found = shapely.STRtree([footprint for _, footprint in footprints])
    covered = []
    for image in images:
        square = sample_square(image.centre_lon, image.centre_lat, side_m)
        offered = [footprints[at] for at in found.query(square)]
        if pdsids := fewest_covering_pdsids(square, offered, settings.ctx_share):
            covered.append(replace(image, pdsids=pdsids))
    print(
        f"conequest: {len(footprints)} daytime CTX observations,"
        f" {len(covered)} of {len(images)} images covered",
        flush=True,
    )
    return covered
