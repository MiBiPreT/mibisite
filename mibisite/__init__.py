"""Documentation about mibisite."""

import logging
from mibisite.mibisite import Mibisite
from mibisite.chem_registry import load_registry
from mibisite.standardize import standardize_names
from mibisite.standardize import style_report

logging.getLogger(__name__).addHandler(logging.NullHandler())

__author__ = "Jaro Camphuijsen"
__email__ = "j.camphuijsen@esciencecenter.nl"
__version__ = "0.1.0"
