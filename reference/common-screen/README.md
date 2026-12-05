# Common reference screen (non-normative)

One `.medui` source with one set of product inputs, for comparing what implementations make of the
same screen (MedUI #49). It is **not** part of the contract: it adds no conformance case, schema,
diagnostic or rule, no claim depends on it, and it is not evidence of conformance, certification or
suitability for a device. Where it and the contract differ, the contract holds.

## Contents

| Path | Content |
|---|---|
| `ReferenceScreen.medui` | the screen, 960x540, using only constructs of the language contract |
| `expected/layout.json` | the rectangles of the eleven compiled nodes and the two golden references |
| `mdux/` | MduX recipes: font, one text package per locale (the strings), image, screen with its numeric template and character set |
| `trustsc-screen.toml` | TrustSC recipe; strings, fonts, template and character set are TrustSC's built-in ones |
| `resources/` | font and image, with licence and provenance files |

There is one recipe set per implementation because recipes and asset formats are
implementation-local (MEDUI-DEC-018). Paths in the recipes are relative to each implementation's
own build, and this repository runs neither.

`expected/layout.json` lists nodes by id and is not an ordering; paint order is what
`spec/component-model.md` says.

## Resources and licences

These files keep their own licences, not the licence of this repository.

| Resource | Licence | Origin |
|---|---|---|
| `resources/roboto/Roboto-Regular.ttf` | Apache-2.0 (`LICENSE`, `NOTICE`) | unmodified upstream file; commit and digests in `provenance.toml` |
| `resources/logo/logo-acme-144x48.ppm`, `.qoi` | CC0-1.0 (`image-manifest.toml`) | generated placeholder mark; the two files hold the same pixels |

## Known limits

- The vi-VN and ru-RU strings have not been reviewed by a native reader, and the fr-FR strings
  lack accents. They are TrustSC's built-in strings, kept identical so both can draw them.
- Strings, template and character set are bounded by TrustSC's built-ins, so `critical-action` is
  labelled "FAULT" and does nothing (`on_press: NoOp`).
- The layout and golden references were observed equal on MduX `83eab2d` and TrustSC `29f0fea`
  against contract `9a57f64`, an earlier pin than this repository's. They have not been re-measured.
- Frames differ: theme values, button presentation and bound content are product or implementation
  choices (MEDUI-DEC-016). Under these two palettes no claim of
  `MEDUI-PROFILE-LEGIBILITY/1` is made for this screen.
- The contract does not say which rendered checks a node owes per component, so no evidence row is
  expected to be comparable between implementations.
- No interaction scenario is provided; scenario files are implementation-local.

The screen was drafted in
[TrustSC](https://github.com/Compliatory/TrustSC/tree/29f0fea3b11e022c3eb9aa45d37bc29be8348660/docs/parity/reference-screen),
which records how each side was built and measured.
