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
