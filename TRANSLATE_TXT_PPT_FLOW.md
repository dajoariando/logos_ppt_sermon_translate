# AI instructions: sermon TXT → translated PowerPoint

You are an AI assistant. Your job is to turn a sermon text file (`.txt`, English **or** Indonesian) into a
translated PowerPoint deck, in one go:

```
sermon.txt --(Phase 1: source rows)--> output/<name>_phase1.csv --(checkpoint)-->
           --(Phase 2: translation)--> output/<name>.csv --(build)--> output/<name>.pptx --> report
```

- **Phase 1 — source rows (column 1 + verse texts).** Cut the sermon into rows (slides), label the Bible
  verses and fill their column 2 with the official Bible text from `bible_lookup.py`. Nothing is
  translated yet. Save the draft and **check it (checkpoint)**: column 1 is then **frozen**.
- **Phase 2 — translation (column 2).** Translate the content rows and the cover title, with the whole
  sermon in mind. Save `output/<name>.csv` and run the final check.
- **Build** the deck with one command (section 7) and **report** to the user (section 8).

Why two phases: if a cut or a verse label is wrong, you find out before translating, so no translation is
wasted or attached to the wrong row.

Names used below:
- `<txt>` = the path of the sermon TXT the user gave you (it can be anywhere, not only in `samples/`).
- `<name>` = that file's name without `.txt` (`D:/sermons/2026-12-20.txt` → `2026-12-20`).
- **Don't overwrite** an `output/<name>_phase1.csv`, `<name>.csv` or `<name>.pptx` that **existed before you
  started** (it may be the user's edited version): ask the user first, or use another name and tell them.
  Files **you** created in this run you may overwrite as often as needed (e.g. when you fix the draft and
  re-run the checkpoint, or go back from phase 2 to phase 1).

Worked example: `samples/input_sample_cover.txt` → `output/input_sample_cover.csv` →
`output/input_sample_cover.pptx`. (There is no reference answer in `samples/`: the CSV is always made by
you, following this file.)

## 0. Setup (once)

Run everything from the project folder (the one with `ppt_gen_from_csv.py`). Use a virtual environment
with the requirements (`python-pptx`, `pandas`, `access-parser`). `requirements.txt` also installs
`pyinstaller`; it is only for building the Windows `.exe` and is not used here, but it does no harm:

```sh
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

`bible_lookup.py` also needs the Bible files in `bible/` (not in git): `itb …bbl` (Indonesian Terjemahan
Baru), `niv …bbl` (New International Version, 1984) and `nlt …bbl` (New Living Translation). If one you need
is missing, stop and tell the user.

---

## 1. The CSV format (strict)

- Exactly **2 columns** per row, no header row.
- **Column 1 = source language**: the TXT text, **unchanged** (it goes into the speaker notes, and on verse
  slides also below the verse). See "The golden rule" below.
- **Column 2 = translation** into the other language (it is shown on the slide).
  - English TXT → column 2 is Indonesian. Indonesian TXT → column 2 is English.
- **One row = one slide.**
- Save as **UTF-8 with BOM** (`utf-8-sig`), every field quoted, `\r\n` line endings. Write it with Python's
  `csv` module (see section 5); don't hand-write CSV, because quotes, commas and newlines inside a cell
  break it.
- Save it to `output/<name>.csv`.

There are 3 kinds of rows:

| Row kind | Column 1 (phase 1) | Column 2 |
|---|---|---|
| Cover (first 1–4 rows only) | `#TITLE: <title>` / `#VERSE: <ref>` / `#SPEAKER: <name>` / `#DATE: <date>` | same marker; `#VERSE`/`#SPEAKER`/`#DATE` in phase 1, the translated `#TITLE` in phase 2 |
| Verse slide | `#VERSE: <full reference> \| <verse text as quoted in the TXT>` | phase 1: `#VERSE: <full reference> \| <official Bible text> (TB)` (or `(NIV)`, see 3.2) |
| Content slide | paragraph, verbatim | phase 2: translated paragraph |

A content cell must never start with `#TITLE:`, `#VERSE:`, `#SPEAKER:` or `#DATE:`.

### The golden rule: never change the TXT text

Column 1 must contain the TXT **exactly as written**: every word, typo, punctuation mark, verse number
(`1`, `vs.1-3`, `v. 24`, `23.`) and quote character, **in the original order**. Don't correct, shorten,
reorder, or move anything — not even for verses. The only things you may do:

- **cut** the text into rows: at blank lines, and inside a Bible reading at verse boundaries
  (and around the preacher's words inside a verse, section 3.2);
- **join** a verse that the TXT splits over two paragraphs into one row (the paragraph break becomes a
  single space);
- **strip** spaces at the start and end of a cell;
- **add** the `#VERSE: <reference> | ` label in front of a verse row (a label, not content).

So if you remove the labels and join column 1 top to bottom, you get the TXT back (apart from spaces and
line breaks). The checkpoint (section 6.1) checks this.

## 2. Steps

### Phase 1 — source rows (column 1 + verse texts)

1. **Read the whole TXT first.** Find the source language, the main passage, and which Bible version the
   preacher quotes (compare a quoted verse with `--bible niv`, `nlt` or `itb`; English sermons often quote
   the NIV).
2. **Cover rows.** If the TXT starts with `#TITLE:`, `#VERSE:`, `#SPEAKER:`, `#DATE:` lines, make one row
   for each, in that order (`#TITLE`, `#VERSE`, `#SPEAKER`, `#DATE`). Fill column 2 now, except the title:
   - `#VERSE`: the reference with the official book name of the other language:
     `python bible_lookup.py "<ref>" --book-name` prints it in Indonesian (`Acts 12` →
     `Kisah Para Rasul 12`), `--bible niv --book-name` in English (`Kis 12` → `Acts 12`).
   - `#SPEAKER`, `#DATE`: copy them as they are (translate a date's month name, e.g. `December` →
     `Desember`). **Never invent** a speaker, date or title; copy placeholders like `<speaker name>` and
     tell the user.
   - `#TITLE`: leave column 2 as `#TITLE:` (empty value); it is translated in phase 2.
3. **Split into slides.** A blank line in the TXT = a new slide. A line with only spaces or tabs also counts
   as blank (split with `re.split(r"\n\s*\n", text)`, not `text.split("\n\n")`). Lines separated by a single
   newline stay in the same cell (they become separate lines on the slide). Keep column 1 **unchanged** (the
   golden rule in section 1; typos too — it is the speaker's own script).
4. **Label the Bible verses** (section 3): cut the readings into verse rows and fill their column 2 with
   the official text.
5. **Save the draft** `output/<name>_phase1.csv` (section 5). Content rows have an **empty** column 2.
6. **Checkpoint** (section 6.1). Fix every failure and re-run it until it passes. From now on **column 1 is
   frozen**: no more cutting, joining, adding, removing or reordering rows.

### Phase 2 — translation (column 2)

7. **Translate** the content rows and the cover title (section 4). Change **only** the empty column 2 cells;
   don't touch column 1 or the verse texts. Easiest: load the draft, put each translation into its row by
   row number, and assert that exactly the empty cells were filled. If you notice a cutting or verse-labeling mistake, go back to
   phase 1, fix the draft, re-run the checkpoint, then continue.
8. **Save** `output/<name>.csv` (section 5) and run the **final check** (section 6.2).

### Then

9. **Build the PowerPoint** (section 7).
10. **Report to the user** (section 8).

## 3. Labeling Bible verses (phase 1)

### 3.1 Decide: is the verse actually read?

**A reference is not a verse.** `Acts 12`, `(Mt. 2)` or `Proverbs 3:5-6` only tells you *which* verse
might be involved. Make a verse row only when the TXT **contains the words of that verse**. The address
and the words don't always come together:

- an address **without** the words (the preacher only cites it) → content row, no `#VERSE`;
- the words **with only part of an address** (`vs.1-3`, `v. 24`, `23.`) or **no address at all** (a
  paragraph that just continues the reading, e.g. `7 Suddenly an angel of the Lord appeared…`) → verse rows.

For every candidate, do this test:

1. **Find the candidate verse.** Use the address in the text. If there is no book or chapter, take it from
   context: the sermon's main passage, the passage being read, or the previous reference
   (`Vs. 4-5` in an Acts 12 sermon = Acts 12:4-5).
2. **Look it up** in the TXT's language: for an English TXT `python bible_lookup.py "<ref>" --bible niv`
   (and `--bible nlt` if the NIV doesn't match); for an Indonesian TXT `--bible itb`.
3. **Compare** the official text with the TXT, sentence by sentence.
   - **Same content, phrase by phrase** → it is a reading: make verse rows. If the preacher reads from a
     version we have (often NIV, or TB for Indonesian), the words match almost exactly. Note: our NIV is
     the **1984** edition; many preachers read the **2011** NIV, which differs in small ways (2011
     `the word of God continued to spread and flourish` vs 1984 `continued to increase and spread`;
     `met with approval` vs `pleased`). Such differences are still a reading. If they read from
     another version (NKJV, ESV, …), the words differ while the meaning, order and length match: NIV
     `Trust in the Lord with all your heart and lean not on your own understanding` = NLT
     `Trust in the LORD with all your heart; do not depend on your own understanding`.
   - **Only the address, or the preacher's own explanation, summary or paraphrase** → content row.
   - **Partly read** → verse row with only the read part (see 3.2); the rest stays content.
4. **Unsure?** Keep it as a content row and list it for the user (section 8). A missed verse slide is
   easier to fix than a fake one.

Special cases:
- **Read again = verse rows again.** If the preacher reads the same verse twice (e.g. reads Acts 12:1-7,
  then later re-reads `vs.1-3` while explaining), make verse rows **each time**: every reading is a slide.
- **Short phrases from the passage inside the preacher's sentence** (`“four squads of four soldiers” - 16
  Roman soldiers…`, `“a sword was taken out”, he was beheaded`) are **never** verse rows. They stay in
  their content row (section 4.2 says how to translate them).
- **Another version quoted as a comment** (`(NKJV) says And He shall direct your paths.`) is a content
  row: the preacher is comparing wordings, not reading the passage.

Examples from `samples/input_sample_cover.txt` (sermon on Acts 12):

| TXT | Verse words present? | Result |
|---|---|---|
| `let’s look at today’s passage together:  Acts 12.  We are going to look at the entire chapter…` | no, address only | content row |
| `Herod the Great: Killed baby boys (Mt. 2). … Herod Agrippa: Killed James, imprisoned Peter (Acts 12)` | no, citations only | content row |
| `The Bible says, in Proverbs 3:5-6. 5 Trust in the Lord with all your heart…` | yes, matches Prov 3:5-6 | content row `The Bible says, in Proverbs 3:5-6.` + verse rows Proverbs 3:5, 3:6 |
| `vs.1-3 It was about this time that King Herod arrested some…` | yes, no book name | verse rows Acts 12:1-3 (book from context); `vs.1-3` stays at the start of the 12:1 row |
| `7 Suddenly an angel of the Lord appeared and a light shone in the cell…` | yes, no address except `7` | verse row Acts 12:7 |
| `23. because Herod did not give praise to God, an angel of the Lord struck him down,` | yes, part of the verse | verse row Acts 12:23 with only that part |
| `Who struck him down?  God did. Do you see what God’s doing?` | no, the preacher's own words | content row |
| `Do you see how careful King Herod was? … “four squads of four soldiers” - 16 Roman soldiers…` | only a short phrase inside the preacher's sentence | content row |
| `(NKJV) says And He shall direct your paths. That’s what we need!…` | another version, quoted as a comment | content row |
| `St. Augustine said, "A God whom I can fully understand…"` | no, not Scripture | content row |

### 3.2 Writing verse rows

Rules for verse rows:
- **One verse per row** (`Acts 12:4`, then `Acts 12:5`). Long passages don't fit on one 40 pt slide.
- **Full book names in each language**, e.g. column 1 `Acts 12:4`, column 2 `Kisah Para Rasul 12:4`;
  `Proverbs 3:5` / `Amsal 3:5`. Work out the chapter from context (`Vs. 4-5` in an Acts 12 sermon is
  Acts 12:4-5).
- **Column 1 verse text = the TXT text, unchanged** (golden rule), **including** the verse numbers and
  addresses in front of it: `1 It was about this time…`, `vs.1-3 It was about this time…`,
  `v. 24 But the word of God…`, `23. because Herod…`. Cut a reading at the verse numbers, so each row
  starts where the TXT starts that verse. If a verse is split over two paragraphs in the TXT, join it into
  one row.
- **Column 2 verse text = the official Bible text**, never your own translation:
  - Indonesian: `python bible_lookup.py "<ref>" --bible itb` (Terjemahan Baru), then append ` (TB)`.
  - English: `python bible_lookup.py "<ref>" --bible niv`, then append ` (NIV)`. Use the NLT
    (`--bible nlt`, append ` (NLT)`) only if the user asks for it. (Both licences ask for the initials
    after every quotation in church media.)
- **Only part of a verse read?** Use only the matching part of the official text:
  - Take the **smallest continuous piece** of the official verse that contains everything the preacher
    read. Copy it exactly: **cut, never reword**.
  - **Drop words at the edges that match words the preacher skipped**, e.g. TB's `Dan seketika itu juga`
    (= "Immediately") when the preacher skipped "Immediately".
  - **Follow the preacher's sentence boundaries.** If the preacher stops at the end of a sentence (e.g.
    reads the first of two sentences), end the piece at the end of the matching official sentence.
  - **Drop leftover punctuation at a cut** (`;`, `,`, `:`). Keep `.`, `?`, `!` and closing quotes when the
    piece ends where the official sentence ends.
  - **Whole verse instead:** if the preacher skipped only a few words (less than about a quarter of the
    verse) or the wording doesn't line up with the official order, use the whole verse. Example: in the
    `vs.1-3` re-reading the preacher reads only the first sentence of Acts 12:3 (`When he saw … seize
    Peter also.`, skipping `This happened during the Festival of Unleavened Bread.`, about a third of the
    verse) → use only TB's first sentence: `Ketika ia melihat, bahwa hal itu menyenangkan hati orang
    Yahudi, ia melanjutkan perbuatannya itu dan menyuruh menahan Petrus. (TB)`.
  - Example, Acts 12:23. The TXT reads `23. because Herod did not give praise to God, an angel of the Lord
    struck him down,` (no "Immediately", no "and he was eaten by worms and died"). TB:
    `Dan seketika itu juga ia ditampar malaikat Tuhan karena ia tidak memberi hormat kepada Allah; ia mati
    dimakan cacing-cacing.` → column 2:
    `ia ditampar malaikat Tuhan karena ia tidak memberi hormat kepada Allah (TB)`.
- **Text around the quote becomes content rows, in the same place.** Never move text.
  - A lead-in sentence before the quote: `The Bible says, in Proverbs 3:5-6.` → its own content row before
    the verses. (A bare address directly in front of the verse, like `vs.1-3` or `v. 24`, is not a
    sentence: it stays at the start of the verse row.)
  - Commentary after the quote in the same paragraph: its own content row after the verse.
  - The preacher's own words **inside** a verse: cut the verse in two around them, keeping the order:
    verse row (part 1) → content row (the preacher's words) → verse row (part 2). Both verse rows have the
    same reference, each with the matching part of the official text. Example, Acts 12:15:

    | Column 1 (unchanged TXT, in order) | Column 2 |
    |---|---|
    | `#VERSE: Acts 12:15 \| 15 “You’re out of your mind,” they told her.` | `#VERSE: Kisah Para Rasul 12:15 \| Kata mereka kepada perempuan itu: "Engkau mengigau." (TB)` |
    | `“Are you crazy?  He’s in prison, get back here so we can pray for Him to be released.”` | translation |
    | `#VERSE: Acts 12:15 \| When she kept insisting that it was so, they said, “It must be his angel.”` | `#VERSE: Kisah Para Rasul 12:15 \| Akan tetapi ia tetap mengatakan, bahwa benar-benar demikian. Kata mereka: "Itu malaikatnya." (TB)` |

On the slide, both texts (the black verse and the blue verse below it) start with the same superscript
**verse number only** (e.g. **2**, not 12:2), taken from the reference. The verse number or address the
preacher wrote at the start of column 1 (`2 `, `vs.1-3 `, `v. 24 `, `23. `) is hidden on the slide; it stays
in the CSV (golden rule) and in the speaker notes. So keep it in column 1 as usual — don't remove it.

Example (English TXT):

```
"#VERSE: Acts 12:2 | 2 He had James, the brother of John, put to death with the sword.","#VERSE: Kisah Para Rasul 12:2 | Ia menyuruh membunuh Yakobus, saudara Yohanes, dengan pedang. (TB)"
"#VERSE: Acts 12:5 | So Peter was kept in prison, but the church was earnestly praying to God for him.","#VERSE: Kisah Para Rasul 12:5 | Demikianlah Petrus ditahan di dalam penjara. Tetapi jemaat dengan tekun mendoakannya kepada Allah. (TB)"
```

### 3.3 bible_lookup.py

```sh
python bible_lookup.py "Acts 12:1-7"                # itb (the default)
python bible_lookup.py "Acts 12:23"  --bible niv
python bible_lookup.py "Ams 3:5-6"   --bible nlt
python bible_lookup.py "Acts 12" --book-name          # -> Kisah Para Rasul 12 (no verse text)
python bible_lookup.py "Kis 12:1-3" --bible niv --book-name   # -> Acts 12:1-3
```

It is installed by section 0 (it needs `access-parser`). It reads the e-Sword modules in `bible/`:
`--bible itb` (default), `niv` or `nlt`. Book names can be English or Indonesian, full or abbreviated
(`Acts`, `Kis`, `1 Cor`, `1Kor`, `Prov`, `Ams`, …); the output uses the module's language. One verse per
line: `Kisah Para Rasul 12:1 | Kira-kira pada waktu itu raja Herodes …`.

## 4. Translating content rows (phase 2)

### 4.1 One row at a time, with the whole sermon in mind

- **Start from the checked phase 1 draft.** The rows are fixed: translate into the empty column 2 cells
  only (the content rows and the cover title).
- **Unit = one row.** Translate each row's column 1 as a whole into its own column 2. Never move text
  between rows: each slide's translation says exactly what that slide's column 1 says.
- **Keep the sentence order.** Translate sentence by sentence in the original order; don't merge, split
  across rows, reorder or summarise sentences.
- **But always translate with the whole sermon as context.** Reread the entire TXT (or the whole draft)
  before translating and keep it in mind for every row:
  - **Continuations:** a row can start mid-thought (`and when they were, …`, `tetapi …`) or end
    mid-sentence (`…buying sleep medications,` followed by `But we see here…`). Translate it so it joins
    naturally to the slides before and after.
  - **References inside the sermon:** `he`, `they`, `that`, `part 2`, `the other family`, `this group of
    people` — work out who or what they mean from the earlier rows, and translate accordingly.
  - **Running themes and key phrases:** translate them the **same way every time** (e.g. the title phrase
    `Faith in Real Life` = `Iman dalam Kehidupan Nyata` on every slide; the points `#1.`, `#2.`, `#3.`
    worded consistently; the same term for `in control`, `trust`, `faith`).
  - **Tone and voice:** the same register, pronouns (`Anda` / `kita`) and names throughout.
- **Practical tip:** translate all content rows in one pass over the whole sermon (not each row in
  isolation), then reread column 2 top to bottom as one text and fix anything inconsistent before saving.

### 4.2 Style

- Translate the **meaning** faithfully and naturally, for a church audience listening to a sermon. Keep the
  speaker's tone, questions, emphasis, lists and numbering (`#1.`, `(a)`–`(e)`).
- **Indonesian:** address the congregation as `Anda`, use `kita` for "we" (inclusive). Use the Terjemahan
  Baru (TB) forms of biblical names and terms: Petrus, Yakobus, Yohanes, Herodes, Maria, Markus, Rode,
  Saulus, Lukas, Getsemani, Kisah Para Rasul, hari raya Roti Tidak Beragi, Paskah, jemaat.
- **English:** use the standard English forms of the same names.
- Translate idioms by meaning, not word for word (`when push comes to shove` → `saat keadaan benar-benar
  mendesak`). If an idiom has no equivalent (`when the rubber meets the road`), say what it **means** in
  plain words (`saat teori diuji oleh kenyataan`). That is translating, not adding; but don't add an
  explanation of the idiom on top.
- When a content row quotes a phrase from the passage (`“four squads of four soldiers”`), use the TB/NIV
  wording for it (`“empat regu, masing-masing terdiri dari empat prajurit”`).
- Quoted English book references inside content rows: use the TB abbreviation (`(Mt. 2)` → `(Mat. 2)`,
  `(Acts 12)` → `(Kis. 12)`).
- Don't add, drop or explain anything. Fix the speaker's typos only in the translation, never in column 1.

## 5. Write the CSV files (Python)

Both files use the same format (section 1). Write them with the `csv` module:

```python
import csv

def write_csv(path, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f, quoting=csv.QUOTE_ALL, lineterminator="\r\n").writerows(rows)

# Phase 1 draft: column 2 filled for cover #VERSE/#SPEAKER/#DATE and verse rows, empty ("") elsewhere
write_csv("output/<name>_phase1.csv", rows)     # see "Don't overwrite"

# Phase 2: same rows, empty column 2 cells now translated (#TITLE: gets its translated title)
write_csv("output/<name>.csv", rows)
```

The `_phase1.csv` draft is not a deck input (its empty cells would give empty slides); keep it as the
record of phase 1.

## 6. Checks

**How to run the snippets** (here and in section 7): from the project folder (the one with
`bible_lookup.py`), with the `.venv` Python. They use relative paths (`output/…`, `bible_lookup`). Either
paste one into `python - <<'EOF'` … `EOF`, or save it to a file anywhere (e.g. `/tmp/check.py`) and run
`python /tmp/check.py` **while in the project folder**. Replace `<txt>` and `<name>` first.

### 6.1 Checkpoint — after phase 1 (must pass before translating)

Run this on the draft; it must print `CHECKPOINT OK`:

```python
import csv, re, sys
sys.path.insert(0, ".")                                          # the project folder (see above)
from bible_lookup import lookup, parse_reference

squash = lambda s: re.sub(r"\s+", " ", s).strip()
is_verse = lambda c: c.startswith("#VERSE:") and "|" in c        # a verse row's cell
txt = open("<txt>", encoding="utf-8-sig").read()                 # the sermon TXT
rows = list(csv.reader(open("output/<name>_phase1.csv", encoding="utf-8-sig", newline="")))
problems = []

# a) golden rule: column 1 without the verse labels is the TXT
col1 = [re.sub(r"^#VERSE: [^|]*\| ", "", r[0]) if is_verse(r[0]) else r[0] for r in rows]
if squash(" ".join(col1)) != squash(txt):
    problems.append("column 1 differs from the TXT")

cover = 0
for n, r in enumerate(rows, 1):
    if len(r) != 2 or not r[0].strip():
        problems.append(f"row {n}: needs 2 cells and a non-empty column 1")
        continue
    c1, c2 = r
    marker = c1.split(":")[0]
    if n == cover + 1 <= 4 and marker in ("#TITLE", "#VERSE", "#SPEAKER", "#DATE") and not is_verse(c1):
        cover += 1                                               # b) cover rows
        if not c2.startswith(marker + ":"):
            problems.append(f"row {n}: cover column 2 must start with {marker}:")
        elif marker == "#TITLE" and c2.strip() != "#TITLE:":
            problems.append(f"row {n}: leave the title empty ('#TITLE:') until phase 2")
        elif marker != "#TITLE" and not c2.split(":", 1)[1].strip():
            problems.append(f"row {n}: cover {marker} needs its column 2 value in phase 1")
    elif is_verse(c1):                                           # c) verse rows
        if not is_verse(c2):
            problems.append(f"row {n}: verse row needs '#VERSE: <ref> | <text>' in column 2")
            continue
        ref1 = c1.split(":", 1)[1].split("|", 1)[0].strip()
        ref2, text = (x.strip() for x in c2.split(":", 1)[1].split("|", 1))
        try:
            if parse_reference(ref1) != parse_reference(ref2):
                problems.append(f"row {n}: references don't match: {ref1} / {ref2}")
        except ValueError as error:
            problems.append(f"row {n}: {error}")
            continue
        text, _, tag = text.rpartition(" (")
        bible = {"TB)": "itb", "NIV)": "niv", "NLT)": "nlt"}.get(tag)
        if not bible:
            problems.append(f"row {n}: column 2 must end with (TB), (NIV) or (NLT)")
        elif not any(text in v for _, _, v in lookup(ref2, bible)):
            problems.append(f"row {n}: column 2 is not the official {bible} text of {ref2}")
    elif c2.strip():                                             # d) content rows
        problems.append(f"row {n}: content row must have an empty column 2 in phase 1")

print("CHECKPOINT OK" if not problems else "\n".join(problems))
```

Also check by reading (the script can't): every verse row passed the test in section 3.1 (its column 1
really reads that verse; no verse row was made from a reference alone), and partial verses follow 3.2.

### 6.2 Final check — after phase 2

It must print `FINAL OK`:

```python
import csv, re
squash = lambda s: re.sub(r"\s+", " ", s).strip()
txt = open("<txt>", encoding="utf-8-sig").read()
draft = list(csv.reader(open("output/<name>_phase1.csv", encoding="utf-8-sig", newline="")))
final = list(csv.reader(open("output/<name>.csv", encoding="utf-8-sig", newline="")))
problems = []
if [r[0] for r in final] != [r[0] for r in draft]:
    problems.append("column 1 or the rows changed since the checkpoint")
for n, (d, f) in enumerate(zip(draft, final), 1):
    if len(f) != 2 or not f[1].strip() or f[1].strip() == "#TITLE:":
        problems.append(f"row {n}: column 2 is empty")
    elif d[1].strip() not in ("", "#TITLE:") and d[1] != f[1]:
        problems.append(f"row {n}: column 2 filled in phase 1 (verse/cover) was changed")
col1 = [re.sub(r"^#VERSE: [^|]*\| ", "", r[0]) for r in final]
if squash(" ".join(col1)) != squash(txt):
    problems.append("column 1 differs from the TXT")
print("FINAL OK" if not problems else "\n".join(problems))
```

Fix any failure before you build the deck.

## 7. Build the PowerPoint (CSV → PPTX)

```sh
python ppt_gen_from_csv.py output/<name>.csv
```

It prints `Saved: .../output/<name>.pptx` (the deck always goes into `output/`, named after the CSV). Then
check the deck:

```python
import csv
from pptx import Presentation
rows = list(csv.reader(open("output/<name>.csv", encoding="utf-8-sig", newline="")))
cover = sum(1 for r in rows[:4] if r[0].split(":")[0] in ("#TITLE", "#VERSE", "#SPEAKER", "#DATE")
            and "|" not in r[0])
slides = len(Presentation("output/<name>.pptx").slides)
expected = len(rows) - cover + (1 if cover else 0)
print("OK" if slides == expected else f"{slides} slides, expected {expected}")
```

The deck has: the cover slide (if there are cover rows), then one slide per row, in CSV order. Content
slides show column 2 with column 1 in the speaker notes; verse slides show the official verse on top and
column 1 below it in italic blue. If the build fails, the CSV breaks the format in section 1: fix the CSV,
not the scripts.

## 8. Report to the user

- Where the files are: `output/<name>.csv`, `output/<name>.pptx` (and the slide count), and the phase 1
  draft `output/<name>_phase1.csv`.
- Placeholders you left (speaker, date) and anything you were unsure of.
- Which paragraphs you turned into verse rows, and any verse you cut in two around the preacher's words.
- Paragraphs you were unsure about (section 3.1, step 4): you kept them as content rows; the user decides.
- That the translation is AI-generated and should be proofread before Sunday. If they edit the CSV, they
  rebuild the deck with the command in section 7.
