#!/usr/bin/env python3

"""Fetch JEFF evaluations for generate_chain.

JEFF distributes its radioactive decay and fission product yield
sub-libraries as single ENDF tapes holding every material. The tapes are
split into their individual materials, as OpenMC only reads the first
material of a file.
"""

import shutil

import openmc.data

from openmc_data.utils import download, extract
from openmc_data import all_decay_release_details


ARCHIVE_SUFFIXES = ('.zip', '.tar.gz', '.tgz', '.tar.bz2', '.tar.xz', '.xz')


def fetch(details, download_path, extract_dir):
    """Download one sub-library and return the paths of its ENDF files."""
    paths = []
    for base_url, name, checksum in zip(details['base_url'],
                                        details['compressed_files'],
                                        details['checksums']):
        downloaded_file = download(
            url=base_url + name + details.get('url_suffix', ''),
            checksum=checksum,
            as_browser=details.get('as_browser', False),
            output_path=download_path,
            output_filename=name,
        )
        if name.endswith(ARCHIVE_SUFFIXES):
            extract(downloaded_file, extract_dir)
        else:
            paths.append(downloaded_file)
    if 'endf_files' in details:
        paths.extend(sorted(extract_dir.rglob(details['endf_files'])))
    return paths


def with_tape_id(path):
    """Return a copy of an ENDF tape with a TPID record added if it lacks one.

    The JEFF fission product yield tapes start directly with the first
    material, which ENDF readers misread as the tape identifier.
    """
    with open(path) as fh:
        first_line = fh.readline()
    if first_line[70:75] == ' 0  0':
        return path
    fixed = path.with_name(f'{path.stem}-fixed{path.suffix}')
    with open(path) as original, open(fixed, 'w') as out:
        out.write(" " * 66 + "   1 0  0    0\n")
        shutil.copyfileobj(original, out)
    return fixed


def materials(paths):
    """Split ENDF tapes into a list of their individual materials."""
    return [material for path in paths
            for material in openmc.data.endf.get_evaluations(with_tape_id(path))]


SUBDIRECTORIES = {"neutron": "neutrons", "decay": "decay", "nfy": "nfy"}


def get_files(release, sublibrary, download_dir, endf_dir):
    """Download one sublibrary and return its evaluations.

    Neutron files are returned as paths, and the decay and fission yield
    tapes as their individual materials.
    """
    details = all_decay_release_details["jeff"][release][sublibrary]
    paths = fetch(details, download_dir, endf_dir / SUBDIRECTORIES[sublibrary])
    if sublibrary == "neutron":
        return paths
    return materials(paths)
