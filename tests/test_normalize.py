"""Tests for the mibisite.normalize module."""

import pytest
from mibisite.normalize import normalize_name

# List of names that should normalize to the same thing
EQUIVALENT_NAMES = [
    pytest.param(["Sample_NR", "sample nr", "sample-nr", "SampleNR", "  sample nr "], id="separators-and-case"),
    pytest.param(["sample nr", "sample\tnr", "sample\nnr"], id="whitespace-variants"),
    pytest.param(
        [
            "1,2-Dichloroethane",
            "1,2 dichloro ethane",
            "1,2–dichloroethane",  # en dash
            "1,2‐dichloroethane",  # unicode hyphen
            "1,2−dichloroethane",  # minus sign
        ],
        id="dash-variants",
    ),
    pytest.param(["µg/l", "μg/l", "ΜG/L"], id="micro-sign-and-greek-mu"),
    pytest.param(["CH₄", "CH4", "ch4"], id="subscripts"),
    pytest.param(["δ¹³C", "Δ13C", "δ13c"], id="superscripts-and-greek-case"),
    pytest.param(["ＣＨ４", "CH4"], id="full-width"),
    pytest.param(
        [
            "﻿Sample",  # byte-order mark, as left by Excel's "CSV UTF-8" export
            "Sam​ple",  # zero-width space
            "Sam­ple",  # soft hyphen
            "Sample",
        ],
        id="invisible-characters",
    ),
]

# List of names that should not be equivalent to each other
# after normalization
DISTINCT_NAMES = [
    pytest.param("1,1-dichloroethane", "1,2-dichloroethane", id="locants"),
    pytest.param("iron(II)", "iron(III)", id="oxidation-state"),
    pytest.param("NH4+", "NH4", id="plus-sign-kept"),
    pytest.param("d13C", "δ13C", id="spelling-variants-are-registry-synonyms"),
]

# List of input names and their expected normalized outputs
EXPECTED_OUTPUT = [
    pytest.param("1,2-Dichloroethane", "1,2dichloroethane", id="hyphen-removed-comma-kept"),
    pytest.param("Sample_NR", "samplenr", id="underscore-removed"),
    pytest.param("Fe(II)", "fe(ii)", id="parentheses-kept"),
    pytest.param("NO3-", "no3", id="trailing-minus-removed"),
    pytest.param("NH4+", "nh4+", id="trailing-plus-kept"),
    pytest.param("mg/l", "mg/l", id="slash-kept"),
    pytest.param("", "", id="empty"),
    pytest.param(" \t ", "", id="whitespace-only"),
]

# Make a list of all the test names
ALL_NAMES = sorted(
    {name for case in EQUIVALENT_NAMES for name in case.values[0]}
    | {name for case in DISTINCT_NAMES for name in case.values}
    | {case.values[0] for case in EXPECTED_OUTPUT}
)


@pytest.mark.parametrize("names", EQUIVALENT_NAMES)
def test_equivalent_names_have_same_normalized_form(names):
    # For each group of names that should be equivalent, run normalize_name
    # on every candidate and put the results in a set. If taht set has only
    # 1 member then they were all normalized to the same string (passing test).
    # If not, print out the set so you can see what variants were created.
    norm_names = {normalize_name(name) for name in names}
    assert len(norm_names) == 1, norm_names


@pytest.mark.parametrize("first, second", DISTINCT_NAMES)
def test_distinct_names_keep_different_normalized_form(first, second):
    assert normalize_name(first) != normalize_name(second)


@pytest.mark.parametrize("name, expected", EXPECTED_OUTPUT)
def test_expected_normalization_output(name, expected):
    assert normalize_name(name) == expected


@pytest.mark.parametrize("name", ALL_NAMES)
def test_normalizing_twice_gives_the_same_result(name):
    norm_name = normalize_name(name)
    assert normalize_name(norm_name) == norm_name


@pytest.mark.parametrize("value", [None, 1, 1.5, float("nan"), b"benzene"])
def test_non_string_input_raises_type_error(value):
    with pytest.raises(TypeError, match="must be a string"):
        normalize_name(value)


