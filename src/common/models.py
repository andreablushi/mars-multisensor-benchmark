"""What every pipeline script reads beside its part's own settings."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class ScriptSettings:
    """The platform a pipeline script submits to.

    Attributes:
        digitalhub: The platform config, as `digitalhub.yaml` holds it.
    """

    digitalhub: dict[str, Any]
