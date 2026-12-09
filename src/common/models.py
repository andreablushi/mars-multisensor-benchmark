"""What every pipeline script is run with, beside its part's own settings."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class ScriptSettings:
    """Where a pipeline script runs, and the platform it submits to.

    Attributes:
        dh: Whether to submit to DigitalHub instead of running here.
        ref: With dh, the branch, tag, or commit the platform clones.
        digitalhub: The platform config, as `digitalhub.yaml` holds it.
    """

    dh: bool
    ref: str
    digitalhub: dict[str, Any]
