"""Check the line-break vectors against the rule as MEDUI-DEC-012 words it.

This is a consistency check of the corpus, written from the specification text, so that a
mistyped expectation is caught here rather than by a consumer. It is not an implementation that
consumers are asked to share.
"""

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def starts_word(scalar):
    return (scalar.isascii() and scalar.isalnum()) or (
        ord(scalar) >= 0xC0 and scalar not in "×÷")


def segments(text):
    pieces, start = [], 0
    for index in range(1, len(text)):
        after_spaces = (text[index - 1] == " " and text[index] != " "
                        and text[:index].strip(" ") != "")
        after_hyphen = (text[index - 1] == "-" and index >= 2 and starts_word(text[index - 2])
                        and starts_word(text[index]))
        if after_spaces or after_hyphen:
            pieces.append(text[start:index])
            start = index
    pieces.append(text[start:])
    return pieces


def break_lines(text, width, advances):
    def measure(piece):
        return sum(advances.get(scalar, 1) for scalar in piece.rstrip(" "))

    lines, current = [], ""
    for piece in segments(text):
        if measure(piece) > width:
            return {"error": "word-too-wide"}
        if current and measure(current + piece) > width:
            lines.append(current.rstrip(" "))
            current = piece
        else:
            current += piece
    lines.append(current.rstrip(" "))
    return {"lines": lines}


class LineBreakVectorTests(unittest.TestCase):
    def test_vectors_follow_the_rule(self):
        paths = sorted((ROOT / "conformance/text").glob("*.json"))
        self.assertTrue(paths)
        for path in paths:
            with self.subTest(vector=path.name):
                case = json.loads(path.read_text(encoding="utf-8"))
                inputs = case["inputs"]
                advances = {entry["scalar"]: entry["advance"]
                            for entry in inputs.get("advances", [])}
                self.assertEqual(break_lines(inputs["text"], inputs["width"], advances),
                                 case["expected"])


if __name__ == "__main__":
    unittest.main()
