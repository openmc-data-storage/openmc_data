from importlib.metadata import version, PackageNotFoundError

try:
    __version__ = version("openmc_data")
except PackageNotFoundError:
    # not installed, for example run from a source checkout
    try:
        from setuptools_scm import get_version
        # the repository root is two directories above src/openmc_data
        __version__ = get_version(root="../..", relative_to=__file__)
    except (ImportError, LookupError):
        __version__ = "develop"

__all__ = ["__version__"]

from .utils import (
    ProgressTracker,
    add_provenance,
    apply_updates,
    calculate_download_size,
    download,
    extract,
    format_duration,
    get_file_types,
    photon_pairs,
    process_neutron,
    process_thermal,
    state_download_size,
    wait_for,
)
from .urls import all_release_details
from .urls_h5 import all_h5_release_details
from .urls_xml import all_chain_release_details
from .urls_chain import all_decay_release_details
