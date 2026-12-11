"""Where the ConeQuest samples are written, and how its metadata is laid out."""

from __future__ import annotations

import re

from mars_bench.coarser.configs import COARSER_ROOT
from mars_bench.coarser.models import CoarserSource

CONEQUEST_ROOT = COARSER_ROOT / CoarserSource.conequest

METADATA_NAME = "metadata.csv"
REGION_COLUMN = "Region"
OUTLINES_COLUMN = "Latitude-Longitude Perimeter"
PATCH_COLUMN = "Patch Id"
PATCH_INDEX = re.compile(r"_(\d{5})")
PATCH_PIXELS = 512
PATCHES_PER_COLUMN = 47
SUBTILE_DEG = 2
CONEQUEST_SQUARE_DEG = 1.0
MOSAIC_PIXEL_DEG = SUBTILE_DEG / 23710
