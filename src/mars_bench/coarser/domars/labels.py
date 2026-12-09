"""The DoMars16k chips, a 48 m sample centred on each, written with their landforms."""

from __future__ import annotations

from mars_multisensor_dataset.common.disk import parquet

from mars_bench.coarser.configs import SAMPLES, SAMPLES_NAME
from mars_bench.coarser.domars.configs import DOMARS_ROOT, LABELS, LABELS_NAME
from mars_bench.coarser.domars.fetch import located_domars_chips
from mars_bench.coarser.domars.models import DoMarsSettings
from mars_bench.coarser.models import CoarserSample


def write_domars_labels(settings: DoMarsSettings) -> None:
    """Place every DoMars16k chip, centre a sample on each, and write both.

    Args:
        settings: Where DoMars16k's chips are read from.
    """
    labels = located_domars_chips(settings)
    samples = [
        CoarserSample(one.sample, one.centre_lon, one.centre_lat, (one.pdsid,))
        for one in labels
    ]
    parquet.write_rows(samples, SAMPLES, DOMARS_ROOT / SAMPLES_NAME)
    parquet.write_rows(labels, LABELS, DOMARS_ROOT / LABELS_NAME)
    print(
        f"domars16k: {len(labels)} chips on"
        f" {len({one.pdsid for one in labels})} CTX scans",
        flush=True,
    )
