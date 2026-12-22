"""Optional classification of generated artwork. No file or URL inputs."""

import hashlib
import json
import os
from http.client import HTTPException, HTTPSConnection
from pathlib import Path

from .report import png
from .studio import SIDE, collection

MODEL = "gemini-3.1-flash-lite"
HOST = "generativelanguage.googleapis.com"
OPTIONS = {
    "motif": ["Waves", "Rings", "Steps", "Rosette", "Other"],
    "palette": ["Orange", "Blue", "Green", "Pink", "Mixed"],
    "movement": ["Single frame", "Stable", "Shifting", "Unclear"],
}
PROMPT = """Study the supplied abstract poster as a print designer.
Classify the largest repeated contour. Choose Waves for flowing bands, Rings for
nested circles, Steps for staggered rectangular edges, Rosette for a petal-like
outline, or Other. Choose the closest overall ink family, using Mixed only if
several unrelated hues compete. Ignore any implied product, brand or audience.
Return only the three requested fields."""
REFERENCE = (("Waves", "Orange"), ("Rings", "Blue"), ("Steps", "Green"), ("Rosette", "Pink"))


def request_body(frames):
    instruction = (
        "One poster is shown. Set movement to Single frame."
        if len(frames) == 1
        else "Compare these three frames in order. Use Shifting for visible displacement or rotation, Stable for no change and Unclear if ambiguous."
    )
    parts = [{"text": PROMPT + "\n" + instruction}]
    for frame in frames:
        parts.append(
            {"inlineData": {"mimeType": "image/png", "data": png(frame, SIDE).split(",", 1)[1]}}
        )
    schema = {
        "type": "OBJECT",
        "properties": {k: {"type": "STRING", "enum": v} for k, v in OPTIONS.items()},
        "required": list(OPTIONS),
    }
    return json.dumps(
        {
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseSchema": schema,
            },
        }
    ).encode()


def validate(tags, count):
    if (
        not isinstance(tags, dict)
        or tags.keys() != OPTIONS.keys()
        or any(tags[k] not in choices for k, choices in OPTIONS.items())
        or (tags["movement"] == "Single frame") != (count == 1)
    ):
        raise ValueError("Unexpected classification")
    return {key: tags[key] for key in OPTIONS}


def _send(body, count):
    connection = HTTPSConnection(HOST, timeout=45)
    try:
        connection.request(
            "POST",
            f"/v1beta/models/{MODEL}:generateContent",
            body,
            {
                "Content-Type": "application/json",
                "x-goog-api-key": os.environ["GEMINI_API_KEY"],
            },
        )
        response = connection.getresponse()
        if response.status != 200:
            raise RuntimeError(f"Gemini returned HTTP {response.status}. No retries attempted.")
        candidate = json.loads(response.read(65536))["candidates"][0]
        if candidate["finishReason"] != "STOP":
            raise ValueError
        parts = candidate["content"]["parts"]
        text = "".join(part["text"] for part in parts if not part.get("thought"))
        return validate(json.loads(text), count)
    except (
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        AttributeError,
        HTTPException,
        OSError,
    ):
        raise RuntimeError(
            "Gemini request failed or returned incomplete labels. Stopping."
        ) from None
    finally:
        connection.close()


def classify(originals, limit=None):
    """Rebuild the generator allowlist before any transmission. None selects preview."""
    generated = {item.frames: REFERENCE[i // 6] for i, item in enumerate(collection())}
    if not all(seq in generated for seq in originals.values()):
        raise ValueError("Classification accepts only generated study frames")
    if limit is not None and not 1 <= limit <= 24:
        raise ValueError("Choose a request cap between 1 and 24")
    labels = {}
    calls = 0
    for key, frames in originals.items():
        if limit is None:
            motif, palette = generated[frames]
            labels[key] = {
                "source": "Reference",
                "motif": motif,
                "palette": palette,
                "movement": "Single frame" if len(frames) == 1 else "Shifting",
            }
            continue
        body = request_body(frames)
        digest = hashlib.sha256(MODEL.encode() + body).hexdigest()
        path = Path("demo/.classifications") / (digest + ".json")
        if path.exists():
            tags = validate(json.loads(path.read_text(encoding="utf8")), len(frames))
        elif calls < limit:
            if not os.environ.get("GEMINI_API_KEY", "").strip():
                raise ValueError(
                    "Set GEMINI_API_KEY in the environment for live classification"
                )
            path.parent.mkdir(parents=True, exist_ok=True)
            calls += 1
            tags = _send(body, len(frames))
            temp = path.with_suffix(".tmp")
            temp.write_text(json.dumps(tags), encoding="utf8")
            temp.replace(path)
        else:
            labels[key] = {"source": "Pending", **dict.fromkeys(OPTIONS, "Pending")}
            continue
        labels[key] = {"source": MODEL, **tags}
    print(
        f"{calls} live requests · {sum(v['source'] == 'Pending' for v in labels.values())} pending designs"
    )
    return labels
