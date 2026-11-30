from textstats import counts


def test_counts_module_is_importable() -> None:
    assert counts.__package__ == "textstats"


def test_word_counts_combines_case_variants() -> None:
    word_counts = getattr(counts, "word_counts", None)
    assert callable(word_counts)
    assert word_counts("Red, blue RED") == {"red": 2, "blue": 1}
