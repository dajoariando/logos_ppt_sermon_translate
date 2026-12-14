"""
PowerPoint helpers (python-pptx): create a 16:9 presentation and add cover and
content slides to it.
"""
from pptx import Presentation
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
    text_frame.text = input_text

    # Optional: turn on auto-size or word wrap as needed
    # text_frame.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
    text_frame.word_wrap = True
    # Iterate through each paragraph in the text frame
    for paragraph in text_frame.paragraphs:
        # Align the paragraph text to the left
        paragraph.alignment = PP_ALIGN.LEFT
        # Set the font size of the paragraph text to 40 points
        paragraph.font.size = Pt(40)
        # Set the font name of the paragraph text to 'Aptos (Body)'
        paragraph.font.name = 'Aptos (Body)'

    # add notes
    notes_slide = slide.notes_slide
    notes_text_frame = notes_slide.notes_text_frame
    notes_text_frame.text = input_notes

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
