[![test_urls](https://github.com/shimwell/data/actions/workflows/test_urls.yml/badge.svg)](https://github.com/shimwell/data/actions/workflows/test_urls.yml)
[![test_package](https://github.com/openmc-data-storage/openmc_data/actions/workflows/test_package.yml/badge.svg)](https://github.com/openmc-data-storage/openmc_data/actions/workflows/test_package.yml)
[![test_convert_scripts](https://github.com/openmc-data-storage/openmc_data/actions/workflows/test_processing.yml/badge.svg)](https://github.com/openmc-data-storage/openmc_data/actions/workflows/test_processing.yml)


# OpenMC Data

Aims to facilitate the use of different nuclear data libraries with OpenMC by
providing command line tools that process and download nuclear data automatically.

# Prerequisites

You should have already installed OpenMC, see the [docs](https://docs.openmc.org/en/stable/quickinstall.html) for installation instructions.

Some scripts (mainly the generate scripts) require [NJOY](https://github.com/njoy/NJOY2016) to be installed and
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

The scripts accept input arguments, to find out the input arguments available
for a particular script run the script name with ```--help``` after the name.
For example:

```convert_endf --help```

## Produce Cross Section Files

In the convert and generate tables, each release lists the data it produces:
n = neutron, g = photon (gamma), s(a,b) = thermal scattering. Temperatures are
for neutron data; thermal scattering data keep the evaluation's own temperatures.

### Download cross sections

| Script name | Library | Release | Neutron temperatures (K) |
|-|-|-|-|
| download_endf | ENDF/B | VII.1<br>VIII.0<br>VIII.1  | 250, 293.6, 600, 900, 1200, 2500 |
| download_jeff | JEFF | 3.3<br>4.0 | 250, 293.6, 600, 900, 1200, 2500 |
| download_tendl | TENDL | 2019<br>2021  | 293.6 |

<!-- | Script name | Library | Release | Download available | Downloads ACE files and convert to HDF5 | Downloads ENDF files and convert to HDF5 | Convert local ACE files |
|-|-|-|-|-|-|-|
|generate_cendl| CENDL | 3.1<br>3.2 |  |  | :heavy_check_mark: |  |
|generate_endf| ENDF/B | VII.1 | [openmc.org](https://anl.box.com/shared/static/9igk353zpy8fn9ttvtrqgzvw1vtejoz6.xz) |  | :heavy_check_mark: |  |
|convert_endf| ENDF/B | VII.1 | [openmc.org](https://anl.box.com/shared/static/9igk353zpy8fn9ttvtrqgzvw1vtejoz6.xz) | :heavy_check_mark: | :heavy_check_mark: |  |
|generate_endf| ENDF/B | VIII.0 | [openmc.org](https://anl.box.com/shared/static/uhbxlrx7hvxqw27psymfbhi7bx7s6u6a.xz) |  | :heavy_check_mark: |  |
|convert_fendl| FENDL | 2.1<br>3.0<br>3.1a<br>3.1d<br>3.2 | [openmc.org 3.2](https://anl.box.com/shared/static/3cb7jetw7tmxaw6nvn77x6c578jnm2ey.xz) | :heavy_check_mark: |  |  |
|generate_jendl| JENDL | 4.0 |  |  | :heavy_check_mark: |  |
|convert_tendl| TENDL | 2015<br>2017<br>2019<br>2021|  | :heavy_check_mark: |  |  | -->

### Convert cross sections

| Script name | Library | Release | Neutron temperatures (K) |
|-|-|-|-|
|convert_endf | ENDF/B | VII.1 (n, g, s(a,b)) | 293.6 |
|convert_fendl | FENDL | 3.2c (n, g)<br>3.2b (n, g)<br>3.2a (n, g)<br>3.2 (n, g)<br>3.1d (n, g)<br>3.1a (n, g)<br>3.1 (n, g)<br>3.0 (n, g)<br>2.1 (n, g) | 3.2c, 3.2b, 3.2a, 3.2: 293.6<br>3.1d, 3.1a, 3.1, 3.0: not yet confirmed<br>2.1: 300 |
|convert_jeff | JEFF | 3.2 (n, s(a,b))<br>3.3 (n, s(a,b))<br>4.0 (n, s(a,b)) (default) | 3.2: 293, 300, 400, 500, 600, 700, 800, 900, 1000, 1200, 1500, 1800<br>3.3: 293, 600, 900, 1200, 1500, 1800<br>4.0: 0.1, 293, 300, 600, 900, 1200, 1500, 1800<br>(all by default; select with `-t`) |
|convert_tendl | TENDL | 2015 (n)<br>2017 (n)<br>2019 (n)<br>2021 (n) | 2015: 293.16<br>2017, 2019, 2021: 293.6 |

### Generate cross sections

| Script name | Library | Release | Neutron temperatures (K) |
|-|-|-|-|
| generate_cendl | CENDL | 3.1 (n)<br>3.2 (n) | 293.6 |
| generate_endf | ENDF/B | VII.1 (n, g, s(a,b))<br>VIII.0 (n, g, s(a,b))<br>VIII.1 (n, g, s(a,b)) | 250, 293.6, 600, 900, 1200, 2500<br>(default; change with `--temperatures`) |
| generate_fendl | FENDL | 3.2c (n)<br>3.2b (n)<br>3.2a (n)<br>3.2 (n)<br>3.1d (n)<br>3.1a (n)<br>3.0 (n) | 293.6 |
| generate_jendl | JENDL | 4.0 (n)<br>5.0 (n, g, s(a,b)) | 250, 293.6, 600, 900, 1200, 2500<br>(default; change with `--temperatures`) |
| generate_jeff | JEFF | 3.3\* (n, s(a,b))<br>4.0 (n, s(a,b)) | 250, 293.6, 600, 900, 1200, 2500<br>(default; change with `--temperatures`) |
| generate_tendl | TENDL | 2023 (n)<br>2025 (n) | 293.6 |

\* `generate_jeff -r 3.3` substitutes TENDL-2019 evaluations for C13 and O17, because
the JEFF 3.3 evaluations of these nuclides have defective MF=6 data. The C13 and O17
files in the output are therefore TENDL-2019 data, not JEFF. JEFF 4.0 has no
substitutions.

### Combine libraries

The generate and convert scripts never mix libraries, so photon data for a
neutron-only library (JEFF, TENDL) come from a separate run. `combine_libraries`
then merges the `cross_sections.xml` files. Libraries are listed in order of
preference: everything from the first is used, and a later library only adds
entries the earlier ones lack. Give the photon library as a photon-only library,
otherwise its neutron and thermal entries would also fill gaps in the first.

JEFF-4.0 neutron and thermal scattering data with ENDF/B-VIII.1 photon data:

```bash
generate_jeff -r 4.0                     # writes jeff-4.0-hdf5/
generate_endf -r viii.1 -p photon        # writes endfb-viii.1-hdf5/ (photon only)
combine_libraries \
    -l jeff-4.0-hdf5/cross_sections.xml endfb-viii.1-hdf5/cross_sections.xml \
    -o jeff-4.0-endfb-viii.1-photon.xml
```

TENDL-2025 neutron data with ENDF/B-VIII.1 photon data:

```bash
generate_tendl -r 2025                   # writes tendl-2025-hdf5/
generate_endf -r viii.1 -p photon        # writes endfb-viii.1-hdf5/ (photon only)
combine_libraries \
    -l tendl-2025-hdf5/cross_sections.xml endfb-viii.1-hdf5/cross_sections.xml \
    -o tendl-2025-endfb-viii.1-photon.xml
```

Without `-d` the combined XML is written to the current directory and points at
the original files. With `-d <directory>` the HDF5 files are copied there too.
The combined XML records, as a comment, how many entries of each type came from
which library. Point OpenMC at it with `openmc.config['cross_sections']` or
`OPENMC_CROSS_SECTIONS`.

Each `cross_sections.xml` written by the generate, convert and combine scripts starts with an XML comment
that records the data source, the number of entries of each type, the
openmc_data version and script, and any evaluations taken from another library.
OpenMC ignores XML comments, so the comment does not change how the library
loads. `openmc.data.DataLibrary` drops comments when it rewrites a file.

## Produce Depletion Chain files

### Download chain files

`download_chain` takes the library and release of the chain's neutron data as
one argument, for example `download_chain tendl-2023 -b FNS`.

| Script name | Library | Argument | Branching options|
|-|-|-|-|
|download_chain | ENDF/B | endf-b7.1<br>endf-b8.0 | None<br>SFR<br>PWR |
|download_chain | ENDF/B | endf-b8.1 | None<br>SFR<br>PWR<br>FNS |
|download_chain | JEFF | jeff-4.0 | None<br>SFR<br>PWR<br>FNS |
|download_chain | JENDL | jendl-5.0 | None<br>SFR<br>PWR<br>FNS |
|download_chain | TENDL | tendl-2017<br>tendl-2019 | None<br>SFR<br>PWR<br>FNS<br>FNS-ORIGEN |
|download_chain | TENDL | tendl-2023<br>tendl-2025 | None<br>SFR<br>PWR<br>FNS |

Chain files are named after where each part of their data comes from,
`chain_n-{neutron}_decay-{decay data}_fy-{fission yields}_{branching}.xml`. For
example `chain_n-tendl-2023_decay-endf-b8.0_fy-endf-b8.0_fns.xml` is TENDL-2023
neutron data with ENDF/B-VIII.0 decay data and neutron induced fission yields,
and FNS branching ratios. Chains without branching ratios have no suffix.
`download_chain` and `generate_chain` both name their files this way.

The JEFF-4.0 and JENDL-5.0 chains are made with `generate_chain jeff-4.0` and
`generate_chain jendl-5.0` and take their neutron, decay and fission yield data from
their own library only, as do the ENDF/B chains. Their FNS branching ratios come
from the isomeric production data of the same library, with the decay data of
the same library passed to `generate_branching_ratios --decay`.

| Chain | Nuclides | FNS reaction types | FNS branched channels | Size |
|-|-|-|-|-|
| ENDF/B-VIII.1 | 3820 | 30 | 236 | 28 MB |
| JEFF-4.0 | 3851 | 29 | 2742 | 9 MB |
| JENDL-5.0 | 4070 | 28 | 2328 | 66 MB |

ENDF/B-VIII.1 has isomeric production data for far fewer reactions than JEFF-4.0,
JENDL-5.0 or TENDL, so its FNS chain splits fewer channels. The JENDL-5.0 chains
are larger because its decay sublibrary holds more, and more detailed, decay
radiation spectra.

All the TENDL chains are made with `generate_chain` using decay data and neutron
induced fission yields from ENDF/B-VIII.0, so the releases can be compared
against one another.

### Generate chain files

`generate_chain` takes the library and release as one argument, for example
`generate_chain jeff-4.0`.

| Script name | Library | Argument | Branching options |
|-|-|-|-|
|generate_chain | ENDF/B | endf-b7.1<br>endf-b8.0<br>endf-b8.1 | None<br>SFR<br>PWR<br>FNS |
|generate_chain | JEFF | jeff-3.3<br>jeff-4.0 | None<br>SFR<br>PWR<br>FNS |
|generate_chain | JENDL | jendl-5.0 | None<br>SFR<br>PWR<br>FNS |
|generate_chain | TENDL | tendl-2015<br>tendl-2017<br>tendl-2019<br>tendl-2021<br>tendl-2023<br>tendl-2025 | None<br>SFR<br>PWR<br>FNS |
|generate_serpent_fissq | |  |  |
|generate_endf71_chain_casl | ENDF/B |  | None<br>SFR<br>PWR |

By default the decay data and neutron induced fission yields come from the same
library as the neutron data. `--decay-data-lib` and `--fission-yields-lib` take
them from any other library that has them instead (endf-b7.1, endf-b8.0,
endf-b8.1, jeff-3.3, jeff-4.0 or jendl-5.0). TENDL has no decay or fission yield
sublibraries, so both options are needed for it.

```bash
# JENDL-5.0 neutron data with ENDF/B-VIII.1 decay data and JENDL-5.0 yields,
# written to chain_n-jendl-5.0_decay-endf-b8.1_fy-jendl-5.0.xml
generate_chain jendl-5.0 --decay-data-lib endf-b8.1

# how the hosted TENDL chains are made, written to
# chain_n-tendl-2023_decay-endf-b8.0_fy-endf-b8.0.xml
generate_chain tendl-2023 --decay-data-lib endf-b8.0 --fission-yields-lib endf-b8.0
```

The generate scripts write the chain without branching ratios (None). SFR and
PWR are added with `add_branching_ratios` and the bundled
`branching_ratios_sfr.json` and `branching_ratios_pwr.json`. FNS branching ratios
are made from the library's own isomeric production data with
`generate_branching_ratios` and added with `add_branching_ratios`, as shown below.

<!-- | Sctipt name | Library | Release | Download available | Download ENDF files and generates XML chain files |
|-|-|-|-|-|
|generate_endf71_chain_casl|ENDF/B|-|[https://github.com/openmc-dev/data/tree/master/depletion](https://github.com/openmc-dev/data/tree/master/depletion)|:heavy_check_mark:|
|generate_endf_chain|ENDF/B|-|[https://github.com/openmc-dev/data/tree/master/depletion](https://github.com/openmc-dev/data/tree/master/depletion)|:heavy_check_mark:|
|generate_serpent_fissq|-|-|[https://github.com/openmc-dev/data/tree/master/depletion](https://github.com/openmc-dev/data/tree/master/depletion)|:heavy_check_mark:|
|generate_tendl_chain|TENDL|2019<br>2021|[https://github.com/openmc-dev/data/tree/master/depletion](https://github.com/openmc-dev/data/tree/master/depletion)|:heavy_check_mark:| -->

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
values. Counts below are for TENDL 2017.

| Branching option | Reactions covered | Branched channels | Ratios come from |
|-|-|-|-|
| None | none | 0 | |
| SFR<br>PWR | `(n,gamma)` only | 101 | [Serpent default isomeric branching ratios](https://serpent.vtt.fi/mediawiki/index.php?title=Default_isomeric_branching_ratios) |
| FNS-ORIGEN | 15 reaction types | 2355 | ORIGEN |
| FNS | 35 reaction types | 14692 | the TENDL files themselves |

The reactor options only ever split capture. For a fusion spectrum the threshold
reactions matter most, and in the FNS chains `(n,gamma)` is only the fourth
largest group behind `(n,na)`, `(n,3He)` and `(n,2n)`, so SFR and PWR leave out
most of what an activation calculation needs.

FNS-ORIGEN is an earlier TENDL 2017 and 2019 chain hosted on the
[openmc_activator](https://github.com/jbae11/openmc_activator) repository, whose
branching ratios are derived from ORIGEN data rather than from TENDL. It is kept
available for comparison, but the FNS chains are the TENDL only option and the
two can differ substantially. For Ag107 capture to Ag108_m1 under a fusion
spectrum, for example, FNS gives 0.056 against FNS-ORIGEN's 0.348, because the
FNS value is reaction rate weighted and the majority of the capture rate sits in
the resolved resonance range where the isomeric ratio is small.

The JSON file written by `generate_branching_ratios` is in the same format as the `branching_ratios_pwr.json`
and `branching_ratios_sfr.json` files, so it can be applied to a chain file with
`add_branching_ratios`.

```bash
# downloads the ENDF files and makes a chain file from them
generate_chain tendl-2017 --decay-data-lib endf-b8.0 --fission-yields-lib endf-b8.0

# collapses the isomeric production data with a fusion neutron source spectrum
# taken from the IAEA CoNDERC FNS benchmark
generate_branching_ratios \
    --neutron-dir tendl-2017-endf/neutron \
    --fispact-fluxes fns/Ag/2000exp_5min_fluxes \
    --chain chain_n-tendl-2017_decay-endf-b8.0_fy-endf-b8.0.xml \
    --decay endf-b8.0-endf/decay --decay-pattern '*.endf' \
    --jobs 20 \
    -o branching_ratios_tendl_2017_fns.json

# adds the branching ratios to the chain file
add_branching_ratios \
    -i chain_n-tendl-2017_decay-endf-b8.0_fy-endf-b8.0.xml \
    -b branching_ratios_tendl_2017_fns.json \
    -o chain_n-tendl-2017_decay-endf-b8.0_fy-endf-b8.0_fns.xml
```

The MF=8 section lists the excited states of each product by excitation energy
but not by isomer number. Pass the decay sublibrary used for the chain with
`--decay` so that each state is matched to the isomer with the closest
excitation energy. Without it the states are numbered in order of energy, which
mislabels an isomer whenever an evaluation lists a higher isomer without the
lower one. JEFF-4.0 Ta181 capture, for example, only lists the 519.6 keV
Ta182_m2 state, which ranking calls Ta182_m1. When an evaluation lists a
metastable state that the decay data has no isomer for, such as the 200.1 keV
Tb156 state in TENDL next to the 88.4 keV Tb156_m2, the isomer goes to the
nearest state and the other is counted as the ground state, as the chain has no
nuclide for it.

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
| convert_tendl_rand | Download random TENDL libraries from PSI and convert it to a HDF5 library for use with OpenMC. Only certain nuclides are available from PSI. This script generates a cross_sections_tendl.xml file with random TENDL evaluations plus a standard library located in 'OPENMC_CROSS_SECTIONS' |
| sample_sandy | This scripts generates random (gaussian) evaluations of a nuclear data file following its covariance matrix using SANDY, and converts them to HDF5 for use in OpenMC. Script generates a cross_sections_sandy.xml file with the standard library plus the sampled evaluations. |
| make_compton | |
| make_stopping_powers | |
| generate_branching_ratios | Finds the branching ratios for the production of metastable states in the ENDF neutron files and collapses them with a multigroup neutron flux, writing a JSON file for add_branching_ratios. |
| add_branching_ratios | Adds branching ratios to a preexisting chain file, for any reaction present in the JSON file provided. |
| reduce_chain | |
| combine_libraries | Combines multiple cross_section.xml files into a single cross_section.xml. |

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

Exactly one URL is explicitly **not tested over HTTP** because of its Cloudflare
challenge:
<https://nds.iaea.org/fendl/data/neutron/fendl-FENDL-3.2c-neutron-endf.zip>.
Its syntax is still checked offline. Other HTTP errors, including IAEA and
Cloudflare 403 responses, remain failures, not skips or expected failures.
Nightly/manual external health checks may remain red until blocked IAEA and
obsolete OECD URLs are restored; passing offline checks does not establish that
downloads are available.
