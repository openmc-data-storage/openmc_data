#!/usr/bin/env python3

"""Convert ACE files of a nuclear data library to an OpenMC HDF5 library.

The library and release are given as one argument, for example jeff-4.0.
"""

from openmc_data.entry_point import make_main

LIBRARIES = {
    "endf": ("openmc_data.convert.convert_endf", ("b7.1",), False),
    "fendl": ("openmc_data.convert.convert_fendl",
              ("3.2c", "3.2b", "3.2a", "3.2", "3.1d", "3.1a", "3.1", "3.0", "2.1"), True),
    "jeff": ("openmc_data.convert.convert_jeff", ("3.2", "3.3", "4.0"), True),
    "tendl": ("openmc_data.convert.convert_tendl", ("2015", "2017", "2019", "2021"), True),
}

main = make_main(
    "convert_library",
    __doc__,
    LIBRARIES,
    ["convert_library fendl-3.2c", "convert_library jeff-4.0 -t 293", "convert_library tendl-2021"],
)

if __name__ == "__main__":
    main()
