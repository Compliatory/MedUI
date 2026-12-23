# Conformance cases

Portable cases grouped by the compiler phase they exercise. Each case is a directory holding a
`case.json` (see `schemas/case.schema.json`) and one `.medui` fixture. `tools/validate.py` checks
their structure; an implementation runs them and compares observable behaviour.

A rejection case pins a full position — `line` and `column`, 1-based, columns in UTF-8 bytes. The
pinned position points at **the token that carries the violation**, and every consumer reproduces
it as far as its declared `positions` precision goes (`spec/diagnostics.md`).

## Compiled observables

An accepted case may pin `expected.compiled` (MEDUI-DEC-009): the resolved `surface`, the
compiled `nodes` and the selected `goldens`. `surface` and `nodes` appear in `layout` and `safety`
cases and are asserted for every consumer claiming `layout`; `goldens` appears in `safety` cases
and is asserted for every consumer claiming `safety`. Nodes are listed in an order a conforming consumer may
produce; only the relative order of overlapping nodes is compared. A case with no `compiled` member
asserts acceptance only. The validator checks that pinned observables are internally
consistent — known kinds, unique ids, rectangles inside the pinned surface, goldens naming listed
nodes with canonical checks — not that any consumer produces them.

## Line-break vectors

`text/*.json` (`schemas/text-case.schema.json`) applies the build-time break rule of
MEDUI-DEC-012 to one string at one line width, with per-scalar advances defaulting to 1. The
expected result is the list of lines, or `word-too-wide`. Every consumer claiming `layout` runs
every vector. `tools/test_text_breaks.py` checks the corpus against the rule's wording; it is a
consistency check of the vectors, not an implementation to share.

Layout cases may supply `lineMetrics` and `textMeasurements` as logical inputs: a consumer uses
them instead of measuring with its own fonts, so `MEDUI-E050` is reproducible without a shared
font model. Measurements must cover every packaged key in every locale. They describe keyed text
only; clock, template and dynamic-text budgets have no font-independent case yet.

## Registered-code coverage

Every registered `MEDUI-E###` should have at least one case once it is mechanically expressible.
Codes still without one, and why:

| Code | Meaning | Blocked on |
|---|---|---|
| `MEDUI-E000`–`MEDUI-E003` | recipe / source I/O failures | a fixture convention for a broken or missing recipe file alongside the `.medui` source |
| `MEDUI-E016` | forbidden construct | a grammar-level statement of what a "forbidden construct" is versus an unexpected token (`MEDUI-E010`) |
| `MEDUI-E053` | dynamic text escapes its charset | a case input for the scalars a character set and a template hold; `charsets` names identifiers only |

Adding any of these is a contract change (a case defines an outcome), not a drop-in fixture.

## Optional profile and schema cases

`profiles/*.json` uses `schemas/profile-case.schema.json` and defines public observation vectors
for the optional profiles in [the profile contract](../spec/profiles.md).
Each rule in `profiles/registry.json` must have at least one vector; the validator rejects missing
coverage, unknown claims/rules and duplicate case IDs. Inputs use the operation and defaults
specified in that contract. Expected members are assertions; unlisted output members are not
compared. A claiming consumer must execute every vector for that profile, including rejection
vectors. This repository provides no runtime, renderer or native artifact oracle.

INTERACTION and KEYBOARD vectors start from a state an implementation can be in (MEDUI-DEC-019).
The validator checks that a vector whose caret or selection lies outside its text expects exactly
`valid:false`, that an initial arm or focus names an eligible control, that a vector supplying
`focusOrder` reaches the same focus under I06 and K01, and that no KEYBOARD vector supplies it.

`contracts/*.json` supplies valid and invalid parsed manifest, evidence, presentation, binding and
theme documents. The repository
validator executes these schema expectations using the dependency-free schema subset checker.
For a theme, `valid` also covers the MEDUI-DEC-013 rules a schema cannot state: the index of the
name, the stroke ceiling and distinct status colours. For a consumer manifest, `valid` also covers the MEDUI-DEC-010 rules a schema cannot state: a
`local_extensions` entry must not be defined by the pinned dictionary, nor declared twice.
Schema acceptance and profile execution are distinct: a well-formed evidence report can still
fail its completeness or identity obligations.

`contracts/presentation-valid.json` contains the canonical synthetic presentation declaration as
a portable positive schema case. Presentation vectors embed their complete declarations to remain
self-contained; no separate fixture under `profiles/` or special validator path is needed.
P01/P02 vectors belong to PRESENTATION; P03 vectors belong to the separately claimed PIXELS profile.
