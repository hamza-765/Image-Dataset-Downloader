# 🖼️ Image-Dataset-Downloader for Character Datasets

A complete pipeline to **search, download, curate, and export** images of any character.  
Built with PyQt6 for fast manual curation (hotkeys: Space/Delete) and exports to **Apache Parquet** for efficient training.

---

## ✨ Features

- 🔍 **Search & download** – Enter any character name, set a limit, and automatically download images from DuckDuckGo.
- 🧹 **Automated pre‑processing** –  
  - Perceptual hashing to detect and discard near‑duplicates.  
  - Optional zero‑shot auto‑tagging (CLIP – extendable).
- 🎛️ **PyQt6 curation GUI** –  
  - Thumbnail grid with lazy loading.  
  - Hotkeys: `Space` = keep, `Delete` = discard, arrow keys = navigate.  
  - Selection persists immediately to SQLite.
- 💾 **Export to Parquet** – Final curated dataset is saved as a single Parquet file (compressed, binary image columns).

---

## 📁 Project Structure

   
image_curator/
├── main.py                 # Entry point – dialog + orchestration
├── config.py               # Paths, hotkeys, defaults
├── scraper/                # Async search & download
├── processing/             # Deduplication, auto‑tagging
├── db/                     # SQLite database helpers
├── gui/                    # PyQt6 widgets & main window
├── export/                 # Parquet exporter
├── data/                   # Created at runtime – images, thumbnails, DB
└── requirements.txt
   

---

## 🚀 Quick Start

### 1. Clone or download the repository

  
git clone https://github.com/hamza-765/Image-Dataset-Downloader.git
cd Image-Dataset-Downloader
   

### 2. Install dependencies

  
pip install -r requirements.txt
   

### 3. Run the pipeline

  
python main.py
   

A dialog will ask for:
- **Character name** (e.g., `Mickey Mouse`)
- **Maximum number of images** to download (e.g., `100`)

After downloading, the curation GUI opens automatically.

---

## 🎮 How to Curate

| Action                | Keyboard Shortcut      |
|-----------------------|------------------------|
| Keep current image    | `Space`                |
| Discard current image | `Delete`               |
| Next image            | `Down arrow`           |
| Previous image        | `Up arrow`             |
| Select by click       | Click on a thumbnail   |

- Kept images are marked in the database; discarded ones are ignored in the final export.
- The grid updates immediately – no need to restart.

---

## 📦 Export to Parquet

After you finish curating, run the export script:

  
python export_parquet.py
   

This creates `curated_dataset.parquet` containing:
- `image_bytes` – raw image data (binary)
- `width`, `height` – original dimensions
- `auto_tags` – (optional) JSON with CLIP confidence scores
- `id` – unique identifier

You can change the output path inside `export/parquet_exporter.py`.

---

## ⚙️ Customisation

- **Change default download limit** – Edit `main.py` line:  
  `self.max_edit.setText("100")`
- **Enable real CLIP auto‑tagging** – Replace the mock in `processing/auto_tag.py` with a Hugging Face CLIP model (requires `transformers` and `torch`).
- **Add more hotkeys** – Modify `keyPressEvent` in `gui/main_window.py`.
- **Use another search engine** – Replace `scraper/search_scraper.py` (e.g., Google Custom Search API).

---

## 🧰 Requirements

- Python 3.8+
- Packages listed in `requirements.txt`

To install all at once:  
`pip install -r requirements.txt`

---

## 📄 License

This project is open‑source under the **MIT License**. See the `LICENSE` file for details.

---

## 🤝 Contributing

Issues and pull requests are welcome!  
For major changes, please open an issue first to discuss what you would like to improve.

---

## ❓ Troubleshooting

- **`ModuleNotFoundError`** – Make sure you installed all dependencies and are running the script from the project root.
- **No images found** – DuckDuckGo may temporarily block rapid requests. Reduce `max_images` or wait a few minutes.
- **GUI shows empty grid** – Check that images were downloaded (`data/raw/` has files) and that the database (`data/curation.db`) contains entries with `status=0`.
- **Asyncio error on Windows** – Add the following to the top of `main.py`:

   python
import asyncio
import sys
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
   

---

## 🙌 Acknowledgements

- [DuckDuckGo Search](https://pypi.org/project/duckduckgo-search/) – free image search
- [PyQt6](https://www.riverbankcomputing.com/software/pyqt/) – GUI framework
- [Apache Parquet](https://parquet.apache.org/) – efficient columnar storage
   
XXXXXXXX
 
