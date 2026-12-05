# MEDUI-DEC-012: Multi-line static text — build-time breaks and a line-count budget

Status: Accepted

Accepted on 2026-12-05 by Ambroise Leclerc, maintainer, by explicit instruction. Raised by
[MedUI #35](https://github.com/Compliatory/MedUI/issues/35) from MduX's implementation; TrustSC
plans the same. Delivered in the 0.4.0 candidate. It restates MEDUI-DEC-001 for multi-line text
and extends the logical inputs of MEDUI-DEC-005.

## Problem

Text is single-line. A notice that needs two lines cannot be authored, and a longer translation
can only fail its budget. MduX wraps static text at build time without changing `.medui` syntax,
but nothing in the contract makes two implementations break one string identically or check the
same budget, and `MEDUI-E050` has never had a case because the contract had no measurement model.

## Decision

1. **Budget.** A text node's measurement has a width and a number of lines (minimum 1), each the
   worst case over the approved locales. The node's box must contain that width and
   `(lines − 1) × lineAdvance + lineHeight`. Horizontal or vertical overflow is `MEDUI-E050`, at the
   text value; a larger box is accepted. Nothing is truncated or ellipsised. An empty text is one
   empty line.
2. **Break rule**, so one string breaks identically everywhere:
   - a break opportunity follows a run of U+0020 that follows another scalar (spaces starting the
     text are part of the first piece);
   - a break opportunity follows `-` when both the scalar before it and the scalar after it are
     word scalars: an ASCII letter or digit, or a scalar at or above U+00C0 other than U+00D7 and
     U+00F7 (so never at the start of the text or after a space, tab or other non-word scalar);
   - lines are filled greedily; spaces at the end of a line are dropped and not measured; spaces
     at the start of the text are kept unless they also end the line, so a text of spaces only is
     one empty line;
   - a piece between opportunities wider than the line is a build error, never broken inside.
     It is a failure of baking the text package, which happens per key from the product's text
     recipe before any screen compiles, so it has no `.medui` position and no `MEDUI-E` code;
     a case cannot yet supply a recipe, the same gap that leaves `MEDUI-E000`–`MEDUI-E003`
     without cases. The vectors pin it as the outcome `word-too-wide`.

   U+00A0 is no break opportunity, and U+00AD is an ordinary scalar with no break meaning. Control
   characters have no break meaning either. This is deliberately not UAX #14: it is a closed rule
   for the Latin, Greek and Cyrillic locales approved today; scripts without spaces need baked
   opportunities and are out of scope.
3. **No on-device reflow.** Line breaks are build-time data; device code selects baked lines and
   never breaks or measures text (MEDUI-DEC-001).
4. **Where wrapping is declared** stays implementation-local: the text recipe names the keys that
   wrap and their width. The screen source gains no field. A source-level declaration would make
   the budget checkable from the screen alone, but neither consumer needs one and the budget
   already depends on baked font data.
5. **Observations.** A layout case may supply `lineMetrics` (`advance`, `height`) and
   `textMeasurements` (`locale`, `key`, `width`, `lines`) as logical inputs, like `textPackages`:
   a consumer claiming `layout` uses them instead of its own font measurement. Supplied
   measurements cover every packaged key in every approved locale, so the worst case is fully
   determined. They cover keyed text only: budgets of `Clock`, display templates and bounded
   dynamic text keep their current status and are not pinned by this record. Line-break vectors
   in `conformance/text/` (`schemas/text-case.schema.json`) apply the rule to one string at one
   width, with per-scalar advances (default 1); every consumer claiming `layout` runs them.

## Answers to the review questions of #35

1. No `.medui` field (item 4).
2. The break rule is contractual (item 2), pinned by vectors.
3. `MEDUI-E050` covers both directions; a second code would split one budget.
4. U+00A0 and U+00AD are stated in item 2.
5. Break vectors live here, under `conformance/text/`, as a compiler-side corpus rather than an
   optional profile, because breaking feeds the `layout` budget.

These mechanisms constrain build-time text; they establish neither certification nor the adequacy
of a manufacturer's risk controls.
