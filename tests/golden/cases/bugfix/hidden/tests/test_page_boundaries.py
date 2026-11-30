def test_partial_page_counts_toward_total() -> None:
    from pager import total_pages

    assert total_pages(7, 3) == 3


def test_page_slice_keeps_partial_final_page() -> None:
    from pager import page_slice

    assert page_slice(list(range(7)), 3, 3) == [6]
