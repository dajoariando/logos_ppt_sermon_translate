"""
This script converts a two-column CSV file into a 16:9 PowerPoint presentation,
one slide per row (column 1: original text, shown in the speaker notes;
column 2: translation, shown on the slide).

The first rows (up to 4) may define a cover page with #TITLE:, #VERSE:,
#SPEAKER: and #DATE: markers (see read_cover).

The PowerPoint file is always written to the "output" folder next to this
script (created if needed).

Usage:
    python ppt_gen_from_csv.py <input_csv> [<output_pptx>]
Arguments:
    <input_csv>     Path to the input CSV file.
    <output_pptx>   Optional output file name, saved inside the output folder.
                    Defaults to the input file name with .pptx.
If no arguments are given, file dialogs open to select both files
(the save dialog starts in the output folder).
Example:
    python ppt_gen_from_csv.py samples/input_sample_cover.csv sermon.pptx
    -> output/sermon.pptx
"""
import csv
import os
import sys
import tkinter as tk
from tkinter import filedialog

import pandas as pd

from ppt_func import new_presentation, add_page, add_cover_page


def _app_dir():
    """Folder of this script, or of the .exe when built with PyInstaller."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


OUTPUT_DIR = os.path.join(_app_dir(), "output")


def output_path(name):
    """Return the path for `name` inside OUTPUT_DIR (any folder part of `name` is ignored)."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    filename = os.path.basename(name)
    if not filename.lower().endswith(".pptx"):
        filename += ".pptx"
    return os.path.join(OUTPUT_DIR, filename)


# ---------------------------------------------------------------------------
# CSV reading
# ---------------------------------------------------------------------------

# Cover page markers, used in the first 4 rows of the CSV, for example:
#   #TITLE: Suffering Before Entering Glory,#TITLE: Penderitaan Sebelum Masuk ke Kemuliaan
#   #VERSE: Luke 24:1-53,#VERSE: Lukas 24:1-53
#   #SPEAKER: Ps. Solomon Liu,#SPEAKER: Ps. Solomon Liu
#   #DATE: 29 December 2024,#DATE: 29 Desember 2024
# As with content rows, column 1 is English (goes to the notes) and column 2 is
# Indonesian (shown on the slide).
COVER_MARKERS = ("TITLE", "VERSE", "SPEAKER", "DATE")
COVER_MAX_ROWS = 4
CSV_ENCODING = "Windows-1252"


def _parse_marker(cell):
    """Return (KEY, value) if the cell looks like "#KEY: value", else None."""
    text = cell.strip()
    if not text.startswith("#") or ":" not in text:
        return None
    key, value = text[1:].split(":", 1)
    key = key.strip().upper()
    if key not in COVER_MARKERS:
        return None
    return key, value.strip()


def read_cover(filename):
    """
    Reads the optional cover page from the first 4 CSV rows.

    A row belongs to the cover if one of its cells starts with #TITLE:, #VERSE:,
    #SPEAKER: or #DATE:. Reading stops at the first row without a marker, or
    after 4 rows. The Indonesian cell (column 2) is shown on the slide; if only
    one cell has the marker, that one is shown. The English title and verse
    (column 1) go to the speaker notes.

    Args:
        filename (str): The path to the CSV file to be read.
    Returns:
        dict or None: {"title", "verse", "speaker", "date", "notes", "rows"}
        where "rows" is the number of CSV rows used by the cover, or None if the
        CSV has no cover rows.
    """
    shown = {}    # value displayed on the slide, per marker
    english = {}  # English value (column 1) for title/verse, used in the notes
    rows = 0

    with open(filename, "r", encoding=CSV_ENCODING, newline="") as f:
        for row in csv.reader(f):
            if rows >= COVER_MAX_ROWS:
                break
            markers = [(col, _parse_marker(cell)) for col, cell in enumerate(row)]
            markers = [(col, m) for col, m in markers if m]
            if not markers:
                break
            rows += 1
            for col, (key, value) in markers:
                if col == 0:
                    english[key] = value
                    shown.setdefault(key, value)  # fallback if no Indonesian cell
                else:
                    shown[key] = value

    if rows == 0:
        return None

    notes_lines = []
    if english.get("TITLE"):
        notes_lines.append("Title: " + english["TITLE"])
    if english.get("VERSE"):
        notes_lines.append(english["VERSE"])

    return {"title": shown.get("TITLE", ""), "verse": shown.get("VERSE", ""),
            "speaker": shown.get("SPEAKER", ""), "date": shown.get("DATE", ""),
            "notes": "\n".join(notes_lines), "rows": rows}


def translate_csv(filename):
    """
    Reads a CSV file, processes its contents, and returns two lists: one for text and one for notes.
    Cover rows at the top (#TITLE/#VERSE/#SPEAKER/#DATE, see read_cover) are skipped;
    every other row is a content slide.
    Args:
        filename (str): The path to the CSV file to be read.
    Returns:
        tuple: A tuple containing two lists:
            - text_indo (list): Indonesian text (second column), shown on the slides.
            - text_eng (list): English text (first column), used as speaker notes.
    Raises:
        FileNotFoundError: If the specified file does not exist.
        pd.errors.EmptyDataError: If the CSV file is empty.
        pd.errors.ParserError: If the CSV file contains parsing errors.
    """
    cover = read_cover(filename)
    skip = cover["rows"] if cover else 0

    # header=None: the CSV has no header row, so the first row is content too.
    # usecols=[0, 1]: ignore any extra columns.
    df = pd.read_csv(filename, encoding=CSV_ENCODING, header=None,
                     skiprows=skip, usecols=[0, 1])

    # Assign columns to variables
    text_eng = df.iloc[:, 0]  # First column
    text_indo = df.iloc[:, 1]  # Second column

    # drop NaN values
    text_indo = text_indo.dropna()
    text_eng = text_eng.dropna()

    # Convert pandas Series to Python lists
    text_indo = text_indo.tolist()
    text_eng = text_eng.tolist()

    return text_indo, text_eng


# ---------------------------------------------------------------------------
# CSV -> PPTX
# ---------------------------------------------------------------------------

def create_ppt_csv(input_csv, output_pptx):
    """
    Builds a presentation from the CSV file and saves it.

    Args:
        input_csv (str): Path to the input CSV file.
        output_pptx (str): Path to the output PowerPoint file.
    """
    prs = new_presentation()

    # add the cover page if the CSV starts with #TITLE/#VERSE/#SPEAKER/#DATE rows
    cover = read_cover(input_csv)
    if cover:
        prs = add_cover_page(prs, cover["title"], cover["verse"],
                             cover["speaker"], cover["date"], cover["notes"])

    # get the text from the csv file
    text_indo, text_eng = translate_csv(input_csv)

    # add the text to the presentation
    for i in range(len(text_indo)):
        prs = add_page(prs, text_indo[i], text_eng[i])

    # save the file
    prs.save(output_pptx)


# ---------------------------------------------------------------------------
# Command line / file dialogs
# ---------------------------------------------------------------------------

def main():
    def get_file_path(prompt, filetypes):
        root = tk.Tk()
        root.withdraw()  # Hide the main tkinter window
        return filedialog.askopenfilename(title=prompt, filetypes=filetypes)

    def get_save_file_path(prompt, default_extension, filetypes, initial_dir, initial_file):
        root = tk.Tk()
        root.withdraw()  # Hide the main tkinter window
        return filedialog.asksaveasfilename(title=prompt, defaultextension=default_extension,
                                            filetypes=filetypes, initialdir=initial_dir,
                                            initialfile=initial_file)

    if len(sys.argv) in (2, 3):
        input_csv = sys.argv[1]
        if len(sys.argv) == 3:
            output_pptx = output_path(sys.argv[2])
        else:
            output_pptx = output_path(os.path.splitext(os.path.basename(input_csv))[0])
    else:
        print("Command-line arguments not provided. Opening file dialogs...")
        input_csv = get_file_path("Select the input CSV file", [("CSV files", "*.csv")])
        if not input_csv:
            print("No input file selected.")
            return
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        default_name = os.path.splitext(os.path.basename(input_csv))[0] + ".pptx"
        output_pptx = get_save_file_path("Select the output PowerPoint file", ".pptx",
                                         [("PowerPoint files", "*.pptx")],
                                         OUTPUT_DIR, default_name)
        if not output_pptx:
            print("No output file selected.")
            return

    create_ppt_csv(input_csv, output_pptx)
    print(f"Saved: {output_pptx}")


if __name__ == "__main__":
    main()
