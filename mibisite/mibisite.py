"""Documentation about the mibisite module."""

import warnings
import contextily as cx
import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
from geopandas import GeoDataFrame
from shapely import Point


class Mibisite:
    """Class that holds can contain all data and models for a Mibipret (field/experimental) site."""

    def __init__(
        self, name: str, perimeter_shapefile: str = None, landmarks_shapefile: str = None, crs: str = "EPSG:4326"
    ):
        """Initialize SiteProperties object."""
        self.name: str = name
        self.crs = crs
        self.perimeter = None
        self.landmarks = None

        if perimeter_shapefile:
            self.perimeter = gpd.read_file(perimeter_shapefile).to_crs(crs=self.crs)
        if landmarks_shapefile:
            self.landmarks = gpd.read_file(landmarks_shapefile).to_crs(crs=self.crs)

        self.locations = GeoDataFrame(
            columns=["Name", "Coordinates", "Type", "Subtype"],
            geometry="Coordinates",
            crs=self.crs,
        )

    def load_locations(self, locations_filename):
        """Load wells data from a csv file into the Mibisite object."""
        locations_df = gpd.read_file(locations_filename)
        self.locations = (
            GeoDataFrame(
                locations_df, geometry=gpd.points_from_xy(locations_df.Longitude, locations_df.Latitude), crs=self.crs
            )
            .drop(["Longitude", "Latitude"], axis=1)
            .rename_geometry("Coordinates")
        )

    def add_location(self, name: str, coordinates: tuple, ltype: str, lsubtype: str, crs: str = None):
        """Add a well to your Mibisite object."""
        coordinates = Point(coordinates[0], coordinates[1])
        well_dict = {
            "Name": [name],
            "Coordinates": [coordinates],
            "Type": [ltype],
            "Subtype": [lsubtype],
        }
        if not crs:
            crs = self.crs
        df_new = GeoDataFrame(
            well_dict,
            geometry="Coordinates",
            crs=crs,
        )
        self.locations = pd.concat([self.locations, df_new], ignore_index=True)

    def create_perimeter_from_wells(self, margin, direction):
        """Create perimeter by creating a bounding box around loaded well location."""
        pass

    def show_map(self):
        """Show the map of your fieldsite with several optional layers of information."""
        fig, ax = plt.subplots(figsize=(15, 12))
        ax.set_title(self.name + " fieldsite", fontsize=20)
        if isinstance(self.perimeter, GeoDataFrame):
            self.perimeter.boundary.plot(ax=ax, color="green")
        else:
            warnings.warn("Your site object does not have a perimeter yet.")
        if isinstance(self.landmarks, GeoDataFrame):
            self.landmarks.boundary.plot(ax=ax, color="gray")
        if not self.locations.empty:
            self.locations.plot(ax=ax, column="Subtype")

        points = self.locations["Coordinates"]
        labels = self.locations["Name"]
        for point, label in zip(points, labels):
            xy = point.coords[0]
            ax.text(xy[0], xy[1], label)

        cx.add_basemap(ax, alpha=0.5, crs=self.crs)

        return fig, ax
