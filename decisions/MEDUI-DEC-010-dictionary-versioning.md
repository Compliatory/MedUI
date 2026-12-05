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
   The existing unknown-name cases pin exactly this refusal, using reserved names (item 4).
3. **`local_extensions`** is an optional, non-empty manifest array of `{entry, proposal}` in which
   no `entry` appears twice:
   - `entry` is `Component`, `Component.field`, `Component.field=Member`, or an
     implementation-local diagnostic code in a consumer-owned namespace (`MDUX-X001`,
     `TRUSTSC-X008`). Each segment is a language identifier. No entry of any form begins with
     `MEDUI-`, the contract's own namespace, so a local code can never be read as a `MEDUI-E` code
     and a local name never as a contract identifier.
   - `proposal` is the issue, pull request (`https://github.com/Compliatory/MedUI/issues/N` or
     `/pull/N`) or `MEDUI-DEC-NNN` record in this repository that proposes the entry. A decision
     must exist at the pinned commit; an issue or pull request is checked for shape only, because
     resolving it needs the network, and it is not required to be open: a rejected proposal stays
     a valid reference for an entry a consumer has not yet removed.
   - An entry the pinned commit defines, including the reserved `Panel`, is an error. So is a
     grammar name (`Screen`, its `layout` and `surface`, the layout kinds `Vertical` and
     `Horizontal` and their entries) or any field of `Panel` or of a grammar name: these are not
     dictionary entries and cannot be extended.
   - `Component.field=Member` adds a member only to a field the pin defines as a closed set, or to
     a field (or component) the same manifest declares.
4. **Reserved unknown names.** Identifiers beginning with `Zz` or `zz` are never defined by any
   release and never declared as extensions. Every case expecting an unknown-name code
   (`MEDUI-E011`, `MEDUI-E013`, `MEDUI-E034`) names a reserved identifier, or the reserved compiled
   kind `Panel`; the repository validator enforces this. Neither a later release nor a consumer's
   declaration can therefore turn a correct rejection into a failure, and the existing cases were
   repointed (`ZzMystery`, `zz_colour`, `ZzHHMM`, `ZzStop`) without changing an outcome.
5. **No claim.** A declared extension is implementation-local and no part of any capability or
   profile claim. A harness runs every pinned case unchanged and reports the declared set beside
   its result; a screen that uses an extension is outside the guarantee that two consumers at one
   pin agree.
6. **Promotion.** The re-pin to a commit that defines an extension removes its manifest row in
   the same change; leaving it is the error of item 3.
7. **Dictionary comparison** is recommended, not required: a consumer claiming `semantics` should
   show that its accepted dictionary equals the pinned tables once declared extensions are
   removed. Cases can show that named unknowns are refused, not that a consumer accepts nothing
   it has not declared; only this comparison shows that. It becomes a rule only with a
   machine-readable dictionary.

## Consequences

`schemas/consumer-manifest.schema.json` gains `local_extensions`. The repository validator checks
the "defined by the pin" and repeated-entry rules on contract cases, because a schema does not know
the dictionary; a contract case's manifest is read as pinned to the commit that contains it. A
consumer harness checks the same rules against its own pinned commit. Array of tables in TOML is written as
inline tables, `local_extensions = [{ entry = "Column", proposal = "…/issues/32" }]`, as `profiles`
already is.

These mechanisms constrain what a manifest can declare; they establish neither certification nor
the adequacy of a manufacturer's risk controls.
