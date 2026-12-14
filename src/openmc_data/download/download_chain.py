#!/usr/bin/env python3

"""
Downloads a preprocessed chain file in xml format for use with OpenMC depletion
simulations.
"""

import argparse
from pathlib import Path

from openmc_data.libraries import available, split
from openmc_data.urls_xml import all_chain_release_details
from openmc_data.utils import download


CHOICES = available(all_chain_release_details)
BRANCHING_RATIOS = ("None", "SFR", "PWR", "FNS", "FNS-ORIGEN")


class CustomFormatter(
    argparse.ArgumentDefaultsHelpFormatter, argparse.RawDescriptionHelpFormatter
):
    pass


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        prog="download_chain",
        description=__doc__,
        formatter_class=CustomFormatter,
        epilog="example: download_chain tendl-2023 -b FNS",
    )
    parser.add_argument(
        "library",
        choices=CHOICES,
        metavar="library",
        help="The library and release of the chain's neutron data, one of "
        f"{', '.join(CHOICES)}",
    )
    parser.add_argument(
        "-b",
        "--branching_ratios",
        choices=BRANCHING_RATIOS,
        default="FNS",
        help="The branching ratios applied to the chain file. None, SFR (sodium "
             "fast reactor) and PWR (pressurized water reactor) are available for "
             "every library. FNS (fusion neutron source) is available "
             "for the tendl releases, endf-b8.1, jeff-4.0 and jendl-5.0, with "
             "branching ratios for the production of metastable states collapsed "
             "from the library's own isomeric production data with a fusion "
             "spectrum. FNS-ORIGEN is an earlier tendl-2017 and tendl-2019 "
             "chain whose branching ratios come from ORIGEN rather than from TENDL. "
             "The endf, jeff and jendl chains use only their own library. The tendl "
             "chains use decay data and neutron induced fission yields "
             "from ENDF/B-VIII.0. To take the decay data or fission yields from "
             "another library, generate your own chain file with the "
             "generate_chain command line tool.",
    )
    parser.add_argument(
        "-d",
        "--destination",
        type=Path,
        default=None,
        help="Directory to save the chain file in",
    )
    parser.add_argument(
        "-f",
        "--filename",
        type=Path,
        default=None,
        help="Filename for the xml chain file. Defaults to a name that gives the "
             "source of its data and its branching ratios, for example "
             "chain_n-tendl-2023_decay-endf-b8.0_fy-endf-b8.0_fns.xml",
    )
    args = parser.parse_args(argv)

    library, release = split(args.library)
    options = all_chain_release_details[library][release]
    if args.branching_ratios not in options:
        parser.error(
            f"branching ratios {args.branching_ratios} are not available for "
            f"{args.library}, options are {', '.join(options)}"
        )
    return args


def main(argv=None):
    args = parse_args(argv)

    library, release = split(args.library)
    details = all_chain_release_details[library][release][args.branching_ratios]["chain"]

    filename = args.filename
    if filename is None:
        filename = Path(details["filename"])
        print(f"Using default filename {filename}")

    download(
        details["url"],
        output_path=args.destination,
        output_filename=filename,
    )


if __name__ == "__main__":
    main()
