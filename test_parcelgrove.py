import json
import zipfile

import pytest

from parcelgrove import collect, demo, names, verify


def test_demo(tmp_path):
    root = tmp_path / "run"
    data = demo(root)
    assert [x["status"] for x in data] == ["copied", "copied", "duplicate", "missing", "ambiguous"]
    out = root / "collection"
    assert verify(out) == []
    with zipfile.ZipFile(out / "collection.zip") as archive:
        assert len(archive.namelist()) == 4
        assert b"https://" not in archive.read("manifest.json")
    (out / data[0]["path"]).write_text("edited")
    assert verify(out) == [data[0]["path"]]


def test_names():
    assert list(names("a, b.txt;../x;https://example.invalid/y%20z.pdf?q=abc")) == [
        "a, b.txt", None, "y z.pdf"]


def test_filter_preview(tmp_path):
    root = tmp_path / "run"
    demo(root)
    out = tmp_path / "plan"
    data = collect(root / "events.csv", root / "library", out, ["Files"], "Event",
                   "Stage=Open", preview=True)
    assert len(data) == 4 and data[0]["status"] == "planned"
    assert not (out / "files").exists()


def test_group_isolation(tmp_path):
    lib = tmp_path / "lib"
    lib.mkdir()
    (lib / "a.txt").write_text("a")
    csv = tmp_path / "files.csv"
    csv.write_text("g,f\n../outside,a.txt\nعربي,a.txt\n", encoding="utf8")
    out = tmp_path / "out"
    data = collect(csv, lib, out, ["f"], "g")
    assert len(list(out.rglob("*.txt"))) == 2
    assert all((out / x["path"]).resolve().is_relative_to(out) for x in data)
    with pytest.raises(FileExistsError):
        collect(csv, lib, out, ["f"], "g")


def test_manifest_boundary(tmp_path):
    sheet = [{"path": "../other", "status": "copied", "sha256": "x"}]
    (tmp_path / "manifest.json").write_text(json.dumps(sheet))
    assert verify(tmp_path) == ["../other"]
