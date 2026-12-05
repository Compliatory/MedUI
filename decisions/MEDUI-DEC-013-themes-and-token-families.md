# MEDUI-DEC-013: Theme names, token families and theme refusal rules

Status: Accepted

Accepted on 2026-12-05 by Ambroise Leclerc, maintainer, by explicit instruction. Raised by
[MedUI #31](https://github.com/Compliatory/MedUI/issues/31) from TrustSC ADR-023 (accepted there),
requested by MduX. Delivered in the 0.4.0 candidate. Domain review of palette and typography is not
recorded here, and nothing in this record fixes a token value or a contrast figure.

## Problem

Products need light, dark, high-contrast and night presentations. Each implementation can bake its
own palette, but the contract did not say what a theme is, which token families exist, what may
differ between two themes of one product, or when a theme must be refused. Without that, a theme
could change geometry under an already proven layout, or fall back silently to another palette.

## Decision

1. A theme is a baked package selected from the closed set `Default` (0), `Light` (1), `Dark` (2),
   `HighContrast` (3), `Night` (4). Indices belong to names; a product ships a subset including
   `Default`. Identity is the name with the SHA-256 of the canonical package bytes.
2. Screens never name a theme. A theme lists the digests of the compiled screens it was verified
   against.
3. Colour, radius and stroke may vary between themes; typography and spacing may not. Radius and
   stroke are drawn inside node bounds, reserved by a product-wide stroke ceiling that every theme
   must respect.
4. The vocabulary of `spec/themes.md` is contractual: ten colour tokens (the eight existing ones,
   `Background` and `Text`), three typography roles, six spacing, four radius and four stroke
   steps. A product may declare further colour tokens, as the existing `themeTokens` inputs
   already allow; every theme then defines exactly the ten and the product's own, with no
   fallback.
5. The refusal rules of `spec/themes.md` fail closed. `Nominal`, `Alert` and `Fault` must be
   pairwise distinct as exact logical channel values. Text contrast is not yet a contract rule (item 3 below).
6. `schemas/theme.schema.json` is the logical view of a package; contract cases pin the rules a
   portable document can show. Loading against a product declaration and run-time selection are
   pinned by the optional candidate profile `MEDUI-PROFILE-THEMES/1` (T01, T02). The screen
   language is unchanged.

## Answers to the review questions of #31

1. Typography stays theme-invariant, including for `Night`: a per-theme weight would need budgets
   proven for every weight. A product needing another weight authors another screen.
2. The five names are enough for now; `Default` remains the name of each product's existing
   palette.
3. Contrast computation, figures and colour-vision checks are left to domain review (MedUI #46).
   Until then only pairwise-distinct status colours are required by the contract; a product's own
   contrast refusal is implementation-local.
4. Whether a theme change is an audit event is device policy, outside the language contract. A
   refused selection must be reported; recording accepted changes is recommended.

## Consequences

Theme packages become comparable between implementations through one logical view, while their
bytes stay local. TrustSC's ADR-023 and this record agree; MduX adopts the same view. Shared
default values and minimum presentation are follow-up work (#46).

These mechanisms constrain presentation data; they establish neither certification nor the
adequacy of a manufacturer's risk controls.
