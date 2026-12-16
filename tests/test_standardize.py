"""Tests for the mibisite.standardize module."""

import pandas as pd
import pytest
from mibisite.chem_registry import Category
from mibisite.chem_registry import ChemEntry
from mibisite.chem_registry import Registry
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
    pd.testing.assert_frame_equal(report, expected)


def test_all_duplicates_are_flagged(registry):
    report = standardize_names(["CH4", "benzene", "methane"], registry)
    assert report["status"].tolist() == ["duplicate", "standard", "duplicate"]
    assert report["standard_name"].tolist() == ["methane", "benzene", "methane"]
