#!/usr/bin/env python3

"""
Generate a depletion chain from TENDL neutron data. TENDL does not contain any
decay or fission product yield (FPY) sublibraries, so these are borrowed from
another library, chosen with --decay-data-lib and --fission-yields-lib. Both
default to JEFF 4.0.
"""

import argparse
from pathlib import Path
from urllib.parse import urljoin

import openmc.deplete as dep

from openmc_data.utils import download, extract
from openmc_data import all_decay_release_details
from openmc_data.depletion import generate_jeff_chain

# The libraries that decay data and fission yields can be taken from, with the
# short name used for them in the default chain filename.
SUBLIBRARIES = {"jeff-4.0": "jeff40", "endf-b8.0": "endf80"}


def parse_args(argv=None):
    parser = argparse.ArgumentParser(prog="generate_tendl_chain",
        description="Generates a OpenMC chain file from TENDL nuclear data files",
    )
    parser.add_argument(
        "--decay-data-lib",
        choices=SUBLIBRARIES,
        default="jeff-4.0",
        help="Library to take the radioactive decay data from",
    )
    parser.add_argument(
        "--fission-yields-lib",
        choices=SUBLIBRARIES,
        default="jeff-4.0",
        help="Library to take the neutron induced fission product yields from",
    )
    parser.add_argument(
        "-r",
        "--release",
        choices=["2015", "2017", "2019", "2021", "2023", "2025"],
        default="2021",
        help="The nuclear data library release "
        "version. The currently supported options are 2015, 2017, 2019, "
        "2021, 2023, and 2025.",
    )
    parser.add_argument(
        "-d",
        "--destination",
        type=Path,
        default=None,
        help="filename of the chain file xml file produced. If left as None then "
        "the filename will be chain_tendl_{release}_{lib}.xml, for example "
        "chain_tendl_2023_endf80.xml, when both sublibraries are from the same "
        "library, or chain_tendl_{release}_decay-{lib}_fy-{lib}.xml otherwise",
    )
    parser.add_argument("--extract", action="store_true", help="Extract tar/zip files")
    parser.add_argument(
        "--no-extract",
        dest="extract",
        action="store_false",
        help="Do not extract tar/zip files",
    )
    parser.set_defaults(extract=True)
    return parser.parse_args(argv)


def get_sublibrary_files(lib, sublibrary, directory):
    """Download a decay or fission yield sublibrary and return its evaluations."""
    library, release = lib.split("-", 1)
    details = all_decay_release_details[library][release][sublibrary]
    if library == "jeff":
        # JEFF tapes hold every material in one file, so they are split up
        tapes = generate_jeff_chain.fetch(details, directory, directory)
        return generate_jeff_chain.materials(tapes)
    for base_url, name in zip(details["base_url"], details["compressed_files"]):
        extract(download(urljoin(base_url, name), output_path=directory), directory)
    return sorted(directory.rglob("*.endf"))


def main(argv=None):
    args = parse_args(argv)

    library_name = "tendl"

    cwd = Path.cwd()

    endf_files_dir = cwd.joinpath("-".join([library_name, args.release, "endf"]))
    download_path = cwd.joinpath("-".join([library_name, args.release, "download"]))

    neutron_dir = endf_files_dir / "neutron"
    decay_dir = endf_files_dir / "decay"
    nfy_dir = endf_files_dir / "nfy"

    neutron_details = all_decay_release_details[library_name][args.release]["neutron"]

    # ==========================================================================
    # Incident neutron data
    for f in neutron_details["compressed_files"]:
        downloaded_file = download(
            url=urljoin(neutron_details["base_url"], f),
            output_path=download_path,
        )

        extract(downloaded_file, neutron_dir)

    neutron_files = list(neutron_dir.rglob("*.tendl"))

    # ==========================================================================
    # Decay and fission product yield data
    decay_files = get_sublibrary_files(args.decay_data_lib, "decay", decay_dir)
    nfy_files = get_sublibrary_files(args.fission_yields_lib, "nfy", nfy_dir)

    chain = dep.Chain.from_endf(
        decay_files, nfy_files, neutron_files, reactions=dep.chain.REACTIONS.keys()
    )

    if args.destination is None:
        decay_lib = SUBLIBRARIES[args.decay_data_lib]
        nfy_lib = SUBLIBRARIES[args.fission_yields_lib]
        if decay_lib == nfy_lib:
            suffix = decay_lib
        else:
            suffix = f"decay-{decay_lib}_fy-{nfy_lib}"
        args.destination = f"chain_{library_name}_{args.release}_{suffix}.xml"

    chain.export_to_xml(args.destination)
    print(f"Chain file written to {args.destination}")


if __name__ == "__main__":
    main()
