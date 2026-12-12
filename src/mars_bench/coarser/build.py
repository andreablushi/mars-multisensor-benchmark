"""The 48 m tasks: ConeQuest and DoMars16k fetched at 6 m and averaged."""

from __future__ import annotations

from mars_bench.coarser.conequest_build import build_conequest
from mars_bench.coarser.configs import COARSER_ROOT, COARSER_TASKS
from mars_bench.coarser.domars_build import build_domars16k
from mars_bench.configs import MarsBenchSettings
from mars_bench.finer.configs import FINER_ROOT
from mars_bench.finer.fetch import download_finer_tasks


def build_coarser_tasks(settings: MarsBenchSettings) -> None:
    """Fetch the 48 m tasks at 6 m, as Mars-Bench publishes them, and average them.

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
