"""Every DoMars16k chip placed on Mars by the projected scan it was cut from."""

from __future__ import annotations

import csv
import io
import math
import re

import httpx
import tifffile
from mars_multisensor_dataset.building.configs import ctx
from mars_multisensor_dataset.building.download.archive import (
    file_fields,
    query_products,
)
from mars_multisensor_dataset.common.fetch.http import REQUEST_TIMEOUT, TLS_CONTEXT
from mars_multisensor_dataset.common.maths import geodesy

from mars_bench.coarser.domars.configs import (
    ANNOTATION_NAME,
    CHIP_NAME,
    CHIP_PIXELS,
    DOMARS_ROOT,
    HEADER_BYTES,
    VOLUME,
)
from mars_bench.coarser.domars.models import DoMarsLabel, DoMarsSettings
from mars_bench.fetch import downloaded_task_file


def located_domars_chips(settings: DoMarsSettings) -> list[DoMarsLabel]:
    """Return every DoMars16k chip placed on Mars by the projected scan it was cut from.

    Args:
        settings: The dataset its annotation is read from, and where ASU serves scans.

    Returns:
        chips: Every chip, grouped by the scan it was cut from.
    """
    path = downloaded_task_file(settings.repository, ANNOTATION_NAME, DOMARS_ROOT)
    with path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    by_scan: dict[str, list[tuple[dict[str, str], re.Match]]] = {}
    for row in rows:
        match = CHIP_NAME.match(row["file_id"])
        by_scan.setdefault(match["scan"], []).append((row, match))
    chips = []
    with httpx.Client(
        follow_redirects=True, verify=TLS_CONTEXT, timeout=REQUEST_TIMEOUT
    ) as client:
        for scan in sorted(by_scan):
            entry = query_products(
                client, productid=scan, **ctx.ODE, pt=ctx.PRODUCT_TYPE
            )[0]
            volume = VOLUME.search(next(iter(file_fields(entry).values()))).group(1)
            head = bytearray()
            with client.stream(
                "GET", settings.projected_url.format(scan=scan, volume=volume)
            ) as reply:
                reply.raise_for_status()
                for chunk in reply.iter_bytes():
                    head += chunk
                    if len(head) >= HEADER_BYTES:
                        break
            frame = tifffile.TiffFile(io.BytesIO(bytes(head))).geotiff_metadata
            scale = frame["ModelPixelScale"][0]
            x0, y0 = frame["ModelTiepoint"][3:5]
            radius = frame["GeogSemiMajorAxisGeoKey"]
            stretch = math.cos(math.radians(frame["ProjStdParallel1GeoKey"]))
            for row, match in by_scan[scan]:
                x = x0 + (int(match["x"]) + 0.5) * scale
                y = y0 - (int(match["y"]) + 0.5) * scale
                chips.append(
                    DoMarsLabel(
                        sample=row["file_id"].rsplit(".", 1)[0],
                        pdsid=scan,
                        centre_lon=float(
                            geodesy.normalise_longitude(
                                frame["ProjCenterLongGeoKey"]
                                + math.degrees(x / (radius * stretch))
                            )
                        ),
                        centre_lat=math.degrees(y / radius),
                        side_m=CHIP_PIXELS * scale,
                        landform=row["feature_name"],
                        label=int(row["label"]),
                    )
                )
            print(f"domars16k: {scan} placed", flush=True)
    return chips
