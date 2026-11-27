import pytest

from app.engines.visual.statistics import adjust_pvalues


@pytest.mark.parametrize("method,expected", [
    ("none", [.01, .04, .03]),
    ("bonferroni", [.03, .12, .09]),
    ("holm", [.03, .06, .06]),
    ("fdr_bh", [.03, .04, .04]),
])
def test_known_multiple_comparison_family(method, expected):
    assert adjust_pvalues([.01, .04, .03], method) == pytest.approx(expected)


def test_adjustment_preserves_ties_bounds_and_order():
    assert adjust_pvalues([.9, .001, .001, 1, 0], "holm") == pytest.approx([1, .004, .004, 1, 0])
    assert adjust_pvalues([], "fdr_bh") == []


@pytest.mark.parametrize("values", [[float("nan")], [-.1], [1.01], [float("inf")]])
def test_invalid_pvalues_are_not_mislabeled_as_nonsignificant(values):
    with pytest.raises(ValueError):
        adjust_pvalues(values)
