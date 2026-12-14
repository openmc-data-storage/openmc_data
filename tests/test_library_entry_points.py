"""Offline tests for convert_library, generate_library and download_library."""

import contextlib
import importlib
import io

import pytest

pytest.importorskip("openmc")

from openmc_data.convert import convert_library
from openmc_data.download import download_library
from openmc_data.generate import generate_library
from openmc_data.libraries import ALL

ENTRY_POINTS = {
    "convert_library": convert_library.main,
    "generate_library": generate_library.main,
    "download_library": download_library.main,
}
SCRIPTS = [
    pytest.param(main, name, module, takes_release, id=f"{prog}-{name}")
    for prog, main in ENTRY_POINTS.items()
    for name, (module, takes_release) in main.scripts.items()
]


def test_choices_are_central_and_ordered():
    for main in ENTRY_POINTS.values():
        names = list(main.scripts)
        assert names == [n for n in ALL if n in names]


@pytest.mark.parametrize("main, name, module, takes_release", SCRIPTS)
def test_library_script_accepts_release(main, name, module, takes_release):
    # the script for each library must accept the release it is given
    script = importlib.import_module(module)
    argv = (["--release", name.split("-", 1)[1]] if takes_release else []) + ["--help"]
    with contextlib.redirect_stdout(io.StringIO()), pytest.raises(SystemExit) as exit:
        script.main(argv)
    assert exit.value.code == 0


@pytest.mark.parametrize(
    "main, argv, module, expected",
    [
        (convert_library.main, ["jeff-4.0", "-t", "293"], "openmc_data.convert.convert_jeff",
         ["--release", "4.0", "-t", "293"]),
        (convert_library.main, ["endf-b7.1", "--cleanup"], "openmc_data.convert.convert_endf",
         ["--cleanup"]),
        (generate_library.main, ["endf-b8.1", "-p", "photon"], "openmc_data.generate.generate_endf",
         ["--release", "b8.1", "-p", "photon"]),
        (generate_library.main, ["fendl-3.2c"], "openmc_data.generate.generate_fendl",
         ["--release", "3.2c"]),
        (download_library.main, ["tendl-2021", "-d", "data"], "openmc_data.download.download_tendl",
         ["--release", "2021", "-d", "data"]),
    ],
)
def test_dispatches_to_library_script(monkeypatch, main, argv, module, expected):
    calls = []
    monkeypatch.setattr(importlib.import_module(module), "main", calls.append)
    main(argv)
    assert calls == [expected]


@pytest.mark.parametrize(
    "main, argv",
    [
        (convert_library.main, []),
        (convert_library.main, ["jeff"]),
        (convert_library.main, ["4.0"]),
        (convert_library.main, ["jeff-4.1"]),
        (convert_library.main, ["jendl-5.0"]),  # no converter for JENDL
        (generate_library.main, ["tendl-2021"]),  # converted, not generated
        (generate_library.main, ["endf-viii.1"]),
        (convert_library.main, ["-t", "293", "jeff-4.0"]),  # library must come first
        (convert_library.main, ["jeff-4.0", "-r", "3.3"]),
        (download_library.main, ["endf-b8.1", "--release=b8.0"]),
        (generate_library.main, ["endf-b8.1", "--rel", "b7.1"]),
        (generate_library.main, ["endf-b8.1", "--rel=b7.1"]),
        (generate_library.main, ["endf-b8.1", "-rb7.1"]),
    ],
)
def test_rejects_bad_arguments(main, argv):
    with contextlib.redirect_stderr(io.StringIO()), pytest.raises(SystemExit) as exit:
        main(argv)
    assert exit.value.code == 2


def test_help_lists_libraries(capsys):
    with pytest.raises(SystemExit) as exit:
        generate_library.main(["--help"])
    assert exit.value.code == 0
    out = capsys.readouterr().out
    assert "tendl-2025" in out and "generate_library LIBRARY --help" in out


@pytest.mark.parametrize("library", ["cendl", "endf", "fendl", "jendl", "tendl"])
def test_njoy_libraries_take_temperatures_and_jobs(library):
    module = importlib.import_module(f"openmc_data.generate.generate_{library}")
    parse = module.parse_args if hasattr(module, "parse_args") else module.parser.parse_args
    args = parse(["--temperatures", "293.6", "900", "--jobs", "4"])
    assert args.temperatures == [293.6, 900.0] and args.jobs == 4
    assert parse([]).jobs is None
