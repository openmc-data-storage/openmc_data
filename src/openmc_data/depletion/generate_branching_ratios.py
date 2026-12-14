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
    help="ENDF decay sublibrary of the same library as the neutron files, as "
    "files, multi-material tapes or directories. The MF=8 states of each "
    "product are matched to the isomer of the decay data with the closest "
    "excitation energy. Without it the states are numbered by ranking their "
    "excitation energies, which mislabels an isomer when an evaluation lists a "
    "higher isomer but not a lower one, for example Ta182_m2 from Ta181 capture",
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


def decay_isomers():
    """Return {(Z, A): {metastable state: excitation energy in eV}} from the
    --decay files, or None when they were not given."""
    if args.decay is None:
        return None
    import openmc.data

    paths = []
    for path in args.decay:
        if path.is_dir():
            paths.extend(p for p in sorted(path.rglob(args.decay_pattern)) if p.is_file())
        else:
            paths.append(path)

    isomers = defaultdict(dict)
    for path in paths:
        for material in openmc.data.endf.get_evaluations(path):
            target = openmc.data.endf.as_evaluation(material).target
            if target["isomeric_state"] > 0:
                key = (target["atomic_number"], target["mass_number"])
                isomers[key][target["isomeric_state"]] = target["excitation_energy"]
    if not isomers:
        raise ValueError(f"No isomers found in the decay data {args.decay}")
    print(f"Read excitation energies of {sum(map(len, isomers.values()))} "
          f"isomers from the decay data")
    return dict(isomers)


def isomer_targets(evaluation, mt, isomers=None):
    """Map the ENDF final state number to a nuclide name for one MF=8 section.

    The final state number (LFS) counts excited states of the product while
    OpenMC nuclide names count metastable states, and the two are not the same.
    TENDL only tabulates the ground state and the states that are metastable, so
    the metastable index is found by ranking the states of each product by their
    excitation energy (ELFS).

    When ``isomers`` from the decay data are given, each excited state is
    instead matched to the isomer of that product with the closest excitation
    energy, as other libraries can list a higher isomer without the lower one.
    When several states are closest to the same isomer, the nearest of them
    takes it and the others, which the decay data has no isomer for and so the
    chain cannot hold, are counted as the ground state. Products whose decay
    data gives an isomer an unknown (zero) excitation energy fall back to the
    ranking.

    Returns {LFS: (nuclide name, LMF)} where LMF is the file, 9 or 10, that
    holds the production data. Several states can map to the same nuclide.
    """
    from openmc.data import gnds_name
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

    # the final state numbers index into the MF=9 or MF=10 subsections so they
    # have to be unique for the mapping to be unambiguous
    final_states = [state[3] for state in states]
    if len(set(final_states)) != len(final_states):
        return {}

    targets = {}
    for za_product in {state[0] for state in states}:
        product_states = sorted(
            (state for state in states if state[0] == za_product), key=lambda s: s[1]
        )
        z, a = divmod(za_product, 1000)
        known = (isomers or {}).get((z, a))
        if known and any(energy <= 0.0 for energy in known.values()):
            # decay files give an excitation energy of zero when it is not
            # known, which cannot be matched against
            known = None
        metastable = 0
        claims = {}
        for _za, excitation, lmf, lfs in product_states:
            if excitation <= 0.0:
                state = 0
            elif known:
                state = min(known, key=lambda m: abs(known[m] - excitation))
                claims.setdefault(state, []).append((abs(known[state] - excitation), lfs))
            else:
                metastable += 1
                state = metastable
            targets[lfs] = (gnds_name(z, a, state), lmf)
        # TENDL can list a metastable state that the decay data does not have,
        # such as Tb156 at 200.1 keV next to the 88.4 keV Tb156_m2, and both
        # are closest to the same isomer
        for claimants in claims.values():
            for _distance, lfs in sorted(claimants)[1:]:
                targets[lfs] = (gnds_name(z, a, 0), targets[lfs][1])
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
        targets = isomer_targets(evaluation, mt, _state["isomers"])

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
        print("\nSkipped channels")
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
