# MEDUI-DEC-018: Implementation-local formats and character set resolution

Status: Accepted

Accepted on 2026-12-05 by Ambroise Leclerc, maintainer, by explicit instruction. Raised by [MedUI
#48](https://github.com/Compliatory/MedUI/issues/48) from an interoperability audit of MduX and
TrustSC. Delivered in the 0.4.0 candidate. Follows the position of MedUI #31 and #35.

## Problem

Neither implementation reads the other's recipes, source assets, packages, reports or scenarios,
and the contract did not say whether it should. Because no case could say which character sets a
product has, an unresolved `charset` had no code.

## Decision

1. The contract covers the language, diagnostics, observables pinned by cases and the logical views
   of `schemas/`. Bake recipes of every kind, source image formats, baked asset and compiled screen
   packages, bake reports and interaction scenario files are implementation-local. No schema is
   published for them.
2. A product declares character sets and numeric templates in its implementation's own form. The
   contract observes their identifiers: `charsets` and `templates` case inputs.
3. An unresolved `charset` identifier is `MEDUI-E035` at the value, with the kind named; its
   existing meaning, unknown resource identifier, already covers it.

## Consequences

A product moving between implementations rewrites its build inputs. Under the project alignment
rule TrustSC may still choose to read MduX's formats; that is not a contract claim. What a
character set or template contains is not yet observable, so `MEDUI-E053` keeps no portable case.
An implementation that offers only built-in character sets or templates still conforms for the
identifiers it declares. Passing these cases is engineering evidence, not certification.
