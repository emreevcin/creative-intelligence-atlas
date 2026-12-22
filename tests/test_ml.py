"""Dependency-free contract tests plus an opt-in real CPU inference test."""

import os
import unittest
from unittest.mock import patch

from creative.ml import analyze_ml, embeddings, project_and_group
from creative.pipeline import prepare
from creative.report import render
from creative.studio import SIDE, collection


class MLContracts(unittest.TestCase):
    def test_noise_propagates_and_coordinates_follow_representatives(self):
        sample = prepare(collection(48)[:2], 48)
        with (
            patch("creative.ml.embeddings", return_value=[]) as encoder,
            patch("creative.ml.project_and_group", return_value=([Point(), Point()], [0, -1])),
        ):
            rows, coords = analyze_ml(sample, 48)
        encoder.assert_called_once_with(list(sample.originals.values()), 48)
        self.assertEqual([r.group for r in rows], [1, -1, -1, -1, -1])
        self.assertEqual(set(coords), set(sample.originals))
        html = render(rows, sample.originals, 48, coordinates=coords)
        self.assertEqual(html.count('"umap_x":'), len(rows))
        self.assertNotIn("k-means", html)

    def test_incomplete_label_set_fails(self):
        sample = prepare(collection(48)[:2], 48)
        with self.assertRaises(ValueError):
            sample.assign({})


class Point:
    def tolist(self):
        return [0.25, 0.75]


@unittest.skipUnless(
    os.environ.get("RUN_ML_TESTS") == "1", "requires cached encoder and ML extras"
)
class MLIntegration(unittest.TestCase):
    def test_real_encoder_and_clustering(self):
        import numpy as np

        sample = prepare(collection(), SIDE)
        vectors = embeddings(list(sample.originals.values()), SIDE)
        self.assertEqual(vectors.shape, (24, 768))
        np.testing.assert_allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-5)
        points, labels = project_and_group(vectors)
        self.assertEqual(points.shape, (24, 2))
        self.assertTrue(np.isfinite(points).all())
        self.assertEqual(len(labels), 24)
        self.assertGreaterEqual(len(set(labels) - {-1}), 2)
        with self.assertRaises(ValueError):
            project_and_group(vectors[:5])
        with self.assertRaises(ValueError):
            project_and_group(np.zeros_like(vectors))
