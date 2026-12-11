"""The DoMars16k chips placed on Mars, a 48 m sample centred on each."""

from __future__ import annotations

from mars_bench.coarser.artifacts import write_samples
from mars_bench.coarser.domars.configs import DOMARS_ROOT
from mars_bench.coarser.domars.fetch import fetch_domars_chips
from mars_bench.coarser.domars.locate import located_domars_chips
from mars_bench.coarser.domars.models import DoMarsSettings
from mars_bench.configs import CLASS_NAMES_FILE
from mars_bench.fetch import downloaded_task_file


def label_domars16k(settings: DoMarsSettings) -> None:
    """Place every DoMars16k chip on Mars, and write them beside their class names.

    Args:
        settings: Where DoMars16k's chips are read from, and where ASU serves CTX.
    """
    samples = located_domars_chips(fetch_domars_chips(settings), settings)
    write_samples(DOMARS_ROOT, samples)
    downloaded_task_file(settings.repository, CLASS_NAMES_FILE, DOMARS_ROOT)
    print(
        f"domars16k: {len(samples)} chips on"
        f" {len({one.pdsids for one in samples})} CTX observations",
        flush=True,
    )
