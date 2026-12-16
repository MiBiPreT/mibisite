"""Standardize names used in data files, using the standard names in a chemical registry."""

from collections import Counter
from collections.abc import Iterable
import pandas as pd
from pandas.io.formats.style import Styler
from mibisite.chem_registry import Registry
from mibisite.chem_registry import load_registry

# Column order in the StandardizationReport table
REPORT_COLUMNS = ["input_name", "standard_name", "category", "concept", "status"]

# Resolves identifiers such as CHEBI:16716 or wikidata:Q419882 to their page in the database they come from
IDENTIFIERS_ORG = "https://identifiers.org/"

# Background colours of report rows by status. Rows with status "standard" are not coloured.
STATUS_COLOURS = {
    "modified": "#dbeafe",     # light blue
    "unrecognized": "#fef3c7", # light amber
    "duplicate": "#fee2e2",    # light red
}


class StandardizationReport(pd.DataFrame):
    """Report table from `standardize_names`- a DataFrame with a styled representation for use in notebooks.

    Only the `StandardizationReport` itself is styled. Operations on it, such as filtering or selecting
    columns, return a plain DataFrame so normal pandas usage is not affected.
    """

    def _repr_html_(self) -> str:
        """Return the HTML that a notebook shows for the report i.e the styled table."""
        return style_report(self).to_html()


def standardize_names(names: Iterable[str], registry: Registry | None = None) -> StandardizationReport:
    """Standardize names, such as the column names of a data file, using a registry.

    Each name then gets assigned a status:

    - ``standard``: the name is already the standard name.
    - ``modified``: the name matched a synonym or a spelling variant of a standard name.
    - ``unrecognized``: the name is not in the registry.
    - ``duplicate``: two or more names map to the same standard name. All such duplicates are flagged
      since there is not really any safe way to tell which one was meant.

    Returns:
        StandardizationReport: Report table with one row per input name, columns indicating the
            read in and standardized terms, and finally the status of that row. It is a
            DataFrame that is shown as a styled table in a notebook (see `style_report`).

    Example:
        >>> report = standardize_names(["benzene", "CH4", "Sample ID"])
        >>> report["status"].tolist()
        ['standard', 'modified', 'unrecognized']

    """
    # If no registry is passed, load the default
    if registry is None:
        registry = load_registry()

    names = list(names)
    entries = [registry.lookup(name) for name in names]

    # Count how many input names map to each standard name.
    # This is used to identify duplicates
    counts = Counter(entry.name for entry in entries if entry is not None)

    rows = []
    for name, entry in zip(names, entries):
        if entry is None:
            rows.append({"input_name": name, "status": "unrecognized"})
            continue

        if counts[entry.name] > 1:
            status = "duplicate"
        elif name == entry.name:
            status = "standard"
        else:
            status = "modified"
        rows.append(
            {
                "input_name": name,
                "standard_name": entry.name,
                "category": str(entry.category),
                "concept": entry.concept,
                "status": status,
            }
        )

    return StandardizationReport(rows, columns=REPORT_COLUMNS)


def style_report(report: pd.DataFrame) -> Styler:
    """Style a report from `standardize_names` for display in a notebook.

    Rows that may need attention are coloured according to their status. Each formal concept
    links to its page on identifiers.org.

    Args:
        report (pd.DataFrame): Report returned by `standardize_names`.

    Returns:
        Styler: The styled report. Shown as a coloured table in a notebook.

    """

    def row_style(row: pd.Series) -> list[str]:
        colour = STATUS_COLOURS.get(row["status"])

        style = ""
        if colour:
            style = f"background-color: {colour}; color: black"

        # Give every cell in the row the same style
        return [style] * len(row)

    def concept_link(concept: str) -> str:
        return f'<a href="{IDENTIFIERS_ORG}{concept}">{concept}</a>'

    return (
        # Apply the status styling to every row
        report.style.apply(row_style, axis=1)
        # Escape any problematic (html-like) characters from all cell values
        .format(na_rep="", escape="html")
        # Escape must happen before passing to concept_link so the link itself is unharmed...
        .format(concept_link, subset=["concept"], na_rep="", escape="html")
    )
