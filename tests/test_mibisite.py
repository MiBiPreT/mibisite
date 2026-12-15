# noqa: D103

"""Tests for the mibisite.my_module module."""

import pytest
from mibisite.mibisite import Mibisite
from geopandas import GeoDataFrame
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"

@pytest.fixture
def test_site():
    """Create test Mibisite object for use in tests."""
    return Mibisite("Test Site")


@pytest.fixture
def test_site_with_perimeter():
    perimeter_file = DATA_DIR / "perimeter/Perimeter.shp"
    landmarks_file = DATA_DIR / "landmarks/Landmarks.shp"
    return Mibisite("Test Site",perimeter_file, landmarks_file)


@pytest.fixture
def test_site_with_perimeter_and_locations():
    perimeter_file = DATA_DIR / "perimeter/Perimeter.shp"
    landmarks_file = DATA_DIR / "landmarks/Landmarks.shp"
    test_site = Mibisite("Test Site",perimeter_file, landmarks_file)
    test_site.load_locations(DATA_DIR / "wells.csv")
    return test_site


def test_site_creation(test_site: Mibisite):
    """Test creation of Mibisite object."""
    name = "My Site"
    test_site.name = name
    assert test_site.name == name


def test_perimeter_loading(test_site_with_perimeter: Mibisite):
    assert isinstance(test_site_with_perimeter.perimeter, GeoDataFrame)
    assert isinstance(test_site_with_perimeter.landmarks, GeoDataFrame)


def test_load_locations(test_site: Mibisite):
    test_site.load_locations("./tests/data/wells.csv")


@pytest.mark.parametrize(
        "ltype, lsubtype, expected_shape",
        [
            pytest.param("observation", "array", (3,4)),
            pytest.param("pump", "injection", (3,4)),
        ]
        )
def test_add_location(test_site: Mibisite, ltype, lsubtype, expected_shape):
    for name in ["well1", "well2", "well3"]:
        coordinates = (4.955805663793695, 52.35571439098452)
        test_site.add_location(name, coordinates, ltype, lsubtype)

    assert test_site.locations.shape == expected_shape


def test_add_location_with_preloaded_locations(test_site_with_perimeter_and_locations: Mibisite):
    """Test map plotting without perimeter raises an attribution error."""
    name = "extra_test_location"
    coordinates = (4.955805663793695, 52.35571439098452)
    ltype = "pumping"
    lsubtype = "extraction"
    test_site_with_perimeter_and_locations.add_location(name, coordinates, ltype, lsubtype)

    assert test_site_with_perimeter_and_locations.locations.shape == (16,4)


def test_show_map_without_perimeter(test_site: Mibisite):
    """Test map plotting without perimeter warns the user for an empty plot."""
    # with pytest.raises(AttributeError):
    with pytest.warns(UserWarning):
        test_site.show_map()


def test_show_map_with_perimeter(test_site_with_perimeter: Mibisite):
    """Test map plotting with perimeter raises an attribution error."""
    fig, ax = test_site_with_perimeter.show_map()
    assert fig
    assert ax

def test_show_map_with_perimeter_and_locations(test_site_with_perimeter_and_locations: Mibisite):
    """Test map plotting with perimeter and data results in a figure."""
    fig, ax = test_site_with_perimeter_and_locations.show_map()
    assert fig
    assert ax
