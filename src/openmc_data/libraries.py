"""The nuclear data library releases that openmc_data knows about.

Scripts name a library and its release together, joined by a hyphen, for
example endf-b8.1, jeff-4.0 or tendl-2023. This is the one list of those
names: each script accepts the ones it supports, and the tests check that
every release in the URL registries is listed here.
"""

LIBRARY_RELEASES = {
    "cendl": ("3.1", "3.2"),
    "endf": ("b7.1", "b8.0", "b8.1"),
    "fendl": ("2.1", "3.0", "3.1", "3.1a", "3.1d", "3.2", "3.2a", "3.2b", "3.2c"),
    "jeff": ("3.2", "3.3", "4.0"),
    "jendl": ("4.0", "5.0"),
    "tendl": ("2015", "2017", "2019", "2021", "2023", "2025"),
}


def join(library, release):
    """Name a library release, e.g. join("endf", "b8.1") is "endf-b8.1"."""
    if release not in LIBRARY_RELEASES.get(library, ()):
        raise ValueError(f"{library} {release} is not a known library release")
    return f"{library}-{release}"


def split(name):
    """Split a library release name, e.g. split("endf-b8.1") is ("endf", "b8.1")."""
    library, _, release = name.partition("-")
    join(library, release)
    return library, release


ALL = [join(library, release)
       for library, releases in LIBRARY_RELEASES.items()
       for release in releases]


def available(registry, has=None):
    """The library releases in a {library: {release: details}} registry.

    They are returned in the order of LIBRARY_RELEASES. If has is given, only
    the releases whose details contain that key are returned.
    """
    names = []
    for name in ALL:
        library, release = split(name)
        details = registry.get(library, {}).get(release)
        if details is not None and (has is None or has in details):
            names.append(name)
    return names
