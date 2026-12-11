"""Where the 6 m tasks are fetched to, and what of them is left out."""

from __future__ import annotations

from mars_bench.configs import MARS_BENCH_ROOT

FINER_ROOT = MARS_BENCH_ROOT / "finer"
LEFT_OUT = ("*partition*", "*shot*", "metadata.csv")
SPLIT_FILES = "data/{split}-*.parquet"
