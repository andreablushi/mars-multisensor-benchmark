"""One image averaged from 6 m to 48 m, each channel alone."""

from __future__ import annotations

import io

import numpy as np
from mars_multisensor_dataset.building.preprocessing.ctx.pool import pooled_pixels
from PIL import Image

from mars_bench.artifacts import convert_bytes_to_array


def pool_image(encoded: bytes, pool: int) -> bytes:
    """Return one image averaged over blocks of `pool` pixels a side, as a PNG.

    Args:
        encoded: The image file.
        pool: How many pixels a side one block holds.

    Returns:
        encoded: The averaged image, each channel alone, rounded to its 8 bits.
    """
    pixels = convert_bytes_to_array(encoded)
    channels = pixels[..., None] if pixels.ndim == 2 else pixels
    measured = np.ones(channels.shape[:2], bool)
    pooled = np.stack(
        [pooled_pixels(one, measured, pool) for one in np.moveaxis(channels, -1, 0)],
        -1,
    )
    pooled = np.rint(pooled).astype(pixels.dtype)
    buffer = io.BytesIO()
    Image.fromarray(pooled[..., 0] if pixels.ndim == 2 else pooled).save(buffer, "PNG")
    return buffer.getvalue()
