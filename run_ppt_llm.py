import sys
import os
import csv
import json
from openai import OpenAI
from create_csv_llm import create_csv_llm
from create_ppt_csv import create_ppt_csv
import tkinter as tk
from tkinter import filedialog
"""
This script converts a text file into a PowerPoint presentation using an LLM-driven
pipeline:
    1) TXT  --(ChatGPT translation)-->  CSV
    2) CSV  ---------------------------> PPTX

Usage:
    python run_ppt_llm.py <openaikey_txt> <input_txt> <output_pptx>
Arguments:
    <openaikey_txt> Path to the text file containing the OpenAI API key.
    <input_txt>     Path to the input text file.
    <output_pptx>   Path to the output PowerPoint file.
Example:
    python run_ppt_llm.py openai_key.txt input_sample.txt output_llm.pptx
"""


def improve_csv_with_context(input_csv_path: str, output_csv_path: str) -> None:
    """
    Improve the translations in the second column of a two-column CSV file
    using ChatGPT, taking into account the full context of all rows.

    The CSV is expected to have:
        - column 0: English text
        - column 1: Indonesian translation (to be improved)
    """

    # Read all rows from the input CSV
    rows = []
    with open(input_csv_path, "r", encoding="Windows-1252", newline="") as f:
        reader = csv.reader(f)
        for row in reader:
            # Skip completely empty rows
            if not row:
                continue
            # Ensure at least two columns
            if len(row) < 2:
                rows.append(row)
                continue
            rows.append(row)

    if not rows:
        print("No rows found in intermediate CSV. Skipping improvement step.")
        return

    # Build a prompt that includes all rows for context
    prompt_lines = [
        "You are given sermon content in two languages.",
        "Column 0 is English (source text). Column 1 is Indonesian (current translation).",
        "Your task is to improve ONLY the Indonesian in column 1 so that:",
        "- It faithfully reflects the meaning and tone of the English.",
        "- It is natural, clear, and consistent across all rows.",
        "- It preserves theological accuracy and terminology.",
        "",
        "Do NOT change or reorder the English texts.",
        "Return EXACTLY one line per row in this format:",
        "<index>\\t<improved Indonesian translation>",
        "where <index> is the zero-based row index.",
        "Do not include any extra commentary, headers, or explanations.",
        "",
        f"There are {len(rows)} rows. Here are the rows:",
        "",
    ]

    for i, row in enumerate(rows):
        if len(row) < 2:
            # No translation column to improve; just show what exists.
            eng = row[0] if row else ""
            prompt_lines.append(f"Row {i}:")
            prompt_lines.append(f"EN: {eng}")
            prompt_lines.append("ID: ")
        else:
            eng = (row[0] or "").replace("\n", " ").strip()
            indo = (row[1] or "").replace("\n", " ").strip()
            prompt_lines.append(f"Row {i}:")
            prompt_lines.append(f"EN: {eng}")
            prompt_lines.append(f"ID: {indo}")
        prompt_lines.append("")  # blank line between rows

    prompt = "\n".join(prompt_lines)

    client = OpenAI()
    response = client.responses.create(
        model="gpt-4o",
        input=prompt,
    )
    output = response.output_text

    # Parse the improved translations back into the rows array
    improved_lines = [line.strip() for line in output.splitlines() if line.strip()]
    index_to_indo = {}

    for line in improved_lines:
        # Expect "<index>\t<improved text>"
        if "\t" not in line:
            continue
        idx_str, improved_indo = line.split("\t", 1)
        try:
            idx = int(idx_str)
        except ValueError:
            continue
        index_to_indo[idx] = improved_indo.strip()

    # Apply improvements to the second column where available and print changes
    for i, row in enumerate(rows):
        if len(row) < 2:
            continue
        if i in index_to_indo:
            old_indo = row[1]
            new_indo = index_to_indo[i]

            # Print only real changes so the user can see all improvements
            if old_indo != new_indo:
                eng = row[0] if row else ""
                print(f"Improved row {i}:")
                print(f"  EN     : {eng}")
                print(f"  ID old : {old_indo}")
                print(f"  ID new : {new_indo}")
                print()

            rows[i][1] = new_indo

    # Write the updated rows to the output CSV file
    with open(output_csv_path, "w", encoding="Windows-1252", newline="") as f:
        writer = csv.writer(f)
        writer.writerows(rows)

    print("Intermediate CSV translations improved using ChatGPT.")


def main():
    def get_file_path(prompt, filetypes):
        root = tk.Tk()
        root.withdraw()  # Hide the main tkinter window
        return filedialog.askopenfilename(title=prompt, filetypes=filetypes)

    def get_save_file_path(prompt, default_extension, filetypes):
        root = tk.Tk()
        root.withdraw()  # Hide the main tkinter window
        return filedialog.asksaveasfilename(
            title=prompt,
            defaultextension=default_extension,
            filetypes=filetypes,
        )

    if len(sys.argv) == 4:
        openaikey_txt = sys.argv[1]
        input_txt = sys.argv[2]
        output_pptx = sys.argv[3]
    else:
        print("Command-line arguments not provided. Opening file dialogs...")
        openaikey_txt = get_file_path(
            "Select the OpenAI API key file", [("Text files", "*.txt")]
        )
        input_txt = get_file_path(
            "Select the input English text file", [("Text files", "*.txt")]
        )
        output_pptx = get_save_file_path(
            "Select the output PowerPoint file",
            ".pptx",
            [("PowerPoint files", "*.pptx")],
        )

    # Load OpenAI API key into environment for translate_chatgpt
    with open(openaikey_txt, "r") as file:
        os.environ["OPENAI_API_KEY"] = file.read().strip()

    # Derive intermediate CSV paths from the desired PPTX output
    base, _ = os.path.splitext(output_pptx)
    intermediate_csv_raw = base + "_llm_raw.csv"
    intermediate_csv_improved = base + "_llm_improved.csv"

    # Step 1: TXT -> raw CSV using LLM translations
    create_csv_llm(input_txt, intermediate_csv_raw)

    # Step 2: Improve the translation into a second CSV file.
    improve_csv_with_context(intermediate_csv_raw, intermediate_csv_improved)

    # Step 3: CSV -> PPTX using the improved CSV and existing CSV-to-PPT pipeline
    create_ppt_csv(intermediate_csv_improved, output_pptx)


if __name__ == "__main__":
    main()