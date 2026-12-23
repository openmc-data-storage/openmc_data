"""Offline tests for how generate_branching_ratios names the isomeric states."""

import importlib
import sys
from types import SimpleNamespace

import pytest

pytest.importorskip("openmc")


@pytest.fixture(scope="module")
def module():
    return importlib.import_module("openmc_data.depletion.generate_branching_ratios")


def number(value):
    if isinstance(value, int):
        return f"{value:11d}"
    mantissa, exponent = f"{value:.6e}".split("e")
    return f"{mantissa}{int(exponent):+d}".rjust(11)


def mf8(states, mt=102):
    """An MF=8 section with one CONT record per (ZA, excitation energy, LFS)."""
    def record(values):
        return "".join(number(v) for v in values) + f"7328 8{mt:3d}    1\n"
    text = record([73181, 180.0, 0, 0, len(states), 1])
    for za, energy, lfs in states:
        text += record([float(za), energy, 10, lfs, 0, 0])
    return SimpleNamespace(section={(8, mt): text})


# Ta181 capture as JEFF-4.0 gives it: the ground state and the 519.6 keV
# isomer, which is Ta182_m2 as the 16.3 keV Ta182_m1 is not listed
TA182 = mf8([(73182, 0.0, 0), (73182, 519577.0, 2)])
TA182_ISOMERS = {(73, 182): {1: (16263.0, 1), 2: (519572.0, 29)}}


def names(targets):
    return {lfs: name for lfs, (name, _lmf) in targets.items()}


def test_ranking_without_decay_data(module):
    assert names(module.isomer_targets(TA182, 102)) == {0: "Ta182", 2: "Ta182_m1"}


def test_decay_data_matches_the_listed_isomer(module):
    targets = module.isomer_targets(TA182, 102, TA182_ISOMERS)
    assert names(targets) == {0: "Ta182", 2: "Ta182_m2"}


def test_an_isomer_of_unknown_energy_leaves_the_others_matched_by_energy(module):
    isomers = {(73, 182): {1: (None, 1), 2: (519572.0, 29)}}
    assert names(module.isomer_targets(TA182, 102, isomers)) == {0: "Ta182", 2: "Ta182_m2"}


def test_a_product_without_isomers_in_the_decay_data_is_the_ground_state(module):
    # the chain made with this decay data has no Ta182_m1 to name
    isomers = {(72, 177): {1: (1315450.0, 1), 2: (2740000.0, 2)}}
    assert names(module.isomer_targets(TA182, 102, isomers)) == {0: "Ta182", 2: "Ta182"}


def test_every_listed_state_takes_an_isomer_of_its_own(module):
    # Tb156 as TENDL-2025 gives it: the 88.4 keV state is Tb156_m2. TENDL lists
    # only metastable states, so its 200.1 keV state is the other isomer, the
    # 24.4 h Tb156_m1 that the ENDF/B-VIII.1 decay data puts at 69.6 keV
    evaluation = mf8([(65156, 0.0, 0), (65156, 88400.0, 3), (65156, 200100.0, 9)])
    isomers = {(65, 156): {1: (69600.0, 3), 2: (88400.0, 4)}}
    targets = module.isomer_targets(evaluation, 102, isomers)
    assert names(targets) == {0: "Tb156", 3: "Tb156_m2", 9: "Tb156_m1"}


def test_two_states_near_one_isomer_do_not_share_it(module):
    # JEFF-4.0 Eu152_m1 inelastic scattering gives levels 1 and 16 both at
    # 45.6 keV. Level 1 is Eu152_m1, and level 16 is the 147.8 keV Eu152_m2,
    # which JEFF-4.0's own decay data numbers as level 16
    evaluation = mf8([(63152, 45600.0, 1), (63152, 45600.0, 16)], mt=4)
    isomers = {(63, 152): {1: (45600.0, 1), 2: (147800.0, 16)}}
    targets = module.isomer_targets(evaluation, 4, isomers)
    assert names(targets) == {1: "Eu152_m1", 16: "Eu152_m2"}


def test_a_state_below_every_isomer_left_over_is_the_ground_state(module):
    # Tl186 in TENDL-2025: states at 120 and 494 keV, one 374 keV isomer
    evaluation = mf8([(81186, 0.0, 0), (81186, 120000.0, 1), (81186, 494000.0, 2)])
    isomers = {(81, 186): {1: (374000.0, 1)}}
    unplaced = []
    targets = module.isomer_targets(evaluation, 102, isomers, unplaced)
    assert names(targets) == {0: "Tl186", 1: "Tl186", 2: "Tl186_m1"}
    assert unplaced == []


def test_a_state_above_an_isomer_left_over_is_reported(module):
    # Ir191 (n,2n) in ENDF/B-VIII.1 gives levels at 26.0, 36.15 and 376.4 keV,
    # and its decay data has Ir190 isomers at 26.1 and 376.4 keV. The 36.15 keV
    # level is neither, and the chain has no nuclide for it
    evaluation = mf8(
        [(77190, 26000.0, 1), (77190, 36150.0, 2), (77190, 376400.0, 3)], mt=16
    )
    isomers = {(77, 190): {1: (26100.0, 2), 2: (376400.0, 37)}}
    unplaced = []
    targets = module.isomer_targets(evaluation, 16, isomers, unplaced)
    assert names(targets) == {1: "Ir190_m1", 2: "Ir190", 3: "Ir190_m2"}
    assert unplaced == [(77190, 2, 36150.0)]


def test_levels_are_placed_across_the_reactions_of_an_evaluation(module):
    # the same level from two reactions is one level, so the isomer it takes
    # in one reaction is not free for another level in the other
    capture = mf8([(73182, 0.0, 0), (73182, 519577.0, 2)])
    inelastic = mf8([(73182, 520000.0, 2), (73182, 16000.0, 1)], mt=4)
    evaluation = SimpleNamespace(section={**capture.section, **inelastic.section})
    targets = module.isomer_targets(evaluation, 102, TA182_ISOMERS)
    assert names(targets) == {0: "Ta182", 2: "Ta182_m2"}


def test_unknown_energies_lie_between_their_neighbours(module):
    # an isomer of unknown energy above a 100 keV one cannot take a 50 keV level
    isomers = {1: (100000.0, 1), 2: (None, 2)}
    assert module.place_levels({1: 50000.0}, isomers) == {1: 1}
    assert module.place_levels({1: 50000.0, 2: 400000.0}, isomers) == {1: 1, 2: 2}


def test_isomer_energies_follow_the_isomeric_transition(module):
    # an isomer with no ELIS whose 162.39 keV transition lands on a first
    # isomer at 127.267 keV is at 289.657 keV. A transition onto a state of
    # unknown energy, or no transition, gives no energy rather than the bare Q
    states = {
        0: (0.0, 0, None),
        1: (127267.0, 1, None),
        2: (0.0, 2, (162390.0, 1)),
        3: (0.0, 3, (50000.0, 4)),
        4: (0.0, 4, None),
    }
    energies = module.isomer_energies(states)
    assert energies[1] == (127267.0, 1)
    assert energies[2][0] == pytest.approx(289657.0)
    assert energies[3] == (None, 3)
    assert energies[4] == (None, 4)


def test_rates_of_states_counted_as_ground_are_summed(module):
    targets = {0: ("Tb156", 10), 3: ("Tb156_m2", 10), 9: ("Tb156", 10)}
    ratios = module.ratios_by_target(targets, {0: 2.0, 3: 1.0, 9: 1.0})
    assert ratios == pytest.approx({"Tb156": 0.75, "Tb156_m2": 0.25})


def test_several_isomers_are_matched_by_energy(module):
    evaluation = mf8([(73182, 0.0, 0), (73182, 16000.0, 1), (73182, 519577.0, 2)])
    targets = module.isomer_targets(evaluation, 102, TA182_ISOMERS)
    assert names(targets) == {0: "Ta182", 1: "Ta182_m1", 2: "Ta182_m2"}


def fluxes_file(path, groups):
    # FISPACT-II layout: highest energy group first, six to a line, then the
    # normalisation and a name
    values = [float(groups - i) for i in range(groups)]
    lines = [" ".join(f"{v:.4E}" for v in values[i:i + 6]) for i in range(0, groups, 6)]
    path.write_text("\n".join(lines) + "\n 1.000\nPosition #3 Normalization Factor 3.0e+11\n")
    return values


def without_pypact(monkeypatch):
    monkeypatch.setitem(sys.modules, "pypact", None)
    monkeypatch.setitem(sys.modules, "pypact.input", None)
    monkeypatch.setitem(sys.modules, "pypact.input.groupstructures", None)


def test_fluxes_file_read_without_pypact(module, monkeypatch, tmp_path):
    import numpy as np
    import openmc.mgxs
    without_pypact(monkeypatch)
    descending = fluxes_file(tmp_path / "fluxes", 709)
    boundaries, values = module.read_fispact_fluxes(tmp_path / "fluxes")
    assert np.array_equal(values, descending[::-1])
    assert np.array_equal(boundaries, openmc.mgxs.GROUP_STRUCTURES["CCFE-709"])


def test_fluxes_file_with_unusual_groups_needs_pypact(module, monkeypatch, tmp_path):
    without_pypact(monkeypatch)
    fluxes_file(tmp_path / "fluxes", 66)
    with pytest.raises(ValueError, match="pip install pypact"):
        module.read_fispact_fluxes(tmp_path / "fluxes")


def test_fluxes_file_matches_pypact(module, tmp_path):
    import numpy as np
    pp = pytest.importorskip("pypact")
    fluxes_file(tmp_path / "fluxes", 709)
    boundaries, values = module.read_fispact_fluxes(tmp_path / "fluxes")
    reference = pp.FluxesFile()
    pp.from_file(reference, str(tmp_path / "fluxes"))
    assert np.array_equal(values, reference.values)
    assert np.array_equal(boundaries, reference.boundaries)


def test_workers_start_without_the_command_line(module):
    # worker processes are started fresh rather than forked on Python 3.14 and
    # on macOS and Windows, so init_worker must not need the parsed arguments
    import multiprocessing
    import os
    from concurrent.futures import ProcessPoolExecutor

    import numpy as np

    assert module.args is None
    context = multiprocessing.get_context("spawn")
    with ProcessPoolExecutor(
        max_workers=1, mp_context=context, initializer=module.init_worker,
        initargs=(np.array([1.0]), np.array([1.0]), None, None, None, 294.0),
    ) as executor:
        assert executor.submit(os.getpid).result() > 0
