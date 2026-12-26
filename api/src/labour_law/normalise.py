"""Make spelling variants of Arabic text equal, for search only. Never show the result to users."""

import re

DIACRITICS = re.compile("[\u064b-\u0652\u0670\u0640]")
LETTERS = str.maketrans("أإآٱىةؤئ٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "اااايهوي01234567890123456789")


def normalise(text: str) -> str:
    return " ".join(DIACRITICS.sub("", text).translate(LETTERS).split())
