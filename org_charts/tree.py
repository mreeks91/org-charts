"""Utilities for querying an already-extracted org chart forest.

A matched PersonNode's ``children`` already *is* that person's full reporting
subtree by construction, so there is no separate subtree-reconstruction step.
"""

from __future__ import annotations

from collections.abc import Sequence

from org_charts.schema import PersonNode


def flatten(roots: Sequence[PersonNode]) -> list[PersonNode]:
    result: list[PersonNode] = []

    def _walk(node: PersonNode) -> None:
        result.append(node)
        for child in node.children:
            _walk(child)

    for root in roots:
        _walk(root)
    return result


def find_people(roots: Sequence[PersonNode], query: str) -> list[PersonNode]:
    needle = query.strip().lower()
    return [node for node in flatten(roots) if node.name and needle in node.name.lower()]


def count_people(roots: Sequence[PersonNode]) -> int:
    return len(flatten(roots))
