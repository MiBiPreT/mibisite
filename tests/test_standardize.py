"""Tests for the mibisite.standardize module."""

import pandas as pd
import pytest
from mibisite.chem_registry import Category
from mibisite.chem_registry import ChemEntry
from mibisite.chem_registry import Registry
from mibisite.standardize import STATUS_COLOURS
from mibisite.standardize import standardize_names


@pytest.fixture
def registry():
    entries = [
        ChemEntry("benzene", Category.CONTAMINANT, "CHEBI:16716"),
        ChemEntry("methane", Category.GEOCHEMICAL, "CHEBI:16183", synonyms=("CH4",)),
    ]
    return Registry(entries, source="test")


def test_report_has_one_row_per_name(registry):
    report = standardize_names(["benzene", "Methane", "Sample ID"], registry)
    expected = pd.DataFrame(
        {
            "input_name": ["benzene", "Methane", "Sample ID"],
            "standard_name": ["benzene", "methane", None],
            "category": ["contaminant", "geochemical", None],
            "concept": ["CHEBI:16716", "CHEBI:16183", None],
            "status": ["standard", "modified", "unrecognized"],
        }
    )
    # The report is a DataFrame subclass so only compare the contents
    pd.testing.assert_frame_equal(report, expected, check_frame_type=False)


def test_all_duplicates_are_flagged(registry):
    report = standardize_names(["CH4", "benzene", "methane"], registry)
    assert report["status"].tolist() == ["duplicate", "standard", "duplicate"]
    assert report["standard_name"].tolist() == ["methane", "benzene", "methane"]


def test_report_is_shown_styled_in_notebook(registry):
    report = standardize_names(["CH4", "methane", "Sample ID"], registry)

    # Check that the report's html has links and colouring
    html = report._repr_html_()
    assert '<a href="https://identifiers.org/CHEBI:16183">CHEBI:16183</a>' in html
    assert STATUS_COLOURS["duplicate"] in html

    # Unrecognized names have no concept, so they get no link
    assert "identifiers.org/nan" not in html

    # Operations on the report give a plain DataFrame, which is shown without styling.
    # Styling a selection without a status column will fail.
    assert "<table" in report[["input_name"]]._repr_html_()


def test_report_escapes_html_in_names(registry):
    html = standardize_names(["<b>Sample ID</b>"], registry)._repr_html_()
    assert "&lt;b&gt;Sample ID&lt;/b&gt;" in html
    assert "<b>" not in html
