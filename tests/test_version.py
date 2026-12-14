"""The version of a source checkout comes from the repository's git tags."""

import importlib
import importlib.metadata
import sys
import types
from pathlib import Path

import openmc_data


def reload_without_install(monkeypatch, get_version):
    def not_installed(name):
        raise importlib.metadata.PackageNotFoundError(name)
    monkeypatch.setattr(importlib.metadata, "version", not_installed)
    monkeypatch.setitem(sys.modules, "setuptools_scm",
                        types.SimpleNamespace(get_version=get_version))
    try:
        return importlib.reload(openmc_data).__version__
    finally:
        monkeypatch.undo()
        importlib.reload(openmc_data)


def test_version_from_repository_root(monkeypatch):
    calls = []

    def get_version(root, relative_to):
        calls.append((Path(relative_to).parent / root).resolve())
        return "9.9.9"

    assert reload_without_install(monkeypatch, get_version) == "9.9.9"
    # two directories above src/openmc_data/__init__.py, the repository root of
    # a source checkout, rather than src/
    assert calls[0] == Path(openmc_data.__file__).resolve().parents[2]


def test_version_without_git_metadata(monkeypatch):
    def get_version(root, relative_to):
        raise LookupError("no git metadata")

    assert reload_without_install(monkeypatch, get_version) == "develop"
