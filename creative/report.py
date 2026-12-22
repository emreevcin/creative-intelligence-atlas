"""Package inline poster frames and a standalone interactive report."""

import base64
import json
import struct
import zlib
from dataclasses import asdict
from pathlib import Path

from .pipeline import Placement

WEB = Path(__file__).with_name("web")


def chunk(tag: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))


def png(rgb: bytes, side: int) -> str:
    header = struct.pack(">IIBBBBB", side, side, 8, 2, 0, 0, 0)
    stride = 3 * side
    scan = b"".join(b"\0" + rgb[i : i + stride] for i in range(0, len(rgb), stride))
    data = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(scan))
        + chunk(b"IEND", b"")
    )
    return "data:image/png;base64," + base64.b64encode(data).decode("ascii")


def render(
    rows: list[Placement],
    frames: dict[str, tuple[bytes, ...]],
    side: int,
    *,
    tags: dict[str, dict[str, str]] | None = None,
    coordinates: dict[str, list[float]] | None = None,
) -> str:
    payload = {
        "rows": [asdict(row) for row in rows],
        "art": {key: [png(frame, side) for frame in seq] for key, seq in frames.items()},
    }
    template = (WEB / "index.html").read_text(encoding="utf8")
    if coordinates is not None:
        for row in payload["rows"]:
            row["umap_x"], row["umap_y"] = coordinates[row["representative"]]
        method = (
            "RGB deduplication selects representatives. DINO ViT-B/8 encodes each frame. "
            "Unit-normalized frame vectors are averaged and normalized again. UMAP projects "
            "these vectors to two dimensions and HDBSCAN groups nearby designs. "
            "Unassigned designs have group -1. Axes have no physical units."
        )
        badge = "Synthetic · DINO / UMAP / HDBSCAN"
    else:
        method = (
            "Each square is divided into 16 cells. Average red, green and blue values "
            "form a 48-number description. Motion samples average three frames. Nearby "
            "descriptions are linked, and each connected set contributes one example "
            "to four-way k-means clustering."
        )
        badge = "Synthetic study"
    if tags is not None:
        for row in payload["rows"]:
            row.update(tags[row["representative"]])
        preview = all(t["source"] == "Reference" for t in tags.values())
        note = (
            "Reference labels from the synthetic generator. No model predictions."
            if preview
            else "Gemini classifications may be inaccurate. Pending designs have no prediction."
        )
        method += " " + note
    else:
        note = ""
    template = template.replace("%%NOTE%%", note)
    template = template.replace("%%BADGE%%", badge).replace("%%METHOD%%", method)
    for filename in ("style.css", "atlas.js"):
        template = template.replace(
            "%%" + filename + "%%", (WEB / filename).read_text(encoding="utf8")
        )
    return template.replace("%%DATA%%", json.dumps(payload).replace("<", r"\u003c"))
