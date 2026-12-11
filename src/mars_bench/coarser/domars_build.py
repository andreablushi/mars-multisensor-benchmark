"""DoMars16k averaged from 6 m to 48 m, only the classes that survive it."""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from mars_bench.artifacts import pooled_image_bytes
from mars_bench.coarser.configs import SPLIT_FILE, SPLITS
from mars_bench.configs import CLASS_NAMES_FILE
from mars_bench.finer.configs import SPLIT_FILES


def build_domars16k(
    finer: Path, coarser: Path, pool: int, kept: Sequence[str], dropped: Sequence[str]
) -> None:
    """Average DoMars16k's kept chips to 48 m, their classes renumbered in order.

    Args:
        finer: Where the fetched 6 m task lies.
        coarser: Where its 48 m version is written.
        pool: How many 6 m pixels a side one 48 m pixel averages.
        kept: The class codes kept.
        dropped: The class codes dropped.

    Raises:
        ValueError: When the two lists do not name every class once between them.
    """
    mapping = json.loads((finer / CLASS_NAMES_FILE).read_text())
    codes = [code for code, _ in mapping.values()]
    if sorted([*kept, *dropped]) != sorted(codes):
        raise ValueError(f"kept {kept} and dropped {dropped} name each of {codes} once")
    old = sorted(int(number) for number, (code, _) in mapping.items() if code in kept)
    numbers = {number: new for new, number in enumerate(old)}
    coarser.mkdir(parents=True, exist_ok=True)
    (coarser / CLASS_NAMES_FILE).write_text(
        json.dumps(
            {str(new): mapping[str(old)] for old, new in numbers.items()}, indent=4
        )
    )
    for split in SPLITS:
        rows = [
            {
                "image": {
                    "bytes": pooled_image_bytes(row["image"]["bytes"], pool),
                    "path": None,
                },
                "label": numbers[row["label"]],
            }
            for path in sorted(finer.glob(SPLIT_FILES.format(split=split)))
            for row in pq.read_table(path).to_pylist()
            if row["label"] in numbers
        ]
        path = coarser / SPLIT_FILE.format(split=split)
        path.parent.mkdir(parents=True, exist_ok=True)
        pq.write_table(pa.Table.from_pylist(rows), path)
        print(f"mars-bench: domars16k {split} {len(rows)} chips", flush=True)
