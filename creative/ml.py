"""Optional CPU inference. Only explicit setup may fetch model files."""

from collections.abc import Sequence

MODEL = "facebook/dino-vitb8"
REVISION = "f1ca762fe312f2617c0f37f3d56a5af83847bf6c"


def load_encoder(*, download=False):
    from transformers import ViTImageProcessor, ViTModel

    options = dict(revision=REVISION, local_files_only=not download, token=False)
    processor = ViTImageProcessor.from_pretrained(MODEL, **options)
    model = ViTModel.from_pretrained(
        MODEL, use_safetensors=True, add_pooling_layer=False, **options
    )
    return processor, model.eval()


def embeddings(sequences: Sequence[tuple[bytes, ...]], side: int, batch_size: int = 4):
    """Unit CLS per frame, then a unit mean vector per design."""
    import torch
    from PIL import Image
    from torch.nn.functional import normalize

    if not sequences or not all(sequences) or batch_size < 1:
        raise ValueError("Expected nonempty designs and a positive batch size")
    processor, model = load_encoder()
    frames = [frame for seq in sequences for frame in seq]
    batches = []
    with torch.inference_mode():
        for start in range(0, len(frames), batch_size):
            images = [
                Image.frombytes("RGB", (side, side), frame)
                for frame in frames[start : start + batch_size]
            ]
            inputs = processor(images=images, return_tensors="pt")
            cls = model(**inputs).last_hidden_state[:, 0, :]
            batches.append(normalize(cls, dim=1))
        per_design = torch.cat(batches).split([len(seq) for seq in sequences])
        means = torch.stack([group.mean(dim=0) for group in per_design])
        return normalize(means, dim=1).numpy()


def project_and_group(vectors):
    """Cluster a seeded two-dimensional projection of the representative vectors."""
    import numpy as np
    from sklearn.cluster import HDBSCAN
    from umap import UMAP

    vectors = np.asarray(vectors)
    if vectors.ndim != 2 or len(vectors) < 6:
        raise ValueError("The ML study needs at least six representative vectors")
    if not np.isfinite(vectors).all() or (np.linalg.norm(vectors, axis=1) == 0).any():
        raise ValueError("Expected finite nonzero embeddings")
    points = UMAP(
        n_components=2, n_neighbors=5, min_dist=0.1, metric="cosine", random_state=42, n_jobs=1
    ).fit_transform(vectors)
    labels = HDBSCAN(min_cluster_size=3, min_samples=2, copy=True).fit_predict(points)
    return points, labels


def analyze_ml(sample, side: int):
    keys = list(sample.originals)
    vectors = embeddings(list(sample.originals.values()), side)
    points, labels = project_and_group(vectors)
    # Keep noise distinct from 1-based display IDs.
    families = {
        key: int(label) + 1 if label >= 0 else -1
        for key, label in zip(keys, labels, strict=True)
    }
    coordinates = {key: point.tolist() for key, point in zip(keys, points, strict=True)}
    return sample.assign(families), coordinates
