# MEDUI-DEC-017: Keyboard operation of buttons

Status: Accepted

Accepted on 2026-12-05 by Ambroise Leclerc, maintainer, by explicit instruction. Raised by [MedUI
#47](https://github.com/Compliatory/MedUI/issues/47). Delivered in the 0.4.0 candidate. TrustSC
implements these rules; MduX had no keyboard activation at the audited pin, and the maintainer
accepted these rules for it on 2026-12-05 (MduX #429). No usability or risk review is recorded
here.

## Problem

Some target devices have a keyboard and no pointer. `MEDUI-PROFILE-INTERACTION` activates only by
primary press, so implementations would add their own rules and could diverge on a critical
control.

## Decision

1. Keyboard operation is its own optional candidate profile, `MEDUI-PROFILE-KEYBOARD/1`, claimed
   together with INTERACTION. INTERACTION itself is unchanged.
2. Focus traversal visits reachable eligible buttons and text inputs in compiled node order, from
   no initial focus.
3. `Enter` arms on the way down and activates on the way up, once per press; `Space` and modified
   `Enter` do nothing. Cancellation matches the pointer's.
4. `Enter` on a text input commits it.

## Consequences

A separate profile lets a device without a keyboard, or an implementation that has not adopted
these rules, keep its INTERACTION claim. The rules should be confirmed by both implementations and
by usability and risk review before the profile is declared stable. The mechanism prevents some
unintended repeats; it does not establish the adequacy of a manufacturer's risk controls.
