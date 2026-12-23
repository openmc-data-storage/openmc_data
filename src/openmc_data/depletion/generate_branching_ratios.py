#!/usr/bin/env python3

"""
Generates a JSON file of branching ratios for the production of metastable
states, collapsed with a user provided multigroup neutron flux.

The branching ratios are taken from the isomeric production data in the ENDF
neutron files. The MF=8 section of each evaluation identifies the isomeric
states of every reaction product, their excitation energies, and whether the
production data is stored as multiplicities in MF=9 or as cross sections in
MF=10. The one group branching ratio for each isomeric state is the reaction
rate weighted average

    branching ratio = sum(production * flux) / sum(all productions * flux)

which is the weighting that preserves the production rate of each isomer when
the chain file only has a single energy group.

Branching ratios are spectrum dependent so a flux that is representative of the
simulation is needed. Fusion neutron source spectra can be found in the IAEA
CoNDERC FNS benchmark (https://nds.iaea.org/conderc/fusion/) as FISPACT-II
fluxes files, which can be passed in with the --fluxes-file option.

Every reaction that has isomeric production data is covered, not just capture.
For TENDL this is 35 of the reactions that OpenMC chain files can represent, and
for a fusion spectrum the threshold reactions such as (n,na), (n,3He) and (n,2n)
produce more branched channels than (n,gamma) does. The bundled
branching_ratios_pwr.json and branching_ratios_sfr.json files, by contrast, only
contain (n,gamma) ratios.

The resulting JSON file can be applied to a chain file with the
add_branching_ratios command line tool.
"""

import argparse
import io
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np


class CustomFormatter(
    argparse.ArgumentDefaultsHelpFormatter, argparse.RawDescriptionHelpFormatter
):
    pass


parser = argparse.ArgumentParser(
    prog="generate_branching_ratios", description=__doc__, formatter_class=CustomFormatter
)
parser.add_argument(
    "-n",
    "--neutron-dir",
    type=Path,
    required=True,
    help="Directory of ENDF neutron files, searched recursively. This is the "
    "neutron directory that generate_chain creates when it downloads and "
    "extracts the ENDF files",
)
parser.add_argument(
    "--pattern",
    default="*.tendl",
    help="Glob pattern used to find the ENDF neutron files in the neutron directory",
)
flux_group = parser.add_mutually_exclusive_group(required=True)
flux_group.add_argument(
    "--fluxes-file",
    type=Path,
    help="A FISPACT-II fluxes file: the flux of each group from the highest "
    "energy to the lowest, then a normalisation line and a name line. The group "
    "structure is taken from the number of groups, so --energy-bins and "
    "--flux-order are not needed. The 172, 175, 315, 616, 709 and 1102 group "
    "structures are read without extra packages, others need pypact. This is "
    "the format of the IAEA CoNDERC benchmark spectra",
)
flux_group.add_argument(
    "--flux-values",
    type=Path,
    help="File of whitespace separated multigroup flux values, one per group, "
    "with the group structure given by --energy-bins and the order by "
    "--flux-order",
)
parser.add_argument(
    "--energy-bins",
    default="CCFE-709",
    help="Group boundaries in eV for --flux-values, either the name of an OpenMC "
    "group structure (for example CCFE-709 or VITAMIN-J-175) or a file of "
    "whitespace separated boundaries in ascending order",
)
parser.add_argument(
    "--flux-order",
    choices=["ascending", "descending"],
    default="descending",
    help="Whether the values in --flux-values run from low to high energy or from high "
    "to low energy. FISPACT-II fluxes files are stored descending",
)
parser.add_argument(
    "--cross-sections",
    type=Path,
    default=None,
    help="Path to a cross_sections.xml file. Reaction cross sections needed to "
    "weight the MF=9 multiplicities are read from this HDF5 library instead of "
    "being reconstructed with NJOY, which is much quicker if the library "
    "already exists. The library should be made from the same ENDF files",
)
parser.add_argument(
    "--temperature",
    type=float,
    default=294.0,
    help="Temperature in Kelvin used when reconstructing cross sections",
)
parser.add_argument(
    "--chain",
    type=Path,
    default=None,
    help="Optional chain file used to check that the parent and target nuclides "
    "exist in the chain. Branching ratios for nuclides that are not in the "
    "chain are dropped and reported",
)
parser.add_argument(
    "--decay",
    type=Path,
    nargs="+",
    default=None,
    help="ENDF decay sublibrary used for the chain, as files, multi-material "
    "tapes or directories. The MF=8 states each evaluation gives a product "
    "are paired one to one with the product's isomers in the decay data, by "
    "excitation energy and then in order. Without it the states are numbered "
    "by ranking their excitation energies, which mislabels an isomer when an "
    "evaluation lists a higher isomer but not a lower one, for example "
    "Ta182_m2 from Ta181 capture",
)
parser.add_argument(
    "--decay-pattern",
    default="*",
    help="Glob pattern used to find the decay files in --decay directories",
)
parser.add_argument(
    "-j",
    "--jobs",
    type=int,
    default=1,
    help="Number of ENDF files to process at the same time. Reconstructing the "
    "cross sections needed for the MF=9 reactions with NJOY takes tens of "
    "seconds per nuclide, so a whole library is worth running in parallel",
)
parser.add_argument(
    "-o",
    "--output",
    type=Path,
    default=Path("branching_ratios.json"),
    help="Filename of the JSON file produced",
)

parser.set_defaults()
# set by main, from the command line
args = None


# FISPACT-II group structures that OpenMC also has, under these names, so a
# fluxes file using one of them can be read without pypact. OpenMC rounds some
# boundaries differently, by at most 4.4e-5 relative, so the FISPACT-II
# boundaries from pypact are used when it is installed.
FISPACT_GROUP_STRUCTURES = {
    172: "XMAS-172",
    175: "VITAMIN-J-175",
    315: "TRIPOLI-315",
    616: "LLNL-616",
    709: "CCFE-709",
    1102: "UKAEA-1102",
}


def read_fispact_fluxes(path):
    """Return (group boundaries, flux values) from a FISPACT-II fluxes file,
    both in ascending energy order.

    The file holds the flux of each group from the highest energy to the lowest,
    followed by a normalisation line and a name line, and the group structure is
    the standard FISPACT-II one with that number of groups.
    """
    lines = [line for line in Path(path).read_text().splitlines() if line.strip()]
    if len(lines) < 3:
        raise ValueError(f"{path} is too short to be a FISPACT-II fluxes file")
    # the last two lines are the normalisation and the name
    try:
        descending = [float(value) for line in lines[:-2] for value in line.split()]
    except ValueError as error:
        raise ValueError(f"{path} is not a FISPACT-II fluxes file: {error}") from None
    groups = len(descending)
    values = np.asarray(descending[::-1], dtype=float)

    try:
        from pypact.input.groupstructures import ALL_GROUPS
    except ImportError:
        ALL_GROUPS = None

    if ALL_GROUPS is None or groups not in ALL_GROUPS:
        if groups in FISPACT_GROUP_STRUCTURES:
            import openmc.mgxs
            name = FISPACT_GROUP_STRUCTURES[groups]
            boundaries = np.asarray(openmc.mgxs.GROUP_STRUCTURES[name], dtype=float)
            return boundaries, values

    if ALL_GROUPS is None:
        raise ValueError(
            f"{path} has {groups} groups. The {', '.join(map(str, FISPACT_GROUP_STRUCTURES))} "
            "group FISPACT-II structures are read without extra packages. For "
            "another, install pypact (pip install pypact), or give the values with "
            "--flux-values and the boundaries with --energy-bins"
        ) from None
    if groups not in ALL_GROUPS:
        raise ValueError(f"{path} has {groups} groups, which is not a FISPACT-II "
                         "group structure")
    return np.sort(np.asarray(ALL_GROUPS[groups], dtype=float)), values


def read_flux():
    """Return (group boundaries, flux values) both in ascending energy order."""
    if args.fluxes_file is not None:
        boundaries, values = read_fispact_fluxes(args.fluxes_file)
    else:
        import openmc.mgxs

        values = np.array(args.flux_values.read_text().replace(",", " ").split(), dtype=float)
        if args.energy_bins in openmc.mgxs.GROUP_STRUCTURES:
            boundaries = np.asarray(
                openmc.mgxs.GROUP_STRUCTURES[args.energy_bins], dtype=float
            )
        else:
            boundaries = np.array(
                Path(args.energy_bins).read_text().replace(",", " ").split(), dtype=float
            )
        if args.flux_order == "descending":
            values = values[::-1]

    if len(boundaries) != len(values) + 1:
        raise ValueError(
            f"Got {len(values)} flux values which needs {len(values) + 1} group "
            f"boundaries but {len(boundaries)} boundaries were found"
        )
    return boundaries, values


# Within this many eV a state's excitation energy and an isomer's are taken to
# be the same level
ISOMER_ENERGY_TOLERANCE = 3000.0


def isomeric_transition(evaluation):
    """(Q in eV, final state RFS) of the first isomeric transition (RTYP 3) in
    a decay evaluation's MF=8 MT=457, or None when it has none."""
    from openmc.data.endf import get_head_record, get_list_record

    if (8, 457) not in evaluation.section:
        return None
    section = io.StringIO(evaluation.section[(8, 457)])
    *_, stable, _ = get_head_record(section)
    if stable == 1:
        return None
    get_list_record(section)  # half-life and mean decay energies
    items, values = get_list_record(section)
    for i in range(items[5]):
        rtyp, rfs, q = values[6 * i:6 * i + 3]
        if rtyp == 3.0:
            return q, int(rfs)
    return None


def isomer_energies(states):
    """{metastable state: (excitation energy in eV or None, LIS)} of one nuclide.

    ``states`` is {LISO: (ELIS, LIS, isomeric transition)} as the decay data
    gives them. The stated ELIS is taken when it is positive. Otherwise an
    isomer's energy is the Q of its isomeric transition plus the energy of the
    state that transition lands on, when that is known. Without either its
    energy is unknown (None) rather than zero or the bare Q, as an isomer at a
    wrong energy can match a level that happens to sit there.
    """
    resolved = {0: 0.0}
    out = {}
    for liso in sorted(states):
        if liso == 0:
            continue
        elis, lis, transition = states[liso]
        if elis > 0.0:
            energy = elis
        elif transition and transition[0] > 0.0 and resolved.get(transition[1]) is not None:
            energy = transition[0] + resolved[transition[1]]
        else:
            energy = None
        resolved[liso] = energy
        out[liso] = (energy, lis)
    return out


def decay_isomers():
    """Return {(Z, A): {metastable state: (excitation energy in eV or None, LIS)}}
    from the --decay files, or None when they were not given."""
    if args.decay is None:
        return None
    import openmc.data

    paths = []
    for path in args.decay:
        if path.is_dir():
            paths.extend(p for p in sorted(path.rglob(args.decay_pattern)) if p.is_file())
        else:
            paths.append(path)

    states = defaultdict(dict)
    for path in paths:
        for material in openmc.data.endf.get_evaluations(path):
            evaluation = openmc.data.endf.as_evaluation(material)
            target = evaluation.target
            key = (target["atomic_number"], target["mass_number"])
            states[key][target["isomeric_state"]] = (
                target["excitation_energy"], target["state"], isomeric_transition(evaluation)
            )
    isomers = {key: isomer_energies(s) for key, s in states.items()}
    isomers = {key: value for key, value in isomers.items() if value}
    if not isomers:
        raise ValueError(f"No isomers found in the decay data {args.decay}")
    print(f"Read {sum(map(len, isomers.values()))} isomers from the decay data")
    return isomers


def mf8_states(evaluation, mt):
    """[(ZA of the product, ELFS, LMF, LFS)] of one MF=8 section."""
    from openmc.data.endf import get_cont_record, get_head_record, get_list_record

    section = io.StringIO(evaluation.section[(8, mt)])
    *_, number_states, no_data = get_head_record(section)
    states = []
    for _ in range(number_states):
        if no_data == 1:
            items = get_cont_record(section)
        else:
            items, _values = get_list_record(section)
        za_product, excitation, lmf, lfs = items[:4]
        states.append((int(za_product), float(excitation), int(lmf), int(lfs)))
    return states


def q_values(evaluation, mf, mt):
    """Return {LFS: (QM, QI)} from an MF=9 or MF=10 section."""
    from openmc.data.endf import get_head_record, get_tab1_record

    section = io.StringIO(evaluation.section[(mf, mt)])
    *_, number_states, _ = get_head_record(section)
    out = {}
    for _ in range(number_states):
        params, _tabulated = get_tab1_record(section)
        out[int(params[3])] = (params[0], params[1])
    return out


def evaluation_levels(evaluation):
    """{ZA of the product: {LFS: excitation energy in eV or None}} over every
    MF=8 section of a neutron evaluation.

    An excited state's energy is its ELFS when that is positive and otherwise
    QM - QI from its MF=9 or MF=10 subsection, when that is positive. IRDFF-II
    writes ELFS = 0 for Nb93m, Nb92m, Rh103m and Ag110m, and QI as ELFS for
    Hg199m and Pb204m, where the Q values give the energy. A level that several
    reactions list is one level, at the lowest energy any of them states.
    """
    levels = defaultdict(dict)
    for mf, mt in sorted(evaluation.section):
        if mf != 8 or mt in (454, 457, 459):
            continue
        for za_product, excitation, lmf, lfs in mf8_states(evaluation, mt):
            if za_product // 1000 <= 0 or za_product % 1000 <= 0:
                continue
            if lfs == 0:
                energy = 0.0
            elif excitation > 0.0:
                energy = excitation
            else:
                energy = None
                if (lmf, mt) in evaluation.section:
                    qm, qi = q_values(evaluation, lmf, mt).get(lfs, (0.0, 0.0))
                    if qm - qi > 0.0:
                        energy = qm - qi
            known = levels[za_product]
            if lfs not in known:
                known[lfs] = energy
            elif energy is not None:
                known[lfs] = energy if known[lfs] is None else min(known[lfs], energy)
    return levels


def place_levels(levels, isomers, tolerance=ISOMER_ENERGY_TOLERANCE):
    """Place the levels one evaluation gives a product on the product's isomers.

    ``levels`` is {LFS: excitation energy in eV or None}. ``isomers`` is
    {metastable state: (excitation energy in eV or None, LIS)} from the decay
    data, or None when it has no isomers of the product. Returns {LFS: state}
    where the state is 0 for the ground state, the metastable state of an
    isomer, or None for a level that no isomer is left for.

    The ground state is the ground state, and a product without isomers takes
    every level to its ground state. Otherwise each excited level is paired
    with one isomer and no isomer with two levels. Of the ways to pair them,
    the one taken is, in turn, the one

    1. pairing most levels with an isomer whose energy is within ``tolerance``
       of the level's own, since an energy that matches says which state a
       level is;
    2. pairing the most levels: a level and an isomer far apart are still one
       state when the two level schemes disagree on its energy, as they do by
       hundreds of keV for Ir194's 171 d isomer;
    3. with the least energy between each level and its isomer, an energy that
       is not known lying anywhere between its neighbours' energies;
    4. keeping the order, a higher level on a higher isomer: two level schemes
       agree on the order of a nuclide's isomers more often than on their
       energies (TENDL-2017 has In118's at 60 and 200 keV where the UKAEA 2012
       decay data has them at 100 and 140 keV);
    5. pairing most levels with the isomer whose level index (LIS) is the
       level's own number, which counts only when nothing else can tell.

    A level left over when every isomer is paired goes to the ground state when
    it is more than ``tolerance`` below every isomer, as it can only cascade
    there. Otherwise no isomer is left for it and its state is None. Every
    pairing is weighed, which is cheap: no evaluation gives one product more
    than three excited levels, and no decay library gives a nuclide more than
    three isomers.
    """
    placed = {lfs: 0 for lfs in levels if lfs == 0}
    metastable = sorted((m, value) for m, value in (isomers or {}).items() if m > 0)
    excited = sorted((lfs, energy) for lfs, energy in levels.items() if lfs > 0)
    if not metastable:
        placed.update({lfs: 0 for lfs, _energy in excited})
        return placed

    def span(energies, i):
        # an energy that is not known lies between its neighbours' energies
        if energies[i] is not None:
            return energies[i], energies[i]
        low = max((e for e in energies[:i] if e is not None), default=0.0)
        high = min((e for e in energies[i + 1:] if e is not None), default=math.inf)
        return low, high

    isomer_energy = [value[0] for _m, value in metastable]
    isomer_span = [span(isomer_energy, j) for j in range(len(metastable))]
    level_energy = [energy for _lfs, energy in excited]
    level_span = [span(level_energy, i) for i in range(len(excited))]
    by_energy = sorted(range(len(excited)), key=lambda i: (level_span[i][0], excited[i][0]))
    rank = {i: r for r, i in enumerate(by_energy)}

    def close(i, j):
        e, s = level_energy[i], isomer_energy[j]
        return e is not None and s is not None and abs(e - s) <= tolerance

    def gap(i, j):
        # to the nearest eV, so energies that differ by rounding tie
        (low, high), (isomer_low, isomer_high) = level_span[i], isomer_span[j]
        return math.floor(max(isomer_low - high, low - isomer_high, 0.0) + 0.5)

    def score(pairing):
        pairs = [(i, j) for i, j in enumerate(pairing) if j is not None]
        crossings = sum(1 for i1, j1 in pairs for i2, j2 in pairs
                        if rank[i1] < rank[i2] and j1 > j2)
        return (
            -sum(close(i, j) for i, j in pairs),
            -len(pairs),
            sum(gap(i, j) for i, j in pairs),
            crossings,
            -sum(metastable[j][1][1] == excited[i][0] for i, j in pairs),
        )

    # every pairing, each level to one free isomer or to none, and of equal
    # scores the first found, which leaves a level on the lowest isomer it can
    def pairings(i, used):
        if i == len(excited):
            yield ()
            return
        for j in range(len(metastable)):
            if j not in used:
                for rest in pairings(i + 1, used | {j}):
                    yield (j, *rest)
        for rest in pairings(i + 1, used):
            yield (None, *rest)

    best = min(pairings(0, frozenset()), key=score)
    lowest = min(low for low, _high in isomer_span)
    for i, (lfs, energy) in enumerate(excited):
        if best[i] is not None:
            placed[lfs] = metastable[best[i]][0]
        elif energy is not None and energy < lowest - tolerance:
            placed[lfs] = 0
        else:
            placed[lfs] = None
    return placed


def isomer_targets(evaluation, mt, isomers=None, unplaced=None):
    """Map the ENDF final state number to a nuclide name for one MF=8 section.

    The final state number (LFS) counts excited states of the product while
    OpenMC nuclide names count metastable states, and the two are not the same.
    TENDL only tabulates the ground state and the states that are metastable,
    so without ``isomers`` the metastable index is found by ranking the states
    of each product by their excitation energy (ELFS).

    With ``isomers`` from the decay data, the levels the evaluation gives each
    product, across all its reactions, are placed on the product's isomers by
    place_levels: one level to one isomer, by energy and then in order. A level
    no isomer is left for is counted as the ground state, as the chain has no
    nuclide for it, and is added to ``unplaced`` as (ZA, LFS, energy) when that
    list is given.

    Returns {LFS: (nuclide name, LMF)} where LMF is the file, 9 or 10, that
    holds the production data. Several states can map to the same nuclide.
    """
    from openmc.data import gnds_name

    states = mf8_states(evaluation, mt)

    # the final state numbers index into the MF=9 or MF=10 subsections so they
    # have to be unique for the mapping to be unambiguous
    final_states = [state[3] for state in states]
    if len(set(final_states)) != len(final_states):
        return {}

    levels = evaluation_levels(evaluation) if isomers is not None else None
    targets = {}
    for za_product in {state[0] for state in states}:
        product_states = sorted(
            (state for state in states if state[0] == za_product), key=lambda s: s[1]
        )
        z, a = divmod(za_product, 1000)
        if levels is not None and z > 0 and a > 0:
            placed = place_levels(levels[za_product], isomers.get((z, a)))
            for _za, _excitation, lmf, lfs in product_states:
                state = placed[lfs]
                if state is None:
                    if unplaced is not None:
                        unplaced.append((za_product, lfs, levels[za_product][lfs]))
                    state = 0
                targets[lfs] = (gnds_name(z, a, state), lmf)
            continue
        metastable = 0
        for _za, excitation, lmf, lfs in product_states:
            if excitation <= 0.0:
                state = 0
            else:
                metastable += 1
                state = metastable
            targets[lfs] = (gnds_name(z, a, state), lmf)
    return targets


def ratios_by_target(targets, rates):
    """Sum the reaction rates into each final state to branching ratios."""
    total = sum(rates.values())
    ratios = {}
    for lfs, rate in rates.items():
        name = targets[lfs][0]
        ratios[name] = ratios.get(name, 0.0) + rate / total
    return ratios


def production_data(evaluation, mf, mt):
    """Return {LFS: Tabulated1D} from an MF=9 or MF=10 section."""
    from openmc.data.endf import get_head_record, get_tab1_record

    section = io.StringIO(evaluation.section[(mf, mt)])
    *_, number_states, _ = get_head_record(section)
    data = {}
    for _ in range(number_states):
        params, tabulated = get_tab1_record(section)
        data[params[3]] = tabulated
    return data


class CrossSections:
    """Reaction cross sections used to weight MF=9 multiplicities."""

    def __init__(self, cross_sections=None, temperature=294.0):
        self._library = None
        self.temperature = temperature
        # reconstructing a nuclide is by far the slowest part of this script so
        # the most recent one is kept, the reactions of a nuclide are processed
        # together so only one needs to be held at a time
        self._cache_key = None
        self._cache = None
        if cross_sections is not None:
            import openmc.data

            self._library = openmc.data.DataLibrary.from_xml(cross_sections)

    def _nuclide(self, path, name):
        import openmc.data

        if self._cache_key == path:
            return self._cache
        if self._library is not None:
            entry = self._library.get_by_material(name, data_type="neutron")
            nuclide = None
            if entry is not None:
                try:
                    nuclide = openmc.data.IncidentNeutron.from_hdf5(entry["path"])
                except OSError:
                    # the paths in a cross_sections.xml are relative to it, which
                    # does not resolve if the file is reached through a symlink
                    nuclide = None
        else:
            # NJOY reconstructs the resonances, which cannot be skipped as the
            # MF=3 cross section is only the background in the resolved range.
            #
            # Only the shape of the cross section is wanted, as a weight, so the
            # modules that do not affect it are turned off and the reconstruction
            # tolerance is loosened. This matters enormously for the actinides,
            # where the unresolved resonance probability tables from purr take
            # over two hours per nuclide against about eight seconds without
            # them, while the branching ratios move by at most 0.2 percent.
            try:
                nuclide = openmc.data.IncidentNeutron.from_njoy(
                    str(path),
                    temperatures=[self.temperature],
                    purr=False,
                    heatr=False,
                    gaspr=False,
                    error=0.01,
                )
            except Exception:
                nuclide = None
        self._cache_key = path
        self._cache = nuclide
        return nuclide

    def get(self, path, name, mt, energies):
        """Return the cross section for one reaction at the given energies."""
        nuclide = self._nuclide(path, name)
        if nuclide is None or mt not in nuclide:
            return None
        cross_section = nuclide[mt].xs
        key = f"{int(self.temperature)}K"
        if key not in cross_section:
            key = sorted(cross_section)[0]
        return cross_section[key](energies)


def chain_nuclides():
    """Return {nuclide name: set of its reaction types} for the chain file, or
    None when no chain was given."""
    if args.chain is None:
        return None
    import openmc.deplete

    return {
        nuclide.name: {reaction.type for reaction in nuclide.reactions}
        for nuclide in openmc.deplete.Chain.from_xml(args.chain).nuclides
    }


# state shared with the worker processes, set by init_worker. Workers may be
# started fresh rather than forked (the default from Python 3.14 on Linux), so
# they get everything through init_worker and nothing from the global args
_state = {}


def init_worker(midpoints, flux, in_chain, isomers=None, cross_sections=None,
                temperature=294.0):
    import openmc.deplete.chain

    _state["isomers"] = isomers
    _state["midpoints"] = midpoints
    _state["flux"] = flux
    _state["in_chain"] = in_chain
    _state["cross_sections"] = CrossSections(cross_sections, temperature)
    _state["mt_to_reaction"] = {
        mt: name
        for name, info in openmc.deplete.chain.REACTIONS.items()
        for mt in info.mts
    }


def process_file(path):
    """Find the branching ratios in one ENDF neutron file.

    Returns (ratios, skipped) where ratios is {reaction: {target: ratio}} for
    this file's nuclide and skipped is a list of (reason, description).
    """
    from openmc.data import gnds_name
    from openmc.data.endf import Evaluation

    midpoints = _state["midpoints"]
    flux = _state["flux"]
    in_chain = _state["in_chain"]
    mt_to_reaction = _state["mt_to_reaction"]

    ratios_by_reaction = {}
    skipped = []

    try:
        evaluation = Evaluation(path)
    except Exception as e:
        return None, [("unreadable evaluation", f"{path.name} ({e})")]
    parent = evaluation.gnds_name

    for mf, mt in sorted(evaluation.section):
        if mf != 8 or mt not in mt_to_reaction:
            continue
        reaction = mt_to_reaction[mt]
        unplaced = []
        targets = isomer_targets(evaluation, mt, _state["isomers"], unplaced)
        for za_product, lfs, energy in unplaced:
            at = "of unknown energy" if energy is None else f"at {energy / 1e3:.1f} keV"
            skipped.append((
                "level with no isomer left for it, counted as the ground state",
                f"{parent} {reaction} level {lfs} {at} ({gnds_name(*divmod(za_product, 1000), 0)})",
            ))

        # only reactions that make more than one state of a product branch
        if len({name for name, _lmf in targets.values()}) < 2:
            continue

        lmf = {lmf for _name, lmf in targets.values()}
        if len(lmf) != 1 or lmf.pop() not in (9, 10):
            skipped.append(("unsupported MF=8 layout", f"{parent} {reaction}"))
            continue
        data_mf = next(iter(targets.values()))[1]
        if (data_mf, mt) not in evaluation.section:
            skipped.append((f"MF={data_mf} section missing", f"{parent} {reaction}"))
            continue

        production = production_data(evaluation, data_mf, mt)
        weight = flux
        if data_mf == 9:
            # MF=9 holds multiplicities so the reaction cross section is needed
            # to turn them into a reaction rate weighting
            cross_section = _state["cross_sections"].get(path, parent, mt, midpoints)
            if cross_section is None:
                skipped.append(
                    ("no cross section for MF=9 weighting", f"{parent} {reaction}")
                )
                continue
            weight = cross_section * flux

        rates = {
            lfs: float(np.sum(tabulated(midpoints) * weight))
            for lfs, tabulated in production.items()
            if lfs in targets
        }
        total = sum(rates.values())
        if total <= 0.0:
            skipped.append(("zero reaction rate for this flux", f"{parent} {reaction}"))
            continue

        ratios = ratios_by_target(targets, rates)

        if in_chain is not None:
            missing = ({parent} | set(ratios)) - in_chain.keys()
            if missing:
                skipped.append(
                    (
                        "not in chain file",
                        f"{parent} {reaction} ({', '.join(sorted(missing))})",
                    )
                )
                continue
            # Chain files only hold reactions with an MF=3 cross section, but
            # an evaluation can give isomeric production in MF=10 for one that
            # has none, such as Tm170 (n,3np) in ENDF/B-VIII.1. A ratio for a
            # reaction the chain lacks cannot be applied, and when no parent
            # has the reaction add_branching_ratios fails
            if reaction not in in_chain[parent]:
                skipped.append(("reaction not in chain file", f"{parent} {reaction}"))
                continue

        ratios_by_reaction[reaction] = ratios

    return (parent, ratios_by_reaction), skipped


def main(argv=None):
    global args
    args = parser.parse_args(argv)

    boundaries, flux = read_flux()
    midpoints = 0.5 * (boundaries[:-1] + boundaries[1:])
    print(
        f"Read {len(flux)} flux groups spanning {boundaries[0]:.3e} to "
        f"{boundaries[-1]:.3e} eV"
    )

    paths = sorted(args.neutron_dir.rglob(args.pattern))
    if not paths:
        raise ValueError(
            f"No files matching {args.pattern} found in {args.neutron_dir}"
        )
    print(f"Found {len(paths)} ENDF neutron files in {args.neutron_dir}")

    in_chain = chain_nuclides()
    isomers = decay_isomers()

    branching_ratios = defaultdict(dict)
    skipped = Counter()
    skipped_detail = defaultdict(list)

    def collect(result):
        found, file_skipped = result
        for reason, description in file_skipped:
            skipped[reason] += 1
            skipped_detail[reason].append(description)
        if found is None:
            return
        parent, ratios_by_reaction = found
        for reaction, ratios in ratios_by_reaction.items():
            branching_ratios[reaction][parent] = ratios

    if args.jobs > 1:
        # the workers get everything they need from init_worker, so they work
        # whether processes are forked or spawned
        from concurrent.futures import ProcessPoolExecutor

        executor = ProcessPoolExecutor(
            max_workers=args.jobs,
            initializer=init_worker,
            initargs=(midpoints, flux, in_chain, isomers, args.cross_sections,
                      args.temperature),
        )
        print(f"Processing with {args.jobs} jobs", flush=True)
        # as_completed rather than map so that the progress reflects the files
        # that have actually finished. Results from map arrive in the order the
        # files were submitted, so one slow file hides all the progress behind it
        from concurrent.futures import as_completed

        with executor:
            futures = {executor.submit(process_file, path): path for path in paths}
            for done, future in enumerate(as_completed(futures), 1):
                collect(future.result())
                if done % 25 == 0 or done == len(paths):
                    print(f"  {done} of {len(paths)} files", flush=True)
    else:
        init_worker(midpoints, flux, in_chain, isomers, args.cross_sections,
                    args.temperature)
        for done, path in enumerate(paths, 1):
            collect(process_file(path))
            if done % 25 == 0 or done == len(paths):
                print(f"  {done} of {len(paths)} files", flush=True)

    total_channels = sum(len(parents) for parents in branching_ratios.values())
    print(f"\nWrote branching ratios for {total_channels} reactions")
    for reaction in sorted(branching_ratios):
        print(f"  {reaction:12s} {len(branching_ratios[reaction]):5d} nuclides")

    if skipped:
        print("\nSkipped channels, and levels counted as the ground state")
        for reason, count in skipped.most_common():
            examples = ", ".join(skipped_detail[reason][:4])
            more = "" if count <= 4 else f", and {count - 4} more"
            print(f"  {count:5d}  {reason}: {examples}{more}")

    ordered = {
        reaction: dict(sorted(branching_ratios[reaction].items()))
        for reaction in sorted(branching_ratios)
    }
    args.output.write_text(json.dumps(ordered, indent=4) + "\n")
    print(f"\nwritten {args.output}")


if __name__ == "__main__":
    main()
