# config.py
"""
Global configuration for EEG processing & Excel export.
"""

from pathlib import Path

# ----------------- DETECTOR / EPOCH CONFIG -----------------

# Percentile of |z-scores| used to set an adaptive threshold
PCTILE: float = 97.0

# Unused now, but kept for clarity. If you want fixed z-thresholding,
# you can use this instead of the percentile.
Z_THRESH: float = 1.0

# Fraction of each second that must exceed threshold to count as "active"
OCC_FRAC: float = 0.1

# Minimum duration (in seconds) for an epoch to be considered a valid run
MIN_DUR_S: int = 7

# Max allowed gap (in seconds) between runs before they are merged
GAP_TOL_S: int = 30

# Excel template used for writing per-epoch rows
TEMPLATE: str = "epochs_TEMPLATE.xlsx"

# Directory where per-epoch images are temporarily written
OUT_DIR: Path = Path("epoch_plots")


# ----------------- DATA / OUTPUT DIRECTORIES -----------------

# Where the EDFs are stored
DATA_DIR: Path = Path("data")

# Where consolidated Excel(s) should be written
OUTPUT_DIR: Path = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True, parents=True)

# Single consolidated workbook
SINGLE_XLSX: Path = OUTPUT_DIR / "FCD EEG Processed Data.xlsx"


# ----------------- EXCEL / IMAGE SETTINGS -----------------

# Column letter in Excel where images should be anchored
IMAGE_COL_LETTER: str = "E"

# Pixel dimensions for embedded images
IMAGE_W_PX: int = 1000
IMAGE_H_PX: int = 200

# Desired row height in pixels (converted to points when applied)
ROW_HEIGHT_PX: int = 200

# Base path for resolving image file paths stored in the DataFrame.
# Adjust this for your environment.
IMAGE_BASE_PATH: Path = Path("/Users/saifsiddiqui/src/mattis-lab/prototype_app/")
