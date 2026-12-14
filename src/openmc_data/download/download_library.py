#!/usr/bin/env python3

"""Download a preprocessed OpenMC HDF5 library and its cross_sections.xml.

The library and release are given as one argument, for example endf-b8.1.
"""

from openmc_data.entry_point import make_main

LIBRARIES = {
    "endf": ("openmc_data.download.download_endf", ("b7.1", "b8.0", "b8.1"), True),
    "jeff": ("openmc_data.download.download_jeff", ("3.3", "4.0"), True),
    "tendl": ("openmc_data.download.download_tendl", ("2019", "2021"), True),
}

main = make_main(
    "download_library",
    __doc__,
    LIBRARIES,
    ["download_library endf-b8.1", "download_library jeff-4.0 -d data"],
)

if __name__ == "__main__":
    main()
