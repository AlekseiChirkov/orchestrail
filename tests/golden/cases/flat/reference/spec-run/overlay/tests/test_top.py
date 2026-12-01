from textstats import top


def test_top_module_is_importable() -> None:
    assert top.__package__ == "textstats"


def test_top_words_orders_ties_and_handles_limits() -> None:
    top_words = getattr(top, "top_words", None)
    assert callable(top_words)
    assert top_words("red blue green RED", 2) == [("red", 2), ("blue", 1)]
    assert top_words("red", 0) == []
    assert top_words("red", -1) == []
    assert top_words("red", 8) == [("red", 1)]
