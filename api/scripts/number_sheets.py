"""Draw every multi-digit number from the page beside its extracted value, for checking by eye.

Usage: python scripts/number_sheets.py OUTPUT_DIRECTORY
"""

import re
import sys
from pathlib import Path

import pymupdf

from labour_law.extract import SOURCE
from labour_law.pdf_text import ARABIC_DIGITS, read_lines

WESTERN = str.maketrans(ARABIC_DIGITS, "0123456789")
NUMBER = re.compile(rf"[{ARABIC_DIGITS}](?:[{ARABIC_DIGITS},]*[{ARABIC_DIGITS}])")
COLUMNS, ROWS, WIDTH, HEIGHT = 2, 34, 480, 24


def main(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    lines = [(line, NUMBER.findall(line.text)) for line in read_lines(SOURCE)]
    lines = [(line, numbers) for line, numbers in lines if numbers]
    print(len(lines), "lines,", sum(len(n) for _, n in lines), "numbers")
    source = pymupdf.open(SOURCE)
    per_sheet = COLUMNS * ROWS
    for sheet, first in enumerate(range(0, len(lines), per_sheet), start=1):
        document = pymupdf.open()
        page = document.new_page(width=COLUMNS * WIDTH, height=ROWS * HEIGHT)
        for i, (line, numbers) in enumerate(lines[first : first + per_sheet]):
            x, y = (i // ROWS) * WIDTH, (i % ROWS) * HEIGHT
            clip = pymupdf.Rect(105, line.y - 13, 485, line.y + 6)
            page.show_pdf_page(pymupdf.Rect(x + 105, y + 2, x + 475, y + 21), source, line.page - 1, clip=clip)
            label = f"p{line.page}: " + "  ".join(n.translate(WESTERN) for n in numbers)
            page.insert_textbox(pymupdf.Rect(x + 2, y + 1, x + 104, y + 24), label, fontsize=8 if len(numbers) < 5 else 4.5, color=(0.8, 0, 0))
        page.get_pixmap(dpi=140).save(output / f"numbers-{sheet:02}.png")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
