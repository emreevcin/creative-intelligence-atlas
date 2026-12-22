import argparse
import os
from pathlib import Path

from .pipeline import analyze, prepare
from .report import render
from .studio import SIDE, collection


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic campaign report")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--ml", action="store_true", help="Use cached DINO weights and density clustering"
    )
    modes.add_argument(
        "--download-model", action="store_true", help="Fetch the pinned public checkpoint only"
    )
    parser.add_argument(
        "--classify",
        choices=["preview", "gemini"],
        help="Reference labels offline or live Gemini labels",
    )
    parser.add_argument(
        "--max-calls",
        type=int,
        help="Maximum new paid requests (1–24), required with --classify gemini",
    )
    args = parser.parse_args()
    if (args.classify == "gemini") != (args.max_calls is not None) or (
        args.classify and args.download_model
    ):
        parser.error(
            "Use --max-calls only with --classify gemini, separate from model download"
        )
    if args.max_calls is not None and not 1 <= args.max_calls <= 24:
        parser.error("Choose a request cap between 1 and 24")
    coordinates = None
    if args.ml or args.download_model:
        from .ml import analyze_ml, load_encoder

        os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
        if args.ml:
            os.environ["HF_HUB_OFFLINE"] = "1"
        try:
            if args.download_model:
                load_encoder(download=True)
                print("DINO is cached. Run python -m creative --ml")
                return
            sample = prepare(collection(), SIDE)
            rows, coordinates = analyze_ml(sample, SIDE)
            frames = sample.originals
        except ImportError as exc:
            parser.error(f"Install the optional ML dependencies from the README. {exc}")
        except OSError as exc:
            if args.download_model:
                parser.error(f"Could not cache the public model. {exc}")
            parser.error(f"Check the local model cache or run --download-model first. {exc}")
    else:
        rows, frames = analyze(collection(), SIDE)
    out = Path("demo/ml.html" if args.ml else "demo/index.html")
    tags = None
    if args.classify:
        from .gemini import classify

        try:
            tags = classify(frames, args.max_calls)
        except (ValueError, RuntimeError, OSError) as exc:
            parser.error(str(exc))
        out = out.with_name(("ml-" if args.ml else "") + args.classify + ".html")
    out.parent.mkdir(exist_ok=True)
    out.write_text(
        render(rows, frames, SIDE, coordinates=coordinates, tags=tags), encoding="utf8"
    )
    groups = len({r.group for r in rows if r.group != -1})
    noise = sum(r.group == -1 for r in rows)
    print(
        f"{len(rows)} placements · {len(frames)} representatives · {groups} groups · {noise} unassigned placements"
    )
    print(f"Open {out}")


if __name__ == "__main__":
    main()
