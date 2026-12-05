# MEDUI-DEC-016: Product token values and a minimum contrast profile

Status: Accepted

Accepted on 2026-12-05 by Ambroise Leclerc, maintainer, by explicit instruction. Raised by [MedUI
#46](https://github.com/Compliatory/MedUI/issues/46) from an interoperability audit of MduX and
TrustSC; it takes up the contrast question MEDUI-DEC-013 left open. Delivered in the 0.4.0
candidate. No domain, human-factors or clinical review of the figure is recorded here.

## Problem

The same token names give visibly different screens, and button labels and titles were observed
at 1.27:1 to 2.31:1 while verification passed. The contract named tokens and fixed neither values
nor any minimum.

## Decision

1. The contract fixes no default token values. They are product data (MEDUI-DEC-013), and
   implementations need not share their built-in palettes.
2. An optional candidate profile, `MEDUI-PROFILE-LEGIBILITY/1`, requires a contrast ratio of at
   least 4.5:1 between each text and the ground composited under it, in every shipped theme.
3. A button presentation meets the same minimum for its label against its face in every state it
   draws. Face shape, placement and colours stay implementation or product choices.

The ratio is the relative-luminance ratio widely used for web content; 4.5:1 is its common figure
for normal-size text, applied here to all text so that no font-size model is needed. This is not
a claim of conformance to any accessibility or usability standard.

## Consequences

A claim can fail on current palettes of both implementations. Because the profile is candidate and
optional, the figure and the pairs may still change before it is declared stable; that should
follow domain review. A passing ratio does not establish that a display is readable in its
environment of use, and does not replace the manufacturer's usability engineering.
