"""How the Mars-Bench notebook marks a sample, draws its labels, and says if missing."""

from __future__ import annotations

from mars_bench.coarser.models import CoarserSource

SAMPLE_MARKER = 4.0
SOURCES = {
    CoarserSource.conequest: "ConeQuest images",
    CoarserSource.domars16k: "DoMars16k chips",
}
WITH_CONES = "with cones"
WITHOUT_CONES = "without cones"
RESOLVED = "#ffd400"
UNRESOLVED = "#ff4fd8"
CHIP_EDGE = "#ffd400"
OUTLINE_WIDTH = 1.2
STRETCH = (2, 98)
FIGURE_SIZE = (12.0, 6.4)
CHIP_FIGURE_SIZE = (6.4, 6.4)
TASKS = ("Segmentation", "Detection")
NOT_BUILT = "This sample is not on disk. Build or download the 48 m Mars-Bench first."
NOTHING_LISTED = "No sample of this source has been labelled."
