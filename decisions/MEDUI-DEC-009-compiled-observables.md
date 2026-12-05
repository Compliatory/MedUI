# MEDUI-DEC-009: Compiled observables for accepted screens

Status: Accepted

Accepted on 2026-12-05 by Ambroise Leclerc, maintainer, by explicit instruction. Raised by
[MedUI #34](https://github.com/Compliatory/MedUI/issues/34). The delivery is part of the 0.4.0
candidate and is proven only when every consumer claiming `layout` or `safety` passes it.

## Problem

MEDUI-DEC-003 and MEDUI-DEC-004 define what a compiled screen means — flat nodes with absolute
rectangles and the selected golden references — but every compiler case asserts only acceptance
and diagnostics. Two consumers can both pass `layout` while placing one node at different
rectangles, and both pass `safety` while selecting different goldens.

## Decision

1. A valid case may carry `expected.compiled` (`schemas/case.schema.json`) with any of three
   optional members; a case pins only what it means to pin:
   - `surface`: the resolved surface `[width, height]`;
   - `nodes`: every compiled node as `{id, kind, rect}`, `rect` being an integer half-open
     `[x, y, width, height]` in authored surface pixels;
   - `goldens`: every node that receives a golden reference, as `{node, checks}`.

   An authored id may end in `-background` (`layout/vertical-fill-flow` pins one); only a `Panel`
   is required to.
2. **Kinds.** A node's `kind` is its component name from `spec/component-model.md`. A container
   is flattened and is never a compiled node. A container's
   synthesized background is a node of kind `Panel` with id `<container id>-background` and the
   container's rectangle. `Panel` names this compiled kind only; it is not authorable.
3. **Node set.** A consumer claiming `layout` produces exactly the listed nodes: the same ids,
   kinds and rectangles, none missing and none extra.
4. **Order.** Node order is paint order, and reverse node order is hit order (MEDUI-DEC-008).
   It is observable only where it changes a frame or a press: between two nodes whose rectangles
   share a pixel. A consumer must reproduce the listed relative order of every such pair; the
   order of nodes that do not overlap is not compared, so a consumer may keep its own order there.
   A background is ordered before every node it overlaps, including a positioned node written
   before its container — except a node in an earlier child of a common `Overlay`, which the
   background follows. Overlap between children of one `Overlay` is ordered by
   [MEDUI-DEC-011](MEDUI-DEC-011-layout-containers.md): the later child is later.
5. **Goldens.** A consumer claiming `safety` produces exactly the listed golden nodes, each with
   its checks de-duplicated and in the canonical order `Bounds`, `ColorHash`, whatever order the
   annotation wrote them in. Goldens are compared as a set keyed by node; their listed order is
   not compared, since node order itself is compared only between overlapping nodes. A positioned
   node's automatic `Bounds` merges with its annotation's checks into one entry (MEDUI-DEC-004).
6. `surface` is both an input — pinned by the source with `surface:` — and an expected value: when
   present, a consumer claiming `layout` must resolve exactly that surface. A case pins
   `compiled.surface` only when its source has `surface:`.
7. **Arithmetic.** The rectangles follow "Vertical screen layout" in `spec/component-model.md`,
   which this record states for the existing vertical flow and `Row`.
8. Kind-specific payload (text key, colour token, template, source) is a `semantics` observable and
   is not pinned by this record.

## Consequences

Compiled observables change what a `layout` or `safety` claim must match, so they start a minor
release: 0.4.0, not 0.3.0. The first accepted cases cover a vertical flow with `Fill` and an unused
remainder, a `Row` with spacing and a background, a positioned node over a later row's background,
and golden selection across several kinds, including a positioned node whose annotation repeats
its automatic `Bounds` and an unannotated positioned node. These observables state meaning, not an encoding:
MEDUI-DEC-003 still leaves artifact layout and bytes to each implementation.
