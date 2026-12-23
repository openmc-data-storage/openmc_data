[![test_urls](https://github.com/openmc-data-storage/openmc_data/actions/workflows/test_urls.yml/badge.svg)](https://github.com/openmc-data-storage/openmc_data/actions/workflows/test_urls.yml)
[![test_package](https://github.com/openmc-data-storage/openmc_data/actions/workflows/test_package.yml/badge.svg)](https://github.com/openmc-data-storage/openmc_data/actions/workflows/test_package.yml)
[![test_convert_scripts](https://github.com/openmc-data-storage/openmc_data/actions/workflows/test_processing.yml/badge.svg)](https://github.com/openmc-data-storage/openmc_data/actions/workflows/test_processing.yml)


# OpenMC Data

Aims to facilitate the use of different nuclear data libraries with OpenMC by
providing command line tools that process and download nuclear data automatically.

# Prerequisites

You should have already installed OpenMC, see the [docs](https://docs.openmc.org/en/stable/quickinstall.html) for installation instructions.

Some scripts (`generate_library`, and `generate_branching_ratios` for MF=9 data) require [NJOY](https://github.com/njoy/NJOY2016) to be installed and
added to your path.
NJOY can be pip installed from the unofficial wheels in the
[shimwell/wheels](https://github.com/shimwell/wheels) repository, which puts the
`njoy` executable on your path:

```bash
python -m pip install --extra-index-url https://shimwell.github.io/wheels njoy2016
```

# Installation

The package is distributed on [PYPI](https://pypi.org/project/openmc-data/) and can be installed with pip.

```bash
pip install openmc_data
```

# Usage

Once installed several scripts are available in your terminal that are able to
download and process nuclear data.

The main scripts take the library and its release as one argument, joined by a
hyphen, such as `endf-b8.1`, `jeff-4.0`, `fendl-3.2c` or `tendl-2025`.

| Script | What it does |
|-|-|
| `download_library` | Downloads a preprocessed HDF5 cross section library |
| `convert_library` | Converts a library's ACE files to HDF5 |
| `generate_library` | Processes a library's ENDF files with NJOY to make HDF5 |
| `download_chain` | Downloads a preprocessed depletion chain |
| `generate_chain` | Makes a depletion chain from a library's ENDF files |

Run a script with `--help` to see the libraries it supports and its options:

```bash
download_library --help
convert_library --help
generate_library --help
download_chain --help
generate_chain --help
```

The cross section scripts pass every argument after the library on to the
script for that library, so the options differ between libraries. Put `--help`
after a library to see them:

```bash
download_library jeff-4.0 --help
convert_library fendl-3.2c --help
generate_library endf-b8.1 --help
```

## Produce Cross Section Files

In the convert and generate tables, each release lists the data it produces:
n = neutron, g = photon (gamma), s(a,b) = thermal scattering. Temperatures are
for neutron data; thermal scattering data keep the evaluation's own temperatures.

### Download cross sections

`download_library` downloads a preprocessed HDF5 library, for example
`download_library endf-b8.1`.

| Library | Argument | Neutron temperatures (K) |
|-|-|-|
| ENDF/B | endf-b7.1<br>endf-b8.0<br>endf-b8.1 | 250, 293.6, 600, 900, 1200, 2500 |
| JEFF | jeff-3.3<br>jeff-4.0 | 250, 293.6, 600, 900, 1200, 2500 |
| TENDL | tendl-2019<br>tendl-2021 | 293.6 |

### Convert cross sections

`convert_library` downloads a library's ACE files and converts them to HDF5, for
example `convert_library fendl-3.2c`.

| Library | Argument | Neutron temperatures (K) |
|-|-|-|
| ENDF/B | endf-b7.1 (n, g, s(a,b)) | 293.6 |
| FENDL | fendl-3.2c (n, g)<br>fendl-3.2b (n, g)<br>fendl-3.2a (n, g)<br>fendl-3.2 (n, g)<br>fendl-3.1d (n, g)<br>fendl-3.1 (n, g)<br>fendl-3.0 (n, g)<br>fendl-2.1 (n, g) | 3.2c, 3.2b, 3.2a, 3.2: 293.6<br>3.1d, 3.1, 3.0, 2.1: 300 |
| JEFF | jeff-3.2 (n, s(a,b))<br>jeff-3.3 (n, s(a,b))<br>jeff-4.0 (n, s(a,b)) | 3.2: 293, 300, 400, 500, 600, 700, 800, 900, 1000, 1200, 1500, 1800<br>3.3: 293, 600, 900, 1200, 1500, 1800<br>4.0: 0.1, 293, 300, 600, 900, 1200, 1500, 1800<br>(all by default; select with `-t`) |
| TENDL | tendl-2015 (n)<br>tendl-2017 (n)<br>tendl-2019 (n)<br>tendl-2021 (n) | 2015: 293.16<br>2017, 2019, 2021: 293.6 |

### Generate cross sections

`generate_library` downloads a library's ENDF files and processes them with NJOY,
for example `generate_library tendl-2025`.

| Library | Argument | Neutron temperatures (K) |
|-|-|-|
| CENDL | cendl-3.1 (n)<br>cendl-3.2 (n) | 293.6<br>(default; change with `--temperatures`) |
| ENDF/B | endf-b7.1 (n, g, s(a,b))<br>endf-b8.0 (n, g, s(a,b))<br>endf-b8.1 (n, g, s(a,b)) | 250, 293.6, 600, 900, 1200, 2500<br>(default; change with `--temperatures`) |
| FENDL | fendl-3.2c (n)<br>fendl-3.2b (n)<br>fendl-3.2a (n)<br>fendl-3.2 (n)<br>fendl-3.1d (n)<br>fendl-3.1 (n)<br>fendl-3.0 (n) | 293.6<br>(default; change with `--temperatures`) |
| JEFF | jeff-3.3\* (n, s(a,b))<br>jeff-4.0 (n, s(a,b)) | 250, 293.6, 600, 900, 1200, 2500<br>(default; change with `--temperatures`) |
| JENDL | jendl-4.0 (n)<br>jendl-5.0 (n, g, s(a,b)) | 250, 293.6, 600, 900, 1200, 2500<br>(default; change with `--temperatures`) |
| TENDL | tendl-2023 (n)<br>tendl-2025 (n) | 293.6<br>(default; change with `--temperatures`) |

Every `generate_library` library takes `--temperatures` and `--jobs`, the number
of NJOY processes to run at once. `--jobs` defaults to the number of CPU cores;
fewer use less memory, which matters with many temperatures.

\* `generate_library jeff-3.3` substitutes TENDL-2019 evaluations for C13 and O17,
because the JEFF 3.3 evaluations of these nuclides have defective MF=6 data. The
C13 and O17 files in the output are therefore TENDL-2019 data, not JEFF. JEFF 4.0
has no substitutions.

#### What NJOY adds

`convert_library` starts from ACE files that the library's distributors have
already processed, usually with NJOY, so it only translates them to HDF5 and the
temperatures and processing choices are theirs. `generate_library` starts from
the evaluated ENDF files and runs NJOY itself, through OpenMC's
`IncidentNeutron.from_njoy` and `ThermalScattering.from_njoy`, so you choose the
temperatures. For each neutron evaluation NJOY runs:

| NJOY module | What it does |
|-|-|
| RECONR | Reconstructs pointwise cross sections from the resonance parameters, to within 0.1% |
| BROADR | Doppler broadens the cross sections to each temperature in `--temperatures` |
| HEATR | Calculates the heating (KERMA) and damage energy, twice: with photons depositing their energy locally and with photons carrying it away |
| GASPR | Adds the hydrogen and helium gas production cross sections |
| PURR | Makes the probability tables for the unresolved resonance range |
| ACER | Writes an ACE file at each temperature, which OpenMC reads and writes to HDF5 |

On top of what an ACE file holds, the generated HDF5 files also contain:
- the 0 K elastic scattering cross section from RECONR, which OpenMC uses for
  resonance elastic scattering;
- the fission energy release data (MF=1, MT=458) from the ENDF file;
- both heating numbers, so OpenMC can tally heating with or without local photon
  deposition.

For thermal scattering, THERMR calculates the S(a,b) tables from the ENDF thermal
scattering sublibrary at the evaluation's own temperatures, and ACER writes them
out. Photon data are read from the ENDF photoatomic and atomic relaxation files
by OpenMC directly, without NJOY, in both `convert_library` and
`generate_library`. Running NJOY takes far longer than converting, from minutes
to hours depending on the library, the number of temperatures and the number of
CPU cores.

### Combine libraries

`generate_library` and `convert_library` never mix libraries, so photon data for a
neutron-only library (JEFF, TENDL) come from a separate run. `combine_libraries`
then merges the `cross_sections.xml` files. Libraries are listed in order of
preference: everything from the first is used, and a later library only adds
entries the earlier ones lack. Add `:TYPE` to a library to take only that type of
data from it, out of `neutron`, `photon`, `thermal` and `wmp`, or several as
`:neutron,thermal`. Without it, a later library's neutron and thermal entries
would also fill gaps in the earlier ones.

JEFF-4.0 neutron and thermal scattering data with ENDF/B-VIII.1 photon data:

```bash
generate_library jeff-4.0                  # writes jeff-4.0-hdf5/
generate_library endf-b8.1 -p photon       # writes endf-b8.1-hdf5/ (photon only, quick)
combine_libraries \
    -l jeff-4.0-hdf5/cross_sections.xml endf-b8.1-hdf5/cross_sections.xml:photon \
    -o jeff-4.0-endf-b8.1-photon.xml
```

TENDL-2025 neutron data with ENDF/B-VIII.1 photon and thermal scattering data:

```bash
generate_library tendl-2025                # writes tendl-2025-hdf5/
generate_library endf-b8.1                 # writes endf-b8.1-hdf5/
combine_libraries \
    -l tendl-2025-hdf5/cross_sections.xml endf-b8.1-hdf5/cross_sections.xml:photon,thermal \
    -o tendl-2025-endf-b8.1.xml
```

Without `-d` the combined XML is written to the current directory and points at
the original files. With `-d <directory>` the HDF5 files are copied there too.
The combined XML records, as a comment, how many entries of each type came from
which library. Point OpenMC at it with `openmc.config['cross_sections']` or
`OPENMC_CROSS_SECTIONS`.

Each `cross_sections.xml` written by `generate_library`, `convert_library` and
`combine_libraries` starts with an XML comment
that records the data source, the number of entries of each type, the
openmc_data version and script, and any evaluations taken from another library.
OpenMC ignores XML comments, so the comment does not change how the library
loads. `openmc.data.DataLibrary` drops comments when it rewrites a file.

## Produce Depletion Chain files

### Download chain files

`download_chain` picks a chain the same way `generate_chain` makes one. It takes
the library and release of the chain's neutron data as one argument, and
`--decay-data` and `--fission-yields` name the libraries its decay data and
neutron induced fission yields come from. These default to the library's own,
and must be given for TENDL, which has neither:

```bash
download_chain jeff-4.0 -b FNS
download_chain tendl-2023 --decay-data jeff-4.0 --fission-yields jeff-4.0 -b FNS
```

Every hosted chain has the branching options None, SFR, PWR and FNS, and without
`-b` the FNS chain is downloaded. If no chain is hosted for the options given,
the error lists the ones that are. The chains are assets of the
[chains-2026.12](https://github.com/openmc-data-storage/openmc_data/releases/tag/chains-2026.12)
release, so the same command always gives the same file.

| Library | Argument | Decay data and fission yields | Branching options|
|-|-|-|-|
| ENDF/B | endf-b7.1<br>endf-b8.0<br>endf-b8.1 | own library | None<br>SFR<br>PWR<br>FNS |
| JEFF | jeff-3.3<br>jeff-4.0 | own library | None<br>SFR<br>PWR<br>FNS |
| JENDL | jendl-5.0 | own library | None<br>SFR<br>PWR<br>FNS |
| TENDL | tendl-2015<br>tendl-2017<br>tendl-2019<br>tendl-2021<br>tendl-2023<br>tendl-2025 | jeff-4.0<br>endf-b8.1 | None<br>SFR<br>PWR<br>FNS |

Chain files are named after where each part of their data comes from,
`chain_n-{neutron}_decay-{decay data}_fy-{fission yields}_{branching}.xml`. For
example `chain_n-tendl-2023_decay-jeff-4.0_fy-jeff-4.0_fns.xml` is TENDL-2023
neutron data with JEFF-4.0 decay data and neutron induced fission yields, and FNS
branching ratios. Chains without branching ratios have no suffix.
`download_chain` and `generate_chain` both name their files this way.

The ENDF/B, JEFF and JENDL chains are made with `generate_chain`, for example
`generate_chain jeff-4.0 -b PWR`, and take their neutron, decay and fission yield
data from their own library only. The FNS branching ratios come from the
isomeric production data of the neutron library, collapsed with the IAEA
CoNDERC FNS spectrum, with the chain's decay data passed to
`generate_branching_ratios --decay` to match the isomers.

| Chain | Nuclides | FNS reaction types | FNS branched channels | Size |
|-|-|-|-|-|
| ENDF/B-VII.1 | 3819 | 13 | 45 | 28 MB |
| ENDF/B-VIII.0 | 3820 | 26 | 270 | 28 MB |
| ENDF/B-VIII.1 | 3820 | 30 | 236 | 28 MB |
| JEFF-3.3 | 3851 | 29 | 1784 | 9 MB |
| JEFF-4.0 | 3851 | 29 | 2742 | 9 MB |
| JENDL-5.0 | 4070 | 28 | 2328 | 66 MB |

The TENDL chains, with JEFF-4.0 / ENDF/B-VIII.1 decay data and fission yields:

| Chain | Nuclides | FNS reaction types | FNS branched channels | Size |
|-|-|-|-|-|
| TENDL-2015 | 3851 / 3820 | 35 | 15192 / 15149 | 14 / 34 MB |
| TENDL-2017 | 3851 / 3820 | 35 | 14734 / 14692 | 14 / 34 MB |
| TENDL-2019 | 3851 / 3820 | 35 | 14784 / 14742 | 14 / 34 MB |
| TENDL-2021 | 3851 / 3820 | 35 | 14771 / 14727 | 14 / 34 MB |
| TENDL-2023 | 3851 / 3820 | 35 | 13568 / 13583 | 14 / 33 MB |
| TENDL-2025 | 3851 / 3820 | 35 | 14589 / 14604 | 14 / 34 MB |

The ENDF/B libraries have isomeric production data for far fewer reactions than
JEFF, JENDL-5.0 or TENDL, so their FNS chains split fewer channels. The decay
data sets the number of nuclides, as JEFF's covers more than ENDF/B's, and most
of the file size, which comes from the decay radiation spectra. JEFF has fewer
of them, so its chains and the TENDL chains with JEFF-4.0 decay data are
smaller, while JENDL-5.0 has more, and more detailed, ones.

TENDL has no decay data or fission yields of its own, so every TENDL release has
chains with those from JEFF-4.0 and chains with those from ENDF/B-VIII.1, made
for example with
`generate_chain tendl-2023 --decay-data jeff-4.0 --fission-yields jeff-4.0`.

### Generate chain files

`generate_chain` downloads a library's ENDF files and makes a chain from them, for
example `generate_chain jeff-4.0`.

| Library | Argument | Decay data and fission yields |
|-|-|-|
| ENDF/B | endf-b7.1<br>endf-b8.0<br>endf-b8.1 | own library by default |
| JEFF | jeff-3.3<br>jeff-4.0 | own library by default |
| JENDL | jendl-5.0 | own library by default |
| TENDL | tendl-2015<br>tendl-2017<br>tendl-2019<br>tendl-2021<br>tendl-2023<br>tendl-2025 | must be given |

By default the decay data and neutron induced fission yields come from the same
library as the neutron data. `--decay-data` and `--fission-yields` take them from
any other library that has them instead (endf-b7.1, endf-b8.0, endf-b8.1,
jeff-3.3, jeff-4.0 or jendl-5.0). TENDL has no decay or fission yield
sublibraries, so both options are needed for it.

```bash
# JENDL-5.0 neutron data with ENDF/B-VIII.1 decay data and JENDL-5.0 yields,
# written to chain_n-jendl-5.0_decay-endf-b8.1_fy-jendl-5.0.xml
generate_chain jendl-5.0 --decay-data endf-b8.1

# TENDL-2023 with JEFF-4.0 decay data and fission yields, as hosted, written to
# chain_n-tendl-2023_decay-jeff-4.0_fy-jeff-4.0.xml
generate_chain tendl-2023 --decay-data jeff-4.0 --fission-yields jeff-4.0
```

`-b` applies branching ratios for the production of metastable states while the
chain is made, and is added to the filename. `SFR` and `PWR` use the bundled
`(n,gamma)` ratios, and a JSON file uses ratios made by
`generate_branching_ratios`, for example for a fusion spectrum (see below):

```bash
# written to chain_n-endf-b8.1_decay-endf-b8.1_fy-endf-b8.1_pwr.xml
generate_chain endf-b8.1 -b PWR
```

Without `-b` the chain has no branching ratios (None). `add_branching_ratios`
applies them to a chain file you already have.

Local ENDF files can be used in place of downloading any part of the data, with
`--neutron-files`, `--decay-files` and `--fission-yields-files`. Each takes files
or directories, and files holding many materials, such as the JEFF decay and
fission yield tapes, are split into their materials.

### Branching ratios for metastable states

Reactions can produce either the ground state or a metastable state of a
nuclide and the split between them is dependent on the neutron spectrum. The
`generate_branching_ratios` script finds this split from the isomeric production
data in the ENDF neutron files (MF=8 identifies the isomeric states and whether
the production data is in MF=9 or MF=10) and collapses it with a multigroup
neutron flux that you provide. The one group branching ratio is reaction rate
weighted, which is the weighting that preserves the production rate of each
isomer in a single energy group chain.

FNS (fusion neutron source) adds branching ratios for the production of
metastable states, which makes a chain suitable for activation calculations
of fusion neutron spectra. They are produced with `generate_branching_ratios`
from the isomeric production data in the library's own neutron files, collapsed with a
spectrum from the [IAEA CoNDERC FNS benchmark](https://nds.iaea.org/conderc/fusion/).

The branching options differ in which reactions they cover, not only in the
values. SFR and PWR apply the same bundled ratios whatever the library, while FNS
ratios are made from each library's own data. Counts below are for the TENDL-2017
chain with JEFF-4.0 decay data and fission yields.

| Branching option | Reactions covered | Branched channels | Ratios come from |
|-|-|-|-|
| None | none | 0 | |
| SFR<br>PWR | `(n,gamma)` only | 101 | [Serpent default isomeric branching ratios](https://serpent.vtt.fi/mediawiki/index.php?title=Default_isomeric_branching_ratios) |
| FNS | 35 reaction types | 14734 | the isomeric production data (MF=8, 9 and 10) in the chain's own neutron library, here TENDL-2017 |

The reactor options only ever split capture. For a fusion spectrum the threshold
reactions matter most, and in the TENDL FNS chains `(n,gamma)` is only the fourth
largest group behind `(n,na)`, `(n,3He)` and `(n,2n)`, so SFR and PWR leave out
most of what an activation calculation needs.

The JSON file written by `generate_branching_ratios` is in the same format as the
`branching_ratios_pwr.json` and `branching_ratios_sfr.json` files, so it can be
given to `generate_chain -b` or applied to an existing chain file with
`add_branching_ratios`.

```bash
# downloads the ENDF files and makes a chain file from them
generate_chain tendl-2017 --decay-data jeff-4.0 --fission-yields jeff-4.0

# collapses the isomeric production data with a fusion neutron source spectrum
# taken from the IAEA CoNDERC FNS benchmark, matching the isomers with the
# JEFF-4.0 decay data the chain uses
generate_branching_ratios \
    --neutron-dir tendl-2017-endf/neutron \
    --fluxes-file fns/Ag/2000exp_5min_fluxes \
    --chain chain_n-tendl-2017_decay-jeff-4.0_fy-jeff-4.0.xml \
    --decay jeff-4.0-download/Radioactive_Decay_Data_JEFF-40.txt \
    --jobs 20 \
    -o fns.json

# applies them to the chain file already made, written to
# chain_n-tendl-2017_decay-jeff-4.0_fy-jeff-4.0_fns.xml
add_branching_ratios \
    -i chain_n-tendl-2017_decay-jeff-4.0_fy-jeff-4.0.xml \
    -b fns.json \
    -o chain_n-tendl-2017_decay-jeff-4.0_fy-jeff-4.0_fns.xml

# or makes the chain again with them applied, reusing the files downloaded by
# the first run
generate_chain tendl-2017 --decay-data jeff-4.0 --fission-yields jeff-4.0 -b fns.json
```

The MF=8 section lists the excited states of each product by excitation energy
but not by isomer number. Pass the decay sublibrary used for the chain with
`--decay` so that the states are matched to its isomers. Without it the states
are numbered in order of energy, which mislabels an isomer whenever an
evaluation lists a higher isomer without the lower one. JEFF-4.0 Ta181 capture,
for example, only lists the 519.6 keV Ta182_m2 state, which ranking calls
Ta182_m1.

With `--decay`, the states an evaluation gives each product, across all its
reactions, are paired one to one with the product's isomers. An energy within
3 keV of an isomer's decides first. The other states still take the isomers
left, as the neutron and decay libraries can disagree on an isomer's energy by
hundreds of keV, choosing the pairing with the least energy between each state
and its isomer and keeping their order. TENDL-2025, for example, lists Tb156
states at 88.4 and 200.1 keV, which are Tb156_m2 and the 24.4 h Tb156_m1 that
the ENDF/B-VIII.1 decay data puts at 69.6 keV. An isomer whose decay file gives
no excitation energy takes it from its isomeric transition, or lies anywhere
between its neighbours, and a state with no excitation energy in MF=8 takes
QM - QI from MF=9 or MF=10, as IRDFF-II needs. A product without isomers in the
decay data is the ground state. A state left over once every isomer is taken
goes to the ground state, as the chain has no nuclide for it, and those above an
isomer are listed in the output, as they may be an isomer the decay data does
not have.

Most reactions store their isomeric production as cross sections in MF=10 and
need no other data. The remainder store multiplicities in MF=9 which have to be
weighted by the reaction cross section, and as the MF=3 cross section is only
the background in the resolved resonance range these are reconstructed with
NJOY. Passing `--cross-sections` will instead read them from an existing HDF5
library, which avoids the NJOY runs if you have already made one.

Only the shape of the cross section is used, as a weight, so the NJOY modules
that do not affect it are skipped and the reconstruction tolerance is loosened.
This is what makes the actinides tractable, as the unresolved resonance
probability tables take over two hours per nuclide, and it changes the branching
ratios by less than 0.2%.

Use `--jobs` to process files in parallel. A whole TENDL library is about 2800
evaluations and takes roughly half an hour with `--jobs 20`, against many hours
in series.

## Other scripts

| Script name | Description |
|-|-|
| convert_tendl_rand | Downloads random TENDL evaluations from PSI and converts them to HDF5. Only certain nuclides are available. Writes a cross_sections_tendl.xml with the random evaluations added to the library in `OPENMC_CROSS_SECTIONS`. |
| sample_sandy | Samples random (Gaussian) evaluations of a nuclear data file from its covariance matrix with SANDY and converts them to HDF5. Writes a cross_sections_sandy.xml with the sampled evaluations added to the standard library. |
| generate_branching_ratios | Finds the branching ratios for the production of metastable states in the ENDF neutron files and collapses them with a multigroup neutron flux, writing a JSON file for add_branching_ratios. |
| add_branching_ratios | Adds branching ratios to a preexisting chain file, for any reaction present in the JSON file provided. |

# Testing

Install the test dependencies with `python -m pip install '.[tests]'`, then run
the offline suite with `python -m pytest -q -rs tests -m 'not network and not integration'`.
Tests stay in the flat [tests](tests) directory: [test_utils.py](tests/test_utils.py)
covers shared utilities, [test_urls.py](tests/test_urls.py) covers registry
validation, HTTP helper regressions and marked live URL checks, and script-specific
tests belong in files named test_&lt;script&gt;.py alongside them. Use pytest's
`tmp_path` for generated test artifacts rather than writing into the repository.

The `network` marker identifies live external URL checks; `integration` identifies
data download and processing tests. Pull requests and pushes run offline tests
and CLI help checks in [test_package.yml](.github/workflows/test_package.yml), and
offline URL syntax and repository-file checks in
[test_urls.yml](.github/workflows/test_urls.yml), without compiling OpenMC for the
URL jobs. Live URL checks run nightly or manually in a separate job of that same
workflow. Full, multi-GB processing runs only through the required script choice
in the manual [test_processing.yml](.github/workflows/test_processing.yml) workflow.

One URL is explicitly **not tested over HTTP** because of its Cloudflare
challenge:
<https://nds.iaea.org/fendl/data/neutron/fendl-FENDL-3.2c-neutron-endf.zip>.
URLs on wwwndc.jaea.go.jp (JENDL) are skipped when the host answers with a web
page instead of the file, as it does for scripted requests; those files have to
be downloaded in a browser. The syntax of every URL is still checked offline.
Other HTTP errors, including IAEA and Cloudflare 403 responses, remain failures,
not skips or expected failures.
Nightly/manual external health checks may remain red until blocked IAEA and
obsolete OECD URLs are restored; passing offline checks does not establish that
downloads are available.
