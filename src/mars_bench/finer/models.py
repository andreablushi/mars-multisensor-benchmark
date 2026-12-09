"""The settings of the 6 m tasks."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class FinerSettings:
    """The tasks fetched as Mars-Bench publishes them.

    Attributes:
        tasks: The Hugging Face dataset of every task, by its name.
    """

    tasks: dict[str, str]
