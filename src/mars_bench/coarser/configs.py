"""Where the 48 m tasks are written, and which tasks they are."""

from __future__ import annotations

from mars_bench.configs import MARS_BENCH_ROOT

COARSER_ROOT = MARS_BENCH_ROOT / "coarser"
COARSER_TASKS = ("conequest_seg", "domars16k")
SPLITS = ("train", "val", "test")
SPLIT_FILE = "data/{split}-00000-of-00001.parquet"
