# Themes and token families

MEDUI-DEC-013 makes the shape of a theme contractual: its names, its token families and their
value forms, what may vary between themes, and when a theme is refused. Token **values** stay
product data, and the encoding and file layout of a baked theme package stay implementation-local.
`schemas/theme.schema.json` describes the logical content a harness compares after reading a
package.

## Names and identity

A theme is a baked package selected at run time from a closed set. Indices belong to names and are
never reassigned or reused:

| Index | Name |
|---|---|
| 0 | `Default` |
| 1 | `Light` |
| 2 | `Dark` |
| 3 | `HighContrast` |
| 4 | `Night` |

A product ships a subset that always includes `Default`; a declaration without it is refused
(`theme-load-no-default`, `theme-select-no-default`). Adding a name is a contract change. A
theme's identity is its name together with the SHA-256 of its canonical package bytes; that
canonical encoding belongs to each implementation.

A `.medui` screen refers to tokens only and never names a theme. A theme package lists the digest
of every compiled screen it was verified against, so the dependency points from theme to screen and
compiling a screen never depends on which themes exist. The screen digest covers the screen id, the
surface extent, then every node and golden reference in order with all their fields; its encoding
is local to each implementation, what it covers is shared.

## Token families

| Family | Name form | Value | Varies between themes |
|---|---|---|---|
| Colour | `Theme.Colors.<Token>` | RGBA, straight alpha, each channel in `[0, 1]` | yes |
| Radius | `Theme.Radius.<Step>` | pixels | yes, drawn inside the node's bounds |
| Stroke width | `Theme.Stroke.<Step>` | pixels | yes, drawn inside the node's bounds |
| Typography | `Theme.Typography.<Role>` | font package id, pixel size, weight 100–900 | no, one set per product |
| Spacing | `Theme.Spacing.<Step>` | pixels | no, one set per product |

Typography and spacing change text extents and layout, so they never vary with the theme: one
compiled screen, one layout proof and one set of golden geometry serve every theme. A product that
needs larger text for one mode authors a second screen.

Radius and stroke are drawn entirely within the node's bounds, and a stroke never reduces the
content box that budgets were computed against. The space is reserved from a product-wide,
theme-invariant **stroke ceiling**: a pixel value declared with the product's typography and
spacing, the `strokeCeiling` of the logical view. Adding a theme therefore never recompiles a screen; raising the ceiling is a product
change that does.

## Vocabulary

- **Colour**: `TopbarBackground`, `Title`, `ScoreDigits`, `Nominal`, `Alert`, `Fault`, `Neutral`,
  `PrimaryAction`, plus `Background` (the frame clear colour) and `Text` (the colour of text that
  declares no other).
- **Typography roles**: `Body`, `Numeric`, `NumericLarge`. The size and weight equal those of the
  named baked font package; there is no run-time scaling or synthetic weight.
- **Spacing steps**: `None`, `XSmall`, `Small`, `Medium`, `Large`, `XLarge`.
- **Radius steps**: `None`, `Small`, `Medium`, `Large`.
- **Stroke steps**: `None`, `Thin`, `Medium`, `Thick`.

These ten colour tokens are required; a product may declare further colour tokens (the
`themeTokens` a semantic case lists are such a product's known tokens), and then every theme of
that product defines exactly the ten and the product's own. A product token name follows the
identifier grammar of `spec/language.md`, is declared once, and is not one of the ten. Every theme package defines every token
of its varying families: there is no inheritance and no fallback to `Default`. The screen
language is unchanged: screens use colour tokens as before and literal pixel values for spacing. Using typography, spacing, radius or stroke tokens in `.medui` is
a later language change. The `themeTokens` input of a semantic case still lists the colour tokens a
product knows.

`Default` keeps each implementation's existing colour values. The contract fixes no shared
default values (MEDUI-DEC-016): token values are product data, and a screen that must look the same
in two implementations is given the same theme values by its product. Honouring `color:` on
text that is drawn in a fixed colour today is a visible change that lands as its own reviewed step.

## Refusal rules

All fail closed, with a typed error and no substitution:

| Condition | When | Pinned by |
|---|---|---|
| name outside the closed set, or an index that does not belong to the name | bake, load, selection | `theme-unknown-name`, `theme-index-mismatch`, `theme-index-outside-set`, `theme-select-outside-set`, `theme-select-negative` |
| a package whose `product` is not the loading product | load | `theme-load-other-product` |
| a name in the set that the product does not ship | load, selection | `theme-load-not-shipped`, `theme-select-not-shipped` |
| a product declaration without `Default`, with an unknown or repeated name, a current theme it does not ship, or malformed, repeated or built-in extra tokens | load, selection | `theme-load-no-default`, `theme-load-unknown-shipped`, `theme-load-duplicate-shipped`, `theme-load-builtin-product-token`, `theme-load-malformed-product-token`, `theme-load-repeated-product-token`, `theme-select-no-default`, `theme-select-unknown-shipped`, `theme-select-duplicate-shipped`, `theme-select-current-not-shipped` |
| package bytes do not match their recorded digest | load | — |
| a token of a varying family missing, duplicated or not declared by the product; typography or spacing in a theme | bake and load | `theme-missing-token`, `theme-malformed-token`, `theme-missing-radius-step`, `theme-unknown-stroke-step`, `theme-typography-in-theme`, `theme-spacing-in-theme`, `theme-load-undeclared-token`, `theme-load-missing-product-token`, `theme-load-missing-token`, `theme-load-malformed-token` |
| a stroke value above the stroke ceiling, or a recorded ceiling other than the product's | bake and load | `theme-stroke-over-ceiling`, `theme-load-stroke-over-ceiling`, `theme-load-ceiling-mismatch` |
| `Nominal`, `Alert` and `Fault` not pairwise distinct, compared as exact logical channel values | bake and load | `theme-status-not-distinct`, `theme-load-status-not-distinct` |
| the loaded screen's digest not listed by the package | load | `theme-load-screen-not-listed`, `theme-no-screen` |

Names starting `theme-load-` and `theme-select-` are vectors of the optional candidate
`MEDUI-PROFILE-THEMES/1` (`spec/profiles.md`); the others are contract cases on the logical view.
Rows marked "—" depend on package bytes that a portable case cannot supply.
Contrast is not a condition for loading or selecting a theme. The minimum contrast of text and
button states is the optional candidate `MEDUI-PROFILE-LEGIBILITY/1` (`spec/profiles.md`,
MEDUI-DEC-016), which a product claims for the pairs its screens use.

The logical view records the stroke ceiling the package was baked against; a loader compares it
with the product's own declaration, never trusting the package alone. Every shipped theme is
validated at start-up, so selecting one is a switch between validated
tables, taking effect on a frame boundary: a selection accepted during frame `n` applies from
frame `n + 1`, and no frame mixes two themes. T02 observes that boundary as `fromFrame`; what each
frame draws is a rendered observation outside the THEMES profile. A refused selection leaves the
current theme in place and is reported; it never silently becomes `Default`. Colour alone never
carries a state: status indicators keep their per-state approved text.

## Verification

Rendered verification runs per (locale, theme). Evidence identities already separate themes
through the presentation declaration and configuration (`spec/profiles.md`), and colour baselines
are per (locale, theme).
