from freehand import usercommands


def test_local_commands_do_not_scan_every_skill(tmp_path, monkeypatch):
    def slow(*args, **kwargs):
        raise AssertionError("Unexpected skill directory scan")
    monkeypatch.setattr(usercommands, "available", slow)
    assert usercommands.expand(tmp_path, "/doctor --live") == "/doctor --live"
    assert usercommands.expand(tmp_path, "/doctor", taken=["doctor"]) is None
