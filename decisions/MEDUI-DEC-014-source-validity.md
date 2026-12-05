# MEDUI-DEC-014: Multiplicity, header form and empty constructs

Status: Accepted

Accepted on 2026-12-05 by Ambroise Leclerc, maintainer, by explicit instruction. Raised by [MedUI
#44](https://github.com/Compliatory/MedUI/issues/44) from an interoperability audit of MduX and
TrustSC. Delivered in the 0.4.0 candidate.

## Problem

Two implementations of the same pin disagreed on whether a source is valid: repeated fields and
header lines, unknown or missing `layout:` entries, member order, empty screens and rows, empty
quoted strings and annotations naming no check. The contract said nothing a case could pin.

## Decision

1. Nothing is written twice. A repeated field of a component or container, a repeated `layout:` or
   `surface:`, and a repeated layout entry are `MEDUI-E010` at the repeated name. No last or first
   value wins.
2. A screen declares one `layout:`. Its block has exactly `spacing` and `padding`, both required,
   in either order. A missing one is `MEDUI-E012` at the `layout` keyword; any other entry is
   `MEDUI-E013` at its name.
3. Member order is free: `layout:` and `surface:` may be written before, between or after nodes.
   Node order keeps its meaning.
4. A screen with no node and an empty `Row` are valid, like the empty containers of
   MEDUI-DEC-011. An empty `Row` still takes its height and compiles its background.
5. A quoted string field (`requirement`, `template`, `stream_source`, and `source` except on
   `Image`) holds at least one character other than U+0009 to U+000D and U+0020. Otherwise it is
   `MEDUI-E033` at the value: an empty requirement traces nothing. The field counts as present, so
   neither `MEDUI-E012` nor `MEDUI-E070` is also reported.
6. `@safety_critical` with no argument or with `cv_check: []` is valid. It selects the node with a
   golden reference whose only check is `Bounds`, and promotes `requirement` as usual. A claim
   that a node is safety-critical is never weaker than a declared position.

## Basis

Where the contract was silent, MduX is the reference (items 3, 4 and 6). Items 1, 2 and 5 refuse
sources MduX accepts today: the contract already says a screen declares one layout, and silently
choosing among two values or tracing an empty requirement hides an authoring error.

## Consequences

MduX must refuse the sources of items 1, 2 and 5. TrustSC must accept those of items 3 and 4 and
6. These rules constrain sources; they establish neither certification nor the adequacy of a
manufacturer's risk controls.
