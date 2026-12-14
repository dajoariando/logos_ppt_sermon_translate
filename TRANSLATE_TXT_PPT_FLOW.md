# AI instructions: sermon TXT → translated PowerPoint

You are an AI assistant. Your job is to turn a sermon text file (`.txt`, English **or** Indonesian) into a
translated PowerPoint deck, in one go:

```
sermon.txt --(Phase 1: source rows)--> output/<name>_phase1.csv --(checkpoint)-->
           --(Phase 2: translation)--> output/<name>.csv --(build)--> output/<name>.pptx --> report
```

- **Phase 1 — source rows (column 1 + verse texts).** You read the sermon and decide where the Bible
  readings are; you write those decisions into a spec, and `build_phase1.py` builds the draft (rows,
  official verse texts from `bible_lookup.py`, cover). Nothing is translated yet. Then **check it
  (checkpoint)**: column 1 is then **frozen**.
- **Phase 2 — translation (column 2).** Translate the content rows and the cover title, with the whole
  sermon in mind. Save `output/<name>.csv` and run the final check.
- **Build** the deck with one command (section 7) and **report** to the user (section 8).

Why two phases: if a cut or a verse label is wrong, you find out before translating, so no translation is
wasted or attached to the wrong row.

Names used below:
- `<txt>` = the path of the sermon TXT the user gave you (it can be anywhere, not only in `samples/`).
- `<name>` = that file's name without `.txt` (`D:/sermons/2026-12-20.txt` → `2026-12-20`).
- **Don't overwrite** an `output/<name>_spec.json`, `<name>_phase1.csv`, `<name>.csv` or `<name>.pptx` that
  **existed before you started** (it may be the user's edited version): ask the user first, or use another name and tell them.
  Files **you** created in this run you may overwrite as often as needed (e.g. when you fix the draft and
  re-run the checkpoint, or go back from phase 2 to phase 1).

Worked example: `samples/sample_eng.txt` → `output/sample_eng.csv` →
`output/sample_eng.pptx`. (There is no reference answer in `samples/`: the CSV is always made by
you, following this file.)

## 0. Setup (once)

Run everything from the project folder (the one with `ppt_gen_from_csv.py`). Use a virtual environment
with the requirements (`python-pptx`, `pandas`, `access-parser`). `requirements.txt` also installs
`pyinstaller`; it is only for building the Windows `.exe` and is not used here, but it does no harm:

```sh
python3 -m venv .venv                # skip if .venv already exists
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt      # quick if everything is already installed
```

**Every `python …` command in this file means the `.venv` Python.** Either activate the venv first (as
above; in each new shell), or call it directly: `.venv/bin/python …` (Windows: `.venv\Scripts\python …`).
On macOS a plain `python` usually doesn't exist outside the venv, and `python3` lacks the packages.

`bible_lookup.py` also needs the Bible files in `bible/` (not in git): `itb …bbl` (Indonesian Terjemahan
Baru) and `niv …bbl` (New International Version, 1984, the default English Bible); `nlt …bbl` (New
Living Translation) only when the sermon reads from it or the user asks. If one you need is missing, stop and tell the user.

---

## 1. The CSV format (strict)

- Exactly **2 columns** per row, no header row.
- **Column 1 = source language**: the TXT text, **unchanged** (it goes into the speaker notes, and on verse
  slides also below the verse). See "The golden rule" below.
- **Column 2 = translation** into the other language (it is shown on the slide).
  - English TXT → column 2 is Indonesian. Indonesian TXT → column 2 is English.
  - Both directions work the same way. With an Indonesian TXT the slides show English (verses from the
    NIV) and the speaker notes show the Indonesian original. `samples/sample_id.txt` is the
    Indonesian version of the English sample, for testing this direction.
- **One row = one slide.**
- Save as **UTF-8 with BOM** (`utf-8-sig`), every field quoted, `\r\n` line endings. Write it with Python's
  `csv` module (section 5.2; the phase 1 draft is written by `build_phase1.py`); don't hand-write CSV,
  because quotes, commas and newlines inside a cell break it.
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

**Rule: you decide, the helper builds.** Which paragraphs are Bible readings, where each verse starts,
which verses are partial and which piece of the official text to use are **your decisions, made by
reading** the sermon (section 3). Never write code that *detects* verses (e.g. by regex on numbers,
`v.`/`ay.` or quotes) or that decides any of this for you. Don't hand-write the draft CSV either: write
your decisions into a **spec** (section 5) and let `build_phase1.py` do the mechanical work (cutting,
looking up the official text, checking partial pieces, cover rows, writing the file).

1. **Read the whole TXT first.** Find the source language, the main passage, and which Bible version the
   preacher quotes (compare a quoted verse with `--bible niv` for English, `--bible itb` for Indonesian).
   **Default versions:** NIV for English, TB for Indonesian, **unless the sermon specifically says it
   reads from another translation** (e.g. `we read from the New Living Translation`, `(NLT)` after the
   readings, `menurut BIS`). Then use that translation, if `bible/` has it (`itb`, `niv`, `nlt`), both to
   recognise the readings (3.1) and for column 2 when it is in the target language (3.2). If we don't
   have it (NKJV, ESV, BIS, …), use the default and tell the user. A single comment that compares
   wordings (`(NKJV) says …`) doesn't count: it is not the version the sermon reads from.
2. **List the paragraphs:** `python build_phase1.py <txt> --list` prints them numbered. A blank line (or a
   line with only spaces) separates paragraphs; one paragraph = one row unless you cut it in step 3.
3. **Decide and write the spec** `output/<name>_spec.json` (format in section 5):
   - **Bible readings** (section 3): for each paragraph (or run of paragraphs, `"10-13"`, only when a verse
     runs over a paragraph break) that contains a reading, list its segments in order: verse rows
     (`"verse"`, `"start"`, and `"part"` for a partial verse) and content rows for lead-ins, commentary
     and the preacher's words inside a verse (`"start"` only). Look up the official text yourself
     (`python bible_lookup.py "<ref>" --bible <itb|niv>`) to choose a `"part"`.
   - **Cover** (if the TXT starts with `#TITLE:`, `#VERSE:`, `#SPEAKER:`, `#DATE:` lines): the helper
     makes the rows. It translates the `#VERSE` book name (`Acts 12` → `Kisah Para Rasul 12`), copies
     `#SPEAKER` and `#DATE`, and leaves `#TITLE:` empty for phase 2. If the date has a month name, put
     the translated date in `"cover"` (`"DATE": "22 Februari 2026"`; `Desember` ↔ `December`).
     **Never invent** a speaker, date or title; placeholders like `<speaker name>` stay as they are
     (tell the user).
   - Everything else becomes a content row automatically, with column 1 **unchanged** (golden rule).
4. **Build the draft:** `python build_phase1.py <txt> output/<name>_spec.json` writes
   `output/<name>_phase1.csv`. If it reports a spec error (start text not found, `"part"` not an exact
   piece, …), fix the **spec** and run it again (add `--force` to replace a draft you made in this run).
5. **Checkpoint** (section 6.1). Fix every failure (in the spec), rebuild, and re-run it until it passes.
   From now on **column 1 is frozen**: no more cutting, joining, adding, removing or reordering rows.

### Phase 2 — translation (column 2)

6. **Translate** the content rows and the cover title (section 4). Change **only** the empty column 2 cells;
   don't touch column 1 or the verse texts. Easiest: load the draft, put each translation into its row by
   row number, and assert that exactly the empty cells were filled. If you notice a cutting or verse-labeling mistake, go back to
   phase 1, fix the draft, re-run the checkpoint, then continue.
7. **Save** `output/<name>.csv` (section 5.2) and run the **final check** (section 6.2).

### Then

8. **Build the PowerPoint** (section 7).
9. **Report to the user** (section 8).

## 3. Labeling Bible verses (phase 1)

### 3.1 Decide: is the verse actually read?

**A reference is not a verse.** `Acts 12`, `(Mt. 2)` or `Proverbs 3:5-6` only tells you *which* verse
might be involved. Make a verse row only when the TXT **contains the words of that verse**. The address
and the words don't always come together:

- an address **without** the words (the preacher only cites it) → content row, no `#VERSE`;
- the words **with only part of an address** (English `vs.1-3`, `v. 24`, `23.`; Indonesian `ay. 1-3`,
  `ayat 24`, `23.`) or **no address at all** (a paragraph that just continues the reading, e.g.
  `7 Suddenly an angel of the Lord appeared…` / `7 Tiba-tiba berdirilah seorang malaikat Tuhan…`) → verse rows.

For every candidate, do this test:

1. **Find the candidate verse.** Use the address in the text. If there is no book or chapter, take it from
   context: the sermon's main passage, the passage being read, or the previous reference
   (`Vs. 4-5` or `Ay. 4-5` in an Acts 12 sermon = Acts 12:4-5; Indonesian `pasal 12` = chapter 12).
2. **Look it up** in the TXT's language: for an English TXT `python bible_lookup.py "<ref>" --bible niv`
   (or the version the sermon names, step 1 of section 2); for an Indonesian TXT `--bible itb`.
3. **Compare** the official text with the TXT, sentence by sentence.
   - **Same content, phrase by phrase** → it is a reading: make verse rows. If the preacher reads from a
     version we have (often NIV, or TB for Indonesian), the words match almost exactly. An Indonesian
     TXT usually quotes the TB word for word; small differences (a skipped `Dan`, older spelling) are still
     a reading. Note: our NIV is
     the **1984** edition; many preachers read the **2011** NIV, which differs in small ways (2011
     `the word of God continued to spread and flourish` vs 1984 `continued to increase and spread`;
     `met with approval` vs `pleased`). Such differences are still a reading. If they read from
     another version (NKJV, ESV, NLT, …), compare it with the NIV anyway: the words differ while the
     meaning, order and length match (NLT `Trust in the LORD with all your heart; do not depend on your
     own understanding` = NIV `Trust in the Lord with all your heart and lean not on your own
     understanding`).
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

Examples from `samples/sample_eng.txt` (sermon on Acts 12):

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
- **Full book names, each column in its own language:** column 1's reference in the TXT's language,
  column 2's in the other language (`bible_lookup.py --book-name`). English TXT: column 1 `Acts 12:4`,
  column 2 `Kisah Para Rasul 12:4`. Indonesian TXT: column 1 `Kisah Para Rasul 12:4` / `Amsal 3:5`,
  column 2 `Acts 12:4` / `Proverbs 3:5`. Work out the chapter from context (`Vs. 4-5` in an Acts 12
  sermon is Acts 12:4-5).
- **A range can run over several paragraphs:** `ay. 12-14` / `v. 12-14` may start in one paragraph and
  continue in the next (`14 Ia terus mengenal…`). Keep counting the verses of the range across the
  paragraph break; each verse is still its own row.
- **Column 1 verse text = the TXT text, unchanged** (golden rule), **including** the verse numbers and
  addresses in front of it: `1 It was about this time…`, `vs.1-3 It was about this time…`,
  `v. 24 But the word of God…`, `23. because Herod…`. Cut a reading at the verse numbers, so each row
  starts where the TXT starts that verse. If a verse is split over two paragraphs in the TXT, join it into
  one row.
- **Column 2 verse text = the official Bible text**, never your own translation:
  - Indonesian: `python bible_lookup.py "<ref>" --bible itb` (Terjemahan Baru), then append ` (TB)`.
  - English: the **NIV** by default: `python bible_lookup.py "<ref>" --bible niv`, then append ` (NIV)`.
    Use the NLT (`--bible nlt`, ` (NLT)`) only if the sermon specifically reads from it (section 2,
    step 1) or the user asks. (Both licences ask for the initials
    after every quotation in church media.)
- **Only part of a verse read?** Use only the matching part of the official text:
  - Take the **smallest continuous piece** of the official verse that contains everything the preacher
    read. Copy it exactly: **cut, never reword**.
  - **Words skipped at the start or end of the verse are always cut off**, however many: e.g. TB's
    `Dan seketika itu juga` (= "Immediately") when the preacher skipped "Immediately", or NIV's
    `When this had dawned on him,` when an Indonesian preacher skipped `Dan setelah berpikir sebentar,`.
  - **A connective that only exists in the official translation is not a skipped word: keep it.** TB often
    starts a verse with `Tetapi`, `Dan`, `Maka`, `Dan ketika` where the preacher's version has nothing
    (`17 Peter motioned…` = TB `Tetapi Petrus memberi isyarat…`). The other way round too: when an
    Indonesian TXT has `Dan` / `Tetapi` / `Maka` (from TB) and the NIV verse has no such word
    (`13 Dan ketika ia mengetuk…` = NIV `Peter knocked at the outer entrance…`), the verse is still read
    **whole**: use the whole NIV verse. Only cut what the preacher actually left out of the verse.
  - **Follow the preacher's sentence boundaries.** If the preacher stops at the end of a sentence (e.g.
    reads the first of two sentences), end the piece at the end of the matching official sentence.
  - **Drop leftover punctuation at a cut** (`;`, `,`, `:`). Keep `.`, `?`, `!` and closing quotes when the
    piece ends where the official sentence ends.
  - **Whole verse instead** only when the skipped words are in the **middle** (a continuous piece
    can't leave them out) or the wording doesn't line up with the official order. Example: in the
    `vs.1-3` re-reading the preacher reads only the first sentence of Acts 12:3 (`When he saw … seize
    Peter also.`, skipping `This happened during the Festival of Unleavened Bread.`, about a third of the
    verse) → use only TB's first sentence: `Ketika ia melihat, bahwa hal itu menyenangkan hati orang
    Yahudi, ia melanjutkan perbuatannya itu dan menyuruh menahan Petrus. (TB)`.
  - Example the other way, Indonesian TXT → NIV, Acts 12:23. The TXT reads `23. ia ditampar malaikat
    Tuhan karena ia tidak memberi hormat kepada Allah` (TB without `Dan seketika itu juga` and `; ia mati
    dimakan cacing-cacing`). NIV: `Immediately, because Herod did not give praise to God, an angel of the
    Lord struck him down, and he was eaten by worms and died.` The clauses come in another order, but the
    read part is still one continuous piece → column 2:
    `because Herod did not give praise to God, an angel of the Lord struck him down (NIV)`.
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

Examples, English TXT:

```
"#VERSE: Acts 12:2 | 2 He had James, the brother of John, put to death with the sword.","#VERSE: Kisah Para Rasul 12:2 | Ia menyuruh membunuh Yakobus, saudara Yohanes, dengan pedang. (TB)"
"#VERSE: Acts 12:5 | So Peter was kept in prison, but the church was earnestly praying to God for him.","#VERSE: Kisah Para Rasul 12:5 | Demikianlah Petrus ditahan di dalam penjara. Tetapi jemaat dengan tekun mendoakannya kepada Allah. (TB)"
```

Indonesian TXT (column 1 Indonesian, column 2 the NIV with ` (NIV)`; the address `ay. 24` stays in column 1):

```
"#VERSE: Kisah Para Rasul 12:2 | 2 Ia menyuruh membunuh Yakobus, saudara Yohanes, dengan pedang.","#VERSE: Acts 12:2 | He had James, the brother of John, put to death with the sword. (NIV)"
"#VERSE: Kisah Para Rasul 12:24 | ay. 24 Maka firman Tuhan makin tersebar dan makin banyak didengar orang.","#VERSE: Acts 12:24 | But the word of God continued to increase and spread. (NIV)"
```

The partial-verse rules above apply to the NIV text in the same way (smallest continuous piece, cut but
never reword, follow the preacher's sentence ends).

### 3.3 bible_lookup.py

```sh
python bible_lookup.py "Acts 12:1-7"                # itb (the default)
python bible_lookup.py "Acts 12:23"  --bible niv
python bible_lookup.py "Ams 3:5-6"   --bible niv
python bible_lookup.py "Acts 12" --book-name          # -> Kisah Para Rasul 12 (no verse text)
python bible_lookup.py "Kis 12:1-3" --bible niv --book-name   # -> Acts 12:1-3
```

It is installed by section 0 (it needs `access-parser`). It reads the e-Sword modules in `bible/`:
`--bible itb` (default), `niv` (the default English Bible) or `nlt` (only if the sermon reads from it
or the user asks). Book names can be English or Indonesian, full or abbreviated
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

- **Cover title** (`#TITLE:`): translate it as a **title**, short and natural (a phrase, not a sentence).
  Capitalize it like a title in the target language (English: Title Case; Indonesian: only the first word
  and names), unless the TXT title does otherwise. If the sermon names the title in its text (e.g.
  `I entitled today's message, Faith in Real Life.`), use **exactly the same translation** there, on the
  cover and in every later mention (`Iman dalam Kehidupan Nyata` each time). Column 2 becomes
  `#TITLE: <translated title>`.
- Translate the **meaning** faithfully and naturally, for a church audience listening to a sermon. Keep the
  speaker's tone, questions, emphasis, lists and numbering (`#1.`, `(a)`–`(e)`).
- **Indonesian:** address the congregation as `Anda`, use `kita` for "we" (inclusive). Use the Terjemahan
  Baru (TB) forms of biblical names and terms: Petrus, Yakobus, Yohanes, Herodes, Maria, Markus, Rode,
  Saulus, Lukas, Getsemani, Kisah Para Rasul, hari raya Roti Tidak Beragi, Paskah, jemaat.
- **English** (Indonesian TXT):
  - **Pronouns:** `you` for `Anda`, `Saudara`, `kalian`, `kamu`. `kita` = `we` including the listeners;
    `kami` = `we` meaning the speaker's group **without** the listeners (e.g. "we, the elders").
  - **`ia` / `dia` / `-nya` have no gender:** work out `he` / `she` / `it` from context (Rhoda is `she`,
    Peter `he`).
  - **God's names:** `Allah` → `God`; `Tuhan` → `the Lord`, or `God` where the preacher is simply talking
    about God and "the Lord" would sound odd; `Tuhan Yesus` → `the Lord Jesus`; `TUHAN` (in TB verses) →
    `the LORD`. In prayers and direct address (`Tuhan, tolong…`) use `Lord`.
  - **Names and terms:** the NIV forms: Peter, James, John, Herod, Mary, Mark, Rhoda, Saul, Luke,
    Gethsemane, Acts, the Festival of Unleavened Bread, the Passover, the church (for `jemaat`).
  - **Recurring sermon terms** (use the same English every time, section 4.1): `perikop` → `passage`;
    `ayat` → `verse`; `pasal` → `chapter`; `firman Tuhan` → `the word of God`; `memegang kendali` →
    `in control`; `berdaulat` → `sovereign`; `pembebasan` → `release`; `penganiayaan` → `persecution`;
    `orang percaya` → `believers`; `Sekolah Minggu` → `Sunday School`; `pendalaman / pemahaman Alkitab` →
    `Bible study`; `gembala (sidang)` → `pastor`; `jemaat` → `the church` / `the congregation`; `kasih
    karunia` → `grace`; `keselamatan` → `salvation`; `penebusan` → `redemption`.
  - **Spelling:** American English (as in the NIV): `realize`, `Mom`, `center`.
  - **Idioms and proverbs** by meaning (`seperti katak dalam tempurung` → `narrow-minded`, not about
    frogs). If the Indonesian is itself clearly a rendering of an English idiom (`saat teori diuji oleh
    kenyataan`), you may use that English idiom (`when the rubber meets the road`).
- Translate idioms by meaning, not word for word (`when push comes to shove` → `saat keadaan benar-benar
  mendesak`). If an idiom has no equivalent (`when the rubber meets the road`), say what it **means** in
  plain words (`saat teori diuji oleh kenyataan`). That is translating, not adding; but don't add an
  explanation of the idiom on top.
- When a content row quotes a phrase from the passage (`“four squads of four soldiers”`), use the TB/NIV
  wording for it (`“empat regu, masing-masing terdiri dari empat prajurit”`; the other way round,
  `“empat regu, masing-masing terdiri dari empat prajurit”` → `“four squads of four soldiers each”`).
  If the quoted phrase is not the official wording (the preacher's own paraphrase, e.g. `“pedang dihunus”`),
  just translate it. If the preacher quotes another version by name (`(NKJV) says …`), translate what is
  written; don't fill in that version's wording from memory (we don't have it).
  **Exception:** when the preacher's point is the word itself (e.g. "the Angel had to “strike” him, the same
  word that was used when Peter struck the soldier"), translate it so the point still works
  (`“memukul”`), even if the TB/NIV verse uses another word (TB `menepuk`, "to tap").
- Book references inside content rows: into Indonesian use the TB abbreviation (`(Mt. 2)` → `(Mat. 2)`,
  `(Acts 12)` → `(Kis. 12)`); into English the English one (`(Mat. 2)` → `(Matt. 2)`, `(Kis. 12)` →
  `(Acts 12)`).
- Don't add, drop or explain anything. Fix the speaker's typos only in the translation, never in column 1.

## 5. The spec (phase 1) and the final CSV (phase 2)

### 5.1 Spec for `build_phase1.py`

Paragraph numbers are the ones `build_phase1.py <txt> --list` prints. List **only** paragraphs that
contain a Bible reading; all others become content rows. The example is part of the spec for
`samples/sample_eng.txt` (its other readings are left out here):

```json
{
  "source": "en",
  "bible": "itb",
  "cover": {"DATE": "22 Februari 2026"},
  "paragraphs": {
    "10-13": [
      {"verse": "Acts 12:1", "start": "1 It was about"},
      {"verse": "Acts 12:2", "start": "2 He had James"},
      {"verse": "Acts 12:3", "start": "3 When he saw"},
      {"verse": "Acts 12:4", "start": "4 After arresting"},
      {"verse": "Acts 12:5", "start": "5 So Peter"},
      {"verse": "Acts 12:6", "start": "6 The night before"},
      {"verse": "Acts 12:7", "start": "7 Suddenly"}
    ],
    "17": [
      {"verse": "Acts 12:1", "start": "vs.1-3 It was"},
      {"verse": "Acts 12:2", "start": "He had James"},
      {"verse": "Acts 12:3", "start": "When he saw",
       "part": "Ketika ia melihat, bahwa hal itu menyenangkan hati orang Yahudi, ia melanjutkan perbuatannya itu dan menyuruh menahan Petrus."}
    ],
    "49": [
      {"verse": "Acts 12:15", "start": "15 “You’re out"},
      {"start": "“Are you crazy?"},
      {"verse": "Acts 12:15", "start": "When she kept",
       "part": "Akan tetapi ia tetap mengatakan, bahwa benar-benar demikian. Kata mereka: \"Itu malaikatnya.\""}
    ],
    "62": [
      {"start": "The Bible says"},
      {"verse": "Proverbs 3:5", "start": "5 Trust in"},
      {"verse": "Proverbs 3:6", "start": "6 in all your"}
    ]
  }
}
```

- `"source"`: the TXT's language, `"en"` or `"id"`. `"bible"`: the column 2 verse text; **leave it out**
  for the default (TB for an English TXT, NIV for an Indonesian TXT). `"nlt"` only if the sermon reads
  from the NLT or the user asks (section 2, step 1).
- `"cover"`: optional column 2 values for cover rows (usually only a translated `"DATE"`).
- `"paragraphs"`: key = paragraph number, or a range `"10-13"` for paragraphs joined into one piece.
  Use a range **only when a verse runs over a paragraph break** (here verse 3 starts in paragraph 10 and
  ends in 11). If every verse lies within one paragraph (e.g. `Vs. 4-5` in paragraph 39 and verse 5 in
  paragraph 40), give each paragraph its own key. Value = the segments, in order:
  - `"start"`: the exact text where the segment begins (copy it from the TXT; long enough to be unique
    after the previous segment). The first segment must start at the paragraph's first character.
  - `"verse"`: one verse (`"Acts 12:15"`, `"Kis 12:15"` and `"Amsal 3:5"` all work); no `"verse"` = a
    content row (lead-in, commentary, the preacher's words inside a verse).
  - `"part"`: only for a partial verse: the exact piece of the official column 2 text to use
    (section 3.2). Leave it out to use the whole verse.
- The helper writes the column 1 and column 2 references in the right languages, the official text with
  ` (TB)` / ` (NIV)` / ` (NLT)`, and stops with a clear error if a start or a `"part"` doesn't match.

Indonesian TXT (`samples/sample_id.txt`): `"source": "id"`, references can be given in Indonesian, the
starts are copied from the Indonesian text, and `"part"` is a piece of the **NIV** text (the default
`"bible"` for an Indonesian TXT, so leave `"bible"` out):

```json
{
  "source": "id",
  "paragraphs": {
    "14": [
      {"verse": "Kis 12:1", "start": "ay. 1-3 Kira-kira"},
      {"verse": "Kis 12:2", "start": "Ia menyuruh"},
      {"verse": "Kis 12:3", "start": "Ketika ia melihat",
       "part": "When he saw that this pleased the Jews, he proceeded to seize Peter also."}
    ],
    "59": [
      {"start": "Alkitab berkata"},
      {"verse": "Amsal 3:5", "start": "5 Percayalah"},
      {"verse": "Amsal 3:6", "start": "6 Akuilah"}
    ]
  }
}
```

### 5.2 Final CSV (phase 2)

Load the checked draft, fill the empty column 2 cells (content rows, and `#TITLE: <translated title>`),
and write it with the `csv` module:

```python
import csv

def write_csv(path, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f, quoting=csv.QUOTE_ALL, lineterminator="\r\n").writerows(rows)

rows = list(csv.reader(open("output/<name>_phase1.csv", encoding="utf-8-sig", newline="")))
# ... put each translation into rows[i][1], only where it was empty (or "#TITLE:") ...
write_csv("output/<name>.csv", rows)            # see "Don't overwrite"
```

The `_phase1.csv` draft is not a deck input (its empty cells would give empty slides); keep it, and the
spec, as the record of phase 1.

## 6. Checks

**How to run the snippets** (here and in section 7): from the project folder (the one with
`bible_lookup.py`), with the `.venv` Python (section 0: activated, or `.venv/bin/python`). They use relative paths (`output/…`, `bible_lookup`). Either
paste one into `python - <<'EOF'` … `EOF`, or save it to a file anywhere (e.g. `/tmp/check.py`) and run
`python /tmp/check.py` **while in the project folder**. First replace **every** `<txt>` and `<name>`
(use "replace all": some lines contain `<name>` twice).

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
`python build_phase1.py <txt> --show` prints the draft row by row for this read-through.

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

- Where the files are: `output/<name>.csv`, `output/<name>.pptx` (and the slide count), the phase 1
  draft `output/<name>_phase1.csv` and your spec `output/<name>_spec.json`.
- Placeholders you left (speaker, date) and anything you were unsure of.
- Which paragraphs you turned into verse rows, and any verse you cut in two around the preacher's words.
- Paragraphs you were unsure about (section 3.1, step 4): you kept them as content rows; the user decides.
- That the translation is AI-generated and should be proofread before Sunday. If they edit the CSV, they
  rebuild the deck with the command in section 7.
