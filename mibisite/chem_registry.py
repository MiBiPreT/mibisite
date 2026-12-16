"""Registry of names for contaminants and other chemicals measured in samples.

The registry allows mapping of names used in user input files to standard names
and formal identifiers.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum
from importlib.resources import files
from pathlib import Path
import yaml
from mibisite.normalize import normalize_name

BUNDLED_REGISTRY = files("mibisite") / "data" / "chem_registry.yaml"


class Category(StrEnum):
    """Kind of chemical: contaminant, metabolite, or geochemical (such as methane or nitrate)."""

    GEOCHEMICAL = "geochemical"
    CONTAMINANT = "contaminant"
    METABOLITE = "metabolite"


@dataclass(frozen=True)
class ChemEntry:
    """A registry entry: a contaminant or other chemical measured in samples.

    Attributes:
        name (str): Standard name.
        category (Category): Kind of chemical.
        concept (str): Formal identifier linking the entry to a chemical database such as ChEBI,
            e.g. ``CHEBI:16716``.
        synonyms (tuple[str, ...]): Other names that refer to this chemical in data files.
        members (tuple[str, ...]): For a group of chemicals such as BTEX, the standard names of the
            entries in the group. Empty for a single chemical.

    """

    name: str
    category: Category
    concept: str
    synonyms: tuple[str, ...] = ()
    members: tuple[str, ...] = ()


class RegistryError(ValueError):
    """Raised when a registry is invalid. Lists all problems found."""

    def __init__(self, source: str, problems: list[str]):
        """Create the error from a list of problem descriptions."""
        self.problems = list(problems)
        details = "\n".join(f"  - {problem}" for problem in self.problems)
        super().__init__(f"Invalid registry {source}:\n{details}")


class Registry:
    """Collection of chemical or contaminant entries with lookup by any name or synonym.

    Lookups are insensitive to case, separators etc as determined by
    `mibisite.normalize.normalize_name`. Every name and synonym must
    be unique after normalization so that a lookup can never be ambiguous.
    """

    def __init__(self, entries: Iterable[ChemEntry], source: str):
        """Build the registry and its lookup index.

        Raises:
            RegistryError: If names are duplicated, names/synonyms collide after normalization,
                or a group has a member that is not the standard name of an entry.

        """
        self._index: dict[str, ChemEntry] = {}  # normalized name or synonym -> entry
        names: set[str] = set()
        spelling_of_key: dict[str, str] = {}  # normalized key -> spelling as written, for error messages
        groups: list[ChemEntry] = []
        problems = []

        for entry in entries:
            if entry.name in names:
                problems.append(f"duplicate name {entry.name!r}")
                continue
            names.add(entry.name)
            if entry.members:
                groups.append(entry)

            # Loop through all spellings of this particular entry
            # i.e. the standard name + all its listed synonyms
            for spelling in (entry.name, *entry.synonyms):
                key = normalize_name(spelling)
                if not key:
                    problems.append(f"{spelling!r} (in {entry.name!r}) is empty after normalization")
                elif key in self._index:
                    problems.append(
                        f"{spelling!r} (in {entry.name!r}) and {spelling_of_key[key]!r} "
                        f"(in {self._index[key].name!r}) both normalize to {key!r}"
                    )
                else:
                    self._index[key] = entry
                    spelling_of_key[key] = spelling

        # Members can be defined after their group, so check them once all names are known
        for group in groups:
            for member in group.members:
                if member not in names:
                    problems.append(f"{member!r} (member of {group.name!r}) is not the standard name of an entry")

        if problems:
            raise RegistryError(source, problems)

    def lookup(self, name: str) -> ChemEntry | None:
        """Find the entry for a name as written in a data file.

        Args:
            name (str): A standard name or synonym, in any spelling variant handled by normalization.

        Returns:
            ChemEntry | None: The matching entry, or None if the name is not recognized.

        """
        return self._index.get(normalize_name(name))


def load_registry(path: str | Path | None = None) -> Registry:
    """Load a registry file.

    Args:
        path (str | Path | None): Path to a registry YAML file. If none is passed then the registry bundled
            with mibisite is loaded.

    Returns:
        Registry: The loaded registry.

    Raises:
        RegistryError: If the file does not have the expected structure, names and synonyms collide,
            or a group has an unknown member.
        FileNotFoundError: If `path` does not exist.

    Example:
        >>> registry = load_registry()
        >>> registry.lookup("CH4").name
        'methane'

    """
    # By default, load the registry bundled with this package
    if path is None:
        text, source = BUNDLED_REGISTRY.read_text(encoding="utf-8"), str(BUNDLED_REGISTRY)
    else:
        text, source = Path(path).read_text(encoding="utf-8"), str(path)

    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as error:
        raise RegistryError(source, [f"Not valid YAML: {error}"]) from error
    if not isinstance(data, dict) or not isinstance(data.get("entries"), list):
        raise RegistryError(source, ["The file must be a mapping with a list of 'entries'"])

    return Registry([raw_entry_to_chem_entry(raw_entry, source) for raw_entry in data["entries"]], source=source)


def raw_entry_to_chem_entry(raw_entry: dict, source: str) -> ChemEntry:
    """Turn one item of the YAML 'entries' list into a ChemEntry.

    The item's keys are passed to ChemEntry's constructor as arguments,
    so unknown or missing fields raise a TypeError.
    """
    fields = dict(raw_entry)
    fields["category"] = Category(raw_entry["category"])
    for key in ("synonyms", "members"):
        values = raw_entry.get(key, [])
        if not isinstance(values, list):
            # Without this check e.g. "synonyms: CH4" would silently become the synonyms "C", "H" and "4".
            raise RegistryError(source, [f"{raw_entry.get('name')!r}: {key} must be a list, e.g. [a, b]"])
        fields[key] = tuple(values)
    return ChemEntry(**fields)
