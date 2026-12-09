"""One raw CTX observation downloaded from ODE and imported into ISIS."""

from __future__ import annotations

import httpx
from mars_multisensor_dataset.building.download.ctx import fetch, place
from mars_multisensor_dataset.common.fetch.http import REQUEST_TIMEOUT, TLS_CONTEXT


def fetch_ctx_observation(pdsid: str) -> None:
    """Download one raw CTX observation and place it with ISIS, ready to calibrate.

    Args:
        pdsid: The observation, as ODE names it.
    """
    identifier = pdsid.lower()
    with httpx.Client(verify=TLS_CONTEXT, timeout=REQUEST_TIMEOUT) as client:
        fetch(identifier, client, ())
    place(identifier)
