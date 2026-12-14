"""Depletion chain files that download_chain can fetch.

Chain files are named after where their data comes from, for example
chain_n-tendl-2023_decay-endf-b8.0_fy-endf-b8.0_fns.xml is TENDL-2023 neutron
data with ENDF/B-VIII.0 decay data and neutron induced fission yields, and FNS
branching ratios. Chains with no branching ratios have no suffix.
"""

HOSTED_URL = (
    "https://github.com/openmc-data-storage/openmc_data/raw/main/"
    "src/openmc_data/depletion/"
)


def chain_filename(neutron, decay, fission_yields, branching_ratios="None"):
    """The filename of a chain, from the library releases of its data."""
    name = f"chain_n-{neutron}_decay-{decay}_fy-{fission_yields}"
    if branching_ratios != "None":
        name += f"_{branching_ratios.lower()}"
    return name + ".xml"


# The chains hosted in src/openmc_data/depletion, as
# (neutron, decay data, fission yields, branching ratio options), each a
# library release. A neutron library can have chains with decay data and
# fission yields from more than one library.
#
# The endf, jeff and jendl chains use the neutron, decay and fission yield
# sublibraries of their own library. The tendl chains use decay data and
# neutron induced fission yields from ENDF/B-VIII.0, so the releases can be
# compared against each other. All are made with generate_chain.
#
# SFR and PWR are the bundled branching ratios for (n,gamma). FNS is a fusion
# neutron source spectrum: these branching ratios for the production of
# metastable states are made with generate_branching_ratios, which collapses
# the isomeric production data in the library's own neutron files with a
# spectrum from the IAEA CoNDERC FNS benchmark.
REACTOR = ("None", "SFR", "PWR")
WITH_FNS = REACTOR + ("FNS",)
HOSTED = [
    ("endf-b7.1", "endf-b7.1", "endf-b7.1", REACTOR),
    ("endf-b8.0", "endf-b8.0", "endf-b8.0", REACTOR),
    ("endf-b8.1", "endf-b8.1", "endf-b8.1", WITH_FNS),
    ("jeff-4.0", "jeff-4.0", "jeff-4.0", WITH_FNS),
    ("jendl-5.0", "jendl-5.0", "jendl-5.0", WITH_FNS),
    ("tendl-2017", "endf-b8.0", "endf-b8.0", WITH_FNS),
    ("tendl-2019", "endf-b8.0", "endf-b8.0", WITH_FNS),
    ("tendl-2023", "endf-b8.0", "endf-b8.0", WITH_FNS),
    ("tendl-2025", "endf-b8.0", "endf-b8.0", WITH_FNS),
]


def _registry():
    registry = {}
    for neutron, decay, fission_yields, options in HOSTED:
        library, release = neutron.split("-", 1)
        chains = registry.setdefault(library, {}).setdefault(release, [])
        for option in options:
            filename = chain_filename(neutron, decay, fission_yields, option)
            chains.append({
                "decay": decay,
                "fission_yields": fission_yields,
                "branching_ratios": option,
                "filename": filename,
                "url": HOSTED_URL + filename,
            })
    return registry


# {library: {release: [{"decay": ..., "fission_yields": ..., "branching_ratios": ...,
#                       "filename": ..., "url": ...}, ...]}}
all_chain_release_details = _registry()
