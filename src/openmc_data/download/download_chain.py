#!/usr/bin/env python3

"""
Downloads a preprocessed chain file in xml format for use with OpenMC depletion
simulations.

The chain is chosen in the same way as generate_chain makes one: the library and
release of its neutron data, the libraries its decay data and fission yields
come from, and its branching ratios.
"""

import argparse
from pathlib import Path

from openmc_data import all_decay_release_details
from openmc_data.libraries import available, split
from openmc_data.urls_xml import all_chain_release_details
from openmc_data.utils import download


CHOICES = available(all_chain_release_details)
DECAY_CHOICES = available(all_decay_release_details, has="decay")
NFY_CHOICES = available(all_decay_release_details, has="nfy")
BRANCHING_RATIOS = ("None", "SFR", "PWR", "FNS")


class CustomFormatter(
    argparse.ArgumentDefaultsHelpFormatter, argparse.RawDescriptionHelpFormatter
):
    pass


def hosted(library):
    """The chains hosted for a library release, e.g. tendl-2023."""
    name, release = split(library)
    return all_chain_release_details[name][release]


def describe(library):
    """The decay data, fission yield and branching options hosted for a library."""
    combinations = {}
    for chain in hosted(library):
        key = (chain["decay"], chain["fission_yields"])
        combinations.setdefault(key, []).append(chain["branching_ratios"])
    return "; ".join(
        f"--decay-data {decay} --fission-yields {fy} (-b {', '.join(options)})"
        for (decay, fy), options in combinations.items()
    )


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        prog="download_chain",
        description=__doc__,
        formatter_class=CustomFormatter,
        epilog="examples:\n"
               "  download_chain jeff-4.0 -b FNS\n"
               "  download_chain tendl-2023 --decay-data jeff-4.0 "
               "--fission-yields jeff-4.0 -b FNS",
    )
    parser.add_argument(
        "library",
        choices=CHOICES,
        metavar="library",
        help="The library and release of the chain's neutron data, one of "
        f"{', '.join(CHOICES)}",
    )
    parser.add_argument(
        "--decay-data",
        choices=DECAY_CHOICES,
        default=None,
        help="The library and release the chain's decay data comes from. "
             "Defaults to the library's own decay data, and must be given for "
             "tendl, which has none.",
    )
    parser.add_argument(
        "--fission-yields",
        choices=NFY_CHOICES,
        default=None,
        help="The library and release the chain's neutron induced fission yields "
             "come from. Defaults to the library's own fission yields, and must "
             "be given for tendl, which has none.",
    )
    parser.add_argument(
        "-b",
        "--branching_ratios",
        choices=BRANCHING_RATIOS,
        default="FNS",
        help="The branching ratios applied to the chain file, available for every "
             "hosted chain. None has none, SFR (sodium fast reactor) and PWR "
             "(pressurized water reactor) are the bundled (n,gamma) ratios, and FNS "
             "(fusion neutron source) has ratios for the production of metastable "
             "states collapsed from the library's own isomeric production data "
             "with a fusion spectrum. To use other branching ratios or other decay "
             "data and fission yields, make your own chain with generate_chain.",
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
    own = all_decay_release_details[library][release]
    for sublibrary, option, description in [
        ("decay", "decay_data", "decay data"),
        ("nfy", "fission_yields", "fission yields"),
    ]:
        if getattr(args, option) is None:
            if sublibrary not in own:
                parser.error(
                    f"{args.library} has no {description} of its own, choose the "
                    f"library to take them from with --{option.replace('_', '-')}. "
                    f"The hosted {args.library} chains have: {describe(args.library)}"
                )
            setattr(args, option, args.library)

    chains = [c for c in hosted(args.library)
              if c["decay"] == args.decay_data and c["fission_yields"] == args.fission_yields]
    if not chains:
        parser.error(
            f"no {args.library} chain is hosted with --decay-data {args.decay_data} "
            f"--fission-yields {args.fission_yields}. The hosted {args.library} "
            f"chains have: {describe(args.library)}"
        )
    options = [c["branching_ratios"] for c in chains]
    if args.branching_ratios not in options:
        parser.error(
            f"branching ratios {args.branching_ratios} are not available for "
            f"{args.library} with --decay-data {args.decay_data} --fission-yields "
            f"{args.fission_yields}, options are {', '.join(options)}"
        )
    args.chain = chains[options.index(args.branching_ratios)]
    return args


def main(argv=None):
    args = parse_args(argv)

    filename = args.filename
    if filename is None:
        filename = Path(args.chain["filename"])
        print(f"Using default filename {filename}")

    download(
        args.chain["url"],
        output_path=args.destination,
        output_filename=filename,
    )


if __name__ == "__main__":
    main()
