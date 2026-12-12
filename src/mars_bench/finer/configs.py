"""Where the 6 m tasks are fetched to, and what of them is left out."""

from __future__ import annotations

from mars_bench.configs import MARS_BENCH_ROOT
from mars_bench.models import Resolution

FINER_ROOT = MARS_BENCH_ROOT / "finer"
FINER_RESOLUTION = Resolution(6.0, [0.0, 100.0])

LEFT_OUT = ("*partition*", "*shot*", "metadata.csv")
