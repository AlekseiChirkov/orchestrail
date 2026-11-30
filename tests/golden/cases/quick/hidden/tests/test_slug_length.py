def test_none_preserves_unbounded_slug() -> None:
    from slug import slugify

    assert slugify("  Red Fox, Jumps!  ", max_length=None) == "red-fox-jumps"


def test_exact_length_word_boundary_is_kept() -> None:
    from slug import slugify

    assert slugify("Red Fox Jumps", max_length=7) == "red-fox"
