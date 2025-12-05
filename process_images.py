from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import matplotlib.dates as mdates
import pandas as pd
from datetime import datetime, timedelta, timezone

OUT_DIR = Path("epoch_plots")
DEFAULT_START = datetime(2024, 5, 21, 7, 0, 14, tzinfo=timezone.utc)



def save_epoch_plot(sig, fs, runs, focus_ix, pad_sec=60.0, thr=None,
                    color="steelblue", meas_dt=None, img_base_path=""):
    """Save shaded EEG epoch plot with x-axis in 24-hour time and consistent dimensions."""
    st, sp = runs[focus_ix]
    dur = sp - st

    # Time window
    t0 = max(st - pad_sec, 0.0)
    t1 = min(sp + pad_sec, len(sig) / fs)
    s = int(t0 * fs)
    e = int(t1 * fs)
    y = sig[s:e]

    # Resolve base datetime
    if meas_dt is None:
        base_dt = DEFAULT_START
    elif isinstance(meas_dt, tuple):
        base_dt = meas_dt[0]
    else:
        base_dt = meas_dt
    if base_dt.tzinfo is None:
        base_dt = base_dt.replace(tzinfo=timezone.utc)

    # Create datetime vector
    t = [base_dt + timedelta(seconds=float(sec)) for sec in np.arange(t0, t1, 1/fs)]

    # Figure setup (fixed size, uniform layout)
    fig, ax = plt.subplots(figsize=(9, 2.2), dpi=180)
    fig.subplots_adjust(left=0.08, right=0.98, top=0.85, bottom=0.25)

    # Plot waveform
    ax.plot(t, y, lw=0.6, color=color)
    ax.axvspan(base_dt + timedelta(seconds=float(st)),
               base_dt + timedelta(seconds=float(sp)),
               color="tab:green", alpha=0.18, lw=0)
    ax.axvline(base_dt + timedelta(seconds=float(st)), color="tab:green", ls="--", lw=0.8)
    ax.axvline(base_dt + timedelta(seconds=float(sp)), color="tab:orange", ls="--", lw=0.8)

    # Format x-axis as 24-hour time
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))
    fig.autofmt_xdate(rotation=0, ha="center")

    # Labels and title (no subtitle)
    ax.set_xlabel("Time (HH:MM:SS)", fontsize=8)
    ax.set_ylabel("µV", fontsize=8)
    ax.tick_params(labelsize=7, length=2)
    ax.set_title(f"Epoch {focus_ix+1} (duration = {dur:.1f}s)", fontsize=10, pad=3)

    # Grid and style
    ax.grid(True)
    for spine in ax.spines.values():
        spine.set_alpha(0.3)

    # Save image (identical dimensions for all)

    img_path = OUT_DIR / f"{img_base_path}_{focus_ix+1:03d}.png"
    fig.savefig(img_path, facecolor="white", pad_inches=0.25)
    plt.close(fig)
    return img_path


def save_image_data(eeg, fs, mouse_id, ch, runs, meas_dt):
    base_fname = f"{mouse_id}_{ch}"
    
    rows = []
    for i, (st, sp) in enumerate(runs, 1):
        img = save_epoch_plot(
            eeg, fs, runs, i-1,
            pad_sec = 30.0, meas_dt=meas_dt,
            img_base_path = base_fname
        )
        if meas_dt is not None:
            base_dt = meas_dt[0] if isinstance(meas_dt, tuple) else meas_dt
            st_dt = base_dt + timedelta(seconds=float(st))
            date_str = st_dt.strftime("%m/%d/%Y")
            time_str = st_dt.strftime("%H:%M:%S")
        else:
            date_str = ""
            time_str = f"{st:.0f}s"
        rows.append({
            "Mouse": mouse_id,
            "Channel": ch,
            "Date": date_str,
            "Time": time_str,
            "ImagePath": str(img),
        })

    df = pd.DataFrame(rows)

    return df
