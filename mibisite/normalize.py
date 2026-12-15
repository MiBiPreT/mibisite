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


def normalize_name(name: str) -> str:
    """Return the normalized form of a column or quantity name, to be used internally for
    looking up/matching names in a database or local registry of recognised names.

    This should not be shown to users as an output name.

    There are three steps to normalize the name:

    1. Unicode NFKC normalization (see https://en.wikipedia.org/wiki/Unicode_equivalence).
       Associates characters that look alike but are encoded differently e.g. the micro sign
       becomes Greek mu, sub- and superscripts become plain digits etc.
    2. Case insensitive matching (e.g. ``Δ`` to ``δ``)
    3. Removal of whitespace, underscores, various dashes and invisible format characters
       (such as a zero-width space).

    This function will keep all other characters (digits, commas, parentheses). That way, names
    that differ in meaning, such as `1,1-dichloroethane` and `1,2-dichloroethane`
    should resolve to different keys.

    Raises:
        TypeError: If `name` is not a string.

    Example:
        >>> normalize_name("1,2-Dichloroethane")
        '1,2dichloroethane'
        >>> normalize_name("Sample_NR")
        'samplenr'
        >>> normalize_name("CH₄")
        'ch4'

    """
    if not isinstance(name, str):
        msg = f"Name must be a string, received {type(name).__name__}"
        raise TypeError(msg)

    # NFKC is applied again after casefolding, because casefolding can produce text
    # that is no longer NFKC-normalized... this is needed to make the result stable
    # when normalized twice.
    nfkc_casefolded = unicodedata.normalize("NFKC", name).casefold()
    nfkc_fully_normed = unicodedata.normalize("NFKC", nfkc_casefolded)

    # Remove any general separators (as defined by is_separator())
    result = "".join(char for char in nfkc_fully_normed if not is_separator(char))

    return result
