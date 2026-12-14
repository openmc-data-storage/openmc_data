"""wait_for reports every file that failed in a pool, instead of carrying on."""

from multiprocessing.pool import ThreadPool

import pytest

from openmc_data.utils import wait_for


def process(name):
    if name.startswith("bad"):
        raise ValueError(f"NJOY failed on {name}")
    return name


def run(names):
    with ThreadPool(2) as pool:
        results = [(name, pool.apply_async(process, (name,))) for name in names]
        wait_for(results)


def test_all_succeed():
    run(["n-H001.tendl", "n-Fe056.tendl"])


def test_failures_are_all_named():
    with pytest.raises(RuntimeError) as error:
        run(["n-H001.tendl", "bad-U235.tendl", "n-Fe056.tendl", "bad-Pu239.tendl"])
    message = str(error.value)
    assert message.startswith("2 of 4 files failed to process")
    assert "bad-U235.tendl: ValueError: NJOY failed on bad-U235.tendl" in message
    assert "bad-Pu239.tendl" in message and "n-Fe056.tendl" not in message
