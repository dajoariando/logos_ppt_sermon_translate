"""
This script converts a two-column CSV file into a 16:9 PowerPoint presentation,
one slide per row (column 1: original text, shown in the speaker notes;
column 2: translation, shown on the slide).

The first rows (up to 4) may define a cover page with #TITLE:, #VERSE:,
#SPEAKER: and #DATE: markers (see read_cover). After the cover, a row of the
form "#VERSE: <reference> | <verse text>" becomes a Bible verse slide
(see read_slides).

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
    python ppt_gen_from_csv.py samples/input_sample_luke24_cover.csv sermon.pptx
    -> output/sermon.pptx
"""
import csv
import os
import sys
import tkinter as tk
from tkinter import filedialog

import pandas as pd

from ppt_func import new_presentation, add_page, add_cover_page, add_verse_page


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
#
# Verse slides (anywhere after the cover), reference and verse text split by "|":
#   #VERSE: 2 Cor. 5:21 | God made Him who knew no sin...,#VERSE: 2 Korintus 5:21 | Dia yang tidak mengenal dosa...
COVER_MARKERS = ("TITLE", "VERSE", "SPEAKER", "DATE")
VERSE_SEPARATOR = "|"
COVER_MAX_ROWS = 4


def detect_encoding(filename):
    """
    Returns the encoding of the CSV file: "utf-8-sig" if its bytes are valid
    UTF-8 (with or without the BOM that Excel's "CSV UTF-8" adds), otherwise
    "Windows-1252" (Excel's plain "CSV" on Windows). This only looks at the
    file's bytes, so it gives the same result on Windows and macOS.
    """
    with open(filename, "rb") as f:
        raw = f.read()
    try:
        raw.decode("utf-8")
        return "utf-8-sig"
    except UnicodeDecodeError:
        return "Windows-1252"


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
    #SPEAKER: or #DATE:. Reading stops at the first row without a marker, at a
    marker that was already used, at a #VERSE row with verse text ("|", which
    is a verse slide), or after 4 rows. The Indonesian cell (column 2) is shown on the slide; if only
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

    with open(filename, "r", encoding=detect_encoding(filename), newline="") as f:
        for row in csv.reader(f):
            if rows >= COVER_MAX_ROWS:
                break
            markers = [(col, _parse_marker(cell)) for col, cell in enumerate(row)]
            markers = [(col, m) for col, m in markers if m]
            if not markers:
                break
            keys = {key for _, (key, _) in markers}
            if keys & set(shown) or any(key == "VERSE" and VERSE_SEPARATOR in value
                                        for _, (key, value) in markers):
                break  # a repeated marker or a verse slide: the cover has ended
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


def _split_verse(value):
    """Split "<reference> | <verse text>" into (reference, verse text)."""
    reference, _, text = value.partition(VERSE_SEPARATOR)
    return reference.strip(), text.strip()


def read_slides(filename):
    """
    Reads the slides after the cover rows (see read_cover).

    Each row is one slide:
      - a normal row is a content slide: column 2 on the slide, column 1 in the notes.
      - a row with "#VERSE: <reference> | <verse text>" is a verse slide: column 2
        is shown on top, column 1 below it in italic blue and in the notes. If only
        one cell has the marker, that cell is shown and there is no second language.

    Args:
        filename (str): The path to the CSV file to be read.
    Returns:
        list of dict: one per slide, either
            {"type": "content", "text": ..., "notes": ...} or
            {"type": "verse", "reference": ..., "text": ...,
             "original_reference": ..., "original_text": ...}
    Raises:
        FileNotFoundError: If the specified file does not exist.
        pd.errors.EmptyDataError: If the CSV file is empty.
        pd.errors.ParserError: If the CSV file contains parsing errors.
    """
    cover = read_cover(filename)
    skip = cover["rows"] if cover else 0

    # header=None: the CSV has no header row, so the first row is content too.
    # usecols=[0, 1]: ignore any extra columns. dtype=str: keep numbers as text.
    df = pd.read_csv(filename, encoding=detect_encoding(filename), header=None,
                     skiprows=skip, usecols=[0, 1], dtype=str)

    slides = []
    for original, translated in df.itertuples(index=False, name=None):
        original = "" if pd.isna(original) else original
        translated = "" if pd.isna(translated) else translated
        if not original.strip() and not translated.strip():
            continue  # skip empty rows

        original_marker = _parse_marker(original)
        translated_marker = _parse_marker(translated)
        is_verse = [m for m in (original_marker, translated_marker) if m and m[0] == "VERSE"]

        if is_verse:
            orig_ref, orig_text = _split_verse(original_marker[1]) if original_marker else ("", "")
            ref, text = _split_verse(translated_marker[1]) if translated_marker else ("", "")
            if not translated_marker:  # only column 1 has the marker: show it
                ref, text, orig_ref, orig_text = orig_ref, orig_text, "", ""
            slides.append({"type": "verse", "reference": ref, "text": text,
                           "original_reference": orig_ref, "original_text": orig_text})
        else:
            slides.append({"type": "content", "text": translated, "notes": original})

    return slides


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

    # add the content and verse slides
    for slide in read_slides(input_csv):
        if slide["type"] == "verse":
            prs = add_verse_page(prs, slide["reference"], slide["text"],
                                 slide["original_reference"], slide["original_text"])
        else:
            prs = add_page(prs, slide["text"], slide["notes"])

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
