import csv
from pathlib import Path

from translate_chatgpt import translate_chatgpt


def translate_txt_whole_to_csv(
    input_txt_path: str = "samples/input_sample_short.txt",
    output_csv_path: str = "samples/input_sample_short_whole.csv",
) -> None:
    """
    Read the entire TXT file as one block, translate it to Indonesian in a single
    ChatGPT call, and write a CSV with two columns: English, Indonesian.

    The CSV format mirrors samples/input_sample_short.csv:
    - Two quoted columns: "English","Indonesian"
    - Single row containing the full original text and full translation
    - Windows-1252 encoding for compatibility with existing tools
    """
    input_path = Path(input_txt_path)
    if not input_path.is_file():
        raise FileNotFoundError(f"Input TXT file not found: {input_txt_path}")

    # Read the whole file as a single text block
    with input_path.open("r", encoding="utf-8") as f:
        english_text = f.read().strip()

    if not english_text:
        raise ValueError("Input TXT file is empty after stripping whitespace")

    # Single ChatGPT call translating the entire text as a whole
    indonesian_text = translate_chatgpt(english_text)

    # Write a CSV with a single row: [full_english, full_indonesian]
    with open(output_csv_path, "w", newline="", encoding="Windows-1252") as csvfile:
        writer = csv.writer(csvfile, quoting=csv.QUOTE_ALL)
        writer.writerow([english_text, indonesian_text])


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description=(
            "Translate a whole TXT file (as a single block) into Indonesian using ChatGPT "
            "and write a two-column CSV: English, Indonesian."
        )
    )
    parser.add_argument(
        "--input",
        default="samples/input_sample_short.txt",
        help="Path to the input TXT file (default: samples/input_sample_short.txt)",
    )
    parser.add_argument(
        "--output",
        default="samples/input_sample_short_whole.csv",
        help=(
            "Path to the output CSV file (default: samples/input_sample_short_whole.csv), "
            "with a single row: English, Indonesian."
        ),
    )

    args = parser.parse_args()
    translate_txt_whole_to_csv(args.input, args.output)