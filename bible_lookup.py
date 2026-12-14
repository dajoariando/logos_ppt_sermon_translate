"""
Look up Bible verses in the e-Sword modules in the bible/ folder:
    itb  Indonesian Terjemahan Baru  (bible/itb [Indonesian Terjemahan Baru].bbl)  - the default
    nlt  New Living Translation      (bible/nlt [New Living Translation].bbl)
    niv  New International Version   (bible/niv [New International Version].bbl)  - 1984 edition

Book names can be English or Indonesian, full or abbreviated
("Acts", "Kis", "Kisah Para Rasul", "1 Cor", "1Kor", "Prov", "Ams", ...).

Usage:
    python bible_lookup.py <reference> [--bible itb|nlt|niv]
Examples:
    python bible_lookup.py "Acts 12:1-3" --bible itb
    python bible_lookup.py "Kis 12:5"                  (default: itb)
    python bible_lookup.py "Proverbs 3:5-6" --bible nlt
    python bible_lookup.py "Acts 12:23" --bible niv
    python bible_lookup.py "Acts 12" --book-name        -> Kisah Para Rasul 12
    python bible_lookup.py "Kis 12:1-3" --bible niv --book-name   -> Acts 12:1-3
Output (one verse per line):
    Kisah Para Rasul 12:1 | Kira-kira pada waktu itu raja Herodes ...

Requires: pip install access-parser
"""
import argparse
import functools
import glob
import os
import re
import sys

BIBLE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bible")
BIBLE_FILES = {"itb": "itb*.bbl", "nlt": "nlt*.bbl", "niv": "niv*.bbl"}

# (English name, Indonesian name, extra abbreviations) for book IDs 1..66
BOOKS = [
    ("Genesis", "Kejadian", "gen ge kej"),
    ("Exodus", "Keluaran", "ex exo exod kel"),
    ("Leviticus", "Imamat", "lev im"),
    ("Numbers", "Bilangan", "num nu bil"),
    ("Deuteronomy", "Ulangan", "deut dt ul"),
    ("Joshua", "Yosua", "josh jos yos"),
    ("Judges", "Hakim-hakim", "judg jdg hak"),
    ("Ruth", "Rut", "ru"),
    ("1 Samuel", "1 Samuel", "1sam 1sa"),
    ("2 Samuel", "2 Samuel", "2sam 2sa"),
    ("1 Kings", "1 Raja-raja", "1kgs 1ki 1kin 1raj"),
    ("2 Kings", "2 Raja-raja", "2kgs 2ki 2kin 2raj"),
    ("1 Chronicles", "1 Tawarikh", "1chr 1chron 1ch 1taw"),
    ("2 Chronicles", "2 Tawarikh", "2chr 2chron 2ch 2taw"),
    ("Ezra", "Ezra", "ezr"),
    ("Nehemiah", "Nehemia", "neh"),
    ("Esther", "Ester", "esth est"),
    ("Job", "Ayub", "jb ayb"),
    ("Psalms", "Mazmur", "ps psa psalm pss mzm"),
    ("Proverbs", "Amsal", "prov pr prv ams"),
    ("Ecclesiastes", "Pengkhotbah", "eccl ecc qoh pkh"),
    ("Song of Songs", "Kidung Agung", "song sos songofsolomon kid"),
    ("Isaiah", "Yesaya", "isa is yes"),
    ("Jeremiah", "Yeremia", "jer yer"),
    ("Lamentations", "Ratapan", "lam rat"),
    ("Ezekiel", "Yehezkiel", "ezek eze yeh"),
    ("Daniel", "Daniel", "dan dn"),
    ("Hosea", "Hosea", "hos"),
    ("Joel", "Yoel", "jl yl"),
    ("Amos", "Amos", "am"),
    ("Obadiah", "Obaja", "obad ob"),
    ("Jonah", "Yunus", "jon yun"),
    ("Micah", "Mikha", "mic mi"),
    ("Nahum", "Nahum", "nah"),
    ("Habakkuk", "Habakuk", "hab"),
    ("Zephaniah", "Zefanya", "zeph zep zef"),
    ("Haggai", "Hagai", "hag"),
    ("Zechariah", "Zakharia", "zech zec za"),
    ("Malachi", "Maleakhi", "mal"),
    ("Matthew", "Matius", "matt mat mt"),
    ("Mark", "Markus", "mrk mk mar"),
    ("Luke", "Lukas", "luk lk"),
    ("John", "Yohanes", "jn jhn yoh"),
    ("Acts", "Kisah Para Rasul", "act ac kis kisah"),
    ("Romans", "Roma", "rom ro rm"),
    ("1 Corinthians", "1 Korintus", "1cor 1co 1kor"),
    ("2 Corinthians", "2 Korintus", "2cor 2co 2kor"),
    ("Galatians", "Galatia", "gal"),
    ("Ephesians", "Efesus", "eph ef"),
    ("Philippians", "Filipi", "phil php flp"),
    ("Colossians", "Kolose", "col kol"),
    ("1 Thessalonians", "1 Tesalonika", "1thess 1th 1tes"),
    ("2 Thessalonians", "2 Tesalonika", "2thess 2th 2tes"),
    ("1 Timothy", "1 Timotius", "1tim 1ti"),
    ("2 Timothy", "2 Timotius", "2tim 2ti"),
    ("Titus", "Titus", "tit"),
    ("Philemon", "Filemon", "philem phlm flm"),
    ("Hebrews", "Ibrani", "heb ibr"),
    ("James", "Yakobus", "jas jam yak"),
    ("1 Peter", "1 Petrus", "1pet 1pe 1pt 1ptr"),
    ("2 Peter", "2 Petrus", "2pet 2pe 2pt 2ptr"),
    ("1 John", "1 Yohanes", "1jn 1jo 1jhn 1yoh"),
    ("2 John", "2 Yohanes", "2jn 2jo 2jhn 2yoh"),
    ("3 John", "3 Yohanes", "3jn 3jo 3jhn 3yoh"),
    ("Jude", "Yudas", "jud yud"),
    ("Revelation", "Wahyu", "rev re why"),
]


def _norm(name):
    """Lower case, without spaces, dots and hyphens: "1 Cor." -> "1cor"."""
    return re.sub(r"[\s.\-]", "", name.lower())


_BOOK_KEYS = {}
for _book_id, (_en, _id, _abbr) in enumerate(BOOKS, start=1):
    for _key in [_en, _id] + _abbr.split():
        _BOOK_KEYS[_norm(_key)] = _book_id


def find_book(name):
    """Return the book ID (1..66) for an English/Indonesian name or abbreviation."""
    key = _norm(name)
    if key in _BOOK_KEYS:
        return _BOOK_KEYS[key]
    # unambiguous prefix of a full name, e.g. "Philipp" -> Philippians
    matches = {book_id for book_id, (en, idn, _) in enumerate(BOOKS, start=1)
               if _norm(en).startswith(key) or _norm(idn).startswith(key)}
    if len(matches) == 1:
        return matches.pop()
    raise ValueError(f"Unknown or ambiguous book name: {name!r}")


def parse_reference(reference):
    """
    Parse "<book> <ch>", "<book> <ch>:<v>", "<book> <ch>:<v>-<v>" or
    "<book> <ch>:<v>-<ch>:<v>" into (book_id, (ch, v), (ch, v)).
    A missing verse means the whole chapter (verse 0 .. 999).
    """
    match = re.match(r"^\s*(.+?)\.?\s+(\d+)(?::(\d+))?(?:\s*[-–]\s*(?:(\d+):)?(\d+))?\s*$", reference)
    if not match:
        raise ValueError(f"Cannot parse reference: {reference!r}")
    book, ch1, v1, ch2, v2 = match.groups()
    ch1 = int(ch1)
    if v1 is None:  # whole chapter(s): "Acts 12" or "Acts 12-13"
        return find_book(book), (ch1, 0), (int(v2) if v2 else ch1, 999)
    v1 = int(v1)
    end = (int(ch2) if ch2 else ch1, int(v2) if v2 else v1)
    return find_book(book), (ch1, v1), end


def clean_text(text):
    """Remove the e-Sword RTF codes (\\emdash, {\\cf6 ...}, {\\b ...}, \\i1 ...\\i0, \\cf0, ...)."""
    text = re.sub(r"\\emdash ?", "\u2014", text)
    text = re.sub(r"\\[a-z]+-?\d* ?", "", text)
    text = text.replace("{", "").replace("}", "")
    return re.sub(r"\s+", " ", text).strip()


@functools.lru_cache(maxsize=None)
def load_bible(bible="itb"):
    """Return {(book, chapter, verse): text} for the given module ("itb", "nlt" or "niv")."""
    try:
        from access_parser import AccessParser
    except ImportError:
        sys.exit("bible_lookup.py needs access-parser: pip install access-parser")
    files = glob.glob(os.path.join(BIBLE_DIR, BIBLE_FILES[bible]))
    if not files:
        sys.exit(f"No {bible} module found in {BIBLE_DIR}")
    table = AccessParser(files[0]).parse_table("Bible")
    return {(int(b), int(c), int(v)): clean_text(t)
            for b, c, v, t in zip(table["Book ID"], table["Chapter"],
                                  table["Verse"], table["Scripture"])}


def lookup(reference, bible="itb"):
    """Return [(chapter, verse, text), ...] for the reference, in order."""
    book, start, end = parse_reference(reference)
    verses = load_bible(bible)
    return [(c, v, verses[(b, c, v)]) for (b, c, v) in sorted(verses)
            if b == book and start <= (c, v) <= end]


def book_name(reference, bible="itb"):
    """Full book name in the module's language: "Kis 12:1" -> "Kisah Para Rasul"."""
    en, idn, _ = BOOKS[parse_reference(reference)[0] - 1]
    return idn if bible == "itb" else en


def translate_reference(reference, bible="itb"):
    """Same reference with the book name in the module's language:
    "Acts 12" -> "Kisah Para Rasul 12" (itb), "Kis 12:1-3" -> "Acts 12:1-3" (niv/nlt)."""
    parse_reference(reference)  # validates the reference
    match = re.match(r"^\s*(.+?)\.?\s+(\d.*?)\s*$", reference)
    return f"{book_name(reference, bible)} {match.group(2)}"


def main():
    parser = argparse.ArgumentParser(description="Look up Bible verses (ITB / NLT / NIV).")
    parser.add_argument("reference", help='e.g. "Acts 12:1-3", "Kis 12:5", "Amsal 3:5-6"')
    parser.add_argument("--bible", choices=sorted(BIBLE_FILES), default="itb",
                        help="itb (default), nlt or niv")
    parser.add_argument("--book-name", action="store_true",
                        help="only print the reference with the book name in this Bible's language "
                             '(e.g. "Acts 12" -> "Kisah Para Rasul 12"); no verse text')
    args = parser.parse_args()

    if args.book_name:
        try:
            print(translate_reference(args.reference, args.bible))
        except ValueError as error:
            sys.exit(str(error))
        return

    try:
        verses = lookup(args.reference, args.bible)
        name = book_name(args.reference, args.bible)
    except ValueError as error:
        sys.exit(str(error))
    if not verses:
        sys.exit(f"No verses found for {args.reference!r}")
    for chapter, verse, text in verses:
        print(f"{name} {chapter}:{verse} | {text}")


if __name__ == "__main__":
    main()
