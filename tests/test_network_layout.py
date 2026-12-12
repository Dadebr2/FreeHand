import pytest

from freehand import network_layout as layout


@pytest.mark.parametrize("name", [".git", ".gitattributes"])
def test_root_marker_and_nested_hint(tmp_path, name):
    db = tmp_path / "db"
    root = tmp_path / "root"
    db.mkdir()
    root.mkdir()
    (root / name).touch()
    assert layout.native(root, db)
    (root / name).unlink()
    assert not layout.native(root, db)
    (root / "nested").mkdir()
    marker = root / "nested" / name
    marker.touch()
    layout.remember(db, "nested/" + name)
    assert layout.native(root, db)
    marker.unlink()
    assert not layout.native(root, db)
    layout.remember(db, "../.git")
    (tmp_path / ".git").touch()
    assert not layout.native(root, db)
