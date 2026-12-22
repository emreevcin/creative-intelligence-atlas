from pathlib import Path

from .pipeline import analyze
from .report import render
from .studio import SIDE, collection


def main():
    rows, frames = analyze(collection(), SIDE)
    out = Path("demo/index.html")
    out.parent.mkdir(exist_ok=True)
    out.write_text(render(rows, frames, SIDE), encoding="utf8")
    print(
        f"{len(rows)} placements · {len(frames)} representatives · {len({r.group for r in rows})} groups"
    )
    print(f"Open {out}")


if __name__ == "__main__":
    main()
