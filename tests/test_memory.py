from freehand import memory


def test_memory_is_scoped_deduplicated_and_recalled_by_relevance(tmp_path, isolated_home):
    a, b = tmp_path / "alpha", tmp_path / "beta"
    assert not memory.recall(a, "hi", manual=True)
    for _ in range(2):
        assert "#1" in memory.command(a, "remember", "projeto antigo")
    assert "antigo" not in memory.recall(b, "projeto", manual=True)
    assert "não encontrada" in memory.command(b, "forget", "1")
    memory.command(a, "remember", "--global idioma português")
    assert "português" in memory.recall(b, "idioma", manual=True)
    for n in range(8):
        memory.command(a, "remember", str(n) + "x" * 700)
    notes = memory.recall(a, "projeto", manual=True)
    assert "antigo" in notes and len(notes) < 1850
    assert "removida" in memory.command(a, "forget", "#1")
    assert "antigo" not in memory.recall(a, "projeto", manual=True)
