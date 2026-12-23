# MEDUI-DEC-019: Interaction vectors start from a reachable state

Status: Accepted

Accepted on 2026-12-23 by Ambroise Leclerc, maintainer, by explicit instruction. Raised by
[MedUI #59](https://github.com/Compliatory/MedUI/issues/59) and
[MedUI #60](https://github.com/Compliatory/MedUI/issues/60), from MduX running the
`MEDUI-PROFILE-INTERACTION` vectors at `0872dfa` (MduX #437). Delivered in the 0.4.0 candidate.
Neither implementation has run the changed vectors yet.

## Problem

Four INTERACTION vectors began in a state that an implementation refusing invalid state cannot
build. `focus-initial` and `focus-traversal` put two text inputs on one rectangle and expected
the covered one to take focus, which K01 forbids. `focus-press` remembered a caret of 1 for an
empty field. `edit-reject-selection` held the selection `[0,5]` over a two-scalar text and
expected it to be kept. The contract did not say whether holding such state is required.

## Decision

1. A vector's initial state is one an implementation can be in. An editor is never required to
   hold a caret or selection outside its text.
2. A caret satisfies `0 ≤ caret ≤ length` and a selection `0 ≤ start ≤ end ≤ length`, in Unicode
   scalars. A scenario supplying anything else is malformed: `valid:false`, with no event consumed.
   This is where I06 refuses invalid selection boundaries; it is not a rejected event.
3. An initial `armed` names an eligible Button or CriticalButton of the vector, and an initial
   `focused` an eligible control.
4. A vector that supplies `focusOrder` lists every eligible TextInput in `nodes` order. It has
   only `focus-next` events, no overlapping nodes, every eligible control with a pixel inside
   surface and clip, and events that reach the same focus under I06 and K01. Every INTERACTION
   vector therefore applies unchanged to a consumer that also claims KEYBOARD. Whether I06
   traversal may visit a covered TextInput is left undefined in INTERACTION/1; no vector asks.
5. `texts` gives the text an unfocused TextInput holds, beside `carets`.

## Consequences

`focus-initial`, `focus-traversal`, `focus-press` and `edit-reject-selection` change, and three
rejection vectors are added. Both profiles are candidates, so they keep version 1. A consumer that
held an out-of-range selection and rejected the edit must refuse the selection instead. The
validator enforces points 1 to 4 on the corpus.
