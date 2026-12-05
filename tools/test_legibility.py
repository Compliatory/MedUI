"""Check the legibility vectors against the arithmetic of spec/profiles.md.

A consistency check of the vectors, not an implementation to share.
"""

import json
import unittest
from pathlib import Path


CASES = Path(__file__).resolve().parents[1] / "conformance/profiles"


def over(top, below):
    alpha = top[3]
    return [alpha * t + (1 - alpha) * b for t, b in zip(top[:3], below[:3])] + [1]


def luminance(color):
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in color[:3]]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def ratio(foreground, layers):
    ground = layers[0]
    for layer in layers[1:]:
        ground = over(layer, ground)
    low, high = sorted((luminance(ground), luminance(over(foreground, ground))))
    return (high + 0.05) / (low + 0.05)


def is_color(value):
    return (isinstance(value, list) and len(value) == 4
            and all(type(c) in (int, float) and 0 <= c <= 1 for c in value))


def evaluate(inputs):
    layers = inputs["layers"]
    colors = list(layers) + [inputs[k] for k in ("foreground",) if k in inputs]
    colors += [state[k] for state in inputs.get("states", []) for k in ("face", "label")]
    if not all(map(is_color, colors)) or not layers or layers[0][3] != 1:
        return {"valid": False}, []
    if inputs["operation"] == "contrast":
        value = ratio(inputs["foreground"], layers)
        return {"valid": True, "pass": value >= 4.5}, [value]
    names = [state["state"] for state in inputs["states"]]
    if len(names) != len(set(names)) or not {"resting", "pressed"} <= set(names):
        return {"valid": False}, []
    values = [ratio(state["label"], layers + [state["face"]]) for state in inputs["states"]]
    failing = [name for name, value in zip(names, values) if value < 4.5]
    return {"valid": True, "pass": not failing, "failing": failing}, values


class LegibilityVectorTests(unittest.TestCase):
    def test_vectors_follow_the_rule(self):
        paths = sorted(CASES.glob("legibility-*.json"))
        self.assertTrue(paths)
        for path in paths:
            with self.subTest(case=path.name):
                case = json.loads(path.read_text(encoding="utf-8"))
                expected, values = evaluate(case["inputs"])
                self.assertEqual(case["expected"], expected)
                for value in values:
                    self.assertGreaterEqual(abs(value - 4.5), 0.01, "too close to the minimum")


if __name__ == "__main__":
    unittest.main()
