# Creative Intelligence Pipeline

How often does a campaign reuse the same artwork? This offline study groups
fictional ad placements by visual similarity, then lets you inspect the original
frames behind each result.

![Creative Atlas showing four visual families from a synthetic campaign](docs/preview.png)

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

## Results you can reproduce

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

## How it works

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
