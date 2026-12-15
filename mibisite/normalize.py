"""Normalization of contaminant/chemical names """

import unicodedata

def is_separator(char: str) -> bool:
    """Return True for characters that are ignored when matching names.

       Try to make this handle a wider range of weird possible separators used
       in the unicode that might be in excel files we receive.
    """
    category = unicodedata.category(char)
    return (
        char.isspace()
        or char == "_"
        or category == "Pd"  # dash punctuation: hyphen-minus, hyphen, en dash, em dash, etc.
        or char == "−" # U+2212 minus sign, another symbol not included in Pd category
        or category == "Cf"  # invisible format characters: byte-order mark, zero-width space, etc.
    )
