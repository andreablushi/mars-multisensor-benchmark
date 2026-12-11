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

from mars_bench.artifacts import decoded_pixels, pooled_image_bytes
from mars_bench.coarser.configs import SPLIT_FILE, SPLITS
from mars_bench.finer.configs import SPLIT_FILES


def build_conequest(finer: Path, coarser: Path, pool: int, cone_share: float) -> None:
    """Average ConeQuest's images and cone masks to 48 m, in Mars-Bench's splits.

    Args:
        finer: Where the fetched 6 m task lies.
        coarser: Where its 48 m version is written.
        pool: How many 6 m pixels a side one 48 m pixel averages.
        cone_share: The least share of a block's pixels that are cone for it to be one.
    """
    for split in SPLITS:
        rows = []
        for path in sorted(finer.glob(SPLIT_FILES.format(split=split))):
            for row in pq.read_table(path).to_pylist():
                mask = decoded_pixels(row["mask"]["bytes"])
                mask = mask if mask.ndim == 2 else mask[..., 0]
                cone = split_blocks(mask == 1, pool).mean(axis=WITHIN) >= cone_share
                encoded = io.BytesIO()
                Image.fromarray(cone.astype(np.uint8)).save(encoded, "PNG")
                rows.append(
                    {
                        "image": {
                            "bytes": pooled_image_bytes(row["image"]["bytes"], pool),
                            "path": None,
                        },
                        "mask": {"bytes": encoded.getvalue(), "path": None},
                    }
                )
        path = coarser / SPLIT_FILE.format(split=split)
        path.parent.mkdir(parents=True, exist_ok=True)
        pq.write_table(pa.Table.from_pylist(rows), path)
        print(f"mars-bench: conequest_seg {split} {len(rows)} images", flush=True)
