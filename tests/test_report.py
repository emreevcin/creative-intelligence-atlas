import json
import unittest
from dataclasses import replace
from html.parser import HTMLParser

from creative.pipeline import analyze
from creative.report import render
from creative.studio import SIDE, collection


class Payload(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inline = False
        self.payload = None

    def handle_starttag(self, tag, attrs):
        self.inline = tag == "script" and dict(attrs).get("id") == "data"

    def handle_endtag(self, tag):
        self.inline = False


    def handle_data(self, data):
        if self.inline:
            self.payload = json.loads(data)


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.frames = analyze(collection(), SIDE)

    def test_demo_snapshot(self):
        self.assertEqual(len(self.rows), 81)
        self.assertEqual(len(self.frames), 24)
        parser = Payload()
        html = render(self.rows, self.frames, SIDE)
        parser.feed(html)
        data = parser.payload
        self.assertEqual(len(data["rows"]), 81)
        self.assertEqual(set(data["art"]), {r["representative"] for r in data["rows"]})
        for row in data["rows"]:
            frames = data["art"][row["representative"]]
            self.assertEqual(len(frames), 3 if row["format"] == "Motion" else 1)
            self.assertTrue(all(f.startswith("data:image/png;base64,iVBOR") for f in frames))

    def test_label_cannot_close_data_script(self):
        label = "</script><b>sample</b>"
        row = replace(self.rows[0], studio=label)
        html = render([row], self.frames, SIDE)
        self.assertNotIn(label, html)
        parser = Payload()
        parser.feed(html)
        self.assertEqual(parser.payload["rows"][0]["studio"], label)
