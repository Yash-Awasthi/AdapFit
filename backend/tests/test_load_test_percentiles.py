"""The load-test percentile is nearest-rank, so p99 is a real sample, not an interpolation."""

import pytest

from scripts.load_test import percentile


def test_nearest_rank_on_a_hundred_samples():
    values = [float(i) for i in range(1, 101)]
    assert percentile(values, 0.50) == 50.0
    assert percentile(values, 0.95) == 95.0
    assert percentile(values, 0.99) == 99.0


def test_single_sample_and_the_top_edge():
    assert percentile([7.0], 0.99) == 7.0
    assert percentile([1.0, 2.0, 3.0, 4.0], 0.99) == 4.0
    assert percentile([1.0, 2.0], 0.95) == 2.0


def test_no_samples_is_an_error():
    with pytest.raises(ValueError, match="no samples"):
        percentile([], 0.99)
