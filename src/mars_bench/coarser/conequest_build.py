"""ConeQuest averaged from 6 m to 48 m, its cone masks with it."""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from mars_multisensor_dataset.building.preprocessing.common.models.position import (
    split_blocks,
)
from mars_multisensor_dataset.building.preprocessing.ctx.pool import WITHIN
from PIL import Image

from mars_bench.artifacts import convert_bytes_to_array
from mars_bench.coarser.configs import SPLIT_FILE, SPLITS
from mars_bench.coarser.pool import pool_image
from mars_bench.configs import SPLIT_FILES


def pool_cone_mask(encoded: bytes, pool: int, cone_share: float) -> bytes:
    """Return one cone mask averaged over blocks of `pool` pixels a side, as a PNG.

    Args:
        encoded: The mask file, 1 on a cone.
        pool: How many pixels a side one block holds.
        cone_share: The least share of a block's pixels that are cone for it to be one.

    Returns:
        encoded: The averaged mask, 1 on a block that is cone and 0 elsewhere.
    """
    mask = convert_bytes_to_array(encoded)
    mask = mask if mask.ndim == 2 else mask[..., 0]
    cone = split_blocks(mask == 1, pool).mean(axis=WITHIN) >= cone_share
    buffer = io.BytesIO()
    Image.fromarray(cone.astype(np.uint8)).save(buffer, "PNG")
    return buffer.getvalue()


def build_conequest(finer: Path, coarser: Path, pool: int, cone_share: float) -> None:
    """Average ConeQuest's images and cone masks to 48 m, in Mars-Bench's splits.

    Args:
        finer: Where the fetched 6 m task lies.
        coarser: Where its 48 m version is written.
        pool: How many 6 m pixels a side one 48 m pixel averages.
        cone_share: The least share of a block's pixels that are cone for it to be one.
    """
    for split in SPLITS:
        rows = [
            {
                "image": {
                    "bytes": pool_image(row["image"]["bytes"], pool),
                    "path": None,
                },
                "mask": {
                    "bytes": pool_cone_mask(row["mask"]["bytes"], pool, cone_share),
                    "path": None,
                },
            }
            for path in sorted(finer.glob(SPLIT_FILES.format(split=split)))
            for row in pq.read_table(path).to_pylist()
        ]
        path = coarser / SPLIT_FILE.format(split=split)
        path.parent.mkdir(parents=True, exist_ok=True)
        pq.write_table(pa.Table.from_pylist(rows), path)
        print(f"mars-bench: conequest_seg {split} {len(rows)} images", flush=True)
