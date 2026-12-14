#!/usr/bin/env python3

"""Generate an OpenMC depletion chain file from a nuclear data library.

The library and release are given together as a single argument, for example
endf-b8.1, jeff-4.0, jendl-5.0 or tendl-2023. The neutron, decay and fission
product yield data all come from that library unless --decay-data or
--fission-yields name another one. TENDL has no decay or fission yield
data of its own, so both of these are needed for it.
"""

import argparse
import importlib
from pathlib import Path

import openmc.deplete

from openmc_data import all_decay_release_details
from openmc_data.libraries import available, split
from openmc_data.urls_xml import chain_filename


CHOICES = available(all_decay_release_details, has="neutron")
DECAY_CHOICES = available(all_decay_release_details, has="decay")
NFY_CHOICES = available(all_decay_release_details, has="nfy")

DESCRIPTIONS = {
    "neutron": "neutron",
    "decay": "decay data",
    "nfy": "neutron induced fission yields",
}

EPILOG = """\
examples:
  generate_chain endf-b8.1
  generate_chain jeff-4.0 -d my_chain.xml
  generate_chain jendl-5.0 --decay-data endf-b8.1
  generate_chain tendl-2023 --decay-data endf-b8.0 --fission-yields endf-b8.0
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
        "--decay-data",
        choices=DECAY_CHOICES,
        default=None,
        help="Library and release to take the radioactive decay data from. "
        "Defaults to the decay data of the library itself, and must be given "
        "for tendl, which has none.",
    )
    parser.add_argument(
        "--fission-yields",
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
        help="Filename of the chain file written. Defaults to a name that gives "
        "the source of the neutron data, decay data and fission yields, for "
        "example chain_n-tendl-2023_decay-endf-b8.0_fy-endf-b8.0.xml. Local "
        "files given with --decay-files or --fission-yields-files are named local.",
    )
    for option, sublibrary in [("--neutron-files", "neutron"), ("--decay-files", "decay"),
                               ("--fission-yields-files", "nfy")]:
        parser.add_argument(
            option,
            type=Path,
            default=[],
            nargs="+",
            metavar="PATH",
            help=f"Local {DESCRIPTIONS[sublibrary]} ENDF files, or directories of "
            "them, to use instead of downloading them. Files holding several "
            "materials, such as the JEFF decay and fission yield tapes, are split "
            "into their materials",
        )
    args = parser.parse_args(argv)

    library, release = split(args.library)
    own = all_decay_release_details[library][release]
    for sublibrary, lib, local, option in [
        ("decay", args.decay_data, args.decay_files, "--decay-data"),
        ("nfy", args.fission_yields, args.fission_yields_files, "--fission-yields"),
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
    library, release = split(lib)
    module = importlib.import_module(f"openmc_data.depletion.generate_{library}_chain")
    cwd = Path.cwd()
    files = module.get_files(release, sublibrary, cwd / f"{lib}-download", cwd / f"{lib}-endf")
    if not files:
        raise IOError(f"No {DESCRIPTIONS[sublibrary]} ENDF files found for {lib}")
    return files


def local_files(paths):
    """The files given, with each directory replaced by the files in it."""
    files = []
    for path in paths:
        if path.is_dir():
            files.extend(sorted(p for p in path.rglob("*") if p.is_file()))
        elif path.is_file():
            files.append(path)
        else:
            raise FileNotFoundError(f"{path} does not exist")
    if not files:
        raise FileNotFoundError(f"No files found in {', '.join(map(str, paths))}")
    return files


def local_evaluations(paths):
    """Every material in the files given, as OpenMC only reads the first
    material of a file. Tapes holding many, such as the JEFF decay data, are
    split, and a missing tape identifier record is added first."""
    from openmc_data.depletion.generate_jeff_chain import materials
    return materials(local_files(paths))


def default_filename(args):
    def source(lib, local):
        return lib or ("local" if local else args.library)
    return chain_filename(
        args.library,
        source(args.decay_data, args.decay_files),
        source(args.fission_yields, args.fission_yields_files),
    )


def main(argv=None):
    args = parse_args(argv)

    if args.neutron_files:
        neutron_files = local_files(args.neutron_files)
    else:
        neutron_files = get_files(args.library, "neutron")
    if args.decay_files:
        decay_files = local_evaluations(args.decay_files)
    else:
        decay_files = get_files(args.decay_data or args.library, "decay")
    if args.fission_yields_files:
        fpy_files = local_evaluations(args.fission_yields_files)
    else:
        fpy_files = get_files(args.fission_yields or args.library, "nfy")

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
