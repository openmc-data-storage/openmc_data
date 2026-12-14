#!/usr/bin/env python3

"""
Download TENDL 2015, 2017, 2019 or 2021 ACE files from Imperial College and
convert them to HDF5 libraries for use with OpenMC.
"""

import argparse
import sys
from pathlib import Path
from shutil import rmtree
from urllib.parse import urljoin

import openmc.data
from openmc_data import add_provenance, download, extract, calculate_download_size, all_release_details, get_file_types, ProgressTracker


# Make sure Python version is sufficient
assert sys.version_info >= (3, 6), "Python 3.6+ is required"


class CustomFormatter(
    argparse.ArgumentDefaultsHelpFormatter, argparse.RawDescriptionHelpFormatter
):
    pass


parser = argparse.ArgumentParser(description=__doc__, formatter_class=CustomFormatter)
parser.add_argument(
    "-d",
    "--destination",
    type=Path,
    default=None,
    help="Directory to create new library in",
)
parser.add_argument("--download", action="store_true", help="Download files")
parser.add_argument(
    "--no-download",
    dest="download",
    action="store_false",
    help="Do not download files",
)
parser.add_argument("--extract", action="store_true", help="Extract tar/zip files")
parser.add_argument(
    "--no-extract",
    dest="extract",
    action="store_false",
    help="Do not extract tar/zip files",
)
parser.add_argument(
    "--libver",
    choices=["earliest", "latest"],
    default="latest",
    help="Output HDF5 versioning. Use "
    "'earliest' for backwards compatibility or 'latest' for "
    "performance",
)
parser.add_argument(
    "-r",
    "--release",
    choices=["2015", "2017", "2019", "2021"],
    default="2021",
    help="The nuclear data library release "
    "version. The currently supported options are 2015, "
    "2017, 2019, and 2021.",
)
parser.add_argument(
    "--cleanup",
    action="store_true",
    help="Remove download directories when data has " "been processed",
)
parser.add_argument(
    "--no-cleanup",
    dest="cleanup",
    action="store_false",
    help="Do not remove download directories when data has " "been processed",
)
parser.set_defaults(download=True, extract=True, cleanup=False)


def main(argv=None):
    args = parser.parse_args(argv)

    library_name = "tendl"
    file_types = get_file_types(["neutron"])
    cwd = Path.cwd()

    ace_files_dir = cwd.joinpath("-".join([library_name, args.release, "ace"]))
    download_path = cwd.joinpath("-".join([library_name, args.release, "download"]))
    # the destination is decided after the release is known
    # to avoid putting the release in a folder with a misleading name
    if args.destination is None:
        args.destination = Path("-".join([library_name, args.release, "hdf5"]))

    # This dictionary contains all the unique information about each release.
    # This can be extended to accommodated new releases
    release_details = all_release_details[library_name][args.release]["neutron"][file_types['neutron']]

    # ==============================================================================
    # DOWNLOAD FILES FROM WEBSITE

    if args.download:
        calculate_download_size(library_name, args.release, ['neutron'], file_types, 'GB')
        for f in release_details["compressed_files"]:
            # Establish connection to URL
            download(urljoin(release_details["base_url"], f), output_path=download_path)

    # ==============================================================================
    # EXTRACT FILES FROM TGZ

    if args.extract:
        extract(
            compressed_files=[
                download_path / f for f in release_details["compressed_files"]
            ],
            extraction_dir=ace_files_dir,
            del_compressed_file=args.cleanup,
        )

    # ==============================================================================
    # CHANGE ZAID FOR METASTABLES

    metastables = ace_files_dir.glob(release_details["metastables"])
    for path in metastables:
        print(f"    Fixing {path} (ensure metastable)...")
        text = open(path, "r").read()
        mass_first_digit = int(text[3])
        if mass_first_digit <= 2:
            text = text[:3] + str(mass_first_digit + 4) + text[4:]
            open(path, "w").write(text)

    # ==============================================================================
    # GENERATE HDF5 LIBRARY -- NEUTRON FILES

    # Get a list of all ACE files
    neutron_files = ace_files_dir.glob(release_details["neutron_files"])

    # Create output directory if it doesn't exist
    args.destination.mkdir(parents=True, exist_ok=True)

    library = openmc.data.DataLibrary()

    neutron_files = sorted(neutron_files)
    if not neutron_files:
        raise FileNotFoundError(f"No TENDL-{args.release} ACE files found in {ace_files_dir}")
    tracker = ProgressTracker(len(neutron_files))
    for filename in neutron_files:

        # this is a fix for the TENDL-2017 release where the B10 ACE file which has an error on one of the values
        if args.release == "2017" and filename.name == "B010":
            text = open(filename, "r").read()
            if text[423:428] == "86843":
                print("Manual fix for incorrect value in ACE file")
                # see OpenMC user group issue for more details
                text = "".join(text[:423]) + "86896" + "".join(text[428:])
                open(filename, "w").write(text)

        tracker.starting(filename)
        data = openmc.data.IncidentNeutron.from_ace(filename)

        # Export HDF5 file
        h5_file = args.destination / f"{data.name}.h5"
        print(f"Writing {h5_file}...")
        data.export_to_hdf5(h5_file, "w", libver=args.libver)

        # Register with library
        library.register_file(h5_file)

    # Write cross_sections.xml
    library.export_to_xml(args.destination / "cross_sections.xml")
    add_provenance(args.destination / "cross_sections.xml", f"TENDL-{args.release}")

    if args.cleanup:
        for directory in (download_path, ace_files_dir):
            if directory.exists():
                rmtree(directory)


if __name__ == "__main__":
    main()
