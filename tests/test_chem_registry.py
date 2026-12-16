"""Tests for the mibisite.chem_registry module."""

import pytest
from mibisite.chem_registry import RegistryError
from mibisite.chem_registry import load_registry

# Define a test registry rather than using the bundled one since
# later the latter will probably become very large.
TEST_REGISTRY = """
entries:
  - name: benzene
    category: contaminant
    concept: CHEBI:16716
    synonyms: [benzol]
  - name: methane
    category: geochemical
    concept: CHEBI:16183
    synonyms: [CH4]
"""


def write_registry(tmp_path, text):
    """Write registry YAML to a temporary file and return its path."""
    path = tmp_path / "chem_registry.yaml"
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def registry(tmp_path):
    return load_registry(write_registry(tmp_path, TEST_REGISTRY))


def test_bundled_registry_loads():
    assert load_registry().lookup("benzene").concept == "CHEBI:16716"


@pytest.mark.parametrize(
    "name, expected",
    [
        pytest.param("benzene", "benzene", id="standard-name"),
        pytest.param("CH4", "methane", id="synonym"),
        pytest.param("BENZOL", "benzene", id="synonym-other-case"),
    ],
)
def test_lookup_finds_entry(registry, name, expected):
    assert registry.lookup(name).name == expected


def test_lookup_of_unknown_name_returns_none(registry):
    assert registry.lookup("toluene") is None


def test_entry_without_concept_is_rejected(tmp_path):
    with pytest.raises(TypeError, match="concept"):
        load_registry(write_registry(tmp_path, "entries:\n  - {name: methane, category: geochemical}"))


def group_registry(members):
    """For testing purposes, returns YAML describing a registry with a BTEX group.

    BTEX defines its members (according to the arg) before toluene is defined.
    This can be used to check that members defined later than a group are accepted.
    """
    return "\n".join(
        [
            "entries:",
            "  - {name: benzene, category: contaminant, concept: CHEBI:16716}",
            "  - {name: btex, category: contaminant, concept: wikidata:Q419882, members: " + members + "}",
            "  - {name: toluene, category: contaminant, concept: CHEBI:17578}",
        ]
    )


def test_group_members_are_loaded_even_if_defined_later(tmp_path):
    registry = load_registry(write_registry(tmp_path, group_registry("[benzene, toluene]")))
    assert registry.lookup("BTEX").members == ("benzene", "toluene")


def test_group_with_unknown_member_is_rejected(tmp_path):
    with pytest.raises(RegistryError, match="'tolueen' \\(member of 'btex'\\) is not the standard name"):
        load_registry(write_registry(tmp_path, group_registry("[benzene, tolueen]")))
