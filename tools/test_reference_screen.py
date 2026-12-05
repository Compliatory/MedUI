"""Keep the non-normative reference screen internally consistent."""

import hashlib
import json
import re
import unittest
from pathlib import Path


SCREEN = Path(__file__).resolve().parents[1] / "reference/common-screen"
CONTAINERS = {"Row", "Column", "Grid", "Overlay"}


class ReferenceScreenTests(unittest.TestCase):
    def setUp(self):
        self.source = (SCREEN / "ReferenceScreen.medui").read_text(encoding="utf-8")
        self.layout = json.loads((SCREEN / "expected/layout.json").read_text(encoding="utf-8"))

    def test_layout_names_the_compiled_nodes_of_the_source(self):
        expected = set()
        for kind, ident in re.findall(r"^\s*([A-Z]\w*) \{\s*\n\s*id: ([\w-]+);", self.source, re.M):
            expected.add(ident + "-background" if kind in CONTAINERS else ident)
        self.assertEqual(set(self.layout["nodes"]), expected)

    def test_rectangles_lie_on_the_surface(self):
        width, height = self.layout["surface"]
        for ident, (x, y, w, h) in self.layout["nodes"].items():
            with self.subTest(node=ident):
                self.assertTrue(w > 0 and h > 0 and x + w <= width and y + h <= height)
        for ident, golden in self.layout["goldens"].items():
            self.assertEqual(golden["bounds"], self.layout["nodes"][ident])

    def test_resources_match_their_recorded_digests(self):
        provenance = (SCREEN / "resources/roboto/provenance.toml").read_text(encoding="utf-8")
        recorded = re.findall(r'local_name = "([^"]+)"[^\[]*?sha256 = "([0-9a-f]{64})"', provenance)
        self.assertTrue(recorded)
        image = (SCREEN / "resources/logo/image-manifest.toml").read_text(encoding="utf-8")
        files = [(SCREEN / "resources/roboto" / name, digest) for name, digest in recorded]
        files.append((SCREEN / "resources/logo/logo-acme-144x48.ppm",
                      re.search(r'source_sha256 = "([0-9a-f]{64})"', image).group(1)))
        for path, digest in files:
            with self.subTest(file=path.name):
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest)


if __name__ == "__main__":
    unittest.main()
