#!/usr/bin/env python3
"""Dependency-free structural validation for the MedUI contract repository."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from schema_check import check_schema, validate

ROOT = Path(__file__).resolve().parents[1]
PHASES = {"syntax", "semantics", "layout", "safety", "support"}
CAPABILITIES = ["syntax", "semantics", "layout", "safety"]
PRECISIONS = ["full", "line-only", "none"]
PROFILE_STATUSES = {"stable", "candidate"}
CASE_ID = re.compile(r"MEDUI-CASE-[A-Z0-9-]+\Z")
CODE = re.compile(r"MEDUI-E[0-9]{3}\Z")
# VERSION is MAJOR.MINOR.PATCH only. Release-candidate and "-candidate" labels live in git tags and
# the consumer manifest's `version` field, never in this file, so a pre-release suffix here is an
# error rather than an accepted shape.
VERSION_SHAPE = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+\Z")
CONSTRUCT_ROW = re.compile(r"^\|\s*`([A-Z][A-Za-z]*)`\s*\|", re.MULTILINE)
# The compiled kind of a synthesized container background (MEDUI-DEC-009). It is not authorable.
BACKGROUND_KIND = "Panel"
# Names the grammar defines outside the dictionary tables (spec/language.md). They are not dictionary
# entries, but no manifest may declare them as extensions (MEDUI-DEC-010).
GRAMMAR_ENTRIES = {
    "Screen", "Screen.layout", "Screen.surface", "Vertical", "Horizontal",
    "Vertical.spacing", "Vertical.padding", "Horizontal.spacing", "Horizontal.padding",
}
# Unknown-name rejections use names no release defines and no manifest may declare (MEDUI-DEC-010).
UNKNOWN_NAME_CODES = {"MEDUI-E011", "MEDUI-E013", "MEDUI-E034"}
RESERVED_PREFIXES = ("Zz", "zz")
# Real field names a pinned case refuses on one component (MEDUI-DEC-015). No manifest may declare
# them, so a declaration never conflicts with a pinned rejection.
REFUSED_ENTRIES = {"Button.on_press", "CriticalButton.source", "Row.requirement"}
# Containers are flattened during compilation: they are never compiled nodes themselves.
CONTAINERS = {"Row", "Column", "Grid", "Overlay"}
# Golden checks are reported de-duplicated, in this canonical order (MEDUI-DEC-009).
CHECK_ORDER = ["Bounds", "ColorHash"]
REGISTRY_ROW = re.compile(r"\|\s*`(MEDUI-E[0-9]{3})`\s*\|\s*([a-z]+)\s*\|")

# Diagnostics registered as of the 0.1 baseline. MEDUI-DEC-005 fixes a code's meaning and forbids
# reuse; this set is the concrete "nothing was dropped" tripwire. New codes are added to
# spec/diagnostics.md and need no entry here.
BASELINE_CODES = {
    "MEDUI-E000", "MEDUI-E001", "MEDUI-E002", "MEDUI-E003", "MEDUI-E004",
    "MEDUI-E010", "MEDUI-E011", "MEDUI-E012", "MEDUI-E013", "MEDUI-E014",
    "MEDUI-E015", "MEDUI-E016", "MEDUI-E017",
    "MEDUI-E030", "MEDUI-E031", "MEDUI-E032", "MEDUI-E033", "MEDUI-E034",
    "MEDUI-E050", "MEDUI-E051", "MEDUI-E052", "MEDUI-E053",
    "MEDUI-E070", "MEDUI-E071",
}


INTERACTION_PROFILES = {"MEDUI-PROFILE-INTERACTION", "MEDUI-PROFILE-KEYBOARD"}
FOCUSABLE = {"Button", "CriticalButton", "TextInput"}


def interaction_problems(case: dict) -> list[str]:
    """MEDUI-DEC-019: an interaction vector starts from a state an implementation can be in."""
    inputs = case["inputs"]
    if case["profile"]["id"] not in INTERACTION_PROFILES or inputs["operation"] not in ("events", "edit"):
        return []
    problems = []
    # JSON strings decode to Unicode scalars, the unit carets and selections count in.
    length = len(inputs.get("text", ""))
    texts = inputs.get("texts", {})
    selection = inputs.get("selection", [0, 0])
    reachable = (0 <= inputs.get("caret", 0) <= length
                 and 0 <= selection[0] <= selection[1] <= length
                 and all(0 <= caret <= len(texts.get(node, ""))
                         for node, caret in inputs.get("carets", {}).items()))
    if not reachable and case["expected"] != {"valid": False}:
        problems.append("a caret or selection outside its text must expect exactly valid:false")
    nodes = inputs.get("nodes", [])
    focusable = [node for node in nodes if node.get("eligible") and node["component"] in FOCUSABLE]
    if inputs["operation"] == "events":
        for member, kinds in (("armed", FOCUSABLE - {"TextInput"}), ("focused", FOCUSABLE)):
            if inputs.get(member) is not None and not any(
                    node["id"] == inputs[member] and node["component"] in kinds for node in focusable):
                problems.append(f"initial {member} must name an eligible control of the vector")
    if "focusOrder" in inputs:
        if case["profile"]["id"] == "MEDUI-PROFILE-KEYBOARD":
            problems.append("focusOrder is not a KEYBOARD input")
        if inputs["focusOrder"] != [node["id"] for node in focusable
                                    if node["component"] == "TextInput"]:
            problems.append("focusOrder must list every eligible TextInput in nodes order")
        events = inputs.get("events", [])
        if any(event["type"] != "focus-next" for event in events):
            problems.append("a vector supplying focusOrder has only focus-next events")
        surface = [0, 0, *inputs["surface"]]
        for node in focusable:
            # Visible area: the rectangle cut by the surface and the clip, which defaults to it.
            left, top, right, bottom = surface
            for x, y, width, height in (node["rect"], node.get("clip", surface)):
                left, top = max(left, x), max(top, y)
                right, bottom = min(right, x + width), min(bottom, y + height)
            if left >= right or top >= bottom:
                problems.append(f"{node['id']} is eligible but no pointer can reach it")
        rects = [node["rect"] for node in nodes]
        if any(a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]
               for index, a in enumerate(rects) for b in rects[index + 1:]):
            problems.append("nodes of a vector supplying focusOrder must not overlap")

        def traverse(order: list[str]) -> str | None:
            focus = inputs.get("focused")
            for _ in events:
                focus = (order[(order.index(focus) + 1) % len(order)] if focus in order
                         else order[0] if order else None)
            return focus
        # With disjoint, visible nodes K01 visits every eligible control in nodes order.
        if traverse(inputs["focusOrder"]) != traverse([node["id"] for node in focusable]):
            problems.append("focusOrder and K01 reach a different focus")
    return problems


def fail(message: str) -> None:
    print(f"MedUI validation: {message}", file=sys.stderr)
    raise SystemExit(1)


def note(message: str) -> None:
    print(f"MedUI validation: note: {message}")


def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        fail(f"{path.relative_to(ROOT)} is not valid JSON: {error}")


def is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def dictionary_entries(model_text: str) -> set[str]:
    """The entries spec/component-model.md defines, in local_extensions spelling (MEDUI-DEC-010).

    Components and their fields come from the construct table, members from the closed named
    values table. The compiled background kind is reserved, so it counts as defined.
    """
    entries = {BACKGROUND_KIND} | GRAMMAR_ENTRIES
    construct = model_text.split("| Construct |", 1)[1].split("\n\n", 1)[0]
    for row in construct.splitlines()[2:]:
        cells = [cell.strip() for cell in row.strip().strip("|").split("|")]
        component = cells[0].strip("`")
        entries.add(component)
        for cell in cells[1:]:
            entries.update(f"{component}.{field}"
                           for field in re.findall(r"`([A-Za-z0-9_-]+)`", cell))
    closed = model_text.split("### Closed named values", 1)[1].split("| Field |", 1)[1]
    closed = closed.split("\n\n", 1)[0]
    field, owners = None, []
    for row in closed.splitlines()[2:]:
        cells = [cell.strip() for cell in row.strip().strip("|").split("|")]
        field = cells[0].strip("`") or field
        owners = re.findall(r"`([A-Za-z0-9_-]+)`", cells[1]) or owners
        member = re.findall(r"`([A-Za-z0-9_-]+)`", cells[2])[0]
        entries.update(f"{component}.{field}={member}" for component in owners)
    return entries


def extension_problems(entries: list[str], defined: set[str]) -> list[str]:
    """MEDUI-DEC-010 rules on declared extensions that a schema cannot state."""
    problems = []
    declared = set(entries)
    for entry in entries:
        component = entry.split(".", 1)[0]
        if entry in REFUSED_ENTRIES:
            problems.append(f"local extension {entry!r} is refused by a pinned case")
        elif entry in defined:
            problems.append(f"local extension {entry!r} is defined by the contract")
        elif "." in entry and component in (BACKGROUND_KIND, "Screen", "Vertical", "Horizontal"):
            problems.append(f"local extension {entry!r} extends a reserved or grammar name")
        elif "=" in entry:
            field = entry.split("=", 1)[0]
            closed = any(name.startswith(field + "=") for name in defined)
            if not (closed or field in declared or component in declared):
                problems.append(f"local extension {entry!r} adds a member to a field that is not "
                                "a closed set")
    return problems


THEME_INDICES = {"Default": 0, "Light": 1, "Dark": 2, "HighContrast": 3, "Night": 4}


def schemas_theme_colors() -> list[str]:
    schema = json.loads((ROOT / "schemas/theme.schema.json").read_text(encoding="utf-8"))
    return schema["properties"]["colors"]["required"]


def theme_problems(theme: dict) -> list[str]:
    """Refusal rules of a theme package that its schema cannot state (MEDUI-DEC-013)."""
    problems = []
    if THEME_INDICES[theme["theme"]["name"]] != theme["theme"]["index"]:
        problems.append("theme index does not belong to the theme name")
    if any(value > theme["strokeCeiling"] for value in theme["stroke"].values()):
        problems.append("a stroke value exceeds the product's stroke ceiling")
    named = set(schemas_theme_colors())
    if any(not re.fullmatch(r"[A-Za-z0-9_-]+", token) for token in set(theme["colors"]) - named):
        problems.append("a product colour token is not a token name")
    status = [tuple(theme["colors"][token]) for token in ("Nominal", "Alert", "Fault")]
    if len(set(status)) != len(status):
        problems.append("Nominal, Alert and Fault are not pairwise distinct")
    return problems


def token_at(source: Path, line: int, column: int) -> str:
    """The identifier starting at a 1-based line and UTF-8 byte column of a fixture."""
    lines = source.read_bytes().split(b"\n")
    if not 1 <= line <= len(lines):
        return ""
    match = re.match(rb"[A-Za-z0-9_-]*", lines[line - 1][column - 1:] if column >= 1 else b"")
    return match.group().decode("ascii")


def component_at(source: Path, line: int, column: int) -> str:
    """The component or container whose block encloses a position (1-based, columns in bytes)."""
    lines = source.read_bytes().split(b"\n")
    before = b"\n".join(lines[:line - 1] + [lines[line - 1][:column - 1]]).decode("utf-8")
    code = re.sub(r'"[^"\n]*"|//[^\n]*', "", before)
    enclosing = []
    for name, close in re.findall(r"([A-Za-z][A-Za-z0-9_-]*)?\s*\{|(\})", code):
        if close:
            del enclosing[-1:]
        else:
            enclosing.append(name)
    return enclosing[-1] if enclosing else ""


def image_references(text: str) -> list[str]:
    """Identifiers of the img() values of a fixture, ignoring comments and whitespace."""
    code = re.sub(r'("[^"\n]*")|//[^\n]*', lambda match: match.group(1) or "", text)
    return re.findall(r'\bimg\s*\(\s*"([^"]*)"\s*\)', code)


def overlaps(a: list[int], b: list[int]) -> bool:
    """Half-open rectangles [x, y, width, height] share at least one pixel."""
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def check_compiled(case: dict, kinds: set[str], source: Path) -> None:
    """Checks the internal consistency of a case's compiled observables (MEDUI-DEC-009)."""
    name = case["id"]
    expected = case["expected"]
    compiled = expected["compiled"]
    if not expected["valid"] or expected["diagnostics"]:
        fail(f"{name} pins compiled observables for a source it does not accept")
    if not compiled:
        fail(f"{name} has an empty compiled member")
    if set(compiled) & {"surface", "nodes"} and case["phase"] not in ("layout", "safety"):
        fail(f"{name} pins a compiled surface or nodes outside the layout or safety phase")
    if "goldens" in compiled and case["phase"] != "safety":
        fail(f"{name} pins goldens outside the safety phase")
    surface = compiled.get("surface")
    if surface and not re.search(r"^\s*surface\s*:", source.read_text(encoding="utf-8"), re.MULTILINE):
        fail(f"{name} pins a compiled surface its source does not pin")
    order = {}
    for node in compiled.get("nodes", []):
        if node["id"] in order:
            fail(f"{name} lists compiled node {node['id']!r} twice")
        order[node["id"]] = len(order)
        if node["kind"] not in kinds:
            fail(f"{name} node {node['id']!r} has an unknown kind {node['kind']!r}")
        if node["kind"] == BACKGROUND_KIND and not node["id"].endswith("-background"):
            fail(f"{name} node {node['id']!r}: a background is named <container id>-background")
        x, y, width, height = node["rect"]
        if width == 0 or height == 0:
            fail(f"{name} node {node['id']!r} has an empty rectangle")
        if surface and (x + width > surface[0] or y + height > surface[1]):
            fail(f"{name} node {node['id']!r} lies outside the pinned surface")
    nodes = compiled.get("nodes", [])
    if not re.search(r"\bOverlay\b", source.read_text(encoding="utf-8")):
        # Without an Overlay the only legal overlap is a background under what it covers, so the
        # listed order of every overlapping pair is fixed (MEDUI-DEC-009, MEDUI-DEC-011).
        for first, a in enumerate(nodes):
            for b in nodes[first + 1:]:
                if overlaps(a["rect"], b["rect"]) and (
                        b["kind"] == BACKGROUND_KIND and a["kind"] != BACKGROUND_KIND
                        or BACKGROUND_KIND not in (a["kind"], b["kind"])):
                    fail(f"{name} lists {a['id']!r} and {b['id']!r} overlapping in an order the "
                         "contract does not allow")
    for golden in compiled.get("goldens", []):
        if golden["checks"] != [check for check in CHECK_ORDER if check in golden["checks"]]:
            fail(f"{name} golden {golden['node']!r} checks are not in canonical order")
        if "nodes" in compiled and golden["node"] not in order:
            fail(f"{name} golden {golden['node']!r} names no compiled node")
    goldens = [golden["node"] for golden in compiled.get("goldens", [])]
    if len(goldens) != len(set(goldens)):
        fail(f"{name} lists a golden node twice")


def main() -> None:
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    if not VERSION_SHAPE.fullmatch(version):
        fail(f"VERSION must be MAJOR.MINOR.PATCH, got {version!r}")

    # Decision identifiers are contiguous from 001. The count is free to grow; a gap or a
    # renumber is not (MEDUI-DEC identities are permanent).
    decision_numbers = sorted(
        int(path.name.split("-")[2]) for path in (ROOT / "decisions").glob("MEDUI-DEC-*.md")
    )
    if decision_numbers != list(range(1, len(decision_numbers) + 1)):
        fail(f"decision identifiers are not contiguous from 001: {decision_numbers}")
    decision_ids = {f"MEDUI-DEC-{number:03d}" for number in decision_numbers}

    # Every schema's $id names the contract minor it belongs to (governance/versioning.md).
    minor = ".".join(version.split(".")[:2])
    schemas = {}
    for schema_path in sorted((ROOT / "schemas").glob("*.schema.json")):
        schema = load_json(schema_path)
        check_schema(schema)
        schemas[schema_path.name.removesuffix(".schema.json")] = schema
        schema_id = schema.get("$id")
        if not isinstance(schema_id, str):
            fail(f"{schema_path.name} has no string $id")
        if not schema_id.endswith(f"/schemas/{minor}/{schema_path.name}"):
            fail(f"{schema_path.name} $id does not carry the {minor} contract minor: {schema_id}")

    registry_text = (ROOT / "spec/diagnostics.md").read_text(encoding="utf-8")
    code_phase = {code: phase for code, phase in REGISTRY_ROW.findall(registry_text)}
    code_list = re.findall(r"^\|\s*`(MEDUI-E[0-9]{3})`\s*\|", registry_text, flags=re.MULTILINE)
    known_codes = set(code_list)
    if len(code_list) != len(known_codes):
        fail("spec/diagnostics.md registers a code more than once")
    if not BASELINE_CODES <= known_codes:
        fail(f"baseline diagnostics dropped from the registry: {sorted(BASELINE_CODES - known_codes)}")
    for phase in code_phase.values():
        if phase not in PHASES:
            fail(f"spec/diagnostics.md registers a code under an unknown phase: {phase}")

    # The consumer-manifest schema and governance/versioning.md state the same constraints; a
    # harness reads one and a maintainer reads the other, so they are checked against each other
    # rather than trusted to stay in step.
    manifest_schema = load_json(ROOT / "schemas/consumer-manifest.schema.json")
    if set(manifest_schema["required"]) != {"repository", "commit", "capabilities", "positions"}:
        fail(f"consumer manifest required keys changed: {manifest_schema['required']}")
    if manifest_schema["additionalProperties"] is not False:
        fail("the consumer manifest must reject unknown keys")
    properties = manifest_schema["properties"]
    if properties["positions"]["enum"] != PRECISIONS:
        fail(f"declared precisions changed: {properties['positions']['enum']}")
    if properties["capabilities"]["items"]["enum"] != CAPABILITIES:
        fail(f"capabilities changed: {properties['capabilities']['items']['enum']}")

    if schemas["theme"]["properties"]["theme"]["properties"]["name"]["enum"] != list(THEME_INDICES):
        fail("theme names in schemas/theme.schema.json differ from the closed set")

    # The case schema is the source of truth for member names; the checks below read it rather
    # than restating it, so a schema edit does not silently diverge from the validator.
    case_schema = load_json(ROOT / "schemas/case.schema.json")
    case_required = set(case_schema["required"])
    case_top_level = set(case_schema["properties"])
    if case_schema["additionalProperties"] is not False:
        fail("the case schema must reject unknown keys")
    inputs_keys = set(case_schema["properties"]["inputs"]["properties"])
    expected_keys = set(case_schema["properties"]["expected"]["properties"])
    expected_required = set(case_schema["properties"]["expected"]["required"])

    # The component dictionary is the first table of spec/component-model.md (MEDUI-DEC-009 kinds).
    model_text = (ROOT / "spec/component-model.md").read_text(encoding="utf-8")
    dictionary_table = model_text.split("| Construct |", 1)[1].split("\n\n", 1)[0]
    components = set(CONSTRUCT_ROW.findall(dictionary_table))
    if not components or BACKGROUND_KIND in components or not CONTAINERS <= components:
        fail("spec/component-model.md construct table is missing, authors the background kind, "
             "or lacks a container")
    compiled_kinds = (components - CONTAINERS) | {BACKGROUND_KIND}
    defined_entries = dictionary_entries(model_text)
    reserved = sorted(entry for entry in defined_entries
                      if any(part.startswith(RESERVED_PREFIXES)
                             for part in re.split(r"[.=]", entry)))
    if reserved:
        fail(f"the dictionary defines reserved unknown names: {reserved}")

    aliases = load_json(ROOT / "compat/mdx-e-aliases-v0.1.json")["aliases"]
    if not set(aliases.values()) <= known_codes:
        fail("an MDX-E alias points outside the canonical diagnostic registry")
    for old, new in aliases.items():
        if old.replace("MDX-", "MEDUI-") != new:
            fail(f"alias changes numeric identity: {old} -> {new}")

    seen = set()
    asserted_codes = set()
    cases = sorted((ROOT / "conformance").glob("**/case.json"))
    if not cases:
        fail("no conformance cases found")
    for path in cases:
        rel = path.relative_to(ROOT)
        case = load_json(path)
        if not isinstance(case, dict):
            fail(f"{rel} is not a JSON object")
        if not case_required <= case.keys() or set(case) - case_top_level:
            fail(f"{rel} has invalid top-level members")
        problems = validate(case, schemas["case"])
        if problems:
            fail(f"{rel}: {'; '.join(problems)}")
        if not isinstance(case["id"], str) or not CASE_ID.fullmatch(case["id"]) or case["id"] in seen:
            fail(f"invalid or duplicate case id {case['id']!r} in {rel}")
        seen.add(case["id"])
        if case["phase"] not in PHASES or path.parent.parent.name != case["phase"]:
            fail(f"{case['id']} has an invalid or mismatched phase")
        if not isinstance(case["source"], str) or "/" in case["source"]:
            fail(f"{case['id']} has an invalid source member")
        source = path.parent / case["source"]
        if not source.is_file() or source.suffix != ".medui":
            fail(f"{case['id']} source does not resolve")
        inputs = case.get("inputs", {})
        if not isinstance(inputs, dict) or set(inputs) - inputs_keys:
            fail(f"{case['id']} has invalid semantic inputs")
        for collection in ("themeTokens", "imageIds", "templates", "charsets"):
            if collection not in inputs_keys:
                continue
            values = inputs.get(collection, [])
            if (not isinstance(values, list)
                    or any(not isinstance(value, str) or not value for value in values)
                    or len(values) != len(set(values))):
                fail(f"{case['id']} has invalid or duplicate {collection}")
        sized = [image["id"] for image in inputs.get("imageSizes", [])]
        if len(sized) != len(set(sized)) or not set(sized) <= set(inputs.get("imageIds", [])):
            fail(f"{case['id']} sizes an image twice or one outside its imageIds")
        # A layout is solved with image sizes, so a case that compiles one supplies them.
        solved = case["phase"] == "layout" or "compiled" in case.get("expected", {})
        if solved:
            used = image_references(source.read_text(encoding="utf-8"))
            if set(used) & set(inputs.get("imageIds", [])) - set(sized):
                fail(f"{case['id']} solves a layout without the size of an image it names")
        text_packages = inputs.get("textPackages", [])
        if not isinstance(text_packages, list):
            fail(f"{case['id']} has invalid text packages")
        locales = set()
        for package in text_packages:
            if not isinstance(package, dict) or set(package) != {"locale", "keys"}:
                fail(f"{case['id']} has an invalid text package")
            locale = package["locale"]
            keys = package["keys"]
            if (not isinstance(locale, str) or not locale or locale in locales
                    or not isinstance(keys, list)
                    or any(not isinstance(key, str) or not key for key in keys)
                    or len(keys) != len(set(keys))):
                fail(f"{case['id']} has an invalid or duplicate locale/key")
            locales.add(locale)
        measured = set()
        for measurement in inputs.get("textMeasurements", []):
            pair = (measurement["locale"], measurement["key"])
            package = next((package for package in text_packages
                            if package["locale"] == pair[0]), None)
            if pair in measured or package is None or pair[1] not in package["keys"]:
                fail(f"{case['id']} measures {pair} twice or outside its text packages")
            measured.add(pair)
        if ("lineMetrics" in inputs) != ("textMeasurements" in inputs):
            fail(f"{case['id']} supplies text measurements and line metrics only together")
        # Injected measurements replace a consumer's fonts, so they must be complete.
        packaged = {(package["locale"], key) for package in text_packages for key in package["keys"]}
        if "textMeasurements" in inputs and measured != packaged:
            fail(f"{case['id']} does not measure every packaged key in every locale")
        expected = case["expected"]
        if not isinstance(expected, dict):
            fail(f"{case['id']} expected is not a JSON object")
        if not expected_required <= expected.keys() or set(expected) - expected_keys:
            fail(f"{case['id']} has invalid expected members")
        if not isinstance(expected.get("valid"), bool) or not isinstance(expected.get("diagnostics"), list):
            fail(f"{case['id']} has invalid expected shape")
        for diagnostic in expected["diagnostics"]:
            if (not isinstance(diagnostic, dict)
                    or set(diagnostic) != {"code", "line", "column"}
                    or not isinstance(diagnostic["code"], str)
                    or not CODE.fullmatch(diagnostic["code"])):
                fail(f"{case['id']} has an invalid diagnostic expectation")
            if not is_int(diagnostic["line"]) or not is_int(diagnostic["column"]):
                fail(f"{case['id']} has a non-integer diagnostic position")
            if diagnostic["code"] not in known_codes or diagnostic["line"] < 0 or diagnostic["column"] < 0:
                fail(f"{case['id']} references an invalid diagnostic")
            registered_phase = code_phase.get(diagnostic["code"])
            if registered_phase and registered_phase != case["phase"]:
                fail(
                    f"{case['id']} is a {case['phase']} case but {diagnostic['code']} "
                    f"is registered under {registered_phase}"
                )
            asserted_codes.add(diagnostic["code"])
            if diagnostic["code"] in UNKNOWN_NAME_CODES:
                token = token_at(source, diagnostic["line"], diagnostic["column"])
                reserved_kind = diagnostic["code"] == "MEDUI-E011" and token == BACKGROUND_KIND
                misplaced = (diagnostic["code"] == "MEDUI-E013"
                             and f"{component_at(source, diagnostic['line'], diagnostic['column'])}.{token}"
                             in REFUSED_ENTRIES)
                if not token.startswith(RESERVED_PREFIXES) and not reserved_kind and not misplaced:
                    fail(f"{case['id']} expects {diagnostic['code']} for {token!r}, which is not a "
                         "reserved unknown name (MEDUI-DEC-010)")
        if "compiled" in expected:
            check_compiled(case, compiled_kinds, source)

    uncovered = sorted(known_codes - asserted_codes)
    if uncovered:
        note(f"{len(uncovered)} registered codes have no conformance case: {', '.join(uncovered)}")

    # Optional profiles carry observations, never .medui parsers or runtime implementations.
    registry = load_json(ROOT / "profiles/registry.json")
    declared = {}
    profile_text = (ROOT / "spec/profiles.md").read_text(encoding="utf-8")
    documented_rules = set(re.findall(r"\*\*([REIBPTLK][0-9]{2}) —", profile_text))
    if set(registry) != {"profiles"}:
        fail("profiles/registry.json has unknown top-level members")
    for profile in registry["profiles"]:
        key = (profile["id"], profile["version"])
        if set(profile) != {"id", "version", "status", "rules"}:
            fail(f"invalid profile registration members: {key}")
        # A stable version is frozen by the first release tag that contains it; a candidate
        # version is shipped for evaluation and may still change (spec/profiles.md).
        if profile["status"] not in PROFILE_STATUSES:
            fail(f"invalid profile status for {key}: {profile['status']!r}")
        if key in declared or not profile["rules"] or len(set(profile["rules"])) != len(profile["rules"]):
            fail(f"invalid or duplicate profile registration: {key}")
        declared[key] = set(profile["rules"])
    if set().union(*declared.values()) != documented_rules:
        fail("profile registry rules differ from spec/profiles.md")
    evidence_identity = schemas["evidence"]["$defs"]["identity"]["properties"]
    evidence_profile = evidence_identity["profile"]["properties"]
    evidence_key = (evidence_profile["id"]["const"], evidence_profile["version"]["const"])
    evidence_check = evidence_identity["check"]["properties"]
    documented_checks = set(re.findall(r"\*\*R[0-9]{2} — ([a-z0-9-]+)/([0-9]+)\.", profile_text))
    schema_checks = {(check, str(evidence_check["version"]["const"]))
                     for check in evidence_check["id"]["enum"]}
    if evidence_key not in declared or schema_checks != documented_checks:
        fail("evidence profile/check identities differ from the registry or specification")
    claim_schema = properties["profiles"]["items"]
    schema_claims = {
        (identifier, claim_schema["properties"]["version"]["const"])
        for identifier in claim_schema["properties"]["id"]["enum"]
    }
    if schema_claims != declared.keys():
        fail("manifest profile claims differ from the profile registry")
    coverage = {key: set() for key in declared}
    profile_cases = sorted((ROOT / "conformance/profiles").glob("*.json"))
    contract_cases = sorted((ROOT / "conformance/contracts").glob("*.json"))
    for path in profile_cases + contract_cases:
        case = load_json(path)
        schema_name = "profile-case" if path.parent.name == "profiles" else "contract-case"
        problems = validate(case, schemas[schema_name])
        if problems:
            fail(f"{path.relative_to(ROOT)}: {'; '.join(problems)}")
        if case["id"] in seen:
            fail(f"duplicate case ID: {case['id']}")
        seen.add(case["id"])
        if schema_name == "profile-case":
            key = (case["profile"]["id"], case["profile"]["version"])
            if key not in declared or not set(case["rules"]) <= declared[key]:
                fail(f"{case['id']} references unknown profile rules")
            coverage[key].update(case["rules"])
            inputs = case["inputs"]
            problems = interaction_problems(case)
            if problems:
                fail(f"{case['id']}: {'; '.join(problems)}")
            if inputs["operation"] == "rendered-check":
                for field in ("captureIdentity", "baselineIdentity"):
                    if field in inputs and inputs[field].get("check") != {
                        "id": inputs.get("check"), "version": key[1]
                    }:
                        fail(f"{case['id']} {field}: identity check differs from the rendered operation")
        else:
            problems = validate(case["document"], schemas[case["schema"]])
            if case["schema"] == "theme" and not problems:
                problems = theme_problems(case["document"])
            if case["schema"] == "consumer-manifest" and not problems:
                # Not expressible in the schema: an extension must not shadow a pinned entry.
                entries = [extension["entry"]
                           for extension in case["document"].get("local_extensions", [])]
                problems = extension_problems(entries, defined_entries)
                if len(entries) != len(set(entries)):
                    problems.append("a local extension entry is declared twice")
                problems += [f"local extension proposal {extension['proposal']} is not a decision "
                             "of this commit"
                             for extension in case["document"].get("local_extensions", [])
                             if extension["proposal"].startswith("MEDUI-DEC-")
                             and extension["proposal"] not in decision_ids]
            if (not problems) != case["valid"]:
                detail = "; ".join(problems) if problems else "document was accepted"
                fail(f"{case['id']} schema outcome differs: {detail}")
    text_cases = sorted((ROOT / "conformance/text").glob("*.json"))
    if not text_cases:
        fail("no line-break vectors found")
    for path in text_cases:
        case = load_json(path)
        problems = validate(case, schemas["text-case"])
        if problems:
            fail(f"{path.relative_to(ROOT)}: {'; '.join(problems)}")
        scalars = [entry["scalar"] for entry in case["inputs"].get("advances", [])]
        if any(len(scalar) != 1 for scalar in scalars) or len(scalars) != len(set(scalars)):
            fail(f"{case['id']} advances must name distinct single scalars")
        if case["id"] in seen:
            fail(f"duplicate case ID: {case['id']}")
        seen.add(case["id"])
    for key, rules in declared.items():
        if rules - coverage[key]:
            fail(f"{key} has uncovered rules: {sorted(rules - coverage[key])}")
    if not contract_cases:
        fail("no contract schema cases found")

    print(f"MedUI validation: OK ({len(cases)} compiler cases, {len(profile_cases)} profile cases, "
          f"{len(contract_cases)} schema cases, {len(text_cases)} line-break vectors, "
          f"{len(known_codes)} diagnostics)")


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        fail(str(error))
