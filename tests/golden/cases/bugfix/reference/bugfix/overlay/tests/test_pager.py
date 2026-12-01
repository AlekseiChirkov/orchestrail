from pager import page_slice, total_pages


def test_total_pages_for_complete_pages() -> None:
    assert total_pages(12, 4) == 3


def test_total_pages_for_empty_items() -> None:
    assert total_pages(0, 4) == 0


def test_page_slice_is_one_based() -> None:
    assert page_slice(list(range(8)), 2, 3) == [3, 4, 5]


def test_page_slice_past_end_is_empty() -> None:
    assert page_slice([0, 1], 3, 2) == []


def test_total_pages_counts_a_partially_filled_page() -> None:
    assert total_pages(5, 2) == 3


def test_total_pages_rejects_nonpositive_page_sizes() -> None:
    for size in (0, -1):
        try:
            total_pages(5, size)
        except ValueError:
            continue
        raise AssertionError(f"Accepted a nonpositive page size: {size}")
