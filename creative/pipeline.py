"""Analyze each placement and project representative labels back to the full sample."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, timedelta

from .analysis import cluster, deduplicate, describe, mean_vector
from .studio import Artwork


@dataclass(frozen=True)
class Placement:
    id: str
    studio: str
    format: str
    week: str
    representative: str
    group: int


def analyze(
    art: Iterable[Artwork], side: int, groups: int = 4, radius: float = 0.06
) -> tuple[list[Placement], dict[str, tuple[bytes, ...]]]:
    records = {}
    vectors = {}
    frames = {}
    for index, piece in enumerate(art):
        if not piece.frames or piece.uses < 1:
            raise ValueError("Each creative needs frames and placements")
        feature = mean_vector([describe(frame, side) for frame in piece.frames])
        kind = "Still" if len(piece.frames) == 1 else "Motion"
        for repeat in range(piece.uses):
            key = f"P{len(records) + 1:03}"
            week = date(2025, 3, 3) + timedelta(weeks=(index + repeat * 3) % 8)
            records[key] = (piece.brand, kind, week.isoformat())
            vectors[key] = feature
            frames[key] = piece.frames

    canonical = deduplicate(vectors, radius)
    originals = {key: frames[key] for key, root in canonical.items() if key == root}
    labels = cluster({key: vectors[key] for key in originals}, groups)
    rows = [
        Placement(key, *info, canonical[key], labels[canonical[key]] + 1)
        for key, info in records.items()
    ]
    return rows, originals
