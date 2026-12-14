"""export_hdf5 never leaves a partly written .h5 file behind."""

import pytest

from openmc_data.utils import export_hdf5


class Data:
    """Stands in for an OpenMC data object; can fail part way through a write."""

    def __init__(self, fail_with=None):
        self.fail_with = fail_with

    def export_to_hdf5(self, path, mode, libver):
        assert mode == "w"
        with open(path, "w") as fh:
            fh.write("partly written")
            if self.fail_with is not None:
                raise self.fail_with
            fh.write(" and complete")


def test_complete_write(tmp_path):
    h5_file = tmp_path / "Zr89.h5"
    export_hdf5(Data(), h5_file, "earliest")
    assert h5_file.read_text() == "partly written and complete"
    assert [p.name for p in tmp_path.iterdir()] == ["Zr89.h5"]


@pytest.mark.parametrize("error", [RuntimeError("NJOY output broken"), KeyboardInterrupt()])
def test_interrupted_write_leaves_nothing(tmp_path, error):
    h5_file = tmp_path / "Zr89.h5"
    with pytest.raises(type(error)):
        export_hdf5(Data(fail_with=error), h5_file, "earliest")
    assert list(tmp_path.iterdir()) == []


def test_interrupted_rewrite_keeps_existing_file(tmp_path):
    h5_file = tmp_path / "Zr89.h5"
    h5_file.write_text("earlier complete file")
    with pytest.raises(RuntimeError):
        export_hdf5(Data(fail_with=RuntimeError()), h5_file, "earliest")
    assert h5_file.read_text() == "earlier complete file"
    assert [p.name for p in tmp_path.iterdir()] == ["Zr89.h5"]


def test_partial_file_is_not_picked_up_as_output(tmp_path):
    # a .part file left by a run that was killed outright is not an .h5 file,
    # so generate_library tendl-YYYY does not count it as processed
    (tmp_path / ".Zr89.h5.part").write_text("partly written")
    assert list(tmp_path.glob("*.h5")) == []
    export_hdf5(Data(), tmp_path / "Zr89.h5", "earliest")
    assert sorted(p.name for p in tmp_path.iterdir()) == ["Zr89.h5"]
