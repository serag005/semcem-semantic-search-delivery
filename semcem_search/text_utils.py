"""Text normalization shared by cleaning, indexing and search.

The same function must be used for products and for queries, otherwise the
two sides will not match each other.
"""
import re

# tashkeel (diacritics) + tatweel
_DIACRITICS = re.compile(r"[ؗ-ًؚ-ْـ]")

_CHAR_MAP = str.maketrans({
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
    "ى": "ي", "ی": "ي", "ئ": "ئ",
    "ة": "ه",
    "ک": "ك", "ڤ": "ف", "پ": "ب", "گ": "ك",
    # Arabic-Indic and Persian digits -> Latin digits
    "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4",
    "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9",
    "۰": "0", "۱": "1", "۲": "2", "۳": "3", "۴": "4",
    "۵": "5", "۶": "6", "۷": "7", "۸": "8", "۹": "9",
})

_NON_WORD = re.compile(r"[^\w\s]|_", re.UNICODE)
_SPACES = re.compile(r"\s+")


def normalize(text) -> str:
    """Normalize Arabic letter variants, digits and punctuation; lowercase English."""
    if text is None:
        return ""
    text = str(text)
    if text.lower() == "nan":
        return ""
    text = _DIACRITICS.sub("", text)
    text = text.translate(_CHAR_MAP)
    text = text.lower()
    text = _NON_WORD.sub(" ", text)
    return _SPACES.sub(" ", text).strip()


def tokens(text) -> list:
    return normalize(text).split()
