# MEDUI-DEC-011: Layout containers — Column, Grid, Overlay, nesting and alignment

Status: Accepted

Accepted on 2026-12-05 by Ambroise Leclerc, maintainer, by explicit instruction. Raised by
[MedUI #32](https://github.com/Compliatory/MedUI/issues/32) from MduX's labelled local extension
and TrustSC's ADR-029, which follows MduX's solver as its reference. Delivered in the 0.4.0
candidate; it amends the "`Row` is the only nested authoring container" sentence of
MEDUI-DEC-002.

## Problem

A screen is one vertical list with one level of `Row`. Columns of controls, tiled readings and
anything drawn over something else need `position:` on every node, and both consumers have built
the same containers outside the contract. Their arithmetic agrees, but the contract cannot say so,
and the safety consequences of overlap were left to one consumer.

## Decision

1. **Components.** `Column`, `Grid` and `Overlay` join `Row` with the fields in
   `spec/component-model.md`. `align` (`Start`, `Center`, `End`), `distribute` (`Start`, `Center`,
   `End`, `SpaceBetween`) and `valign` (`Top`, `Center`, `Bottom`) are closed sets whose first
   member is the default; `columns` is a positive integer (`MEDUI-E033` otherwise).
2. **Nesting.** At most four containers enclose one another, `Row` included; the depth is a
   contract constant, not an implementation limit. A fifth is `MEDUI-E010`; a `Row` under a `Row`
   at any distance stays `MEDUI-E015`. A container has no `position`; its positioned children use
   surface coordinates and stay inside it.
3. **Arithmetic** is integer and truncating with the remainder unused, exactly as listed in the
   component model. Under a `Vertical` screen, wrapping the children in one full-size `Column`
   with the screen's spacing gives the same rectangles; no root container is implied.
4. **Overlap and order.** Only nodes in different children of one `Overlay` may overlap, the later
   child painted over and hit first. A background is otherwise under everything it overlaps. Any
   other overlap is `MEDUI-E051`. This refines MEDUI-DEC-009's order rule for overlays.
5. **Safety.** An annotated `Column`, `Grid` or `Overlay` selects its `<id>-background` with
   `Bounds` only; without a background it is `MEDUI-E012`, and `ColorHash` on it is the new
   `MEDUI-E073` (CV check not applicable). No later node may cover a node that has a golden
   reference or a `CriticalButton`, annotated or not: the new `MEDUI-E072`. An annotated
   container's own descendants are exempt over its background.

## Answers to the review questions of #32

1. `MEDUI-E010` (depth) and `MEDUI-E051` (overlap) are kept: a case pins the token, which makes the
   reuse precise. The cover of a verified node is a different hazard from overflow and gets its
   own code, `MEDUI-E072`.
2. Yes: a node with a golden reference, and every `CriticalButton`, is refused when a later node
   covers it, because a press would resolve to the cover and the rendered evidence would measure
   the cover's pixels. This adopts TrustSC's `TRUSTSC-X008` rule into the contract.
3. `Grid` has no `valign`; children sit at the top of their cell.
4. The depth limit of four is a contract constant.
5. A screen's `layout:` is not a root `Column`, but is equivalent to one for rectangles.

## Consequences

`Column`, `Grid` and `Overlay` stop being local extensions at a pin that contains this record;
the re-pin removes them from `local_extensions` (MEDUI-DEC-010). Implementations that list every
background first, or accept a cover of a verified node, change outcomes. The container's
`requirement` is traceable in the source; compiled observables do not carry it.

These mechanisms constrain what a screen can express; they do not by themselves establish
certification or the adequacy of a manufacturer's risk controls.
