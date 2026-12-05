# MEDUI-DEC-010: Dictionary versioning and declared local extensions

Status: Accepted

Accepted on 2026-12-05 by Ambroise Leclerc, maintainer, by explicit instruction. Raised by
[MedUI #33](https://github.com/Compliatory/MedUI/issues/33) from MduX's draft record and
TrustSC's labelling of the same extensions. Delivered in the 0.4.0 candidate.

## Problem

Both consumers accept, or are about to accept, dictionary entries that no pinned release defines
(`Column`, `Grid`, `Overlay`: #32). The consumer manifest refuses unknown keys, so such an
extension can only be recorded as a comment no tool reads. Nothing says what a consumer pinned to
an older release does with a name a newer release defines, and a harness cannot tell a declared
extension from drift.

## Decision

1. **The dictionary** is the construct table and the "Closed named values" table of
   `spec/component-model.md`, plus the diagnostic registry of `spec/diagnostics.md`. Adding,
   changing or removing an entry in any of them is at least a minor release. `Panel`, the compiled
   kind of a synthesized background (MEDUI-DEC-009), is reserved.
2. **Pinned dictionary only.** A consumer accepts exactly the dictionary of the commit it pins,
   plus what it declares under `local_extensions`. A name defined only by a later release, and not
   declared, is refused with the code an unknown name of its kind already gets: `MEDUI-E011`
   (component), `MEDUI-E013` (field), `MEDUI-E034` (closed-set member). There is no "newer
   contract" code, no acceptance because a newer release defines it, and no downgrade to a warning.
   `semantics/undeclared-row-align` and `semantics/undeclared-clock-format` pin two such names a
   consumer might accept locally; `semantics/authored-panel` pins the reserved kind.
3. **`local_extensions`** is an optional, non-empty manifest array of `{entry, proposal}` in which
   no `entry` appears twice:
   - `entry` is `Component`, `Component.field`, `Component.field=Member`, or an
     implementation-local diagnostic code in a consumer-owned namespace (`MDUX-X001`,
     `TRUSTSC-X008`). A local code never uses the `MEDUI-` namespace.
   - `proposal` is the issue, pull request (`https://github.com/Compliatory/MedUI/issues/N` or
     `/pull/N`) or `MEDUI-DEC-NNN` record in this repository that proposes the entry. It is not
     required to be open: a rejected proposal stays a valid reference for an entry a consumer has
     not yet removed.
   - An entry the pinned commit defines, including the reserved `Panel`, is an error.
4. **No claim.** A declared extension is implementation-local and no part of any capability or
   profile claim. A harness runs every pinned case unchanged and reports the declared set beside
   its result; a screen that uses an extension is outside the guarantee that two consumers at one
   pin agree. The one exception: a rejection case whose expected diagnostic is the unknown-name
   code for a name the consumer declares (for example `semantics/undeclared-clock-format` when
   `Clock.format=TimeMinutes` is declared) is **not applicable** to that consumer. The harness
   reports it as not applicable, naming the declaration, and counts it neither as passed nor as
   failed. Every other case, including other diagnostics in the same source, still applies, and
   the reserved `Panel` cannot be declared, so `semantics/authored-panel` always applies.
5. **Promotion.** The re-pin to a commit that defines an extension removes its manifest row in
   the same change; leaving it is the error of item 3.
6. **Dictionary comparison** is recommended, not required: a consumer claiming `semantics` should
   show that its accepted dictionary equals the pinned tables once declared extensions are
   removed. It becomes a rule only with a machine-readable dictionary.

## Consequences

`schemas/consumer-manifest.schema.json` gains `local_extensions`. The repository validator checks
the "defined by the pin" rule on contract cases, because a schema does not know the dictionary;
a consumer harness checks it against its pinned commit. Array of tables in TOML is written as
inline tables, `local_extensions = [{ entry = "Column", proposal = "…/issues/32" }]`, as `profiles`
already is.

These mechanisms constrain what a manifest can declare; they establish neither certification nor
the adequacy of a manufacturer's risk controls.
