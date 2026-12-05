# MEDUI-DEC-015: Value domains and shared codes for refused sources

Status: Accepted

Accepted on 2026-12-05 by Ambroise Leclerc, maintainer, by explicit instruction. Raised by [MedUI
#45](https://github.com/Compliatory/MedUI/issues/45) from an interoperability audit of MduX and
TrustSC. Delivered in the 0.4.0 candidate.

## Problem

Both implementations refused, or meant to refuse, the same sources with different codes, with
local codes, or with an internal error, and the contract assigned no code or bound.

## Decision

1. `MEDUI-E036` (semantics): `colors` does not list one colour per state. `MEDUI-E055` (layout):
   an `Image` does not resolve to the intrinsic size of its image. Cases supply sizes through
   `imageSizes`.
2. Every source integer is at most 65535. Sizes, surface dimensions, `columns` and `max_length`
   are at least 1. A value outside its range is `MEDUI-E033` at the value, never a layout code.
3. One violation produces one finding. A refused value does not make its field missing; an unknown
   field does not satisfy a required one, so both `MEDUI-E013` and `MEDUI-E012` are reported.
4. The screen `layout` kind is a closed named value: anything but `Vertical` or `Horizontal` is
   `MEDUI-E034`.
5. A `Row` cannot be annotated: `MEDUI-E037` (semantics) at the annotation. A `requirement` written
   on a `Row` is a second violation, `MEDUI-E013`.
6. `Button.on_press`, `CriticalButton.source` and `Row.requirement` are pinned refusals, so no
   manifest may declare them as `local_extensions` (MEDUI-DEC-010).

## Basis

Item 3 follows MduX, the reference where the contract is silent. For item 5, MduX reports
`MEDUI-E070` or `MEDUI-E013` and TrustSC `MEDUI-E016`; none of these published meanings is "this
component cannot be annotated", so a code is allocated rather than one being widened. Item 2 follows the stated
domains (sizes are positive, a wrong domain is `MEDUI-E033`) and takes the 16-bit bound TrustSC
already applies; MduX had none for `max_length`. For item 4, MduX reports `MEDUI-E016` with one
message for every kind but `Vertical`, `Horizontal` included, which the contract allows; that does
not identify an unknown kind, so the closed-set code of MEDUI-DEC-006 is used.

## Consequences

Three diagnostic identities are allocated and never reused. Both implementations need changes.
`MEDUI-E016` keeps its meaning. Passing these cases is engineering evidence, not certification.
