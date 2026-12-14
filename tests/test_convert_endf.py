"""convert_endf only fixes the S(a,b) ZAIDs once, in the IZ/AW lines."""

import pytest

pytest.importorskip("openmc")

from openmc_data.convert.convert_endf import fix_sab_zaids

HEADER = " beo.10t   8.934780  2.5301E-08   12/17/08\nBe in BeO   mat7027\n"
DATA = "   4009.00000   8.934780\n" * 6 + "  1.8016000E+00  2.4009000E+00\n" * 3


def izaw(first, second):
    # four lines of IZ/AW pairs, with the two materials of the table first
    return (f"{first:>7d} 0.000000{second:>7d} 0.000000" + "      0 0.000000" * 2 + "\n"
            + ("      0 0.000000" * 4 + "\n") * 3)


@pytest.mark.parametrize("table, old", [("bebeo.acer", 8016), ("obeo.acer", 4009)])
def test_zaid_fixed_once_and_data_untouched(tmp_path, table, old):
    path = tmp_path / table
    original = HEADER + izaw(4009 if old == 8016 else 8016, old) + DATA
    for other in ("bebeo.acer", "obeo.acer"):
        if other != table:
            (tmp_path / other).write_text(HEADER + izaw(0, 0) + DATA)
    path.write_text(original)

    fix_sab_zaids(tmp_path)
    fixed = path.read_text()
    assert fixed.splitlines()[2].split()[2] == "0"
    assert fixed.splitlines()[6:] == original.splitlines()[6:]

    # a rerun changes nothing, even though the data still contains the ZAID digits
    fix_sab_zaids(tmp_path)
    assert path.read_text() == fixed
    assert str(old) in fixed
