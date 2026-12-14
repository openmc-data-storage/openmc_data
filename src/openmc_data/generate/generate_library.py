#!/usr/bin/env python3

"""Generate an OpenMC HDF5 library by processing the ENDF files of a nuclear
data library with NJOY.

The library and release are given as one argument, for example tendl-2025.
"""

from openmc_data.entry_point import make_main

LIBRARIES = {
    "cendl": ("openmc_data.generate.generate_cendl", ("3.1", "3.2"), True),
    "endf": ("openmc_data.generate.generate_endf", ("b7.1", "b8.0", "b8.1"), True),
    "fendl": ("openmc_data.generate.generate_fendl",
              ("3.2c", "3.2b", "3.2a", "3.2", "3.1d", "3.1a", "3.0"), True),
    "jeff": ("openmc_data.generate.generate_jeff", ("3.3", "4.0"), True),
    "jendl": ("openmc_data.generate.generate_jendl", ("4.0", "5.0"), True),
    "tendl": ("openmc_data.generate.generate_tendl", ("2023", "2025"), True),
}

main = make_main(
    "generate_library",
    __doc__,
    LIBRARIES,
    ["generate_library endf-b8.1", "generate_library endf-b8.1 -p photon",
     "generate_library tendl-2025", "generate_library jeff-4.0 --temperatures 293.6 600"],
)

if __name__ == "__main__":
    main()
