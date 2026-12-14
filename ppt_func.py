"""
PowerPoint helpers (python-pptx): create a 16:9 presentation and add cover,
content and Bible verse slides to it.
"""
import re

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Cm, Pt
from pptx.enum.text import MSO_VERTICAL_ANCHOR, PP_ALIGN


def new_presentation(author="David Ariando"):
    """
    Creates an empty 16:9 (33.867 cm x 19.05 cm) presentation.

    Args:
        author (str): Value for the file's Author property.

    Returns:
        Presentation: A new python-pptx Presentation object with no slides.
    """
    prs = Presentation()
    prs.core_properties.author = author

    # set slide size to 16:9 format
    prs.slide_width = 12192000
    prs.slide_height = 6858000

    return prs


# content slides: font and position shared by add_page and add_verse_page
CONTENT_FONT_SIZE = 40
CONTENT_FONT_NAME = 'Aptos (Body)'
VERSE_ORIGINAL_COLOR = RGBColor(0x00, 0x70, 0xC0)  # blue, like example.pptx


def _add_content_textbox(prs):
    """
    Adds a blank slide with one large, top-anchored, word-wrapped textbox
    (1 cm side margins, 2 cm top/bottom margins), as used by content slides.

    Returns:
        tuple: (slide, text_frame)
    """
    # add a blank slide
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)

    # create a box in the middle of the page
    paper_width_cm = prs.slide_width
    paper_height_cm = prs.slide_height
    left = Cm(1)
    top = Cm(2)
    width = paper_width_cm - 2*left
    height = paper_height_cm - 2*top

    # add a textbox shape to the slide
    textbox = slide.shapes.add_textbox(left, top, width, height)
    text_frame = textbox.text_frame
    text_frame.vertical_anchor = MSO_VERTICAL_ANCHOR.TOP
    return slide, text_frame


def _format_content_paragraphs(text_frame):
    """Left-align every paragraph and set the default content font."""
    for paragraph in text_frame.paragraphs:
        # Align the paragraph text to the left
        paragraph.alignment = PP_ALIGN.LEFT
        # Set the font size of the paragraph text to 40 points
        paragraph.font.size = Pt(CONTENT_FONT_SIZE)
        # Set the font name of the paragraph text to 'Aptos (Body)'
        paragraph.font.name = CONTENT_FONT_NAME


def add_page (prs, input_text, input_notes):
    """
    Adds a new blank slide to the provided Presentation object. On this new slide, 
    creates a textbox (centered vertically and horizontally within margins), places 
    the specified input text inside it, and adds speaker notes.

    Args:
        prs (Presentation): A python-pptx Presentation object.
        input_text (str): The text to display in the slide’s main textbox.
        input_notes (str): The text for the speaker notes of this slide.

    Returns:
        Presentation: The updated Presentation object with the newly added slide.
    """
    slide, text_frame = _add_content_textbox(prs)
    text_frame.text = input_text

    # Optional: turn on auto-size or word wrap as needed
    # text_frame.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
    text_frame.word_wrap = True
    _format_content_paragraphs(text_frame)

    # add notes
    notes_slide = slide.notes_slide
    notes_text_frame = notes_slide.notes_text_frame
    notes_text_frame.text = input_notes

    return prs


def verse_number(reference):
    """
    Returns the chapter:verse part at the end of a Bible reference,
    e.g. "2 Korintus 5:21" -> "5:21", "Roma 5:1-11" -> "5:1-11", "Acts 12" -> "12".
    Returns "" if the reference does not end in a number.
    """
    match = re.search(r"(\d+(?::\d+)?(?:\s*[-–]\s*\d+(?::\d+)?)?)\s*:?\s*$", reference)
    return match.group(1) if match else ""


def add_verse_page(prs, reference, verse_text, original_reference="",
                   original_text="", notes=None):
    """
    Adds a Bible verse slide in the format of samples/example.pptx (slide 18):

        2 Korintus 5:21:
        <sup><b>5:21</b></sup> Dia yang tidak mengenal dosa ...     (slide language)

        God made Him who knew no sin ...                           (original language,
                                                                    italic, blue)

    Args:
        prs (Presentation): A python-pptx Presentation object.
        reference (str): Reference in the slide language, e.g. "2 Korintus 5:21".
        verse_text (str): Verse text in the slide language.
        original_reference (str): Reference in the original language, e.g. "2 Cor. 5:21".
        original_text (str): Verse text in the original language, shown below in
            italic blue. Left out if empty.
        notes (str or None): Speaker notes. If None, uses
            "<original_reference> <original_text>" (as in example.pptx).

    Returns:
        Presentation: The updated Presentation object with the verse slide added.
    """
    slide, text_frame = _add_content_textbox(prs)
    text_frame.word_wrap = True

    # 1) reference line, then verse number (bold, small caps, superscript) + verse text
    paragraph = text_frame.paragraphs[0]
    if reference:
        paragraph.add_run().text = reference.rstrip(":").strip() + ":"
        paragraph.add_line_break()
    number = verse_number(reference)
    if number:
        number_run = paragraph.add_run()
        number_run.text = number + " "
        number_run.font.bold = True
        number_run.font.size = Pt(CONTENT_FONT_SIZE)
        number_run.font.name = 'Aptos'
        number_run.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
        number_run.font._rPr.set("cap", "small")
        number_run.font._rPr.set("baseline", "30000")  # superscript
    paragraph.add_run().text = verse_text

    # 2) blank line + 3) original-language verse in italic blue
    if original_text:
        text_frame.add_paragraph()
        original = text_frame.add_paragraph()
        original_run = original.add_run()
        original_run.text = original_text
        original_run.font.italic = True
        original_run.font.color.rgb = VERSE_ORIGINAL_COLOR

    _format_content_paragraphs(text_frame)

    # add notes
    if notes is None:
        notes = " ".join(part for part in (original_reference.strip(), original_text.strip()) if part)
    slide.notes_slide.notes_text_frame.text = notes

    return prs


def _add_cover_textbox(slide, left, top, width, height, anchor, lines, font_size):
    """Add a centered, bold Aptos textbox; `lines` are joined with line breaks."""
    textbox = slide.shapes.add_textbox(left, top, width, height)
    text_frame = textbox.text_frame
    text_frame.word_wrap = True
    text_frame.vertical_anchor = anchor

    paragraph = text_frame.paragraphs[0]
    paragraph.alignment = PP_ALIGN.CENTER
    for i, line in enumerate(lines):
        if i > 0:
            paragraph.add_line_break()
        run = paragraph.add_run()
        run.text = line
        run.font.size = Pt(font_size)
        run.font.bold = True
        run.font.name = 'Aptos'
    return textbox


def add_cover_page(prs, title, verse, speaker="", date="", notes=""):
    """
    Adds a cover slide to the provided Presentation object, following the layout
    of example.pptx: title at the top, Bible verse in the center, and speaker/date
    at the bottom. All text is centered, bold Aptos (44 pt title and verse,
    30 pt speaker/date).

    Args:
        prs (Presentation): A python-pptx Presentation object.
        title (str): Sermon title, shown at the top (e.g. "Pembenaran oleh Iman").
        verse (str): Bible reference, shown in the center (e.g. "Roma 5: 1-11").
        speaker (str): Speaker name, shown at the bottom (e.g. "Ps. Solomon Liu").
        date (str): Date, shown below the speaker (e.g. "22 Februari 2026").
        notes (str): Text for the speaker notes, e.g. the English title and verse.

    Returns:
        Presentation: The updated Presentation object with the cover slide added.
    """

    # add a blank slide
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)

    # same side margins as the content pages; three stacked regions
    left = Cm(1)
    margin_y = Cm(1)
    width = prs.slide_width - 2 * left
    usable_height = prs.slide_height - 2 * margin_y
    region_height = int(usable_height / 3)

    # title (top)
    _add_cover_textbox(slide, left, margin_y, width, region_height,
                       MSO_VERTICAL_ANCHOR.TOP, [title], 44)

    # verse (center)
    _add_cover_textbox(slide, left, margin_y + region_height, width, region_height,
                       MSO_VERTICAL_ANCHOR.MIDDLE, [verse], 44)

    # speaker / date (bottom), each on its own line; skip empty values
    bottom_lines = [s for s in (speaker, date) if s]
    if bottom_lines:
        _add_cover_textbox(slide, left, margin_y + 2 * region_height, width, region_height,
                           MSO_VERTICAL_ANCHOR.BOTTOM, bottom_lines, 30)

    # add notes
    if notes:
        slide.notes_slide.notes_text_frame.text = notes

    return prs
