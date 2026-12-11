"""Every DoMars16k chip placed on Mars by the projected CTX observation it is from."""

from __future__ import annotations

import io
import logging
import time
from collections.abc import Sequence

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
from pyproj import Proj

from mars_bench.coarser.domars.configs import (
    CHIP_PIXELS,
    EQUIRECTANGULAR,
    HEADER_BYTES,
    HEADER_STEP,
    POLAR_KEY,
    POLAR_STEREOGRAPHIC,
    VOLUME,
)
from mars_bench.coarser.domars.models import (
    DoMarsChip,
    DoMarsSample,
    DoMarsSettings,
    ProjectedFrame,
)


def header_projected_frame(head: bytes) -> ProjectedFrame | None:
    """Return the frame a GeoTIFF's keys give, once the start of its file holds them.

    Args:
        head: The first bytes of the file.

    Returns:
        frame: Its projection, corner and pixel side, or None while a key is missing.
    """
    quiet = logging.getLogger("tifffile")
    level = quiet.level
    quiet.setLevel(logging.CRITICAL)
    try:
        keys = tifffile.TiffFile(io.BytesIO(head)).geotiff_metadata or {}
    except tifffile.TiffFileError:
        return None
    finally:
        quiet.setLevel(level)
    template = POLAR_STEREOGRAPHIC if POLAR_KEY in keys else EQUIRECTANGULAR
    try:
        west_m, north_m = keys["ModelTiepoint"][3:5]
        return ProjectedFrame(
            Proj(template.format(**keys)),
            west_m,
            north_m,
            keys["ModelPixelScale"][0],
        )
    except KeyError:
        return None


def projected_frame(
    pdsid: str, client: httpx.Client, settings: DoMarsSettings
) -> ProjectedFrame:
    """Return where the pixels of one observation lie, as ASU projected it.

    Args:
        pdsid: The observation, as ODE names it.
        client: The client whose connections to reuse.
        settings: Where ASU serves projected observations.

    Returns:
        frame: Its projection, corner and pixel side, read off the start of its file.

    Raises:
        FetchError: When every attempt fails, past the query deadline, or when the
            keys are not in the file's first bytes.
    """
    entry = query_products(client, productid=pdsid, **ctx.ODE, pt=ctx.PRODUCT_TYPE)[0]
    volume = VOLUME.search(next(iter(file_fields(entry).values()))).group(1)
    url = settings.projected_url.format(pdsid=pdsid, volume=volume)
    host = httpx.URL(url).host
    archive = throttle(host)
    started = time.monotonic()
    last: Exception = FetchError("no attempt was made")
    for _ in attempts(archive, started + QUERY_DEADLINE, STREAM_RETRIES):
        head, tried = bytearray(), 0
        try:
            with client.stream("GET", url) as reply:
                if retry := retry_error(reply.status_code, url, archive):
                    last = retry
                    continue
                for chunk in reply.iter_bytes():
                    head += chunk
                    if len(head) - tried < HEADER_STEP:
                        continue
                    tried = len(head)
                    if frame := header_projected_frame(bytes(head)):
                        return frame
                    if len(head) >= HEADER_BYTES:
                        break
        except httpx.HTTPError as error:
            last = transport_failure(error, host, archive)
            continue
        if frame := header_projected_frame(bytes(head)):
            return frame
        raise FetchError(f"{url} holds no GeoTIFF keys in its first {len(head):,} B")
    raise gave_up(host, started, last)


def located_domars_chips(
    chips: Sequence[DoMarsChip], settings: DoMarsSettings
) -> list[DoMarsSample]:
    """Return every chip placed on Mars by the projected observation it was cut from.

    Args:
        chips: Every chip, in the pixels it was cut from.
        settings: Where ASU serves projected observations.

    Returns:
        samples: Every chip with its centre and side, grouped by its observation.
    """
    by_pdsid: dict[str, list[DoMarsChip]] = {}
    for chip in chips:
        by_pdsid.setdefault(chip.pdsid, []).append(chip)
    samples = []
    with httpx.Client(
        follow_redirects=True, verify=TLS_CONTEXT, timeout=REQUEST_TIMEOUT
    ) as client:
        for pdsid in sorted(by_pdsid):
            frame = projected_frame(pdsid, client, settings)
            for chip in by_pdsid[pdsid]:
                lon, lat = frame.projection(
                    frame.west_m + (chip.x + 0.5) * frame.pixel_m,
                    frame.north_m - (chip.y + 0.5) * frame.pixel_m,
                    inverse=True,
                )
                samples.append(
                    DoMarsSample(
                        sample=chip.sample,
                        pdsids=(pdsid,),
                        centre_lon=float(geodesy.normalise_longitude(lon)),
                        centre_lat=lat,
                        side_m=CHIP_PIXELS * frame.pixel_m,
                        landform=chip.landform,
                        label=chip.label,
                    )
                )
            print(f"domars16k: {pdsid} placed", flush=True)
    return samples
