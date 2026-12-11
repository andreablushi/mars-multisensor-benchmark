"""What the files of either resolution hold: images read or averaged, class names."""

from __future__ import annotations

import io
import json
from pathlib import Path

import numpy as np
from mars_multisensor_dataset.building.preprocessing.ctx.pool import pooled_pixels
from PIL import Image, ImageSequence

from mars_bench.configs import CLASS_NAMES_FILE


def decoded_pixels(encoded: bytes) -> np.ndarray:
    """Return one image's pixels, a TIFF's pages stacked as its rows, as MMLS's are.

    Args:
        encoded: The image file.

    Returns:
        pixels: Its pixels, the channels last where it has any. (H, W) or (H, W, C)
    """
    image = Image.open(io.BytesIO(encoded))
    pages = [np.asarray(page) for page in ImageSequence.Iterator(image)]
    return np.stack(pages) if len(pages) > 1 else pages[0]


def pooled_image_bytes(encoded: bytes, pool: int) -> bytes:
    """Return one image averaged over blocks of `pool` pixels a side, as a PNG.

    Args:
        encoded: The image file.
        pool: How many pixels a side one block holds.

    Returns:
        encoded: The averaged image, each channel alone, rounded to its 8 bits.
    """
    pixels = decoded_pixels(encoded)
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


def read_class_names(root: Path) -> list[str]:
    """Return the classes of one classification task, as Mars-Bench names them.

    Args:
        root: The task's directory.

    Returns:
        names: Each class's name, by its index.
    """
    mapping = json.loads((root / CLASS_NAMES_FILE).read_text())
    return [name for _, name in mapping.values()]
