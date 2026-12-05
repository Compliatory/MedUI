"""Dependency-free checker for the JSON Schema subset used by repository contracts.

This validates documents, not consumer implementations. Unsupported schema keywords fail
closed so a new constraint cannot silently disappear from repository validation.
"""

import re


KEYWORDS = {
    "$schema", "$id", "$defs", "$ref", "title", "description", "type", "properties",
    "additionalProperties", "required", "items", "minItems", "maxItems", "uniqueItems", "contains",
    "minLength", "pattern", "minimum", "maximum", "enum", "const", "anyOf",
}


def resolve_reference(root, ref):
    if not isinstance(ref, str) or not ref.startswith("#/"):
        raise ValueError(f"only local schema references are supported: {ref}")
    target = root
    try:
        for part in ref[2:].split("/"):
            key = part.replace("~1", "/").replace("~0", "~")
            target = target[int(key)] if isinstance(target, list) else target[key]
    except (KeyError, IndexError, TypeError, ValueError) as error:
        raise ValueError(f"unresolved schema reference: {ref}") from error
    if not isinstance(target, dict):
        raise ValueError(f"schema reference does not target a schema object: {ref}")
    return target


def check_schema(schema, root=None):
    root = schema if root is None else root
    if not isinstance(schema, dict):
        raise ValueError("schemas must be objects")
    unknown = set(schema) - KEYWORDS
    if unknown:
        raise ValueError(f"unsupported schema keywords: {sorted(unknown)}")
    if "$ref" in schema:
        resolve_reference(root, schema["$ref"])
    for key in ("properties", "$defs"):
        for child in schema.get(key, {}).values():
            check_schema(child, root)
    for key in ("items", "contains"):
        if key in schema:
            check_schema(schema[key], root)
    if isinstance(schema.get("additionalProperties"), dict):
        check_schema(schema["additionalProperties"], root)
    for child in schema.get("anyOf", []):
        check_schema(child, root)


def ecma_pattern(pattern):
    """Rewrite each top-level unescaped `$` as `\\Z`, leaving escapes and classes intact."""
    result, index, in_class = [], 0, False
    while index < len(pattern):
        char = pattern[index]
        if char == "\\":
            result.append(pattern[index:index + 2])
            index += 2
            continue
        if char == "[" and not in_class:
            in_class = True
        elif char == "]" and in_class:
            in_class = False
        result.append("\\Z" if char == "$" and not in_class else char)
        index += 1
    return "".join(result)


def equal(left, right):
    # JSON booleans are not numbers; Python's True == 1 is not schema equality.
    if isinstance(left, bool) != isinstance(right, bool):
        return False
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(equal(left[k], right[k]) for k in left)
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(equal(a, b) for a, b in zip(left, right))
    return left == right


def errors(value, schema, root=None, path="$"):
    root = schema if root is None else root
    result = []
    if "$ref" in schema:
        target = resolve_reference(root, schema["$ref"])
        result.extend(errors(value, target, root, path))
    if "anyOf" in schema and not any(
        not errors(value, child, root, path) for child in schema["anyOf"]
    ):
        result.append(f"{path}: no anyOf alternative matches")
    kind = schema.get("type")
    types = {
        "object": isinstance(value, dict), "array": isinstance(value, list),
        "string": isinstance(value, str), "boolean": isinstance(value, bool),
        "null": value is None,
        "integer": (isinstance(value, (int, float)) and not isinstance(value, bool)
                    and value == int(value)),
        "number": isinstance(value, (int, float)) and not isinstance(value, bool),
    }
    if kind is not None and kind not in types:
        raise ValueError(f"unsupported schema type: {kind}")
    if kind is not None and not types[kind]:
        return result + [f"{path}: expected {kind}"]
    if "const" in schema and not equal(value, schema["const"]):
        result.append(f"{path}: incorrect constant")
    if "enum" in schema and not any(equal(value, item) for item in schema["enum"]):
        result.append(f"{path}: outside enum")
    if isinstance(value, dict):
        properties = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in value:
                result.append(f"{path}: missing {key}")
        additional = schema.get("additionalProperties")
        for key in sorted(value.keys() - properties.keys()):
            if additional is False:
                result.append(f"{path}: unknown {key}")
            elif isinstance(additional, dict):
                result.extend(errors(value[key], additional, root, f"{path}.{key}"))
        for key in value.keys() & properties.keys():
            result.extend(errors(value[key], properties[key], root, f"{path}.{key}"))
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            result.append(f"{path}: too few items")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            result.append(f"{path}: too many items")
        if schema.get("uniqueItems") and any(
            equal(item, earlier) for index, item in enumerate(value) for earlier in value[:index]
        ):
            result.append(f"{path}: duplicate item")
        if "contains" in schema and all(errors(item, schema["contains"], root, path)
                                        for item in value):
            result.append(f"{path}: no item matches contains")
        if "items" in schema:
            for index, item in enumerate(value):
                result.extend(errors(item, schema["items"], root, f"{path}[{index}]"))
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            result.append(f"{path}: string too short")
        # JSON Schema patterns match anywhere; schemas use anchors when the whole string matters.
        # ECMA-262 `$` matches only at the end of input, never before a final newline as Python's
        # does, so an unescaped `$` is read as `\Z`.
        if "pattern" in schema and not re.search(ecma_pattern(schema["pattern"]), value):
            result.append(f"{path}: pattern mismatch")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            result.append(f"{path}: below minimum")
        if "maximum" in schema and value > schema["maximum"]:
            result.append(f"{path}: above maximum")
    return result


def validate(value, schema):
    check_schema(schema)
    return errors(value, schema)
