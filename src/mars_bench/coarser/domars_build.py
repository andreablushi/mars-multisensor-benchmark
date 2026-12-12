"""DoMars16k averaged from 6 m to 48 m, only the classes that survive it."""

from __future__ import annotations

import json
from collections.abc import Collection, Mapping
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from mars_bench.coarser.configs import SPLIT_FILE, SPLITS
from mars_bench.coarser.pool import pool_image
from mars_bench.configs import CLASS_NAMES_FILE, SPLIT_FILES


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
