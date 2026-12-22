"""Draw original square campaign posters in memory, without asset downloads."""

from dataclasses import dataclass
from math import atan2, cos, hypot, sin

SIDE = 240
PALETTES = (
    "ffd999 ff6439 c33321 58201f",
    "c7e0ff 749afb 254ae3 101c64",
    "f5f7c4 c4e955 318866 093f36",
    "fbe0f3 f19ac2 9f489a 46174c",
)
STUDIOS = ("Studio A", "Studio B", "Studio C")


@dataclass(frozen=True)
class Artwork:
    brand: str
    frames: tuple[bytes, ...]
    uses: int


def pigment(x, y, motif, offset):
    """Select an ink at normalized coordinates."""
    u, v = x - 0.5 - offset, y - 0.47
    if motif == 0:
        for layer in (3, 2, 1):
            if y > 0.33 + 0.15 * layer + 0.12 * sin(5 * x + layer + offset * 8):
                return layer
        return 1 if hypot(u, v + 0.11) < 0.235 else 0
    if motif == 1:
        r = hypot(u, v)
        return 3 - int((r + 0.04) * 9) % 4 if r < 0.46 else 1
    if motif == 2:
        for i in range(5, -1, -1):
            if x > 0.06 + 0.14 * i + offset and y > 0.78 - 0.13 * i:
                return 3 - i % 3
        return 0
    r = hypot(u, v)
    angle = atan2(v, u)
    if r < 0.115:
        return 3
    return 2 if r < 0.33 + 0.11 * cos(9 * angle + 6 * offset) else 1


def draw(motif: int, variant: int, frame: int, side: int = SIDE) -> bytes:
    colors = [bytes.fromhex(code) for code in PALETTES[motif].split()]
    offset = (variant - 2.5) * 0.044 + frame * 0.028
    return b"".join(
        colors[pigment(x / side, y / side, motif, offset)]
        for y in range(side)
        for x in range(side)
    )


def collection(side: int = SIDE) -> list[Artwork]:
    art = []
    for motif in range(4):
        for variant in range(6):
            frames = 1 if variant % 2 == 0 else 3
            art.append(
                Artwork(
                    STUDIOS[(variant // 2 + motif) % 3],
                    tuple(draw(motif, variant, f, side) for f in range(frames)),
                    1 + (variant * 3 + motif * 2 + variant * motif) % 5,
                )
            )
    return art
