"""Small, independently testable statistical policies used by chart annotations."""
import math


def adjust_pvalues(pvalues, method="none"):
    """Adjust one family of finite p values, preserving its original order."""
    values = [float(value) for value in pvalues]
    if any(not math.isfinite(value) or not 0 <= value <= 1 for value in values):
        raise ValueError("p 值必须为 0 到 1 之间的有限数值")
    if method not in {"none", "bonferroni", "holm", "fdr_bh"}:
        raise ValueError("未知多重比较校正方法")
    if method == "none" or not values:
        return values
    size = len(values)
    if method == "bonferroni":
        return [min(1.0, value * size) for value in values]
    order = sorted(range(size), key=values.__getitem__)
    adjusted = [0.0] * size
    if method == "holm":
        running = 0.0
        for rank, index in enumerate(order):
            running = max(running, values[index] * (size - rank))
            adjusted[index] = min(1.0, running)
    else:
        running = 1.0
        for rank in range(size - 1, -1, -1):
            index = order[rank]
            running = min(running, values[index] * size / (rank + 1))
            adjusted[index] = min(1.0, running)
    return adjusted
