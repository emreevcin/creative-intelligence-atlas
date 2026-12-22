import json
import os
import unittest
from base64 import b64decode
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from creative import gemini
from creative.studio import collection

STILL = dict(motif="Waves", palette="Orange", movement="Single frame")


class GeminiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.art = collection()
        cls.originals = {str(i): item.frames for i, item in enumerate(cls.art[:3])}

    def setUp(self):
        generator = patch.object(gemini, "collection", return_value=self.art)
        generator.start()
        self.addCleanup(generator.stop)
        connection = patch.object(gemini, "HTTPSConnection")
        self.socket = connection.start()
        self.addCleanup(connection.stop)

    def test_preview_and_foreign_frame_guard(self):
        labels = gemini.classify(self.originals)
        self.assertEqual(labels["1"]["movement"], "Shifting")
        self.assertEqual(labels["0"]["source"], "Reference")
        with self.assertRaises(ValueError):
            gemini.classify({**self.originals, "bad": (b"unknown",)}, 1)
        with self.assertRaises(ValueError):
            gemini.classify(self.originals, 25)
        self.socket.assert_not_called()

    def test_request_scope(self):
        data = json.loads(gemini.request_body(self.originals["1"]))
        parts = data["contents"][0]["parts"]
        self.assertEqual(len(parts), 4)
        self.assertNotIn("Studio", str(data))
        for part in parts[1:]:
            self.assertTrue(b64decode(part["inlineData"]["data"]).startswith(b"\x89PNG"))

    def test_missing_key(self):
        with (
            TemporaryDirectory() as tmp,
            chdir(tmp),
            patch.dict(os.environ, {}, clear=True),
            self.assertRaises(ValueError),
        ):
            gemini.classify(self.originals, 1)
        self.socket.assert_not_called()

    def test_bounded_requests_cache_and_redaction(self):
        conn = self.socket.return_value
        reply = conn.getresponse.return_value
        reply.status = 200

        def result(tags):
            return json.dumps(
                {
                    "candidates": [
                        {
                            "finishReason": "STOP",
                            "content": {"parts": [{"text": json.dumps(tags)}]},
                        }
                    ]
                }
            ).encode()

        reply.read.side_effect = [
            result(STILL),
            result({**STILL, "movement": "Shifting"}),
            b"invalid",
        ]
        with (
            TemporaryDirectory() as tmp,
            chdir(tmp),
            patch.dict(os.environ, GEMINI_API_KEY="offline-placeholder"),
        ):
            self.assertEqual(gemini.classify(self.originals, 1)["1"]["source"], "Pending")
            labels = gemini.classify(self.originals, 1)
            self.assertEqual(labels["1"]["source"], gemini.MODEL)
            self.assertEqual(conn.request.call_count, 2)
            self.assertNotIn("offline-placeholder", str(conn.request.call_args.args[:3]))
            with self.assertRaises(RuntimeError):
                gemini.classify(self.originals, 1)
            files = list(Path("demo/.classifications").glob("*.json"))
            self.assertEqual(len(files), 2)
            for file in files:
                self.assertEqual(set(json.loads(file.read_text())), set(gemini.OPTIONS))

    def test_invalid_response(self):
        for bad in (
            {},
            {**STILL, "extra": "unexpected"},
            {**STILL, "palette": "unknown"},
            {**STILL, "movement": "Shifting"},
        ):
            with self.subTest(tags=bad), self.assertRaises(ValueError):
                gemini.validate(bad, 1)
