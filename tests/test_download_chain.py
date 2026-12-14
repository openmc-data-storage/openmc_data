"""Offline tests for download_chain: nothing is downloaded."""

from pathlib import Path

import pytest

from openmc_data.download import download_chain
from openmc_data.urls_xml import HOSTED_URL

JEFF = ["--decay-data", "jeff-4.0", "--fission-yields", "jeff-4.0"]
ENDF = ["--decay-data", "endf-b8.1", "--fission-yields", "endf-b8.1"]


def test_choices():
    assert download_chain.CHOICES == [
        "endf-b7.1", "endf-b8.0", "endf-b8.1", "jeff-3.3", "jeff-4.0", "jendl-5.0",
        "tendl-2015", "tendl-2017", "tendl-2019", "tendl-2021", "tendl-2023", "tendl-2025",
    ]


@pytest.mark.parametrize(
    "argv, message",
    [
        (["tendl-2023"], "tendl-2023 has no decay data of its own"),
        (["tendl-2023", "--decay-data", "jeff-4.0"], "tendl-2023 has no fission yields of its own"),
        (["tendl-2023", "--decay-data", "endf-b8.0", "--fission-yields", "endf-b8.0"],
         "no tendl-2023 chain is hosted with --decay-data endf-b8.0"),
        (["tendl-2023", "--decay-data", "jeff-4.0", "--fission-yields", "endf-b8.1"],
         "no tendl-2023 chain is hosted with --decay-data jeff-4.0 --fission-yields endf-b8.1"),
        (["jeff-4.0", "--decay-data", "endf-b8.0"], "no jeff-4.0 chain is hosted"),
    ],
)
def test_explains_what_is_hosted(capsys, argv, message):
    with pytest.raises(SystemExit) as exit:
        download_chain.parse_args(argv)
    assert exit.value.code == 2
    err = capsys.readouterr().err
    assert message in err
    assert "hosted" in err


def test_tendl_error_lists_both_sources(capsys):
    with pytest.raises(SystemExit):
        download_chain.parse_args(["tendl-2023"])
    err = capsys.readouterr().err
    assert "--decay-data jeff-4.0 --fission-yields jeff-4.0" in err
    assert "--decay-data endf-b8.1 --fission-yields endf-b8.1" in err


@pytest.mark.parametrize(
    "argv",
    [[], ["tendl"], ["2023"], ["endf-viii.1"], ["tendl-2017", *JEFF, "-b", "FNS-ORIGEN"],
     ["-l", "tendl", "-r", "2023"], ["tendl-2023", "--decay-data", "tendl-2025"]],
)
def test_rejects_bad_arguments(argv):
    with pytest.raises(SystemExit):
        download_chain.parse_args(argv)


@pytest.mark.parametrize(
    "argv, filename",
    [
        (["tendl-2023", *JEFF], "chain_n-tendl-2023_decay-jeff-4.0_fy-jeff-4.0_fns.xml"),
        (["tendl-2015", *ENDF, "-b", "PWR"], "chain_n-tendl-2015_decay-endf-b8.1_fy-endf-b8.1_pwr.xml"),
        (["endf-b8.0"], "chain_n-endf-b8.0_decay-endf-b8.0_fy-endf-b8.0_fns.xml"),
        (["endf-b7.1", "-b", "None"], "chain_n-endf-b7.1_decay-endf-b7.1_fy-endf-b7.1.xml"),
        (["jeff-3.3", "-b", "SFR"], "chain_n-jeff-3.3_decay-jeff-3.3_fy-jeff-3.3_sfr.xml"),
    ],
)
def test_downloads_chain(monkeypatch, argv, filename):
    calls = []
    monkeypatch.setattr(download_chain, "download",
                        lambda url, **kwargs: calls.append((url, kwargs)))
    download_chain.main(argv)
    (url, kwargs), = calls
    assert url == HOSTED_URL + filename
    assert kwargs["output_filename"] == Path(filename)


def test_filename_option(monkeypatch):
    calls = []
    monkeypatch.setattr(download_chain, "download",
                        lambda url, **kwargs: calls.append((url, kwargs)))
    download_chain.main(["jeff-4.0", "-b", "PWR", "-f", "mine.xml"])
    (url, kwargs), = calls
    assert url.endswith("/chain_n-jeff-4.0_decay-jeff-4.0_fy-jeff-4.0_pwr.xml")
    assert kwargs["output_filename"] == Path("mine.xml")
