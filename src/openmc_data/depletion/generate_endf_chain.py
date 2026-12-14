#!/usr/bin/env python3

"""Fetch ENDF/B evaluations for generate_chain."""

from urllib.parse import urljoin

from openmc_data.utils import download, extract
from openmc_data import all_decay_release_details


SUBDIRECTORIES = {"neutron": "neutrons", "decay": "decay", "nfy": "nfy"}

# Erroneous Be7 evaluations in ENDF/B-VII.1 that can cause problems
EXCLUDED = {"b7.1": {"dec-004_Be_007.endf", "n-004_Be_007.endf"}}


def get_files(release, sublibrary, download_dir, endf_dir):
    """Download and extract one sublibrary and return its ENDF files."""
    details = all_decay_release_details["endf"][release][sublibrary]
    extract_dir = endf_dir / SUBDIRECTORIES[sublibrary]
    for base_url, name in zip(details["base_url"], details["compressed_files"]):
        downloaded_file = download(url=urljoin(base_url, name), output_path=download_dir)
        extract(downloaded_file, extract_dir)
    excluded = EXCLUDED.get(release, set())
    return [p for p in sorted(extract_dir.rglob("*endf")) if p.name not in excluded]
