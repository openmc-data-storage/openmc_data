#!/usr/bin/env python3

"""Generate an OpenMC depletion chain file from a nuclear data library.

The library and release are given together as a single argument, for example
endf-b8.1, jeff-4.0, jendl-5.0 or tendl-2023. Any further options are passed on
to the generator for that library.
"""

import argparse
import importlib

from openmc_data import all_decay_release_details


LIBRARIES = ("endf", "jeff", "jendl", "tendl")
CHOICES = [
    f"{library}-{release}"
    for library in LIBRARIES
    for release in all_decay_release_details[library]
]

EPILOG = """\
further options, passed after the library:
  all    -d, --destination FILE  filename of the chain file written, by default
                                chain_{library}_{release}.xml, with _{lib}
                                added for tendl
  tendl  --lib {jeff33,endf80}  library for the decay data and fission yields
                                (default jeff33)
  jendl  --neutron PATH [PATH ...], --decay PATH [PATH ...], --fpy PATH [PATH ...]
                                use local ENDF files instead of downloading them

examples:
  generate_chain endf-b8.1
  generate_chain jeff-4.0 -d my_chain.xml
  generate_chain tendl-2023 --lib endf80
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
        help=f"The library and release to make the chain from, one of {', '.join(CHOICES)}",
    )
    args, extra = parser.parse_known_args(argv)
    if any(a in ("-r", "--release") or a.startswith("--release=") for a in extra):
        parser.error("the release is part of the library argument, e.g. tendl-2023")
    return args, extra


def main(argv=None):
    args, extra = parse_args(argv)
    library, release = args.library.split("-", 1)
    module = importlib.import_module(
        f"openmc_data.depletion.generate_{library}_chain"
    )
    module.main(["--release", release, *extra])


if __name__ == "__main__":
    main()
