"""Depletion chain files that download_chain can fetch.

Chain files are named after where their data comes from, for example
chain_n-tendl-2023_decay-jeff-4.0_fy-jeff-4.0_fns.xml is TENDL-2023 neutron
data with JEFF-4.0 decay data and neutron induced fission yields, and FNS
branching ratios. Chains with no branching ratios have no suffix.

The chains are assets of a GitHub release rather than files in the
repository, so the same command always gives the same file.
"""

# the release whose assets are the hosted chains
CHAINS_RELEASE = "chains-2026.12"
HOSTED_URL = (
    "https://github.com/openmc-data-storage/openmc_data/releases/download/"
    f"{CHAINS_RELEASE}/"
)


def chain_filename(neutron, decay, fission_yields, branching_ratios="None"):
    """The filename of a chain, from the library releases of its data."""
    name = f"chain_n-{neutron}_decay-{decay}_fy-{fission_yields}"
    if branching_ratios != "None":
        name += f"_{branching_ratios.lower()}"
    return name + ".xml"


# The hosted chains, as (neutron, decay data, fission yields, branching ratio
# options), each a library release. All are made with generate_chain, and the
# SFR, PWR and FNS versions from the chain without branching ratios with
# add_branching_ratios, which applies them in the same way as generate_chain -b.
#
# The endf, jeff and jendl chains use the neutron, decay and fission yield
# sublibraries of their own library. TENDL has no decay data or fission
# yields, so each TENDL release has chains with those from JEFF-4.0 and from
# ENDF/B-VIII.1.
#
# SFR and PWR are the bundled branching ratios for (n,gamma). FNS is a fusion
# neutron source spectrum: these branching ratios for the production of
# metastable states are made with generate_branching_ratios, which collapses
# the isomeric production data in the library's own neutron files with the
# spectrum of the IAEA CoNDERC FNS benchmark (fns/Ag/2000exp_5min_fluxes),
# matching isomers with the chain's decay data.
BRANCHING = ("None", "SFR", "PWR", "FNS")
OWN = ("endf-b7.1", "endf-b8.0", "endf-b8.1", "jeff-3.3", "jeff-4.0", "jendl-5.0")
TENDL = ("tendl-2015", "tendl-2017", "tendl-2019", "tendl-2021", "tendl-2023", "tendl-2025")
TENDL_SOURCES = ("jeff-4.0", "endf-b8.1")
HOSTED = (
    [(lib, lib, lib, BRANCHING) for lib in OWN]
    + [(tendl, source, source, BRANCHING) for tendl in TENDL for source in TENDL_SOURCES]
)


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
