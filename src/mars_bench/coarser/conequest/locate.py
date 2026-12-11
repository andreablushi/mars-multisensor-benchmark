"""The daytime CTX observations over ConeQuest's region, and those of each image."""

from __future__ import annotations

from collections.abc import Sequence
from itertools import combinations

import httpx
import shapely
from mars_multisensor_dataset.analysis.config import analysis_settings
from mars_multisensor_dataset.analysis.metadata.fetchers.products import every_product
from mars_multisensor_dataset.building.configs import ctx
from mars_multisensor_dataset.common.fetch import ode
from mars_multisensor_dataset.common.fetch.http import REQUEST_TIMEOUT, TLS_CONTEXT

from mars_bench.coarser.conequest.models import ConeQuestSettings


def list_ctx_candidates(
    settings: ConeQuestSettings,
) -> list[tuple[str, shapely.Polygon]]:
    """Return every CTX observation over the region taken in daylight, as ODE lists it.

    Args:
        settings: The region searched.

    Returns:
        candidates: Each observation's PDS id and footprint, longitudes -180 to 180.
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


def select_ctx_candidates(
    square: shapely.Polygon, candidates: Sequence[tuple[str, shapely.Polygon]]
) -> tuple[str, ...]:
    """Return the fewest observations whose mosaic covers one square whole.

    Args:
        square: The square's ground.
        candidates: The PDS id and footprint of every observation.

    Returns:
        pdsids: The observations, the one covering most first, none when a gap is left.
    """
    widest_first = sorted(
        (one for one in candidates if one[1].intersects(square)),
        key=lambda one: one[1].intersection(square).area,
        reverse=True,
    )
    if shapely.union_all([footprint for _, footprint in widest_first]).covers(square):
        for count in range(1, len(widest_first) + 1):
            for chosen in combinations(widest_first, count):
                pdsids, footprints = zip(*chosen)
                if shapely.union_all(footprints).covers(square):
                    return pdsids
    return ()
