"""The DoMars16k chips read from its annotation, each in the pixels it was cut from."""

from __future__ import annotations

import csv

from mars_bench.coarser.domars.configs import ANNOTATION_NAME, CHIP_NAME, DOMARS_ROOT
from mars_bench.coarser.domars.models import DoMarsChip, DoMarsSettings
from mars_bench.fetch import downloaded_task_file


def read_domars_chips(settings: DoMarsSettings) -> list[DoMarsChip]:
    """Return every chip DoMars16k annotates, in its annotation's order.

    Args:
        settings: The dataset its annotation is read from.

    Returns:
        chips: Each chip, its observation and centre read off its file's name.
    """
    path = downloaded_task_file(settings.repository, ANNOTATION_NAME, DOMARS_ROOT)
    with path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    chips = []
    for row in rows:
        match = CHIP_NAME.match(row["file_id"])
        chips.append(
            DoMarsChip(
                sample=row["file_id"].rsplit(".", 1)[0],
                pdsid=match["pdsid"],
                x=int(match["x"]),
                y=int(match["y"]),
                landform=row["feature_name"],
                label=int(row["label"]),
            )
        )
    return chips
