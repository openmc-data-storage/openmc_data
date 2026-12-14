#!/usr/bin/env python3

"""Fetch JENDL evaluations for generate_chain."""

import ssl
from urllib.parse import urljoin

from openmc_data.utils import apply_updates, download, extract
from openmc_data import all_decay_release_details


def get_files(release, sublibrary, download_dir, endf_dir):
    """Download and extract one sublibrary and return its ENDF files.

    The corrected neutron evaluations listed as updates are applied over the
    original release.
    """
    details = all_decay_release_details["jendl"][release][sublibrary]
    if sublibrary == "neutron":
        for name in details["compressed_files"] + details.get("updates", []):
            download(
                urljoin(details["base_url"], name),
                context=ssl._create_unverified_context(),
                output_path=download_dir,
            )
        extract(
            compressed_files=[download_dir / f for f in details["compressed_files"]],
            extraction_dir=endf_dir,
            del_compressed_file=False,
        )
        apply_updates([download_dir / f for f in details.get("updates", [])],
                      (endf_dir / details["endf_files"]).parent)
        return sorted(endf_dir.glob(details["endf_files"]))

    for base_url, name in zip(details["base_url"], details["compressed_files"]):
        downloaded_file = download(url=urljoin(base_url, name), output_path=download_dir)
        extract([downloaded_file], endf_dir)
    return sorted(endf_dir.rglob(details[f"{sublibrary}_files"]))
