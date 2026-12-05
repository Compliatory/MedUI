# Versioning and compatibility

MedUI uses Semantic Versioning. Before 1.0, a minor release may change accepted syntax, semantics,
or conformance outcomes; a patch release may clarify prose or add cases that do not change an
already-defined outcome. Tags are immutable. Consumers pin the exact 40-character commit SHA.

A contract change is accepted only after every implementation claiming the affected capability
passes the candidate commit. Compiler capabilities are `syntax`, `semantics`, `layout`, and `safety`. Optional profile
claims are independently versioned and tested as specified in [profiles](../spec/profiles.md).

## Current line: 0.4.0 (candidate)

`VERSION` is `0.4.0` and every schema carries the `0.4` identity. This line changes what a
`layout` or `safety` claim must match: accepted cases may pin compiled observables
(MEDUI-DEC-009). The [release notes](releases/0.4.0.md) list its changes as they land. Use
`0.4.0-candidate` for an informational pin label and `v0.4.0-rc.N` for candidate tags; `v0.4.0`
requires proof from every consumer claiming an affected capability or profile, at the exact
candidate commit. `v0.3.0` is released from the 0.3.0 line below, never from a 0.4.0 commit.

## Previous line: 0.3.0

`VERSION` is `0.3.0`. This line extends the accepted manifest shape with optional `profiles`
and adds observation contracts, evidence schemas and synthetic cases for MEDUI-DEC-007/008.
Existing compiler outcomes are unchanged from 0.2.0. A consumer pinning a release candidate uses
the label of its tag (`0.3.0-rc.2`) and `0.3.0` once `v0.3.0` names that commit; `v0.3.0-rc.N`
are candidate tags and `v0.3.0` requires consumer proof. A repository
validator result is not such proof.

`v0.3.0-rc.1` (`9a57f64`) was proven by both consumers for the compiler capabilities they claim,
and by MduX for `MEDUI-PROFILE-RENDERED/1` and `MEDUI-PROFILE-EVIDENCE/1`. Since then the shared
check-identity rule and two R02 vectors were added (MedUI #37), and the registry gained a
per-profile `status`. No compiler outcome changed, but a profile claim must be proven at the
exact commit it is released at, so the release is cut as `v0.3.0-rc.2` and `v0.3.0` is held for
proof at that commit (MedUI #36, option 3):

1. tag `v0.3.0-rc.2` at the commit that contains this section and the release notes;
2. every consumer claiming an affected capability or profile records its proof on MedUI #36 —
   implementation SHA, contract SHA, claimed capabilities, positions and profiles, case and vector
   counts executed, and a CI run link;
3. tag `v0.3.0` at that same commit. Tags are immutable, so nothing changes between the proven
   commit and the release tag; consumers then label their pin `0.3.0`.

Proof is recorded outside the tagged commit, on MedUI #36 and in the GitHub release, so that
step 3 can tag the commit that was proven. A capability or profile claimed by one consumer only is
proven by that consumer alone; the [release notes](releases/0.3.0.md) name which have one consumer. Anything that would change an
outcome before step 3 cuts `rc.3` instead.

## Previous line: 0.2.0 (candidate)

The 0.2.0 line changes conformance outcomes relative to `0.1.0`: it adds
`MEDUI-E035` and `MEDUI-E054`, repoints `conformance/layout/position-requires-fixed/` from
`MEDUI-E051` to `MEDUI-E054`, and states that `@safety_critical` promotes `requirement`. Under the
rule above it is a **candidate** until TrustSC and MduX each pass a pinned 0.2.0 commit at the
precision they declare. Release candidates are tagged `v0.2.0-rc.N`; `v0.2.0` is tagged only once
both implementations have passed. Consumers taking a pin from this line before then use a
`version = "0.2.0-candidate"` label, exactly as they did for `0.1.0-candidate`.

## Schema identity

Every file in `schemas/` carries an `$id` ending `/schemas/<MAJOR.MINOR>/<name>.schema.json`. The
`$id` is an identity, not a fetch target: it names the contract revision a schema belongs to, so
two consumers that resolve "the case schema" through a pinned commit are resolving the same
document. The `<MAJOR.MINOR>` segment tracks the `VERSION` file's major and minor. A schema change
that alters what validates is at least a minor release and moves the segment with it; a patch
release leaves every `$id` untouched. Consumers still pin the commit SHA, which is what makes any
`$id` reproducible.

## The consumer manifest

A consumer records what it pins and what it claims in a `medui-conformance.toml` at its repository
root:

```toml
# The MedUI contract repository being pinned - always this one, never the consumer's own.
repository = "https://github.com/Compliatory/MedUI"
version = "0.1.0-candidate"
commit = "<40-character SHA>"
capabilities = ["syntax"]
positions = "full"          # or "line-only", or "none"
```

| Key | Required | Value |
|---|---|---|
| `repository` | yes | the MedUI contract repository this manifest pins. It identifies the contract, not the consumer, and is always this repository. |
| `commit` | yes | the exact 40-character lowercase hexadecimal commit SHA pinned in that repository. |
| `capabilities` | yes | a non-empty array drawn from `syntax`, `semantics`, `layout`, `safety`. |
| `positions` | yes | exactly one of `full`, `line-only`, `none`. |
| `profiles` | no | a non-empty, duplicate-free array of `{id, version}` claims from `profiles/registry.json`; omission claims no profiles. |
| `local_extensions` | no | a non-empty array of `{entry, proposal}`, no `entry` repeated, declaring dictionary entries accepted beyond the pin (MEDUI-DEC-010); omission declares none. |
| `version` | no | a human-readable label for the pinned revision. |

`commit` alone identifies the contract. `version` is informational: it records which release a pin
was taken from and is never consulted, so a `version` that does not match the `VERSION` file at the
pinned commit is not an error — a pre-release label such as `0.1.0-candidate` against a `VERSION`
of `0.1.0` is the ordinary case.

An unknown key is an error rather than something to ignore, so a misspelled `capabilties` fails
instead of silently claiming nothing; TOML already forbids a repeated key in one table. An empty
`capabilities` array is an error too, because a harness reading it would assert nothing while still
reporting success.

`schemas/consumer-manifest.schema.json` states these constraints in machine-readable form. It
describes the manifest's *parsed* structure — the file on disk is TOML — so a harness can validate
against it after parsing rather than reimplementing the rules.

## The dictionary and local extensions

The dictionary is the construct and closed-named-value tables of `spec/component-model.md` and the
diagnostic registry of `spec/diagnostics.md`; any change to them is at least a minor release
(MEDUI-DEC-010). A consumer accepts exactly the dictionary of its pinned commit. A name only a
later release defines is unknown to it and refused with `MEDUI-E011`, `MEDUI-E013` or `MEDUI-E034`
by kind, unless the consumer declares it:

```toml
local_extensions = [
  { entry = "Gauge", proposal = "https://github.com/Compliatory/MedUI/issues/99" },
  { entry = "Column.max_width", proposal = "https://github.com/Compliatory/MedUI/issues/99" },
  { entry = "MDUX-X001", proposal = "MEDUI-DEC-010" },
]
```

An entry is `Component`, `Component.field`, `Component.field=Member`, or a local diagnostic code
in a consumer-owned namespace; each segment is a language identifier and no entry begins with
`MEDUI-`. An entry the pinned commit defines or refuses
by name (`Button.on_press`, `CriticalButton.source`, `Row.requirement`, MEDUI-DEC-015), the
reserved compiled kind `Panel`, a grammar name such as `Screen` or `Vertical`, a field of either,
or a member added to a field that is not a closed set, is an error, so the re-pin that defines
an extension removes its row. Declared extensions are no part of any capability or profile claim: a harness runs every
pinned case unchanged and reports the declared set beside the result. Identifiers beginning with
`Zz` or `zz` are reserved for unknown-name cases: no release defines them and no manifest may
declare them, so a declaration never conflicts with a pinned rejection.

`positions` declares the diagnostic position precision defined by `spec/diagnostics.md`. A phase
claimed at reduced precision is still claimed, and counts for the rule above: a candidate commit
must pass every implementation claiming the affected capability, each at the precision it
declares. Precision is a property of the implementation, not of the phase, so it is declared once
rather than per capability.

Moving TrustSC or MduX into the Compliatory organization is deferred until the 1.0 milestone and
appropriate open-source GitHub Copilot benefits are available. Repository ownership is not part of
the language contract.
