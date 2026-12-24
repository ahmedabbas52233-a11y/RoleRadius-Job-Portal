"""Ranking metrics for the offline matching evaluation.

Every function takes `grades`: the relevance grades (0, 1 or 2) of the
jobs in the order a method ranked them, best first.
"""
from __future__ import annotations

import math

STRONG = 2  # grade that counts as "relevant" for precision and MRR


def precision_at_k(grades: list[int], k: int) -> float:
    """Share of the top k jobs that are a strong fit."""
    top = grades[:k]
    return sum(1 for g in top if g >= STRONG) / k if k else 0.0


def irrelevant_at_k(grades: list[int], k: int) -> int:
    """How many of the top k jobs are not a fit at all (grade 0)."""
    return sum(1 for g in grades[:k] if g == 0)


def reciprocal_rank(grades: list[int]) -> float:
    """1 / position of the first strong fit (0 if there is none)."""
    for i, g in enumerate(grades, start=1):
        if g >= STRONG:
            return 1.0 / i
    return 0.0


def dcg_at_k(grades: list[int], k: int) -> float:
    """Discounted cumulative gain with gain 2^grade - 1 (Jarvelin and Kekalainen, 2002)."""
    return sum((2 ** g - 1) / math.log2(i + 1) for i, g in enumerate(grades[:k], start=1))


def ndcg_at_k(grades: list[int], k: int) -> float:
    """DCG of this ranking divided by the DCG of the best possible ranking."""
    ideal = dcg_at_k(sorted(grades, reverse=True), k)
    return dcg_at_k(grades, k) / ideal if ideal > 0 else 0.0
