"""Image features, duplicate resolution and deterministic visual grouping."""

from collections.abc import Mapping, Sequence
from math import dist
from statistics import fmean

Vector = tuple[float, ...]


def describe(rgb: bytes, side: int, grid: int = 4) -> Vector:
    """Pool RGB pixels into normalized spatial color features."""
    if side < 1 or grid < 1 or side % grid or len(rgb) != side * side * 3:
        raise ValueError("Expected a square RGB frame divisible into equal cells")
    step = side // grid
    result = []
    for top in range(0, side, step):
        for left in range(0, side, step):
            rows = [(y * side + left) * 3 for y in range(top, top + step)]
            for channel in range(3):
                total = sum(sum(rgb[i + channel : i + step * 3 : 3]) for i in rows)
                result.append(total / (255 * step * step))
    return tuple(result)


def roots(parents: Mapping[str, str]) -> dict[str, str]:
    """Resolve chains once, rejecting cycles and references to missing records."""
    resolved = {}
    for key in parents:
        path = set()
        node = key
        while node not in resolved:
            if node not in parents or node in path:
                raise ValueError(f"Invalid duplicate chain at {node}")
            path.add(node)
            if parents[node] == node:
                resolved[node] = node
                break
            node = parents[node]
        for item in path:
            resolved[item] = resolved[node]
    return resolved


def deduplicate(vectors: Mapping[str, Vector], radius: float) -> dict[str, str]:
    """Single-link grouping. The smallest placement ID represents each component."""
    if radius < 0:
        raise ValueError("Negative distance threshold")
    parents = {key: key for key in vectors}

    def find(key):
        while parents[key] != key:
            key = parents[key]
        return key

    ordered = sorted(vectors)
    for index, a in enumerate(ordered):
        for b in ordered[:index]:
            if dist(vectors[a], vectors[b]) <= radius:
                lo, hi = sorted((find(a), find(b)))
                parents[hi] = lo
    return roots(parents)


def mean_vector(points: Sequence[Vector]) -> Vector:
    return tuple(map(fmean, zip(*points, strict=True)))


def cluster(vectors: Mapping[str, Vector], count: int) -> dict[str, int]:
    """Lloyd's algorithm with deterministic farthest-first initialization."""
    points = [vectors[k] for k in sorted(vectors)]
    if not 1 <= count <= len(set(points)):
        raise ValueError("Choose between one and the number of distinct vectors")
    centers = [points[0]]
    while len(centers) < count:
        centers.append(max(points, key=lambda p: min(dist(p, c) for c in centers)))
    previous = {}
    for _ in range(100):
        groups = {}
        members = [[] for _ in centers]
        for key, point in vectors.items():
            group = min(range(count), key=lambda i: dist(point, centers[i]))
            groups[key] = group
            members[group].append(point)
        if groups == previous:
            return groups
        if not all(members):
            raise ValueError("Empty cluster. Try fewer groups.")
        centers = list(map(mean_vector, members))
        previous = groups
    raise RuntimeError("Clustering did not converge")
