from textstats import top


def test_top_module_is_importable() -> None:
    assert top.__package__ == "textstats"
