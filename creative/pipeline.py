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


@dataclass
class Sample:
    records: dict[str, tuple[str, str, str]]
    canonical: dict[str, str]
    originals: dict[str, tuple[bytes, ...]]
    features: dict[str, tuple[float, ...]]

    def assign(self, labels: dict[str, int]) -> list[Placement]:
        if labels.keys() != self.originals.keys():
            raise ValueError("Each representative needs exactly one label")
        return [
            Placement(key, *info, self.canonical[key], labels[self.canonical[key]])
            for key, info in self.records.items()
        ]


def prepare(art: Iterable[Artwork], side: int, radius: float = 0.06) -> Sample:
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
    return Sample(records, canonical, originals, {key: vectors[key] for key in originals})


def analyze(
    art: Iterable[Artwork], side: int, groups: int = 4, radius: float = 0.06
) -> tuple[list[Placement], dict[str, tuple[bytes, ...]]]:
    sample = prepare(art, side, radius)
    labels = cluster(sample.features, groups)
    return sample.assign({key: label + 1 for key, label in labels.items()}), sample.originals
