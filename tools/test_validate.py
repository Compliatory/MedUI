"""Exercise repository validation against corrupted candidate contract inputs."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class RepositoryValidationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        for name in ("tools", "schemas", "decisions", "spec", "profiles", "compat", "conformance"):
            shutil.copytree(ROOT / name, self.root / name, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copyfile(ROOT / "VERSION", self.root / "VERSION")

    def rewrite(self, name, change):
        path = self.root / name
        value = json.loads(path.read_text(encoding="utf-8"))
        change(value)
        path.write_text(json.dumps(value), encoding="utf-8")

    def assert_rejected(self, message):
        result = subprocess.run([sys.executable, str(self.root / "tools/validate.py")],
                                text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(message, result.stdout + result.stderr)

    def test_missing_rule_coverage(self):
        for path in (self.root / "conformance/profiles").glob("extent-*.json"):
            path.unlink()
        self.assert_rejected("uncovered rules: ['R01']")

    def test_wrong_profile_rule(self):
        self.rewrite("conformance/profiles/extent-exact.json",
                     lambda case: case.update(rules=["E01"]))
        self.assert_rejected("unknown profile rules")

    def test_duplicate_case_identity(self):
        shutil.copyfile(self.root / "conformance/profiles/extent-exact.json",
                        self.root / "conformance/profiles/duplicate.json")
        self.assert_rejected("duplicate case ID")

    def test_incorrect_schema_expectation(self):
        self.rewrite("conformance/contracts/manifest-profile-unknown.json",
                     lambda case: case.update(valid=True))
        self.assert_rejected("schema outcome differs")

    def test_out_of_range_selection_cannot_be_held(self):
        self.rewrite("conformance/profiles/edit-reject-selection.json", lambda case:
                     case.update(expected={"text": "ab", "selection": [0, 5], "rejectedEvents": [0]}))
        self.assert_rejected("must expect exactly valid:false")

    def test_remembered_caret_needs_its_text(self):
        self.rewrite("conformance/profiles/focus-press.json",
                     lambda case: case["inputs"].pop("texts"))
        self.assert_rejected("must expect exactly valid:false")

    def test_focus_order_nodes_do_not_overlap(self):
        self.rewrite("conformance/profiles/focus-initial.json", lambda case:
                     case["inputs"]["nodes"][1].update(rect=[0, 0, 10, 10]))
        self.assert_rejected("must not overlap")

    def test_focus_order_node_is_inside_its_clip(self):
        self.rewrite("conformance/profiles/focus-initial.json", lambda case:
                     case["inputs"]["nodes"][1].update(clip=[0, 0, 10, 10]))
        self.assert_rejected("no pointer can reach it")

    def test_focus_order_node_is_on_the_surface(self):
        self.rewrite("conformance/profiles/focus-traversal.json", lambda case:
                     case["inputs"]["nodes"][1].update(rect=[20, 0, 10, 10]))
        self.assert_rejected("no pointer can reach it")

    def test_focus_order_follows_node_order(self):
        self.rewrite("conformance/profiles/focus-traversal.json",
                     lambda case: case["inputs"]["focusOrder"].reverse())
        self.assert_rejected("focusOrder must list every eligible TextInput in nodes order")

    def test_focus_order_agrees_with_keyboard_traversal(self):
        self.rewrite("conformance/profiles/focus-initial.json",
                     lambda case: case["inputs"]["nodes"].reverse())
        self.assert_rejected("focusOrder and K01 reach a different focus")

    def test_focus_order_vector_only_traverses(self):
        self.rewrite("conformance/profiles/focus-initial.json", lambda case:
                     case["inputs"]["events"].append({"type": "cancel"}))
        self.assert_rejected("has only focus-next events")

    def test_initial_arm_names_a_button(self):
        self.rewrite("conformance/profiles/focus-traversal.json",
                     lambda case: case["inputs"].update(armed="button"))
        self.assert_rejected("initial armed must name an eligible control")

    def test_initial_focus_names_a_control(self):
        self.rewrite("conformance/profiles/focus-outside.json",
                     lambda case: case["inputs"].update(focused="absent"))
        self.assert_rejected("initial focused must name an eligible control")

    def test_keyboard_vector_has_no_focus_order(self):
        self.rewrite("conformance/profiles/keyboard-first.json",
                     lambda case: case["inputs"].update(focusOrder=[]))
        self.assert_rejected("focusOrder is not a KEYBOARD input")

    def test_keyboard_claim_needs_interaction(self):
        self.rewrite("conformance/contracts/manifest-profile-keyboard-alone.json",
                     lambda case: case.update(valid=True))
        self.assert_rejected("schema outcome differs")

    def test_local_extension_defined_by_the_pin(self):
        self.rewrite("conformance/contracts/manifest-local-extensions-defined-field.json",
                     lambda case: case.update(valid=True))
        self.assert_rejected("is defined by the contract")

    def test_local_extension_not_yet_defined(self):
        self.rewrite("conformance/contracts/manifest-local-extensions.json", lambda case:
                     case["document"]["local_extensions"].append(
                         {"entry": "Clock.format=TimeHours", "proposal": "MEDUI-DEC-010"}))
        result = subprocess.run([sys.executable, str(self.root / "tools/validate.py")],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_unknown_name_case_without_reserved_prefix(self):
        source = self.root / "conformance/semantics/unknown-component/source.medui"
        source.write_text(source.read_text(encoding="utf-8").replace("ZzMystery", "Mystery"),
                          encoding="utf-8")
        self.assert_rejected("is not a reserved unknown name")

    def test_promoted_field_with_any_identifier_shape(self):
        model = self.root / "spec/component-model.md"
        text = model.read_text(encoding="utf-8")
        model.write_text(text.replace("| `Clock` | `id`, `width`, `height`, `format` | `position` |",
                                      "| `Clock` | `id`, `width`, `height`, `format` | `position`, `_2d-mode` |"),
                         encoding="utf-8")
        self.rewrite("conformance/contracts/manifest-local-extensions.json", lambda case:
                     case["document"]["local_extensions"].append(
                         {"entry": "Clock._2d-mode", "proposal": "MEDUI-DEC-010"}))
        self.assert_rejected("is defined by the contract")

    def test_dictionary_defines_a_reserved_name(self):
        model = self.root / "spec/component-model.md"
        text = model.read_text(encoding="utf-8")
        model.write_text(text.replace("| `Clock` | `TimeSeconds` |", "| `Clock` | `ZzTime` |"),
                         encoding="utf-8")
        self.assert_rejected("the dictionary defines reserved unknown names")

    def test_layout_case_without_image_size(self):
        self.rewrite("conformance/layout/image-size-mismatch/case.json",
                     lambda case: case["inputs"].pop("imageSizes"))
        self.assert_rejected("without the size of an image")

    def test_image_reference_spelling(self):
        case = "conformance/layout/image-size-mismatch"
        source = self.root / case / "source.medui"
        original = source.read_text(encoding="utf-8")
        source.write_text(original.replace('img("MARK")', 'img ( // mark\n "MARK" )'), encoding="utf-8")
        self.rewrite(case + "/case.json", lambda value: value["inputs"].pop("imageSizes"))
        self.assert_rejected("without the size of an image")

    def test_refused_field_on_another_component(self):
        source = self.root / "conformance/semantics/button-with-on-press/source.medui"
        source.write_text(source.read_text(encoding="utf-8").replace("Button {", "Clock  {"),
                          encoding="utf-8")
        self.assert_rejected("is not a reserved unknown name")

    def test_refused_field_on_the_opening_line(self):
        case = "conformance/semantics/button-with-on-press"
        source = self.root / case / "source.medui"
        lines = source.read_text(encoding="utf-8").split("\n")
        start = next(i for i, row in enumerate(lines) if row.strip() == "Button {")
        field = next(i for i, row in enumerate(lines) if "on_press" in row)
        lines.pop(field)
        lines[start] += " on_press: NoOp;"
        source.write_text("\n".join(lines), encoding="utf-8")
        self.rewrite(case + "/case.json", lambda value: value["expected"]["diagnostics"][1].update(
            line=start + 1, column=lines[start].index("on_press") + 1))
        result = subprocess.run([sys.executable, str(self.root / "tools/validate.py")],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_refused_field_after_a_nested_block(self):
        case = "conformance/semantics/annotated-row-requirement"
        source = self.root / case / "source.medui"
        text = source.read_text(encoding="utf-8").replace("Row {", "Column {").replace(
            '        requirement:', '        Row { id: inner; height: 1px; }\n        requirement:')
        source.write_text(text, encoding="utf-8")
        line = next(number for number, row in enumerate(text.split("\n"), 1) if "requirement:" in row)
        self.rewrite(case + "/case.json",
                     lambda value: value["expected"]["diagnostics"][1].update(line=line))
        self.assert_rejected("is not a reserved unknown name")

    def test_image_size_without_identifier(self):
        self.rewrite("conformance/layout/image-size-mismatch/case.json", lambda case:
                     case["inputs"].update(imageIds=[]))
        self.assert_rejected("outside its imageIds")

    def test_incomplete_text_measurements(self):
        self.rewrite("conformance/layout/text-budget-two-lines/case.json", lambda case:
                     case["inputs"]["textMeasurements"].pop())
        self.assert_rejected("does not measure every packaged key in every locale")

    def test_theme_refusal_rules(self):
        for name in ("index-mismatch", "stroke-over-ceiling", "status-not-distinct"):
            with self.subTest(case=name):
                path = f"conformance/contracts/theme-{name}.json"
                self.rewrite(path, lambda case: case.update(valid=True))
                self.assert_rejected("schema outcome differs")
                self.rewrite(path, lambda case: case.update(valid=False))

    def test_undocumented_rule(self):
        self.rewrite("profiles/registry.json",
                     lambda registry: registry["profiles"][0]["rules"].append("R99"))
        self.assert_rejected("registry rules differ")

    def test_unknown_profile_status(self):
        self.rewrite("profiles/registry.json",
                     lambda registry: registry["profiles"][0].update(status="released"))
        self.assert_rejected("invalid profile status")

    def test_unknown_registry_member(self):
        self.rewrite("profiles/registry.json", lambda registry: registry.update(status="candidate"))
        self.assert_rejected("unknown top-level members")

    def test_missing_profile_status(self):
        self.rewrite("profiles/registry.json",
                     lambda registry: registry["profiles"][0].pop("status"))
        self.assert_rejected("invalid profile registration members")

    def test_compiled_nodes_on_a_rejected_case(self):
        self.rewrite("conformance/layout/surface-exceeded/case.json", lambda case:
                     case["expected"].update(compiled={"nodes": []}))
        self.assert_rejected("does not accept")

    def test_compiled_unknown_kind(self):
        self.rewrite("conformance/layout/row-background/case.json", lambda case:
                     case["expected"]["compiled"]["nodes"][1].update(kind="Paragraph"))
        self.assert_rejected("unknown kind 'Paragraph'")

    def test_compiled_container_kind(self):
        self.rewrite("conformance/layout/row-background/case.json", lambda case:
                     case["expected"]["compiled"]["nodes"][1].update(kind="Row"))
        self.assert_rejected("unknown kind 'Row'")

    def test_compiled_background_after_overlapping_node(self):
        def swap(case):
            nodes = case["expected"]["compiled"]["nodes"]
            nodes[0], nodes[1] = nodes[1], nodes[0]
        self.rewrite("conformance/layout/positioned-over-row-background/case.json", swap)
        self.assert_rejected("in an order the contract does not allow")

    def test_compiled_golden_checks_out_of_order(self):
        self.rewrite("conformance/safety/golden-selection/case.json", lambda case:
                     case["expected"]["compiled"]["goldens"][0].update(checks=["ColorHash", "Bounds"]))
        self.assert_rejected("not in canonical order")

    def test_compiled_golden_for_unknown_node(self):
        self.rewrite("conformance/safety/golden-selection/case.json", lambda case:
                     case["expected"]["compiled"]["goldens"][0].update(node="missing"))
        self.assert_rejected("names no compiled node")

    def test_compiled_panel_name(self):
        self.rewrite("conformance/layout/row-background/case.json", lambda case:
                     case["expected"]["compiled"]["nodes"][0].update(id="topbar-panel"))
        self.assert_rejected("a background is named <container id>-background")

    def test_compiled_goldens_outside_safety(self):
        self.rewrite("conformance/layout/vertical-fill-flow/case.json", lambda case:
                     case["expected"]["compiled"].update(goldens=[{"node": "title", "checks": ["Bounds"]}]))
        self.assert_rejected("goldens outside the safety phase")

    def test_compiled_rect_outside_surface(self):
        self.rewrite("conformance/layout/vertical-fill-flow/case.json", lambda case:
                     case["expected"]["compiled"]["nodes"][0].update(rect=[16, 16, 400, 41]))
        self.assert_rejected("outside the pinned surface")

    def test_rendered_identity_names_the_exercised_check(self):
        for field in ("captureIdentity", "baselineIdentity"):
            with self.subTest(field=field):
                self.rewrite("conformance/profiles/hash-match.json", lambda case:
                             case["inputs"][field]["check"].update(id="extent-equality"))
                self.assert_rejected("identity check differs from the rendered operation")
                self.rewrite("conformance/profiles/hash-match.json", lambda case:
                             case["inputs"][field]["check"].update(id="rgba8-sha256"))

    def test_dangling_reference_has_a_readable_failure(self):
        self.rewrite("schemas/evidence.schema.json", lambda schema:
                     schema["properties"]["obligations"]["items"].update({"$ref": "#/$defs/missing"}))
        self.assert_rejected("unresolved schema reference: #/$defs/missing")

    def test_evidence_check_registry_drift(self):
        self.rewrite("schemas/evidence.schema.json", lambda schema:
                     schema["$defs"]["identity"]["properties"]["check"]["properties"]["id"]["enum"].pop())
        self.assert_rejected("evidence profile/check identities differ")


if __name__ == "__main__":
    unittest.main()
