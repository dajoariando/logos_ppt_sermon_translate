"""
Build the phase 1 draft CSV (see TRANSLATE_TXT_PPT_FLOW.md) from a sermon TXT and a
decision file ("spec") written by the AI.

This script decides nothing. The AI reads the sermon and decides which paragraphs are Bible
readings, where each verse starts and which verses are partial (section 3 of the guide), and
writes those decisions into the spec. The script only does the mechanical work:
  - cuts the paragraphs at the start texts given in the spec (column 1 stays word for word),
  - looks up the official verse text (bible_lookup.py) and checks partial pieces are exact,
  - fills the cover rows, and writes output/<name>_phase1.csv in the CSV format of the guide.

Usage:
    python build_phase1.py <txt> --list                       # numbered paragraphs, to write the spec
    python build_phase1.py <txt> <spec.json> [--force]        # writes output/<name>_phase1.csv
    python build_phase1.py <txt> --show                       # prints the built draft, row by row
--force overwrites an existing draft (only for a draft you made yourself in this run).

Spec (JSON), paragraph numbers as printed by --list:
{
  "source": "en",                 # language of the TXT: "en" or "id"
  "bible": "itb",                 # column 2 verse text: "itb" (TB), "niv" or "nlt";
                                  #   default: itb for an English TXT, niv for an Indonesian TXT
  "cover": {"DATE": "22 Februari 2026"},   # optional column 2 overrides (e.g. translated month)
  "paragraphs": {                 # only paragraphs that contain a Bible reading
    "10-13": [                    # a range only when a verse runs over a paragraph break
      {"verse": "Acts 12:1", "start": "1 It was about"},
      {"verse": "Acts 12:2", "start": "2 He had James"},
      ...                         # (one segment per verse; 12:3-12:7 left out here)
    ],
    "62": [
      {"start": "The Bible says"},                       # no "verse": a content row
      {"verse": "Proverbs 3:5", "start": "5 Trust in"},
      {"verse": "Proverbs 3:6", "start": "6 in all your"}
    ],
    "70": [
      {"verse": "Acts 12:23", "start": "23. because",    # "part": exact piece of the official text
       "part": "ia ditampar malaikat Tuhan karena ia tidak memberi hormat kepada Allah"}
    ]
  }
}
(Paragraph numbers are those of samples/sample_eng.txt.)
Each paragraph listed in "paragraphs" is cut into segments; the first segment must start at the
paragraph's first character, and the starts must appear in order. Unlisted paragraphs become
content rows (column 2 empty).
"""
import argparse
import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bible_lookup import lookup, parse_reference, translate_reference  # noqa: E402

COVER_MARKERS = ("TITLE", "VERSE", "SPEAKER", "DATE")
TAGS = {"itb": "TB", "niv": "NIV", "nlt": "NLT"}
SOURCE_BIBLE = {"en": "niv", "id": "itb"}      # module whose book names column 1 uses
DEFAULT_BIBLE = {"en": "itb", "id": "niv"}     # column 2 verse text


def read_paragraphs(txt_path):
    """Paragraphs of the TXT: split at blank lines (lines with only spaces count as blank)."""
    with open(txt_path, encoding="utf-8-sig") as f:
        text = f.read().replace("\r\n", "\n")
    return [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]


def cover_marker(paragraph):
    """Return "TITLE"/"VERSE"/"SPEAKER"/"DATE" if the paragraph is a "#KEY: value" cover line."""
    match = re.match(r"^#(\w+)\s*:", paragraph)
    if match and match.group(1).upper() in COVER_MARKERS and "|" not in paragraph:
        return match.group(1).upper()
    return None


def parse_key(key, count):
    """ "13" -> [13], "9-12" -> [9, 10, 11, 12] (1-based paragraph numbers)."""
    match = re.fullmatch(r"\s*(\d+)\s*(?:-\s*(\d+))?\s*", key)
    if not match:
        raise ValueError(f"paragraph key {key!r}: use a number or a range like \"9-12\"")
    first, last = int(match.group(1)), int(match.group(2) or match.group(1))
    if not 1 <= first <= last <= count:
        raise ValueError(f"paragraph key {key!r}: out of range 1..{count}")
    return list(range(first, last + 1))


def verse_text(reference, bible):
    """Official text of exactly one verse."""
    verses = lookup(reference, bible)
    if len(verses) != 1:
        raise ValueError(f"{reference!r}: give exactly one verse per row (found {len(verses)})")
    return verses[0][2]


def build_rows(paragraphs, spec):
    source = spec.get("source")
    if source not in SOURCE_BIBLE:
        raise ValueError('spec "source" must be "en" or "id"')
    bible = spec.get("bible", DEFAULT_BIBLE[source])
    if bible not in TAGS:
        raise ValueError('spec "bible" must be "itb", "niv" or "nlt"')
    overrides = {k.upper(): v for k, v in spec.get("cover", {}).items()}

    # which paragraphs are cut by the spec
    groups = {}
    for key, segments in spec.get("paragraphs", {}).items():
        numbers = parse_key(key, len(paragraphs))
        groups[numbers[0]] = (numbers, segments)
    covered = [n for numbers, _ in groups.values() for n in numbers]
    if len(covered) != len(set(covered)):
        raise ValueError("a paragraph is used in two spec entries")

    rows, n = [], 1
    # cover rows: the first (up to 4) paragraphs that are #KEY: lines, each marker once
    used = set()
    while n <= min(4, len(paragraphs)) and cover_marker(paragraphs[n - 1]) and n not in covered:
        marker = cover_marker(paragraphs[n - 1])
        if marker in used:
            break
        used.add(marker)
        value = paragraphs[n - 1].split(":", 1)[1].strip()
        if marker in overrides:
            column2 = f"#{marker}: {overrides[marker]}"
        elif marker == "TITLE":
            column2 = "#TITLE:"                      # translated in phase 2
        elif marker == "VERSE":
            column2 = f"#VERSE: {translate_reference(value, bible)}"
        else:
            column2 = f"#{marker}: {value}"           # speaker, date: copied
        rows.append([paragraphs[n - 1], column2])
        n += 1

    while n <= len(paragraphs):
        if n not in groups:
            if n in covered:
                raise ValueError(f"paragraph {n} is inside a range that doesn't start there")
            rows.append([paragraphs[n - 1], ""])      # content row, translated in phase 2
            n += 1
            continue
        numbers, segments = groups[n]
        text = " ".join(paragraphs[i - 1] for i in numbers)
        label = "-".join(str(x) for x in (numbers[0], numbers[-1])) if len(numbers) > 1 else str(n)
        if not segments:
            raise ValueError(f"paragraph {label}: no segments")
        starts, position = [], 0
        for segment in segments:
            start = segment.get("start", "")
            found = text.find(start, position) if start else -1
            if found < 0:
                rest = re.sub(r"\s+", " ", text[position:])
                raise ValueError(
                    f"paragraph {label}: start text {start!r} not found (in order). Copy it exactly "
                    f"from the TXT (curly quotes, double spaces). Searched in:\n  "
                    f"{rest[:300]}{'…' if len(rest) > 300 else ''}")
            starts.append(found)
            position = found + 1
        if starts[0] != 0:
            raise ValueError(f"paragraph {label}: the first segment must start at the paragraph's "
                             f"beginning ({text[:40]!r}…)")
        for i, segment in enumerate(segments):
            piece = text[starts[i]: starts[i + 1] if i + 1 < len(segments) else len(text)].strip()
            if "verse" not in segment:
                rows.append([piece, ""])                       # content row
                continue
            reference = segment["verse"]
            try:
                parse_reference(reference)                     # validates it
                official = verse_text(reference, bible)
            except ValueError as error:
                raise ValueError(f"paragraph {label}: {error}")
            part = segment.get("part")
            if part is not None and part not in official:
                raise ValueError(f"paragraph {label}, {reference}: \"part\" is not an exact piece "
                                 f"of the official {TAGS[bible]} text:\n  {official}")
            column1_ref = translate_reference(reference, SOURCE_BIBLE[source])
            column2_ref = translate_reference(reference, bible)
            rows.append([f"#VERSE: {column1_ref} | {piece}",
                         f"#VERSE: {column2_ref} | {part if part is not None else official} ({TAGS[bible]})"])
        n = numbers[-1] + 1
    return rows


def check_golden_rule(paragraphs, rows):
    """Column 1 without the verse labels, joined, must be the TXT (ignoring spaces)."""
    squash = lambda s: re.sub(r"\s+", " ", s).strip()
    column1 = [re.sub(r"^#VERSE: [^|]*\| ", "", r[0]) if r[0].startswith("#VERSE:") and "|" in r[0]
               else r[0] for r in rows]
    return squash(" ".join(column1)) == squash(" ".join(paragraphs))


def main():
    parser = argparse.ArgumentParser(description="Build output/<name>_phase1.csv from a TXT and a spec.")
    parser.add_argument("txt", help="the sermon TXT")
    parser.add_argument("spec", nargs="?", help="the spec JSON (decisions made by reading the sermon)")
    parser.add_argument("--list", action="store_true", help="print the numbered paragraphs and exit")
    parser.add_argument("--show", action="store_true",
                        help="print the built draft output/<name>_phase1.csv row by row and exit")
    parser.add_argument("--force", action="store_true",
                        help="overwrite an existing draft (only one you made yourself in this run)")
    args = parser.parse_args()

    paragraphs = read_paragraphs(args.txt)
    if args.list:
        for number, paragraph in enumerate(paragraphs, 1):
            flat = re.sub(r"\s+", " ", paragraph)
            print(f"{number:3d}: {flat[:110]}{'…' if len(flat) > 110 else ''}")
        return
    name = os.path.splitext(os.path.basename(args.txt))[0]
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
    out_path = os.path.join(out_dir, f"{name}_phase1.csv")
    if args.show:
        if not os.path.exists(out_path):
            sys.exit(f"{out_path} doesn't exist yet: build it first")
        with open(out_path, encoding="utf-8-sig", newline="") as f:
            for number, (column1, column2) in enumerate(csv.reader(f), 1):
                kind = "VERSE  " if column1.startswith("#VERSE:") and "|" in column1 else \
                       "COVER  " if number <= 4 and column1.startswith("#") else "content"
                print(f"{number:3d} {kind} | {re.sub(chr(10), ' / ', column1)}")
                if column2:
                    print(f"            -> {column2}")
        return
    if not args.spec:
        parser.error("give a spec JSON, or --list / --show")

    with open(args.spec, encoding="utf-8") as f:
        spec = json.load(f)
    try:
        rows = build_rows(paragraphs, spec)
    except ValueError as error:
        sys.exit(f"spec error: {error}")
    if not check_golden_rule(paragraphs, rows):
        sys.exit("internal error: column 1 differs from the TXT")

    if os.path.exists(out_path) and not args.force:
        sys.exit(f"{out_path} exists. If you created it in this run, add --force; "
                 "otherwise ask the user first.")
    os.makedirs(out_dir, exist_ok=True)
    with open(out_path, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f, quoting=csv.QUOTE_ALL, lineterminator="\r\n").writerows(rows)
    verses = sum(1 for r in rows if "|" in r[0])
    print(f"Saved: {out_path} ({len(rows)} rows, {verses} verse rows). Now run the checkpoint (6.1).")


if __name__ == "__main__":
    main()
