"""What the files of either resolution hold, read back: images and class names."""

from __future__ import annotations

import io
import json
from pathlib import Path

import numpy as np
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


def read_class_names(root: Path) -> list[str]:
    """Return the classes of one classification task, as Mars-Bench names them.

    Args:
        root: The task's directory.

    Returns:
        names: Each class's name, by its index.
    """
    mapping = json.loads((root / CLASS_NAMES_FILE).read_text())
    return [name for _, name in mapping.values()]
