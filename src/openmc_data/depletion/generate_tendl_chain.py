#!/usr/bin/env python3

"""Fetch TENDL evaluations for generate_chain.

TENDL only has incident neutron data. It has no decay or fission product
yield sublibraries, so these are taken from another library, chosen with
the --decay-data-lib and --fission-yields-lib options of generate_chain.
"""

from urllib.parse import urljoin

from openmc_data.utils import download, extract
from openmc_data import all_decay_release_details


def get_files(release, sublibrary, download_dir, endf_dir):
    """Download and extract the neutron sublibrary and return its ENDF files."""
    details = all_decay_release_details["tendl"][release]
    if sublibrary not in details:
        raise ValueError(f"TENDL has no {sublibrary} sublibrary")
    neutron_dir = endf_dir / "neutron"
    for name in details["neutron"]["compressed_files"]:
        downloaded_file = download(
            url=urljoin(details["neutron"]["base_url"], name),
            output_path=download_dir,
        )
        extract(downloaded_file, neutron_dir)
    return sorted(neutron_dir.rglob("*.tendl"))
