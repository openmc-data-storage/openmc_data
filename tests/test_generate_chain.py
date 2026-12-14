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
        ["tendl-2023", "--decay-data", "endf-b8.0"],
        ["tendl-2023", "--fission-yields", "endf-b8.0"],
        ["tendl-2023", "--decay-data", "tendl-2025", "--fission-yields", "endf-b8.0"],
        ["jeff-4.0", "--decay-data", "endf-b8.0", "--decay-files", "decay.endf"],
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
        (["tendl-2023", "--decay-data", "endf-b8.0", "--fission-yields", "endf-b8.0"],
         "chain_n-tendl-2023_decay-endf-b8.0_fy-endf-b8.0.xml"),
        (["tendl-2023", "--decay-data", "endf-b8.0", "--fission-yields", "jeff-4.0"],
         "chain_n-tendl-2023_decay-endf-b8.0_fy-jeff-4.0.xml"),
        (["jendl-5.0", "--decay-data", "endf-b8.1"],
         "chain_n-jendl-5.0_decay-endf-b8.1_fy-jendl-5.0.xml"),
        (["tendl-2023", "--decay-files", "a.endf", "--fission-yields-files", "b.endf"],
         "chain_n-tendl-2023_decay-local_fy-local.xml"),
    ],
)
def test_default_filename(argv, filename):
    assert generate_chain.default_filename(generate_chain.parse_args(argv)) == filename


@pytest.mark.parametrize(
    "argv, expected",
    [
        (["jeff-4.0"], [("jeff-4.0", "neutron"), ("jeff-4.0", "decay"), ("jeff-4.0", "nfy")]),
        (["tendl-2023", "--decay-data", "endf-b8.0", "--fission-yields", "jeff-4.0"],
         [("tendl-2023", "neutron"), ("endf-b8.0", "decay"), ("jeff-4.0", "nfy")]),
        (["jendl-5.0", "--fission-yields", "endf-b8.1"],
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


def record(text, mat, mf, mt):
    return f"{text:<66}{mat:4d}{mf:2d}{mt:3d}{0:5d}\n"


def material(mat):
    # a minimal material: one section that the ENDF reader keeps as text
    return (record(" 1.000000+0", mat, 1, 999) + record("", mat, 1, 0)
            + record("", mat, 0, 0) + record("", 0, 0, 0))


# a tape of two materials with no tape identifier record, like the JEFF tapes
TAPE = material(9228) + material(9437) + record("", -1, 0, 0)


@pytest.mark.filterwarnings("ignore:MF=1, MT=999 ignored")
def test_local_files_are_not_downloaded_and_tapes_are_split(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "decay.txt").write_text(TAPE)
    yields = tmp_path / "yields"
    yields.mkdir()
    (yields / "a.endf").write_text(TAPE)
    get_files = Mock(return_value=["neutron"])
    from_endf = Mock()
    monkeypatch.setattr(generate_chain, "get_files", get_files)
    monkeypatch.setattr(generate_chain.openmc.deplete.Chain, "from_endf", from_endf)
    generate_chain.main(["tendl-2023", "--decay-files", "decay.txt",
                         "--fission-yields-files", "yields", "-d", "out.xml"])

    get_files.assert_called_once_with("tendl-2023", "neutron")
    kwargs = from_endf.call_args.kwargs
    # every material of each tape, not only the first
    assert [ev.MAT for ev in kwargs["decay_files"]] == [9228, 9437]
    assert [ev.MAT for ev in kwargs["fpy_files"]] == [9228, 9437]
    from_endf.return_value.export_to_xml.assert_called_once_with(Path("out.xml"))


def test_missing_local_file_is_an_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        generate_chain.local_files([tmp_path / "missing.endf"])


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


@pytest.mark.parametrize(
    "branching, filename",
    [
        (["-b", "SFR"], "chain_n-endf-b8.1_decay-endf-b8.1_fy-endf-b8.1_sfr.xml"),
        (["-b", "pwr"], "chain_n-endf-b8.1_decay-endf-b8.1_fy-endf-b8.1_pwr.xml"),
        (["-b", "None"], "chain_n-endf-b8.1_decay-endf-b8.1_fy-endf-b8.1.xml"),
        (["-b", "{json}"], "chain_n-endf-b8.1_decay-endf-b8.1_fy-endf-b8.1_fns.xml"),
    ],
)
def test_branching_ratios_in_default_filename(tmp_path, branching, filename):
    json_file = tmp_path / "fns.json"
    json_file.write_text("{}")
    branching = [str(json_file) if b == "{json}" else b for b in branching]
    args = generate_chain.parse_args(["endf-b8.1", *branching])
    assert generate_chain.default_filename(args) == filename


def test_unknown_branching_ratios_rejected(tmp_path):
    with pytest.raises(SystemExit):
        generate_chain.parse_args(["endf-b8.1", "-b", str(tmp_path / "missing.json")])


@pytest.mark.parametrize("branching, applied", [("None", False), ("PWR", True)])
def test_branching_ratios_applied_before_writing(monkeypatch, tmp_path, branching, applied):
    from openmc_data.depletion import add_branching_ratios
    monkeypatch.chdir(tmp_path)
    calls = []
    from_endf = Mock()
    monkeypatch.setattr(generate_chain, "get_files", lambda lib, sub: [f"{lib}/{sub}"])
    monkeypatch.setattr(generate_chain.openmc.deplete.Chain, "from_endf", from_endf)
    monkeypatch.setattr(add_branching_ratios, "apply_branching_ratios",
                        lambda chain, ratios: calls.append((chain, ratios)))
    generate_chain.main(["jeff-4.0", "-b", branching])
    assert calls == ([(from_endf.return_value, "PWR")] if applied else [])
    suffix = "_pwr" if applied else ""
    from_endf.return_value.export_to_xml.assert_called_once_with(
        f"chain_n-jeff-4.0_decay-jeff-4.0_fy-jeff-4.0{suffix}.xml")


def test_directories_only_give_endf_files(tmp_path):
    (tmp_path / "dec-001_H_003.endf").write_text(TAPE)
    (tmp_path / "README.txt").write_text("ENDF/B decay sublibrary\nsee the release notes\n")
    (tmp_path / "notes.pdf").write_bytes(b"%PDF-1.4\x00\x01")
    assert generate_chain.local_files([tmp_path]) == [tmp_path / "dec-001_H_003.endf"]
    # a file named explicitly is used as given
    assert generate_chain.local_files([tmp_path / "README.txt"]) == [tmp_path / "README.txt"]
