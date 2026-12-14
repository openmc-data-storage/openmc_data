"""Offline tests for generate_chain: nothing is downloaded."""

import importlib
from pathlib import Path
from unittest.mock import Mock

import pytest

pytest.importorskip("openmc")

from openmc_data import all_decay_release_details
from openmc_data.depletion import generate_chain


def test_choices():
    assert generate_chain.CHOICES == [
        f"{library}-{release}"
        for library in ("endf", "jeff", "jendl", "tendl")
        for release in all_decay_release_details[library]
    ]
    # TENDL has neutron data only, so it can not supply decay data or yields
    for choices in (generate_chain.DECAY_CHOICES, generate_chain.NFY_CHOICES):
        assert "jeff-4.0" in choices and "endf-b8.1" in choices
        assert not any(c.startswith("tendl") for c in choices)


@pytest.mark.parametrize("choice", generate_chain.CHOICES)
def test_every_library_has_a_fetcher(choice):
    library, _ = choice.split("-", 1)
    module = importlib.import_module(f"openmc_data.depletion.generate_{library}_chain")
    assert callable(module.get_files)


@pytest.mark.parametrize(
    "argv",
    [
        ["jeff-4.1"],
        ["4.0"],
        [],
        ["tendl-2023"],
        ["tendl-2023", "--decay-data-lib", "endf-b8.0"],
        ["tendl-2023", "--fission-yields-lib", "endf-b8.0"],
        ["tendl-2023", "--decay-data-lib", "tendl-2025", "--fission-yields-lib", "endf-b8.0"],
        ["jeff-4.0", "--decay-data-lib", "endf-b8.0", "--decay", "decay.endf"],
        ["jeff-4.0", "-r", "3.3"],
    ],
)
def test_rejects_bad_arguments(argv):
    with pytest.raises(SystemExit):
        generate_chain.parse_args(argv)


@pytest.mark.parametrize(
    "argv, filename",
    [
        (["endf-b8.1"], "chain_n-endf-b8.1_decay-endf-b8.1_fy-endf-b8.1.xml"),
        (["jeff-4.0"], "chain_n-jeff-4.0_decay-jeff-4.0_fy-jeff-4.0.xml"),
        (["tendl-2023", "--decay-data-lib", "endf-b8.0", "--fission-yields-lib", "endf-b8.0"],
         "chain_n-tendl-2023_decay-endf-b8.0_fy-endf-b8.0.xml"),
        (["tendl-2023", "--decay-data-lib", "endf-b8.0", "--fission-yields-lib", "jeff-4.0"],
         "chain_n-tendl-2023_decay-endf-b8.0_fy-jeff-4.0.xml"),
        (["jendl-5.0", "--decay-data-lib", "endf-b8.1"],
         "chain_n-jendl-5.0_decay-endf-b8.1_fy-jendl-5.0.xml"),
        (["tendl-2023", "--decay", "a.endf", "--fpy", "b.endf"],
         "chain_n-tendl-2023_decay-local_fy-local.xml"),
    ],
)
def test_default_filename(argv, filename):
    assert generate_chain.default_filename(generate_chain.parse_args(argv)) == filename


@pytest.mark.parametrize(
    "argv, expected",
    [
        (["jeff-4.0"], [("jeff-4.0", "neutron"), ("jeff-4.0", "decay"), ("jeff-4.0", "nfy")]),
        (["tendl-2023", "--decay-data-lib", "endf-b8.0", "--fission-yields-lib", "jeff-4.0"],
         [("tendl-2023", "neutron"), ("endf-b8.0", "decay"), ("jeff-4.0", "nfy")]),
        (["jendl-5.0", "--fission-yields-lib", "endf-b8.1"],
         [("jendl-5.0", "neutron"), ("jendl-5.0", "decay"), ("endf-b8.1", "nfy")]),
    ],
)
def test_sublibraries_come_from_chosen_library(monkeypatch, tmp_path, argv, expected):
    monkeypatch.chdir(tmp_path)
    calls = []

    def get_files(lib, sublibrary):
        calls.append((lib, sublibrary))
        return [f"{lib}/{sublibrary}"]

    from_endf = Mock()
    monkeypatch.setattr(generate_chain, "get_files", get_files)
    monkeypatch.setattr(generate_chain.openmc.deplete.Chain, "from_endf", from_endf)
    generate_chain.main(argv)

    assert calls == expected
    kwargs = from_endf.call_args.kwargs
    assert kwargs["neutron_files"] == [f"{expected[0][0]}/neutron"]
    assert kwargs["decay_files"] == [f"{expected[1][0]}/decay"]
    assert kwargs["fpy_files"] == [f"{expected[2][0]}/nfy"]


def test_local_files_are_not_downloaded(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    get_files = Mock(return_value=["neutron"])
    from_endf = Mock()
    monkeypatch.setattr(generate_chain, "get_files", get_files)
    monkeypatch.setattr(generate_chain.openmc.deplete.Chain, "from_endf", from_endf)
    generate_chain.main(["tendl-2023", "--decay", "d.endf", "--fpy", "y.endf", "-d", "out.xml"])

    get_files.assert_called_once_with("tendl-2023", "neutron")
    assert from_endf.call_args.kwargs["decay_files"] == [Path("d.endf")]
    from_endf.return_value.export_to_xml.assert_called_once_with(Path("out.xml"))


def test_get_files_uses_library_directories(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("openmc_data.depletion.generate_endf_chain")
    fetch = Mock(return_value=["file"])
    monkeypatch.setattr(module, "get_files", fetch)
    assert generate_chain.get_files("endf-b8.0", "decay") == ["file"]
    fetch.assert_called_once_with(
        "b8.0", "decay", tmp_path / "endf-b8.0-download", tmp_path / "endf-b8.0-endf"
    )
    fetch.return_value = []
    with pytest.raises(IOError):
        generate_chain.get_files("endf-b8.0", "decay")
