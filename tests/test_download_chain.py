"""Offline tests for download_chain: nothing is downloaded."""

from pathlib import Path

import pytest

from openmc_data.download import download_chain


def test_choices():
    assert download_chain.CHOICES == [
        "endf-b7.1", "endf-b8.0", "endf-b8.1", "jeff-4.0", "jendl-5.0",
        "tendl-2017", "tendl-2019", "tendl-2023", "tendl-2025",
    ]


@pytest.mark.parametrize(
    "argv",
    [[], ["tendl"], ["2023"], ["endf-viii.1"], ["endf-b8.0"], ["endf-b8.0", "-b", "FNS"],
     ["tendl-2023", "-b", "FNS-ORIGEN"], ["-l", "tendl", "-r", "2023"]],
)
def test_rejects_bad_arguments(argv):
    with pytest.raises(SystemExit):
        download_chain.parse_args(argv)


@pytest.mark.parametrize(
    "argv, url_end, filename",
    [
        (["tendl-2023"], "/chain_n-tendl-2023_decay-endf-b8.0_fy-endf-b8.0_fns.xml",
         "chain_n-tendl-2023_decay-endf-b8.0_fy-endf-b8.0_fns.xml"),
        (["endf-b8.0", "-b", "None"], "/chain_n-endf-b8.0_decay-endf-b8.0_fy-endf-b8.0.xml",
         "chain_n-endf-b8.0_decay-endf-b8.0_fy-endf-b8.0.xml"),
        (["tendl-2019", "-b", "FNS-ORIGEN"], "/fns_spectrum.chain.xml",
         "chain_n-tendl-2019_decay-endf-b8.0_fy-endf-b8.0_fns-origen.xml"),
        (["jeff-4.0", "-b", "PWR", "-f", "mine.xml"], "/chain_n-jeff-4.0_decay-jeff-4.0_fy-jeff-4.0_pwr.xml",
         "mine.xml"),
    ],
)
def test_downloads_chain(monkeypatch, argv, url_end, filename):
    calls = []
    monkeypatch.setattr(download_chain, "download",
                        lambda url, **kwargs: calls.append((url, kwargs)))
    download_chain.main(argv)
    (url, kwargs), = calls
    assert url.endswith(url_end)
    assert kwargs["output_filename"] == Path(filename)
