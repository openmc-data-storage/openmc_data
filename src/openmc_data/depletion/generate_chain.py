#!/usr/bin/env python3

"""Generate an OpenMC depletion chain file from a nuclear data library.

The library and release are given together as a single argument, for example
endf-b8.1, jeff-4.0, jendl-5.0 or tendl-2023. The neutron, decay and fission
product yield data all come from that library unless --decay-data-lib or
--fission-yields-lib name another one. TENDL has no decay or fission yield
data of its own, so both of these are needed for it.
"""

import argparse
import importlib
from pathlib import Path

import openmc.deplete

from openmc_data import all_decay_release_details


LIBRARIES = ("endf", "jeff", "jendl", "tendl")


def releases_with(sublibrary):
    """The library-release names that hold the given sublibrary."""
    return [
        f"{library}-{release}"
        for library in LIBRARIES
        for release, details in all_decay_release_details[library].items()
        if sublibrary in details
    ]


CHOICES = releases_with("neutron")
DECAY_CHOICES = releases_with("decay")
NFY_CHOICES = releases_with("nfy")

DESCRIPTIONS = {
    "neutron": "neutron",
    "decay": "decay data",
    "nfy": "neutron induced fission yields",
}

EPILOG = """\
examples:
  generate_chain endf-b8.1
  generate_chain jeff-4.0 -d my_chain.xml
  generate_chain jendl-5.0 --decay-data-lib endf-b8.1
  generate_chain tendl-2023 --decay-data-lib endf-b8.0 --fission-yields-lib endf-b8.0
"""


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        prog="generate_chain",
        description=__doc__,
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "library",
        choices=CHOICES,
        metavar="library",
        help="The library and release to take the neutron data from, one of "
        f"{', '.join(CHOICES)}",
    )
    parser.add_argument(
        "--decay-data-lib",
        choices=DECAY_CHOICES,
        default=None,
        help="Library and release to take the radioactive decay data from. "
        "Defaults to the decay data of the library itself, and must be given "
        "for tendl, which has none.",
    )
    parser.add_argument(
        "--fission-yields-lib",
        choices=NFY_CHOICES,
        default=None,
        help="Library and release to take the neutron induced fission product "
        "yields from. Defaults to the fission yields of the library itself, and "
        "must be given for tendl, which has none.",
    )
    parser.add_argument(
        "-d",
        "--destination",
        type=Path,
        default=None,
        help="Filename of the chain file written. Defaults to "
        "chain_{library}_{release}.xml, with the decay data and fission yield "
        "libraries added when they are not the library's own, for example "
        "chain_tendl_2023_endf80.xml.",
    )
    for option, sublibrary in [("--neutron", "neutron"), ("--decay", "decay"),
                               ("--fpy", "nfy")]:
        parser.add_argument(
            option,
            type=Path,
            default=[],
            nargs="+",
            metavar="PATH",
            help=f"Local {DESCRIPTIONS[sublibrary]} ENDF files to use instead "
            "of downloading them",
        )
    args = parser.parse_args(argv)

    library, release = args.library.split("-", 1)
    own = all_decay_release_details[library][release]
    for sublibrary, lib, local, option in [
        ("decay", args.decay_data_lib, args.decay, "--decay-data-lib"),
        ("nfy", args.fission_yields_lib, args.fpy, "--fission-yields-lib"),
    ]:
        if lib and local:
            parser.error(f"give {option} or local files, not both")
        if not lib and not local and sublibrary not in own:
            parser.error(
                f"{args.library} has no {DESCRIPTIONS[sublibrary]}, choose a "
                f"library to take them from with {option}"
            )
    return args


def get_files(lib, sublibrary):
    """Download and extract a sublibrary of a library-release, such as jeff-4.0."""
    library, release = lib.split("-", 1)
    module = importlib.import_module(f"openmc_data.depletion.generate_{library}_chain")
    cwd = Path.cwd()
    files = module.get_files(release, sublibrary, cwd / f"{lib}-download", cwd / f"{lib}-endf")
    if not files:
        raise IOError(f"No {DESCRIPTIONS[sublibrary]} ENDF files found for {lib}")
    return files


def short_name(lib):
    """Short form of a library-release for filenames, e.g. endf80 for endf-b8.0."""
    library, release = lib.split("-", 1)
    return library + release.lstrip("b").replace(".", "")


def default_filename(args):
    library, release = args.library.split("-", 1)
    decay, nfy = args.decay_data_lib, args.fission_yields_lib
    if decay and decay == nfy:
        parts = [short_name(decay)]
    else:
        parts = [f"{prefix}-{short_name(lib)}"
                 for prefix, lib in [("decay", decay), ("fy", nfy)] if lib]
    return "_".join(["chain", library, release, *parts]) + ".xml"


def main(argv=None):
    args = parse_args(argv)

    neutron_files = args.neutron or get_files(args.library, "neutron")
    decay_files = args.decay or get_files(args.decay_data_lib or args.library, "decay")
    fpy_files = args.fpy or get_files(args.fission_yields_lib or args.library, "nfy")

    chain = openmc.deplete.Chain.from_endf(
        decay_files=decay_files,
        fpy_files=fpy_files,
        neutron_files=neutron_files,
        reactions=list(openmc.deplete.chain.REACTIONS.keys()),
    )

    destination = args.destination or default_filename(args)
    chain.export_to_xml(destination)
    print(f"Chain file written to {destination}")


if __name__ == "__main__":
    main()
