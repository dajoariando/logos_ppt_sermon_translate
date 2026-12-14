import csv
import pandas as pd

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
