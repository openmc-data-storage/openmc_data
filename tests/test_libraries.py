"""The central list of library releases covers every registry."""

from pathlib import Path

import pytest

from openmc_data.libraries import ALL, available, join, split
from openmc_data.urls import all_release_details
from openmc_data.urls_chain import all_decay_release_details
from openmc_data.urls_h5 import all_h5_release_details
from openmc_data.urls_jeff import jeff_endf_details
from openmc_data.urls_xml import HOSTED, HOSTED_URL, all_chain_release_details, chain_filename

REGISTRIES = {
    "urls": all_release_details,
    "urls_h5": all_h5_release_details,
    "urls_chain": all_decay_release_details,
    "urls_xml": all_chain_release_details,
    "urls_jeff": {"jeff": jeff_endf_details},
}
# The chain files are tracked in the repository and served from main, but are
# left out of the installed package, so they are looked for in the checkout.
DEPLETION = Path(__file__).parents[1] / "src" / "openmc_data" / "depletion"


@pytest.mark.parametrize("name", REGISTRIES)
def test_every_registry_release_is_listed(name):
    for library, releases in REGISTRIES[name].items():
        for release in releases:
            assert join(library, release) in ALL


def test_split_and_join():
    assert split("endf-b8.1") == ("endf", "b8.1")
    assert split("fendl-3.2c") == ("fendl", "3.2c")
    assert join("tendl", "2023") == "tendl-2023"
    for name in ALL:
        assert join(*split(name)) == name
    for bad in ("endf-viii.1", "endf", "jeff-4.1", "foo-1.0", "4.0"):
        with pytest.raises(ValueError):
            split(bad)


def test_available_keeps_central_order():
    registry = {"tendl": {"2023": {}}, "endf": {"b8.1": {"decay": 1}, "b7.1": {}}}
    assert available(registry) == ["endf-b7.1", "endf-b8.1", "tendl-2023"]
    assert available(registry, has="decay") == ["endf-b8.1"]


def test_chain_filename():
    assert (chain_filename("tendl-2023", "endf-b8.0", "endf-b8.0", "FNS")
            == "chain_n-tendl-2023_decay-endf-b8.0_fy-endf-b8.0_fns.xml")
    assert (chain_filename("jeff-4.0", "jeff-4.0", "jeff-4.0")
            == "chain_n-jeff-4.0_decay-jeff-4.0_fy-jeff-4.0.xml")


def test_hosted_chains_exist():
    for neutron, decay, fission_yields, options in HOSTED:
        assert {neutron, decay, fission_yields} <= set(ALL)
        for option in options:
            assert (DEPLETION / chain_filename(neutron, decay, fission_yields, option)).is_file()


def test_hosted_chains_are_unique_and_match_filenames():
    seen = set()
    for library, releases in all_chain_release_details.items():
        for release, chains in releases.items():
            for chain in chains:
                key = (library, release, chain["decay"], chain["fission_yields"],
                       chain["branching_ratios"])
                assert key not in seen
                seen.add(key)
                assert chain["filename"] == chain_filename(
                    f"{library}-{release}", chain["decay"], chain["fission_yields"],
                    chain["branching_ratios"])
                assert chain["url"] == HOSTED_URL + chain["filename"]
