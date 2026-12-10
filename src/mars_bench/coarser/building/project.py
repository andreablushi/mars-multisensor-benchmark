"""One sample cut from a calibrated CTX observation, projected square at 6 m."""

from __future__ import annotations

import numpy as np
import tifffile
from mars_multisensor_dataset.building.configs import ctx
from mars_multisensor_dataset.building.preprocessing.ctx.isis import (
    export_image,
    read_cube_label,
    run_isis,
)
from mars_multisensor_dataset.building.preprocessing.ctx.models.observation import (
    CtxObservation,
)
from mars_multisensor_dataset.building.preprocessing.ctx.models.sample import BLANK
from mars_multisensor_dataset.common.maths.geodesy import HALF_TURN, TURN
from mars_multisensor_dataset.common.pds import labels

from mars_bench.coarser.models import CoarserSample
from mars_bench.coarser.square import square_half_spans_deg

SQUARE_MAP = """Group = Mapping
  ProjectionName = Equirectangular
  CenterLatitude = {latitude}
  CenterLongitude = {longitude}
  LongitudeDomain = {domain}
End_Group
End
"""


def projected_sample_counts_and_label(
    observation: CtxObservation, sample: CoarserSample, side_m: float
) -> tuple[np.ndarray, dict[str, str]]:
    """Return one sample of an observation projected square at 6 m, and its label.

    Args:
        observation: The calibrated observation, which says where its lines fall.
        sample: The sample, a square of ground around its centre.
        side_m: The sample's side in metres.

    Returns:
        counts: The calibrated counts, blank where nothing was measured, rows from
            the north. (N, N)
        label: The projected label merged over the observation's, as in training.

    Raises:
        RuntimeError: When an ISIS application fails.
    """
    half_lon, half_lat = square_half_spans_deg(sample.centre_lat, side_m)
    domain = HALF_TURN if abs(sample.centre_lon) < HALF_TURN / 2 else TURN
    lon = sample.centre_lon if domain == HALF_TURN else sample.centre_lon % TURN
    offset = (observation.longitude - lon + HALF_TURN) % TURN - HALF_TURN
    near = (np.abs(observation.latitude - sample.centre_lat) <= 2 * half_lat) & (
        np.abs(offset) <= 2 * half_lon
    )
    first = max(1, int(observation.line[near].min()) - ctx.CROP_MARGIN_LINES)
    last = min(
        observation.lines, int(observation.line[near].max()) + ctx.CROP_MARGIN_LINES
    )
    work = observation.cube.parent / sample.sample
    trimmed, template, projected, image = (
        work.with_suffix(suffix) for suffix in (".cut.cub", ".map", ".map.cub", ".tif")
    )
    template.write_text(
        SQUARE_MAP.format(latitude=sample.centre_lat, longitude=lon, domain=int(domain))
    )
    try:
        run_isis(
            "crop",
            {
                "from": observation.cube,
                "to": trimmed,
                "line": first,
                "nlines": last - first + 1,
            },
        )
        run_isis(
            "cam2map",
            {
                "from": trimmed,
                "to": projected,
                "map": template,
                "pixres": "mpp",
                "resolution": ctx.PIXEL_RESOLUTION_M,
                "warpalgorithm": ctx.WARP_ALGORITHM,
                "interp": ctx.INTERPOLATION,
                "patchsize": ctx.PATCH_SIZE,
                "defaultrange": "map",
                "minlat": sample.centre_lat - half_lat,
                "maxlat": sample.centre_lat + half_lat,
                "minlon": lon - half_lon,
                "maxlon": lon + half_lon,
            },
        )
        export_image(projected, image)
        counts = tifffile.imread(image)
        label = labels.merge(read_cube_label(projected), observation.label)
    finally:
        for path in work.parent.glob(f"{work.name}.*"):
            path.unlink()
    side = round(side_m / ctx.PIXEL_RESOLUTION_M)
    pixels = np.full((side, side), BLANK, counts.dtype)
    held = counts[:side, :side]
    pixels[: held.shape[0], : held.shape[1]] = held
    return pixels, label
