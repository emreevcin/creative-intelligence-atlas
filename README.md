# Creative Atlas · visual ad analysis

[![CI](https://github.com/emreevcin/creative-intelligence-atlas/actions/workflows/ci.yml/badge.svg)](https://github.com/emreevcin/creative-intelligence-atlas/actions/workflows/ci.yml)

Explore how **81 synthetic placements reuse 24 designs across 48 frames**. The offline pipeline generates artwork, groups near-duplicates, clusters representative designs and exports a self-contained HTML report with a filterable CSV.

| Path | Implementation | Requirements |
| --- | --- | --- |
| Baseline | Pooled RGB features and distance-based grouping | Python standard library |
| Visual embeddings | DINO ViT-B/8 → UMAP → HDBSCAN | Optional ML packages and cached weights |
| Tagging | Schema-validated Gemini responses independent of clustering | Explicit opt-in, API key and call limit |

[Download the interactive report](https://github.com/emreevcin/creative-intelligence-atlas/releases/download/v0.1.0/creative-atlas.html)
and open it locally in a browser. The report includes the DINO projection and
reference tags supplied by the artwork generator. No account or installation is required.

![Creative Atlas showing four visual families from a synthetic campaign](docs/preview.png)

## Docker · offline CPU demo

The slim image runs the dependency-free baseline. From the repository root:

```sh
docker build -t creative-atlas .
mkdir -p demo
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD/demo:/app/demo" creative-atlas
```

Open `demo/index.html`. For DINO or live tags, use the optional local workflows below.

## Run the demo

From the repository root, use Python 3.11 or newer.

```sh
python3 -m creative
```

Open **demo/index.html** in a browser with JavaScript enabled. The command
regenerates this file each time. It needs no server, package installation,
model download, API credentials or network access. The HTML includes all artwork.

Try **Studio B** and **Motion**, then select **Family 01**. Open its poster to
compare three frames. Download the filtered CSV to check the five placements
that share that design. Reset restores the complete study.

## Optional DINO study

The second report uses the same synthetic placements and RGB duplicate groups.
Use Python 3.11 for the tested setup. From the repository root, with
[uv](https://docs.astral.sh/uv/) installed, run the following commands.

```sh
uv venv --python 3.11 .venv
uv pip install -r pyproject.toml --extra ml
.venv/bin/python -m creative --download-model
.venv/bin/python -m creative --ml
```

Installation and initial model setup require network access on a fresh machine.
Skip the download step when the pinned checkpoint is cached. The ML command
uses local files only and writes **demo/ml.html**. The report opens offline.
The default **demo/index.html** remains independent of these packages.

The ML report uses [DINO ViT-B/8](https://huggingface.co/facebook/dino-vitb8)
with the revision fixed in [creative/ml.py](creative/ml.py). The CPU encoder
produces one unit-length 768-dimensional CLS vector for each of 48 frames.
We average the vectors for each design and normalize again. UMAP uses cosine
distance, five neighbors, minimum distance 0.1 and seed 42. Scikit-learn
HDBSCAN clusters the resulting 2D coordinates with a minimum cluster size of
three and two minimum samples. It determines the number of families.

Expand **UMAP projection** and select a marker to inspect its frames. Nearby
markers are separated on screen. CSV fields `umap_x` and `umap_y` retain the
computed coordinates. Group -1 means unassigned. These rows remain in exports.
Family numbers are local to each run and should not be compared across methods.

The tested sample produced four groups of six designs with no unassigned
placements. This is a check on deliberately distinct illustrations. UMAP can
distort density and group assignments can change with inputs, versions or
parameters. The projection requires at least six designs. Motion examples
contain three generated frames without audio or temporal modeling.

## Optional Gemini classification

Run the offline preview first. It uses reference tags defined for the generated
artwork and makes zero requests.

```sh
python3 -m creative --classify preview
```

Open **demo/preview.html**, filter by motif and inspect the palette and movement
fields. To use [Gemini 3.1 Flash-Lite](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-lite)
instead, supply GEMINI_API_KEY through your environment. The following command
sends data to Google and may incur charges. It permits one new request.

```sh
python3 -m creative --classify gemini --max-calls 1
```

The [original prompt and schema](creative/gemini.py) describe contour, ink family
and movement. Each request contains a single generated PNG or three ordered
frames. The classifier checks all inputs against the generated collection first.
Only validated enum values are saved under demo/.classifications. The cache key
covers the model, instructions, schema and images. No automatic retries occur.

Open **demo/gemini.html** to review predictions. Partial runs mark remaining
designs as Pending. Rerun with a cap from 1 to 24 to continue. The source column
in the CSV distinguishes predictions, reference labels and pending designs.
Add **--ml** for the DINO report with classification. Its output is
**demo/ml-preview.html** or **demo/ml-gemini.html**.

The automated tests use simulated Gemini responses. No live model performance
is claimed.

## Baseline results you can reproduce

| Measurement | Synthetic sample |
| --- | ---: |
| Studios | 3 |
| Campaign weeks | 8 |
| Placements | 81 |
| Representative designs | 24 |
| Placements grouped with an earlier design | 57 |
| Placements assigned to a family | 81 |
| Visual families requested | 4 |

The generator deliberately repeats designs. These counts describe one constructed
sample and cannot establish accuracy or savings on real campaigns.

## How the baseline works

1. [Generate artwork](creative/studio.py). Draw square RGB images from geometric
   rules. A still has one frame. A motion study has three sampled frames.
2. [Describe each design](creative/analysis.py). Split each frame into a 4 × 4
   grid and normalize the average red, green and blue channels. Average the
   resulting 48-dimensional vectors across frames. Studio names and drawing
   instructions are excluded from the features.
3. [Resolve duplicates](creative/pipeline.py). Connect placement vectors within
   Euclidean distance 0.06. Each connected component takes its lowest placement
   ID as its representative. Resolve chains before assigning labels.
4. Cluster representatives with deterministic farthest-first k-means.
   The requested group count is a parameter. Each design gets one vote,
   regardless of its number of placements.
5. [Build the report](creative/report.py). Project labels back onto every
   placement. Family percentages use all placements matching the studio and
   format filters. Selecting a family narrows the library and CSV. The CSV
   includes the placement ID, studio, format, week start, representative ID
   and group.

## Check the implementation

```sh
python3 -m unittest discover -s tests -v
```

With the ML dependencies and checkpoint available, also run the real encoder test.

```sh
HF_HUB_OFFLINE=1 RUN_ML_TESTS=1 .venv/bin/python -m unittest discover -s tests -v
```

Tests cover feature pooling, multi-frame input, chained duplicates, invalid
references, cluster assignments, complete placement coverage and report encoding.
Ruff settings are in pyproject.toml for optional local linting.

## Limits

Color pooling can group unrelated artwork with similar palettes. Averaging
loses temporal order. Single-link grouping can bridge distant designs through
intermediate examples. Pairwise comparisons scale quadratically. This small
study does not decode video, perform semantic inference, estimate spend or
collect live ads.

See [data provenance and licensing](PROVENANCE.md). The preview is a screenshot
of the generated sample.
