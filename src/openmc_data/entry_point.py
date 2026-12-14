"""Single entry points that take a library release and run that library's script.

convert_library, generate_library and download_library each take the library
and release as one argument, for example jeff-4.0, and pass every other
argument on to the script for that library. The release is passed to that
script as its --release option, so it is not given separately.
"""

import argparse
import importlib
import sys

from openmc_data.libraries import ALL, join, split


def _sets_release(argument):
    """Whether an argument would set the release of the library script.

    This catches -r, -rVALUE, --release, --release=VALUE and the abbreviations
    of --release, such as --rel, that argparse accepts.
    """
    if argument.startswith("--"):
        name = argument.split("=", 1)[0]
        return len(name) > 2 and "--release".startswith(name)
    return argument.startswith("-r")


def library_scripts(libraries):
    """Map library release names to the module that handles them.

    libraries is {library: (module, releases, takes_release)}, where
    takes_release is False for a script that only handles one release and so
    has no --release option.
    """
    scripts = {}
    for library, (module, releases, takes_release) in libraries.items():
        for release in releases:
            scripts[join(library, release)] = (module, takes_release)
    # keep the order of the central list
    return {name: scripts[name] for name in ALL if name in scripts}


def make_main(prog, description, libraries, examples):
    """Return the main function of a single entry point."""
    scripts = library_scripts(libraries)
    choices = list(scripts)

    def build_parser():
        parser = argparse.ArgumentParser(
            prog=prog,
            description=description,
            epilog=(
                "Every argument after the library is passed on to the script for "
                f"that library. To see those options run: {prog} LIBRARY --help\n\n"
                "examples:\n" + "\n".join(f"  {e}" for e in examples)
            ),
            formatter_class=argparse.RawDescriptionHelpFormatter,
        )
        parser.add_argument(
            "library",
            choices=choices,
            metavar="library",
            help=f"The library and release, one of {', '.join(choices)}",
        )
        return parser

    def main(argv=None):
        argv = sys.argv[1:] if argv is None else list(argv)
        parser = build_parser()
        if not argv or argv[0].startswith("-"):
            # prints the help, or the error for a missing library
            parser.parse_args(argv)
            parser.error("the library must be the first argument, e.g. "
                         f"{prog} {choices[-1]}")
        name, rest = argv[0], argv[1:]
        if name not in scripts:
            parser.error(f"argument library: invalid choice: {name!r} "
                         f"(choose from {', '.join(choices)})")
        if any(_sets_release(a) for a in rest):
            parser.error(f"the release is part of the library argument, e.g. {name}")

        module_name, takes_release = scripts[name]
        _, release = split(name)
        module = importlib.import_module(module_name)
        module.main((["--release", release] if takes_release else []) + rest)

    main.scripts = scripts
    return main
