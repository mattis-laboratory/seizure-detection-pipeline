# eeg_pipeline.py
"""
End-to-end pipeline:

EDF file -> (filter + downsample + epoch detection) -> image generation
-> append rows + images into a consolidated Excel workbook.

Relies on:
- config.py      : global configs, paths
- mappings.py    : mouse/channel mappings for each batch
- batches.py     : list of EDFs and their measurement datetimes
- process_images : save_image_data(...) which returns a DataFrame
"""

import gc
import sys
import time
from fractions import Fraction
from pathlib import Path
import shutil
from typing import List, Tuple, Dict

import mne
import numpy as np
from scipy.signal import (
    iirnotch,
    butter,
    sosfiltfilt,
    sosfilt,
    resample_poly,
    lfilter,
)

from openpyxl import load_workbook
from openpyxl.drawing.image import Image
from openpyxl.utils import get_column_letter
from dotenv import load_dotenv

from process_images import save_image_data
from config import (
    PCTILE,
    Z_THRESH,
    OCC_FRAC,
    MIN_DUR_S,
    GAP_TOL_S,
    TEMPLATE,
    OUT_DIR,
    DATA_DIR,
    OUTPUT_DIR,
    SINGLE_XLSX,
    IMAGE_COL_LETTER,
    IMAGE_W_PX,
    IMAGE_H_PX,
    ROW_HEIGHT_PX,
    IMAGE_BASE_PATH,
)
from mappings import MAP_BATCH_ONE, MAP_BATCH_TWO
from batches import ITEMS, DATE_DICT

load_dotenv()


# ----------------------------------------------------------------------
# FILTERING / DOWNSAMPLING
# ----------------------------------------------------------------------

def filter_and_downsample(
    eeg: np.ndarray,
    fs: float,
    target_fs: float,
    band: Tuple[float, float] = (1.0, 70.0),
    notch: float = 60.0,
    bp_order: int = 4,
    zero_phase_bp: bool = True,
    dtype=np.float32,
) -> Tuple[np.ndarray, float]:
    """
    Filter and downsample raw EEG data.

    Steps:
    1) Downsample from fs → target_fs using polyphase resampling (anti-aliased).
    2) Apply 60 Hz notch at the downsampled fs (if feasible).
    3) Apply 1–70 Hz band-pass filter at the downsampled fs.

    Parameters
    ----------
    eeg : np.ndarray
        1D EEG signal.
    fs : float
        Original sampling frequency (Hz).
    target_fs : float
        Desired sampling frequency after downsampling (Hz).
    band : (float, float)
        Lower and upper cutoff for band-pass in Hz.
    notch : float
        Notch frequency (Hz) to remove line noise.
    bp_order : int
        Band-pass filter order.
    zero_phase_bp : bool
        If True, use zero-phase (sosfiltfilt), else one-pass (sosfilt).
    dtype : np.dtype
        Data type used during processing for memory efficiency.

    Returns
    -------
    x_filt : np.ndarray
        Filtered and downsampled EEG.
    fs_ds : float
        New sampling frequency.
    """
    print("1. Downsampling")
    x = np.asarray(eeg, dtype=dtype)

    if target_fs >= fs:
        # No downsampling required (or upsampling) – keep original fs
        fs_ds = float(fs)
        x_ds = x
    else:
        # Robust rational up/down for non-integer fs ratios
        r = Fraction(int(target_fs), int(fs)).limit_denominator(256)
        up, down = r.numerator, r.denominator
        fs_ds = fs * (up / down)
        x_ds = resample_poly(x, up, down)

    print("2. Notch Filter")
    nyq = 0.5 * fs_ds
    if 0 < notch < nyq:
        b, a = iirnotch(w0=notch, Q=30.0, fs=fs_ds)
        # One-pass notch (phase distortion limited to narrowband around 60 Hz)
        x_ds = lfilter(b, a, x_ds)

    print("3. Bandpass")
    low, high = band
    if not (0 < low < high < nyq):
        raise ValueError(
            f"Bad band {band} for fs_down={fs_ds:.3f} Hz (Nyquist={nyq:.3f})"
        )

    sos = butter(bp_order, [low / nyq, high / nyq], btype="band", output="sos")
    if zero_phase_bp:
        x_filt = sosfiltfilt(sos, x_ds)
    else:
        x_filt = sosfilt(sos, x_ds)

    print(f"Downsampled fs: {fs_ds:.3f} Hz")
    print(
        f"Amplitude range (post-filter): "
        f"{np.min(x_filt):.2f} to {np.max(x_filt):.2f} µV"
    )

    return x_filt, fs_ds


# ----------------------------------------------------------------------
# EPOCH DETECTION
# ----------------------------------------------------------------------

def find_runs(eeg: np.ndarray, fs: float) -> List[Tuple[int, int]]:
    """
    Detect candidate "epochs" of high activity in a univariate EEG signal.

    Algorithm:
    ----------
    1. Z-score the EEG and compute |z|.
    2. Compute an adaptive threshold as a percentile of |z| (PCTILE).
    3. Make a boolean mask of samples where |z| >= threshold.
    4. For each second, compute the fraction of time that mask is True.
    5. Mark seconds as "active" if this fraction >= OCC_FRAC.
    6. Convert active seconds into contiguous runs (>= MIN_DUR_S seconds).
    7. Merge runs separated by <= GAP_TOL_S seconds.

    Returns
    -------
    epochs : list of (start_second, stop_second)
        Start/stop indices in seconds (integer bins).
    """

    def _zscore(x: np.ndarray) -> np.ndarray:
        x = np.asarray(x, dtype=float)
        m = np.nanmean(x)
        s = np.nanstd(x) + 1e-9
        return (x - m) / s

    def _count_percent_exceeds(mask: np.ndarray, fs: float) -> np.ndarray:
        """
        For each second, compute (seconds above threshold within that second).
        """
        n_samples = len(mask)
        n_seconds = int(np.ceil(n_samples / fs))
        counts = np.zeros(n_seconds, dtype=float)

        for i in range(n_seconds):
            start = int(i * fs)
            end = int((i + 1) * fs)
            counts[i] = np.sum(mask[start:end]) / fs

        return counts

    # 1) Z-score and thresholding
    z = _zscore(eeg)
    thr = np.percentile(np.abs(z), PCTILE)  # Adaptive threshold
    mask = np.abs(z) >= thr

    # Free large arrays early
    del z
    gc.collect()

    # 2) Per-second occupancy fraction
    frac_exceeds = _count_percent_exceeds(mask, fs)
    is_active = frac_exceeds >= OCC_FRAC

    del frac_exceeds
    gc.collect()

    # 3) Convert active seconds -> contiguous runs
    print("\n---------------\nRunning Detector\n---------------\n")

    is_active = is_active.astype(bool)
    edges = np.diff(is_active.astype(int), prepend=0, append=0)
    starts = np.where(edges == 1)[0]
    stops = np.where(edges == -1)[0]

    # 4) Filter out runs that are shorter than MIN_DUR_S seconds
    keep = (stops - starts) >= int(MIN_DUR_S)
    starts, stops = starts[keep], stops[keep]

    # 5) Merge runs separated by <= GAP_TOL_S seconds
    if len(starts) > 1:
        merged_starts = [starts[0]]
        merged_stops = [stops[0]]

        for i in range(1, len(starts)):
            gap = starts[i] - merged_stops[-1]
            if gap <= GAP_TOL_S:
                merged_stops[-1] = stops[i]
            else:
                merged_starts.append(starts[i])
                merged_stops.append(stops[i])

        starts, stops = np.array(merged_starts), np.array(merged_stops)

    epochs = [(int(st), int(sp)) for st, sp in zip(starts, stops)]
    return epochs


# ----------------------------------------------------------------------
# EXCEL HELPERS
# ----------------------------------------------------------------------

def _ensure_workbook_exists(xlsx_path: Path, template: Path | None = None) -> None:
    """
    Ensure the consolidated workbook exists.

    - If xlsx_path already exists: do nothing.
    - Else if a template is provided and exists: copy template -> xlsx_path.
    - Else: error and exit.

    This avoids accidentally overwriting an existing Excel file.
    """
    if xlsx_path.exists():
        return

    if template and Path(template).exists():
        shutil.copy(template, xlsx_path)
    else:
        print("[ERROR] OUTPUT FILE DOES NOT EXIST AND NO TEMPLATE PROVIDED")
        sys.exit(1)


def _get_or_create_sheet(wb, sheet_name: str, header_row: list[str] | None = None):
    """
    Return a worksheet with name=sheet_name. If it doesn't exist, create it.
    If created and header_row is provided, write headers to row 1.
    """
    if sheet_name in wb.sheetnames:
        return wb[sheet_name]

    # Create a new sheet and seed headers (if provided)
    ws = wb.create_sheet(title=sheet_name)
    if header_row:
        for col_idx, header in enumerate(header_row, start=1):
            ws.cell(row=1, column=col_idx, value=header)
    return ws


def _next_append_row(ws, min_row: int = 2, sentinel_col: int = 1) -> int:
    """
    Find the next empty row >= min_row by scanning a "sentinel" column
    (default: column A). Used to append new rows without overwriting.

    Returns
    -------
    int
        Row index where new data should be written.
    """
    maxr = ws.max_row or 1
    r = max(min_row, 2)

    # Early-exit if only header exists
    if maxr < min_row:
        return min_row

    # Scan downward until we hit the first empty cell
    while ws.cell(row=r, column=sentinel_col).value not in (None, ""):
        r += 1
    return r


def write_to_excel(
    df,
    template: str = TEMPLATE,
    output: str = "",
    sheet: str = "Epochs",
    cur_excel_row: int = 2,
) -> int:
    """
    Append rows from a DataFrame to an Excel sheet, embedding images.

    Requirements:
    -------------
    - df must contain an 'ImagePath' column with relative paths to images.
    - The target workbook must already contain:
      - A sheet with the given `sheet` name, or
      - A template sheet (via TEMPLATE) to copy headers/styles from.

    Parameters
    ----------
    df : pandas.DataFrame
        DataFrame with columns matching Excel headers and an 'ImagePath'.
    template : str
        Path to a template XLSX to use if the output file doesn't exist.
    output : str
        Path to the consolidated XLSX file.
    sheet : str
        Worksheet name (per-mouse).
    cur_excel_row : int
        Starting row index for the first row to append.

    Returns
    -------
    int
        The next available row index after writing these rows.
    """
    from config import (  # avoid circular import at module level
        IMAGE_COL_LETTER,
        IMAGE_W_PX,
        IMAGE_H_PX,
        ROW_HEIGHT_PX,
        IMAGE_BASE_PATH,
    )

    if "ImagePath" not in df.columns:
        raise ValueError("df must include 'ImagePath'")

    # Non-image columns to write as scalar cell values
    cols = [c for c in df.columns if c != "ImagePath"]

    # Ensure workbook exists (creating from template if needed)
    _ensure_workbook_exists(Path(output), template=Path(template))

    wb = load_workbook(output)
    ws = wb[sheet]  # assume sheet already exists (created in process_one)

    # Map header names to column indices based on row 1
    headers = [cell.value for cell in ws[1]]
    col_ix = {h: i + 1 for i, h in enumerate(headers) if h}

    cur_excel_row = max(cur_excel_row, 2)
    template_row = cur_excel_row  # use first written row for style copying

    for idx in range(len(df)):
        rec = df.iloc[idx]

        # Write scalar columns
        for c in cols:
            if c not in col_ix:
                raise KeyError(f"Header '{c}' not found in sheet '{sheet}'")
            col_letter = get_column_letter(col_ix[c])
            ws[f"{col_letter}{cur_excel_row}"] = rec[c]

        # Insert image
        img_path = (IMAGE_BASE_PATH / rec["ImagePath"]).resolve()

        try:
            img = Image(str(img_path))
            img.width = IMAGE_W_PX
            img.height = IMAGE_H_PX
            ws.row_dimensions[cur_excel_row].height = ROW_HEIGHT_PX * 0.75
            img.anchor = f"{IMAGE_COL_LETTER}{cur_excel_row}"
            ws.add_image(img)
        except Exception as e:
            print(f"Error adding image: {e}")
            ws[f"{IMAGE_COL_LETTER}{cur_excel_row}"] = f"[Image error] {img_path}"

        # Copy row formatting to next row
        if idx < len(df) - 1:
            for col in range(1, ws.max_column + 1):
                source_cell = ws.cell(template_row, col)
                target_cell = ws.cell(cur_excel_row + 1, col)
                if source_cell.has_style:
                    from copy import copy as _copy

                    target_cell.font = _copy(source_cell.font)
                    target_cell.border = _copy(source_cell.border)
                    target_cell.fill = _copy(source_cell.fill)
                    target_cell.number_format = _copy(source_cell.number_format)
                    target_cell.protection = _copy(source_cell.protection)
                    target_cell.alignment = _copy(source_cell.alignment)

        cur_excel_row += 1

    wb.save(output)
    print(f"\nWrote {len(df)} entries\n")
    return cur_excel_row


# ----------------------------------------------------------------------
# EDF → EXCEL PIPELINE
# ----------------------------------------------------------------------

def process_one(edf_path: Path, out_xlsx_path: Path) -> None:
    """
    Process a single EDF file and append its detected epochs to the
    consolidated workbook (one sheet per mouse).

    Steps:
    ------
    1. Load EDF metadata and sampling rate.
    2. Determine which batch mapping to use (MAP_BATCH_ONE vs MAP_BATCH_TWO).
    3. For each mouse and each selected channel:
       - Load channel data.
       - Filter + downsample.
       - Detect epochs (find_runs).
       - Dump per-epoch image data (save_image_data).
       - Append results + images into the Excel sheet for that mouse.
    """
    if not edf_path.exists():
        print(f"[SKIP] EDF not found: {edf_path}")
        return

    # Ensure workbook exists; do NOT overwrite existing file
    _ensure_workbook_exists(out_xlsx_path, template=None)

    print(f"\n{'=' * 70}\n[START] {edf_path.name} → {out_xlsx_path.name}\n{'=' * 70}")

    # Load EDF lazily (no preload to keep memory down)
    raw = mne.io.read_raw_edf(
        edf_path,
        preload=False,
        infer_types=True,
        verbose="error",
    )
    fs_raw = raw.info["sfreq"]

    try:
        meas_dt = DATE_DICT[edf_path.name]
    except KeyError:
        print(f"[WARN] No meas_date for {edf_path.name}; using None")
        meas_dt = None

    print(f"\nsfreq={fs_raw} Hz | meas_date={meas_dt}\n")

    # Per-mouse row tracker (mouse_id -> next row index)
    cur_row_by_mouse: Dict[str, int] = {}

    # Load workbook to inspect / create per-mouse sheets
    wb = load_workbook(str(out_xlsx_path))

    # Use headers from first sheet as template, if any
    ref_headers = None
    if wb.sheetnames:
        ref_headers = [
            cell.value for cell in wb[wb.sheetnames[0]][1] if cell.value
        ]

    # Decide which mapping to use based on filename prefix
    # (you were using 'x' vs 'p' implicitly)
    if edf_path.name.startswith("xiaogang"):
        print("Processing Batch 1")
        mouse_mappings = MAP_BATCH_ONE
    else:
        print("Processing Batch 2")
        mouse_mappings = MAP_BATCH_TWO

    # Process per mouse → per channel
    for mouse_id, ch_picks in mouse_mappings.items():
        print(f"\n--- Mouse {mouse_id} ---")

        # Ensure sheet exists and has headers
        ws = _get_or_create_sheet(wb, mouse_id, header_row=ref_headers)

        # Compute next row where we should append
        cur_row_by_mouse[mouse_id] = _next_append_row(ws, min_row=2, sentinel_col=1)

        for ch in ch_picks:
            print(f"  Channel: {ch}")

            if ch not in raw.ch_names:
                print("   [warn] Channel not found in EDF; skipping.")
                continue

            # Extract channel data only (returns [n_channels, n_samples])
            data, times = raw.get_data(picks=[ch], return_times=True)
            data = data * 1e6  # convert from V to µV

            print(
                f"   len(samples)={len(data[0])} | "
                f"len(sec)~{len(data[0]) / fs_raw:.1f}"
            )

            eeg_down, fs_down = filter_and_downsample(
                eeg=data[0],
                fs=fs_raw,
                target_fs=512,
            )

            # Free raw arrays ASAP
            del data, times
            gc.collect()

            # Detect potential epochs
            runs = find_runs(eeg_down, fs_down)
            print(f"   Detected {len(runs)} epochs (>= {MIN_DUR_S}s)")

            for i, (st, sp) in enumerate(runs[:5], 1):
                print(f"     {i:02d}: {st:.2f}s → {sp:.2f}s  (len={sp - st:.1f}s)")

            OUT_DIR.mkdir(exist_ok=True, parents=True)

            if len(runs) > 0:
                # save_image_data must return a DataFrame with 'ImagePath'
                epoch_data = save_image_data(
                    eeg_down,
                    fs_down,
                    mouse_id,
                    ch,
                    runs,
                    meas_dt,
                )

                next_row = cur_row_by_mouse[mouse_id]
                new_row = write_to_excel(
                    epoch_data,
                    output=str(out_xlsx_path),
                    sheet=mouse_id,
                    cur_excel_row=next_row,
                )
                cur_row_by_mouse[mouse_id] = new_row

            # Clean up per-file image directory to keep disk usage low
            if OUT_DIR.exists():
                shutil.rmtree(OUT_DIR)

    # Persist any new sheets / changes
    wb.save(str(out_xlsx_path))


# ----------------------------------------------------------------------
# BATCH DRIVER
# ----------------------------------------------------------------------

def run_batch() -> None:
    """
    Run the pipeline over all EDF files listed in batches.ITEMS,
    appending results into a single consolidated workbook.
    """
    # Ensure consolidated workbook exists (will not overwrite existing)
    _ensure_workbook_exists(SINGLE_XLSX, template=None)

    start = time.perf_counter()

    for date_str, edf_name in ITEMS:
        t0 = time.perf_counter()
        print(f"\nProcessing date: {date_str}")
        edf_path = DATA_DIR / edf_name
        process_one(edf_path, SINGLE_XLSX)
        print(f"[DONE] {date_str}\n[TIME] {time.perf_counter() - t0:.1f}s")

    dur = time.perf_counter() - start
    print(f"[COMPLETED ALL] in {dur:.1f}s")


if __name__ == "__main__":
    mne.set_log_level("warning")
    run_batch()
