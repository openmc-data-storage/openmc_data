"""Offline tests for generate_chain: the library generators are not run."""

import importlib

import pytest

pytest.importorskip("openmc")

from openmc_data import all_decay_release_details
from openmc_data.depletion import generate_chain


def test_choices_cover_every_release():
    assert generate_chain.CHOICES == [
        f"{library}-{release}"
        for library in ("endf", "jeff", "jendl", "tendl")
        for release in all_decay_release_details[library]
    ]
    assert {"endf-b8.1", "jeff-4.0", "jendl-5.0", "tendl-2023"} <= set(generate_chain.CHOICES)


@pytest.mark.parametrize("choice", generate_chain.CHOICES)
def test_release_accepted_by_library_generator(choice):
    library, release = choice.split("-", 1)
    module = importlib.import_module(f"openmc_data.depletion.generate_{library}_chain")
    assert module.parse_args(["--release", release]).release == release


@pytest.mark.parametrize(
    "argv, library, expected",
    [
        (["endf-b8.1"], "endf", ["--release", "b8.1"]),
        (["jeff-4.0", "-d", "out.xml"], "jeff", ["--release", "4.0", "-d", "out.xml"]),
        (["jendl-5.0"], "jendl", ["--release", "5.0"]),
        (
            ["tendl-2023", "--decay-data-lib", "endf-b8.0"],
            "tendl",
            ["--release", "2023", "--decay-data-lib", "endf-b8.0"],
        ),
    ],
)
def test_dispatches_to_library_generator(monkeypatch, argv, library, expected):
    module = importlib.import_module(f"openmc_data.depletion.generate_{library}_chain")
    calls = []
    monkeypatch.setattr(module, "main", calls.append)
    generate_chain.main(argv)
    assert calls == [expected]


@pytest.mark.parametrize(
    "argv",
    [["jeff-4.1"], ["4.0"], ["tendl-2023", "-r", "2019"], ["tendl-2023", "--release=2019"], []],
)
def test_rejects_bad_arguments(argv):
    with pytest.raises(SystemExit):
        generate_chain.parse_args(argv)
