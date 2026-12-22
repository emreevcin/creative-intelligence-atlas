import unittest

from creative.analysis import cluster, deduplicate, describe, roots
from creative.pipeline import analyze
from creative.studio import Artwork, collection


class AnalysisTests(unittest.TestCase):
    def test_two_hop(self):
        self.assertEqual(roots({"c": "b", "b": "a", "a": "a"}), dict.fromkeys("abc", "a"))

    def test_invalid_chain(self):
        for links in ({"a": "b"}, {"a": "b", "b": "a"}):
            with self.subTest(links=links), self.assertRaises(ValueError):
                roots(links)

    def test_single_link_bridge(self):
        self.assertEqual(
            deduplicate({"a": (0,), "b": (2,), "c": (1,)}, 1), dict.fromkeys("abc", "a")
        )

    def test_last_frame_contributes(self):
        dark, light = bytes(48), bytes([255]) * 48
        rows, _ = analyze([Artwork("A", (dark,), 1), Artwork("B", (dark, light), 2)], 4, 2)
        self.assertNotEqual(rows[0].group, rows[1].group)
        self.assertEqual(rows[2].representative, rows[1].id)

    def test_pixel_pooling(self):
        self.assertEqual(describe(bytes([255, 0, 0]) * 16, 4, 1), (1, 0, 0))
        with self.assertRaises(ValueError):
            describe(b"", 4)

    def test_clustering(self):
        points = {"a": (0,), "b": (0.1,), "c": (1,)}
        labels = cluster(points, 2)
        self.assertEqual(labels["a"], labels["b"])
        self.assertNotEqual(labels["a"], labels["c"])
        self.assertEqual(labels, cluster(dict(reversed(points.items())), 2))
        with self.assertRaises(ValueError):
            cluster(points, 4)

    def test_complete_coverage(self):
        art = collection(48)
        rows, originals = analyze(art, 48)
        self.assertEqual(len(rows), sum(x.uses for x in art))
        self.assertEqual(len({row.id for row in rows}), len(rows))
        self.assertEqual({row.group for row in rows}, {1, 2, 3, 4})
        labels = {r.id: r.group for r in rows if r.id in originals}
        for row in rows:
            self.assertEqual(row.group, labels[row.representative])
