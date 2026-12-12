"""The 48 m tasks: ConeQuest and DoMars16k fetched at 6 m and averaged."""

from __future__ import annotations

import io
import json
from collections.abc import Collection, Mapping
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from mars_multisensor_dataset.building.preprocessing.common.models.position import (
    split_blocks,
)
from mars_multisensor_dataset.building.preprocessing.ctx.pool import WITHIN
from PIL import Image

from mars_bench.artifacts import convert_bytes_to_array, write_resolution
from mars_bench.coarser.configs import COARSER_ROOT, COARSER_TASKS, SPLIT_FILE, SPLITS
from mars_bench.coarser.pool import pool_image
from mars_bench.configs import CLASS_NAMES_FILE, SPLIT_FILES, MarsBenchSettings
from mars_bench.finer.configs import FINER_RESOLUTION, FINER_ROOT
from mars_bench.finer.fetch import download_finer_tasks
from mars_bench.models import Resolution


def build_coarser_tasks(settings: MarsBenchSettings) -> None:
    """Fetch the 48 m tasks at 6 m, average them, and write their resolution.

    Args:
        settings: The tasks fetched at 6 m, and how two of them are averaged.
    """
    download_finer_tasks({task: settings.finer[task] for task in COARSER_TASKS})
    coarser = settings.coarser
    build_conequest(
        FINER_ROOT / "conequest_seg",
        COARSER_ROOT / "conequest_seg",
        coarser.pool,
        coarser.conequest_seg.cone_share,
    )
    build_domars16k(
        FINER_ROOT / "domars16k",
        COARSER_ROOT / "domars16k",
        coarser.pool,
        coarser.domars16k.kept,
        coarser.domars16k.dropped,
    )
    write_resolution(
        COARSER_ROOT,
        Resolution(FINER_RESOLUTION.pixel_m * coarser.pool, list(coarser.clip)),
    )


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


def renumbered_kept_classes(
    mapping: Mapping[str, list[str]], kept: Collection[str]
) -> dict[int, int]:
    """Return each kept class's new number, the kept classes in Mars-Bench's order.

    Args:
        mapping: Each class's code and name, keyed by its number, as `mapping.json`.
        kept: The class codes kept.

    Returns:
        numbers: Each kept class's new number, keyed by its Mars-Bench number.
    """
    old = sorted(int(number) for number, (code, _) in mapping.items() if code in kept)
    return {number: new for new, number in enumerate(old)}


def build_domars16k(
    finer: Path,
    coarser: Path,
    pool: int,
    kept: Collection[str],
    dropped: Collection[str],
) -> None:
    """Average DoMars16k's kept chips to 48 m, their classes renumbered in order.

    Args:
        finer: Where the fetched 6 m task lies.
        coarser: Where its 48 m version is written.
        pool: How many 6 m pixels a side one 48 m pixel averages.
        kept: The class codes kept.
        dropped: The class codes dropped, counted in what each split loses.
    """
    mapping = json.loads((finer / CLASS_NAMES_FILE).read_text())
    numbers = renumbered_kept_classes(mapping, kept)
    lost = {int(number) for number, (code, _) in mapping.items() if code in dropped}
    coarser.mkdir(parents=True, exist_ok=True)
    (coarser / CLASS_NAMES_FILE).write_text(
        json.dumps(
            {str(new): mapping[str(old)] for old, new in numbers.items()}, indent=4
        )
    )
    for split in SPLITS:
        read = [
            row
            for path in sorted(finer.glob(SPLIT_FILES.format(split=split)))
            for row in pq.read_table(path).to_pylist()
        ]
        rows = [
            {
                "image": {
                    "bytes": pool_image(row["image"]["bytes"], pool),
                    "path": None,
                },
                "label": numbers[row["label"]],
            }
            for row in read
            if row["label"] in numbers
        ]
        path = coarser / SPLIT_FILE.format(split=split)
        path.parent.mkdir(parents=True, exist_ok=True)
        pq.write_table(pa.Table.from_pylist(rows), path)
        dropped_chips = sum(row["label"] in lost for row in read)
        print(
            f"mars-bench: domars16k {split} {len(rows)} chips,"
            f" {dropped_chips} dropped of {', '.join(dropped)}",
            flush=True,
        )
