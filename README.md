# Setup

### For Linux/MacOS
```sh
sudo apt install python3-venv
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### For Windows
```sh
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Verify installation
```sh
pip list
```

## Run scripts

`run_ppt_csv.py` turns a two-column CSV into a 16:9 PowerPoint deck, one slide per row:

- column 0: English text
- column 1: Indonesian translation

```sh
python run_ppt_csv.py samples/input_sample.csv output.pptx
```

### Optional cover page

If the first rows of the CSV (up to 4) contain `#TITLE:`, `#VERSE:`, `#SPEAKER:` or `#DATE:` markers, they become a cover slide (title at the top, verse in the center, speaker/date at the bottom) instead of content slides:

```
#TITLE: Suffering Before Entering Glory,#TITLE: Penderitaan Sebelum Masuk ke Kemuliaan
#VERSE: Luke 24:1-53,#VERSE: Lukas 24:1-53
#SPEAKER: Ps. Solomon Liu,#SPEAKER: Ps. Solomon Liu
#DATE: 29 December 2024,#DATE: 29 Desember 2024
```

As with content rows, the Indonesian (second column) is shown on the slide and the English title and verse (first column) go into the speaker notes. Each marker is optional; content slides start at the first row without a marker. Example: `samples/input_sample_cover.csv`.

If you run it without arguments, file dialogs open so you can pick the input CSV and the output file.

Files used: `run_ppt_csv.py` -> `create_ppt_csv.py` -> `add_page.py` (`add_page`, `add_cover_page`), `translate_csv.py`.
The older LLM/ChatGPT pipeline (`run_ppt_llm.py` and its helpers) is kept in `obsolete/` and is no longer maintained.

### Run precompiled binary (Windows only)

If you are using Windows, you can run the precompiled binary located in the `dist` folder:

```sh
.\dist\run_ppt_csv.exe ../samples/input_sample.csv ./output.pptx
```

## Clean up
To deactivate the virtual environment:

### For Linux/MacOS
```sh
deactivate
```

### For Windows
```sh
.venv\Scripts\deactivate
```

## Create standalone application (tested in Windows)
```sh
pyinstaller --onefile run_ppt_csv.py
```