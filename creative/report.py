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


def render(rows: list[Placement], frames: dict[str, tuple[bytes, ...]], side: int) -> str:
    payload = {
        "rows": [asdict(row) for row in rows],
        "art": {key: [png(frame, side) for frame in seq] for key, seq in frames.items()},
    }
    template = (WEB / "index.html").read_text(encoding="utf8")
    for filename in ("style.css", "atlas.js"):
        template = template.replace(
            "%%" + filename + "%%", (WEB / filename).read_text(encoding="utf8")
        )
    return template.replace("%%DATA%%", json.dumps(payload).replace("<", r"\u003c"))
