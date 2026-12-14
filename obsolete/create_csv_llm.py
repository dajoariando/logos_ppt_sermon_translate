import csv
import sys
from translate_chatgpt import translate_chatgpt
from parse_txt_dual_enter import parse_txt_dual_enter


def create_csv_llm(input_txt, output_csv):
    """
    Read an input text file, translate each English chunk to Indonesian using ChatGPT,
    and write the result to a two-column CSV file (English, Indonesian).

    The generated CSV is compatible with `create_ppt_csv()` / `run_ppt_csv.py`,
    which expect:
        - column 0: English text
        - column 1: Indonesian translation

    Args:
        input_txt (str): Path to the input text file.
        output_csv (str): Path to the output CSV file.
    """

    # --- Parse input text into English chunks ---
    # uses two newline characters as page separator
    text_eng = parse_txt_dual_enter(input_txt)

    if not text_eng:
        print("No text segments found in input file. Nothing to translate.")
        return

    # --- First loop: translate all text first ---
    translations_indo = []
    for i in range(len(text_eng)):
        src_text = text_eng[i]

        # translate using ChatGPT (requires API access)
        translation_indo = translate_chatgpt(src_text)

        translations_indo.append(translation_indo)

        # Calculate and print the translation progress percentage
        percentage = (i + 1) / len(text_eng) * 100
        print(f"Translation progress:{percentage:3.0f} %")

    # --- Second loop: write CSV rows (English, Indonesian) ---
    with open(output_csv, "w", encoding="Windows-1252", newline="") as csvfile:
        writer = csv.writer(csvfile)

        for i in range(len(text_eng)):
            writer.writerow([text_eng[i], translations_indo[i]])


def main():
    """
    Optional CLI usage:

        python create_csv_llm.py <input_txt> <output_csv>

    Example:

        python create_csv_llm.py samples/input_sample.txt output_llm.csv

    The resulting CSV can then be passed to run_ppt_csv.py, e.g.:

        python run_ppt_csv.py output_llm.csv output_llm.pptx
    """
    if len(sys.argv) != 3:
        print("Usage: python create_csv_llm.py <input_txt> <output_csv>")
        sys.exit(1)

    input_txt = sys.argv[1]
    output_csv = sys.argv[2]

    create_csv_llm(input_txt, output_csv)


if __name__ == "__main__":
    main()