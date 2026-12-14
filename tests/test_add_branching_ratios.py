"""add_branching_ratios applies what it can and reports the rest."""

import json

import pytest

pytest.importorskip("openmc")

import openmc.deplete
from openmc.deplete import Chain, Nuclide

from openmc_data.depletion import add_branching_ratios


@pytest.fixture
def chain_file(tmp_path):
    chain = Chain()
    for name in ("Na23", "Na24", "Na24_m1", "Co59", "Co60", "Co60_m1"):
        chain.add_nuclide(Nuclide(name))
    chain["Na23"].add_reaction("(n,gamma)", "Na24", 0.0, 1.0)
    chain["Co59"].add_reaction("(n,gamma)", "Co60", 0.0, 1.0)
    path = tmp_path / "chain.xml"
    chain.export_to_xml(path)
    return path


def ratios(chain_path, parent):
    chain = openmc.deplete.Chain.from_xml(chain_path)
    return {r.target: r.branching_ratio for r in chain[parent].reactions if r.type == "(n,gamma)"}


@pytest.mark.parametrize("bundled", ["SFR", "pwr"])
def test_bundled_ratios(tmp_path, chain_file, bundled):
    out = tmp_path / "out.xml"
    applied, skipped = add_branching_ratios.update_chain(chain_file, bundled, out)
    assert applied == ["(n,gamma)"] and skipped == []
    na24 = ratios(out, "Na23")
    assert set(na24) == {"Na24", "Na24_m1"}
    assert sum(na24.values()) == pytest.approx(1.0)


def test_reaction_no_parent_can_take_is_skipped(tmp_path, chain_file):
    branching = {
        "(n,gamma)": {"Co59": {"Co60": 0.4, "Co60_m1": 0.6}},
        "(n,3np)": {"Tm170": {"Tm168": 0.5, "Tm168_m1": 0.5}},
    }
    json_file = tmp_path / "ratios.json"
    json_file.write_text(json.dumps(branching))
    out = tmp_path / "out.xml"

    applied, skipped = add_branching_ratios.update_chain(chain_file, json_file, out)

    assert applied == ["(n,gamma)"]
    assert len(skipped) == 1 and skipped[0].startswith("(n,3np)")
    assert ratios(out, "Co59") == pytest.approx({"Co60": 0.4, "Co60_m1": 0.6})


def test_command_line(tmp_path, chain_file):
    out = tmp_path / "out.xml"
    add_branching_ratios.main(["-i", str(chain_file), "-b", "PWR", "-o", str(out)])
    assert out.is_file()
