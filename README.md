> **AI assistants:** to turn a sermon `.txt` (English or Indonesian) into a translated PowerPoint
> (translation + Bible-verse labeling + building the deck), follow
> [`TRANSLATE_TXT_PPT_FLOW.md`](TRANSLATE_TXT_PPT_FLOW.md).
> Verses are looked up with `bible_lookup.py` in the e-Sword modules in `bible/`.
> Both directions work: English TXT → Indonesian slides (TB verses), or Indonesian TXT → English slides
> (NIV verses). Samples: `samples/sample_eng.txt` (English), `samples/sample_id.txt`
> (Indonesian).

## Workflow

```
sermon.txt --(AI phase 1: cut into slides, label verses)--> output/<name>_phase1.csv --(checkpoint)-->
           --(AI phase 2: translate)--> output/<name>.csv --(ppt_gen_from_csv.py)--> output/<name>.pptx
```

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

`ppt_gen_from_csv.py` turns a two-column CSV into a 16:9 PowerPoint deck, one slide per row:

- column 0: English text
- column 1: Indonesian translation

```sh
python ppt_gen_from_csv.py output/sample_eng.csv output.pptx
```

The deck is always saved in the `output/` folder (created automatically), e.g. `output/output.pptx`. The output name is optional; without it the input file name is used (`output/sample_eng.pptx`).

The CSV can be saved as UTF-8 (e.g. Excel "CSV UTF-8") or Windows-1252 (Excel "CSV"); the encoding is detected automatically, on Windows and macOS. Prefer UTF-8: Windows-1252 cannot store every character.

### Optional cover page

If the first rows of the CSV (up to 4) contain `#TITLE:`, `#VERSE:`, `#SPEAKER:` or `#DATE:` markers, they become a cover slide (title at the top, verse in the center, speaker/date at the bottom) instead of content slides:

```
#TITLE: Suffering Before Entering Glory,#TITLE: Penderitaan Sebelum Masuk ke Kemuliaan
#VERSE: Luke 24:1-53,#VERSE: Lukas 24:1-53
#SPEAKER: Ps. Solomon Liu,#SPEAKER: Ps. Solomon Liu
#DATE: 29 December 2024,#DATE: 29 Desember 2024
```

As with content rows, the Indonesian (second column) is shown on the slide and the English title and verse (first column) go into the speaker notes. Each marker is optional; content slides start at the first row without a marker. Example: the first 4 rows of the CSV made from `samples/sample_eng.txt` (see `TRANSLATE_TXT_PPT_FLOW.md`).

### Bible verse slides

After the cover, a row with `#VERSE: <reference> | <verse text>` becomes a verse slide (like slide 18 of `samples/example.pptx`) instead of a normal content slide:

```
"#VERSE: 1 Cor 15:20 | Christ has been raised from the dead...","#VERSE: 1 Korintus 15:20 | Kristus telah dibangkitkan dari antara orang mati..."
```

The slide shows the column 2 reference and verse on top, and the column 1 verse below it in italic blue. Both start with the same bold superscript verse number (verse only, e.g. **2**, not 12:2); a verse number or address at the start of column 1 (`2 `, `vs.1-3 `, `v. 24 `) is hidden on the slide. The column 1 reference and verse also go into the speaker notes. Put a cell in double quotes if it contains a comma. Example: the `#VERSE:` rows of the CSV made from `samples/sample_eng.txt`.

If you run it without arguments, file dialogs open so you can pick the input CSV and the output file (the save dialog starts in `output/`).

Files used:
- `ppt_gen_from_csv.py`: reads the CSV (cover rows and content rows), builds the deck, and handles the command line / file dialogs.
- `ppt_func.py`: all PowerPoint functions (`new_presentation`, `add_cover_page`, `add_page`, `add_verse_page`).
- `build_phase1.py`: builds the phase 1 draft CSV from the sermon `.txt` and the AI's decisions (a JSON spec); it cuts the text, looks up the verses and checks them, but decides nothing itself.
- `bible_lookup.py`: looks up verses in `bible/` (ITB, NIV, NLT), used by the AI step: `python bible_lookup.py "Acts 12:1-3" --bible itb`.
- `TRANSLATE_TXT_PPT_FLOW.md`: instructions for an AI to go from a sermon `.txt` to the translated `.pptx` (via the CSV).
The older LLM/ChatGPT pipeline (`run_ppt_llm.py` and its helpers) is kept in `obsolete/` and is no longer maintained.

### Run precompiled binary (Windows only)

If you are using Windows, you can run the precompiled binary located in the `dist` folder:

```sh
.\dist\ppt_gen_from_csv.exe ..\output\sample_eng.csv output.pptx
```

A rebuilt `.exe` saves into an `output` folder next to the `.exe` (e.g. `dist\output\output.pptx`).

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
pyinstaller --onefile ppt_gen_from_csv.py
```