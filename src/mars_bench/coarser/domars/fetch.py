"""Every DoMars16k chip placed on Mars by the projected scan it was cut from."""

from __future__ import annotations

import csv
import io
import math
import re
import time

import httpx
import tifffile
from mars_multisensor_dataset.building.configs import ctx
from mars_multisensor_dataset.building.download.archive import (
    file_fields,
    query_products,
)
from mars_multisensor_dataset.common.fetch.http import (
    QUERY_DEADLINE,
    REQUEST_TIMEOUT,
    STREAM_RETRIES,
    TLS_CONTEXT,
    FetchError,
    attempts,
    gave_up,
    retry_error,
    throttle,
    transport_failure,
)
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


def projected_scan_frame(url: str, client: httpx.Client) -> dict:
    """Return the GeoTIFF keys of a projected scan, read off the start of its file.

    Args:
        url: Where ASU serves the scan, which ignores byte ranges.
        client: The client whose connections to reuse.

    Returns:
        frame: The scan's GeoTIFF keys, its pixel scale and tie point among them.

    Raises:
        FetchError: When every attempt fails, or past the query deadline.
    """
    host = httpx.URL(url).host
    archive = throttle(host)
    started = time.monotonic()
    last: Exception = FetchError("no attempt was made")
    for _ in attempts(archive, started + QUERY_DEADLINE, STREAM_RETRIES):
        head = bytearray()
        try:
            with client.stream("GET", url) as reply:
                if retry := retry_error(reply.status_code, url, archive):
                    last = retry
                    continue
                for chunk in reply.iter_bytes():
                    head += chunk
                    if len(head) >= HEADER_BYTES:
                        break
        except httpx.HTTPError as error:
            last = transport_failure(error, host, archive)
            continue
        return tifffile.TiffFile(io.BytesIO(bytes(head))).geotiff_metadata
    raise gave_up(host, started, last)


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
            frame = projected_scan_frame(
                settings.projected_url.format(scan=scan, volume=volume), client
            )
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
