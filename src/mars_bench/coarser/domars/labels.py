"""The DoMars16k chips placed on Mars, a 48 m sample centred on each."""

from __future__ import annotations

from mars_bench.coarser.artifacts import write_coarser_samples
from mars_bench.coarser.domars.artifacts import write_domars_labels
from mars_bench.coarser.domars.configs import DOMARS_ROOT
from mars_bench.coarser.domars.fetch import read_domars_chips
from mars_bench.coarser.domars.locate import located_domars_chips
from mars_bench.coarser.domars.models import DoMarsSettings
from mars_bench.coarser.models import CoarserSample


def label_domars16k(settings: DoMarsSettings) -> None:
    """Place every DoMars16k chip, centre a sample on each, and write both.

    Args:
        settings: Where DoMars16k's chips are read from, and where ASU serves CTX.
    """
    labels = located_domars_chips(read_domars_chips(settings), settings)
    samples = [
        CoarserSample(one.sample, one.centre_lon, one.centre_lat, (one.pdsid,))
        for one in labels
    ]
    write_coarser_samples(DOMARS_ROOT, samples)
    write_domars_labels(DOMARS_ROOT, labels)
    print(
        f"domars16k: {len(labels)} chips on"
        f" {len({one.pdsid for one in labels})} CTX observations",
        flush=True,
    )
