from textstats import counts


def test_counts_module_is_importable() -> None:
    assert counts.__package__ == "textstats"
