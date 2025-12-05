# EEG Processing Pipeline

This project processes EEG `.EDF` files, detects high-activity epochs, generates images for those epochs, and writes all results into a consolidated Excel workbook.

---

## How to Run

1. Install dependencies:

   pip install -r requirements.txt

2. Place all EDF files in the "data/" folder.

3. Run the main pipeline:

   python eeg_pipeline.py

All results will be written to:

output/FCD EEG Processed Data.xlsx

---

## Project Structure

eeg_pipeline.py       - Main script
config.py             - Configuration (paths, thresholds, Excel/image settings)
mappings.py           - Mouse → channel mappings
batches.py            - List of EDF files to process and their measurement dates
process_images.py     - Creates per-epoch images and returns a DataFrame
data/                 - Place EDF files here
output/               - Excel output is written here

---

## Customization

Edit config.py to modify thresholds, sampling rates, directories, or Excel/image settings.
Edit mappings.py to change mouse/channel mappings.
Edit batches.py to add or remove EDF files or update their timestamps.

---

## Requirements

Install everything with:

pip install -r requirements.txt

---

## Output

Each detected epoch is written into Excel as:

* A row containing metadata (mouse ID, channel, start/end timestamps, duration, etc.)
* An embedded image (spectrogram or time-series plot)

---

## Notes

* The template file "epochs_TEMPLATE.xlsx" must exist in the project root.
* EDF filenames in batches.py must exactly match the files inside data/.