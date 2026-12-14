"""Offline tests for combine_libraries, on small fake HDF5 libraries."""

from pathlib import Path

import pytest

pytest.importorskip("openmc")
h5py = pytest.importorskip("h5py")

import numpy as np
import openmc.data

from openmc_data.other import combine_libraries
from openmc_data.other.combine_libraries import library_spec
from openmc_data.utils import add_provenance


def make_library(directory, source, entries):
    """A cross_sections.xml listing one fake .h5 file per (type, material)."""
    directory.mkdir()
    library = openmc.data.DataLibrary()
    for kind, material in entries:
        path = directory / f"{material}.h5"
        with h5py.File(path, "w") as f:
            f.attrs["filetype"] = np.bytes_(f"data_{kind}")
            f.create_group(material)
        library.register_file(path)
    xml = directory / "cross_sections.xml"
    library.export_to_xml(xml)
    add_provenance(xml, source)
    return xml


@pytest.fixture
def libraries(tmp_path):
    jeff = make_library(tmp_path / "jeff", "JEFF-4.0",
                        [("neutron", "Fe56"), ("thermal", "c_H_in_H2O")])
    endf = make_library(tmp_path / "endf", "ENDF/B-VIII.1",
                        [("neutron", "Fe56"), ("neutron", "Li6"), ("photon", "Fe"),
                         ("thermal", "c_Graphite")])
    return jeff, endf


def combined(path):
    library = openmc.data.DataLibrary.from_xml(path)
    return sorted((entry["type"], entry["materials"][0], Path(entry["path"]).parent.name)
                  for entry in library.libraries)


def test_preference_order(monkeypatch, tmp_path, libraries):
    monkeypatch.chdir(tmp_path)
    jeff, endf = libraries
    combine_libraries.main(["-l", str(jeff), str(endf), "-o", "all.xml"])
    assert combined(tmp_path / "all.xml") == [
        ("neutron", "Fe56", "jeff"),       # from the first library, not repeated
        ("neutron", "Li6", "endf"),        # only the second has it
        ("photon", "Fe", "endf"),
        ("thermal", "c_Graphite", "endf"),
        ("thermal", "c_H_in_H2O", "jeff"),
    ]


def test_types_taken_from_a_library(monkeypatch, tmp_path, libraries):
    monkeypatch.chdir(tmp_path)
    jeff, endf = libraries
    combine_libraries.main(["-l", str(jeff), f"{endf}:photon", "-o", "jeff_photon.xml"])
    assert combined(tmp_path / "jeff_photon.xml") == [
        ("neutron", "Fe56", "jeff"),
        ("photon", "Fe", "endf"),
        ("thermal", "c_H_in_H2O", "jeff"),
    ]
    text = (tmp_path / "jeff_photon.xml").read_text()
    assert "JEFF-4.0 + ENDF/B-VIII.1" in text
    assert "1) 1 neutron, 1 thermal from JEFF-4.0" in text
    assert "2) 1 photon from ENDF/B-VIII.1" in text


def test_copy_into_destination(tmp_path, libraries):
    jeff, endf = libraries
    combine_libraries.main(["-l", str(jeff), f"{endf}:photon", "-d", str(tmp_path / "out")])
    assert sorted(p.name for p in (tmp_path / "out").iterdir()) == [
        "Fe.h5", "Fe56.h5", "c_H_in_H2O.h5", "cross_sections.xml"]


def test_overwriting_an_input_keeps_its_provenance(monkeypatch, tmp_path, libraries):
    jeff, endf = libraries
    monkeypatch.chdir(endf.parent)
    combine_libraries.main(["-l", str(jeff), str(endf), "-o", endf.name])
    assert "JEFF-4.0 + ENDF/B-VIII.1" in endf.read_text()


@pytest.mark.parametrize("text, path, types", [
    ("lib/cross_sections.xml", "lib/cross_sections.xml", None),
    ("lib/cross_sections.xml:photon", "lib/cross_sections.xml", {"photon"}),
    ("lib/cross_sections.xml:neutron,thermal", "lib/cross_sections.xml", {"neutron", "thermal"}),
    ("C:\\data\\cross_sections.xml", "C:\\data\\cross_sections.xml", None),
    ("lib/cross_sections.xml:gamma", "lib/cross_sections.xml:gamma", None),
])
def test_library_spec(text, path, types):
    assert library_spec(text) == (Path(path), types)
