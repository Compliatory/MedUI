# Component and semantic model

The construct table and the closed named values below, with the registry in
[diagnostics](diagnostics.md), are the **dictionary** (MEDUI-DEC-010). A consumer accepts exactly
the dictionary of the commit it pins plus the `local_extensions` its manifest declares; a name a
later release defines is unknown to an older pin.

| Construct | Required fields | Optional fields |
|---|---|---|
| `Row` | `id`, `height` | `spacing`, `background` |
| `Column` | `id`, `width`, `height` | `spacing`, `background`, `align`, `distribute`, `requirement` |
| `Grid` | `id`, `width`, `height`, `columns` | `spacing`, `background`, `align`, `requirement` |
| `Overlay` | `id`, `width`, `height` | `background`, `align`, `valign`, `requirement` |
| `CriticalButton` | `id`, `requirement`, `width`, `height`, `label`, `color`, `on_press` | `position` |
| `Button` | `id`, `width`, `height`, `label`, `color`, `source` | `position`, `requirement` |
| `VulkanViewport` | `id`, `width`, `height`, `stream_source` | `position` |
| `SignalTrace` | `id`, `width`, `height`, `stream_source`, `color` | `position` |
| `NumericDisplay` | `id`, `width`, `height`, `requirement`, `template`, `source`, `color` | `position` |
| `StatusIndicator` | `id`, `width`, `height`, `requirement`, `source`, `states` | `position`, `colors` |
| `Label` | `id`, `width`, `height`, `text`, `color` | `position` |
| `Clock` | `id`, `width`, `height`, `format` | `position` |
| `Image` | `id`, `width`, `height`, `source` | `position` |
| `TextInput` | `id`, `width`, `height`, `source`, `max_length`, `color` | `position`, `charset`, `requirement` |

## Field value domains

Field presence and field value shape are separate semantic checks. A known field whose value has
the wrong domain reports `MEDUI-E033`; it is not a syntax error merely because the field cannot use
that syntactically valid value.

| Field | Accepted value domain |
|---|---|
| `id` | identifier |
| `width`, `height` | positive pixel size or `Fill` |
| `spacing` | pixel size, `0px` allowed; `0px` when omitted |
| `position` | pixel coordinate pair |
| `requirement`, `template`, `stream_source` | quoted string |
| `source` | `img("ID")` for `Image`; quoted string for every other component |
| `label`, `text` | `t("KEY")` |
| `states` | non-empty list of `t("KEY")` values |
| `color`, `background` | `Theme.Colors.<Token>` |
| `colors` | non-empty list of `Theme.Colors.<Token>` values, one per state |
| `on_press`, `format`, `align`, `distribute`, `valign` | member of the field's closed set (below) |
| `columns` | positive integer |
| `charset` | named value, resolved against the implementation's baked charsets |
| `max_length` | positive integer |

A quoted string holds at least one character other than U+0009 to U+000D and U+0020; an empty or
blank one is `MEDUI-E033` at the value (MEDUI-DEC-014). The field counts as present, so neither
`MEDUI-E012` nor `MEDUI-E070` is also reported for it.

### Numeric limits

Every integer written in a source is at most 65535 (MEDUI-DEC-015): pixel sizes, spacing, padding,
coordinates, surface dimensions, `columns` and `max_length`. `width`, `height`, surface
dimensions, `columns` and `max_length` are at least 1; spacing, padding and coordinates may be 0.
A value outside its range is `MEDUI-E033` at that value, before any layout arithmetic.

### State colours and intrinsic image size

When `colors` is written, it lists one colour per entry of `states`; otherwise `MEDUI-E036` at the
`colors` value. An `Image` resolves to exactly the intrinsic width and height of the image it
names, `Fill` included; otherwise `MEDUI-E055` at the `img` value. A layout case supplies the
sizes with the `imageSizes` input.

### Closed named values

`format`, `on_press`, `align`, `distribute` and `valign` accept only the members below. A syntactically valid identifier that is not
a member reports `MEDUI-E034`; a value of the wrong *kind* still reports `MEDUI-E033`.

| Field | Component | Members | Rendering |
|---|---|---|---|
| `format` | `Clock` | `TimeSeconds` | `HH:MM:SS` |
| | | `DateTimeSeconds` | `YYYY-MM-DD HH:MM:SS` |
| `on_press` | `CriticalButton` | `NoOp` | no effect |
| | | `TriggerHalt` | requests the host's halt path |
| `align` | `Column`, `Grid`, `Overlay` | `Start` (default) | child at the leading edge of the cross axis |
| | | `Center` | child centred, truncating |
| | | `End` | child at the trailing edge |
| `distribute` | `Column` | `Start` (default) | free height after the last child |
| | | `Center` | half the free height before the first child, truncating |
| | | `End` | free height before the first child |
| | | `SpaceBetween` | free height shared between children, truncating |
| `valign` | `Overlay` | `Top` (default) | child at the top of the box |
| | | `Center` | child centred, truncating |
| | | `Bottom` | child at the bottom |

Every member above is pinned by a positive conformance case as well as a negative one: a closed set
whose members are all rejected would otherwise satisfy the rejection cases while implementing an
empty vocabulary. The compiler corpus has no clock text-budget case and no shared font, so
`clock-format-members` carries the renderings as an `observations` entry. The optional candidate
[binding profile](profiles.md) separately asserts formatted text from injected civil time; those
string observations do not establish font measurement or pixel output.

Closing `format` is what makes a clock measurable. Because the rendering of each member is fixed
here, a text-budget pass knows a `TimeSeconds` clock draws eight glyphs and can check them against
the node's bounds. An open name can only be looked up in a table the product supplies, which moves a
compile-time guarantee into configuration.

Closing `on_press` is what keeps a critical control honest: a screen that can name any system event
can name one the host does not implement, and the press of a critical button is the worst place to
discover it.

`Start` and `End` are logical edges. Today they are left and right; a later right-to-left decision
can mirror them without a language change.

## Containers

`Row`, `Column`, `Grid` and `Overlay` are containers (MEDUI-DEC-011). They are resolved at build
time into their descendants' rectangles and, with a `background`, one synthesized `Panel`; a
container itself is never a compiled node.

- **Nesting.** A container holds leaves and containers. At most four containers enclose one
  another, `Row` included and the screen's `layout:` not counted; a fifth is `MEDUI-E010` at its
  component name. A `Row` with a `Row` ancestor at any distance is `MEDUI-E015`. Containers need
  a `Vertical` screen; under `Horizontal` the screen fails compilation with no code assigned yet.
- **No position.** A container has no `position` field. Its children may be positioned, in
  absolute surface coordinates, and must lie inside the container's box (`MEDUI-E051`).
- **Sizes.** A top-level container takes `width: Fill` as the padded content width and is placed at
  its leading edge; a fixed width wider than the content box is `MEDUI-E052`. A `Row` below another
  container has no `width`: it takes the width its parent offers. Any container, `Row`
  included, may be empty (MEDUI-DEC-014); an empty `Row` still takes its height and compiles its
  background.

### Layout arithmetic

All arithmetic is integer and truncating; a remainder is left unused at the end. `n` counts the
children in flow — a positioned child counts nowhere — and `gaps = max(n − 1, 0)`, so a container
with no child in flow has no spacing and its whole extent is free.

- **Main axis** of a `Row` (widths) or `Column` (heights): refused if `spacing × gaps` exceeds
  the space, if a fixed size exceeds what is left, or if `Fill` would receive nothing.
  `Fill = (space − spacing × gaps − fixed) / fillCount`.
- **Cross axis**: `Fill` is the whole extent; a fixed size must not exceed it.
- **Spacing** of a container is `0px` when omitted; `spacing: Fill` is `MEDUI-E033`.
- **Placement** in a free extent: `Start` and `Top` give `0`, `Center` gives
  `(extent − size) / 2`, `End` and `Bottom` give `extent − size`.
- **`Row`**: children start to end, at the row's top.
- **`Column`**: children top to bottom, each placed across by `align`. The free height is
  `height − (sum of heights + spacing × gaps)`, or `0` when any child is `Fill`. The first child
  starts at `0` (`Start`), `free / 2` (`Center`) or `free` (`End`). `SpaceBetween` starts at `0` and
  adds `free / (n − 1)` after each child when `n > 1`.
- **`Grid`**: `rows = ceil(n / columns)`, `1` when `n` is `0`. Cell width is
  `(width − spacing × (columns − 1)) / columns` and cell height
  `(height − spacing × (rows − 1)) / rows`; a cell without area is refused. Children fill cells row
  by row in source order, placed across the cell by `align` and at its top; `Fill` takes the cell.
- **`Overlay`**: each child is placed in the whole box by `align` and `valign`; `Fill` takes the box.
- A fixed size larger than its `Grid` cell or than the `Overlay` box is refused, like one larger
  than a `Row` or `Column` cross axis.

Every such refusal is `MEDUI-E051`, reported at the component name of the container whose
arithmetic fails. Under `Vertical { spacing: s; padding: p; }`, the same children
give the same rectangles listed directly or inside one
`Column { width: Fill; height: Fill; spacing: s; }` with default `align` and `distribute`: no root
container is implied, and a wrapper adds only a nesting level, an id and, with a `background`, a node.
A top-level node's containing box is the padded content box, which is also that column's box, so
positioned children are accepted or refused alike in both forms.

### Overlap and paint order

Two rectangles overlap when they share a pixel. Node order is document order, depth first, each
container's background immediately before its descendants, adjusted so that every overlapping
pair is ordered as follows:

1. Two nodes in different children of one `Overlay`, at any depth below them, may overlap; the node
   in the later child is later, so it is painted over and hit first — even when it is a background.
2. Otherwise a background is earlier than every node it overlaps: under its own descendants, under
   a nested container's background, and under a positioned node written before its container.
3. Any other overlap is `MEDUI-E051`.

### Safety on containers

- `@safety_critical` on a `Column`, `Grid` or `Overlay` selects its `<id>-background` for a golden
  reference. Without a `background` it selects nothing and is `MEDUI-E012` at the component name.
  The annotation promotes `requirement` as on any component (`MEDUI-E070`). Its only applicable
  check is `Bounds`: children paint other colours inside the rectangle, so `ColorHash` on a
  container is `MEDUI-E073`. `Row` stays unannotatable.
- **A verified node is not covered.** No node later in paint order may overlap, even partially, a
  node that has a golden reference or a `CriticalButton`, annotated or not. The descendants of an
  annotated container are exempt over its background. Such a cover is `MEDUI-E072` at the
  covering node's component name; the rule is geometric, so a transparent cover is refused too.

## Text budgets

A text node's measurement is a width and a number of lines, each the worst case over the
approved locales (MEDUI-DEC-012). Its box must contain the width and
`(lines − 1) × lineAdvance + lineHeight`; horizontal or vertical overflow is `MEDUI-E050` at the text value; a
larger box is accepted. An empty text is one empty line.
Nothing is truncated or ellipsised, and lines are never reflowed on the device.

Static text that a product's text recipe declares as wrapping is broken at build time by one rule:

- a break opportunity follows a run of U+0020 that follows another scalar (spaces starting the
  text are part of the first piece);
- a break opportunity follows `-` when both the scalar before it and the scalar after it are word
  scalars (an ASCII letter or digit, or a scalar at or above U+00C0 other than U+00D7 and U+00F7);
- lines are filled greedily; spaces ending a line are dropped and not measured; spaces starting
  the text are kept unless they also end the line (a text of spaces only is one empty line);
- a piece between opportunities wider than the line is a build error, never broken inside. It
  fails baking the text package, before any screen compiles, so it has no `.medui` position and no
  `MEDUI-E` code; the vectors pin it as `word-too-wide`.

U+00A0, U+00AD and control characters have no break meaning. `conformance/text/` pins the rule
with per-scalar advances; layout cases supply `lineMetrics` and `textMeasurements` as logical
inputs in place of a font.

## Resource identifiers

`img("ID")` names a baked image and `template` names a baked display template. Neither is a member
of a closed set — the identifiers a screen may use are whichever ones the product baked — so an
identifier that does not resolve reports `MEDUI-E035` (unknown resource identifier), with the kind
named in the message. A semantic case declares the resolvable identifiers with the `imageIds` and
`templates` `inputs` collections, the same way `themeTokens` declares the known colour tokens.

`charset` also names an implementation resource rather than a member of a fixed vocabulary, but it
stays **outside** `MEDUI-E035`: an unresolved `charset` fails compilation with no code assigned,
because a case cannot yet declare which character sets exist. The screen `layout` kind is a
closed named value, `Vertical` or `Horizontal`: another identifier is `MEDUI-E034` at the kind
(MEDUI-DEC-015).

Node IDs are unique after synthetic container-background nodes are included: an authored id equal
to a synthesized `<container id>-background` reports `MEDUI-E014` at the authored `id` value.
`position` requires fixed
dimensions and removes the node from flow; a positioned node whose `width` or `height` is `Fill`
reports `MEDUI-E054`, which is distinct from layout overflow (`MEDUI-E051`) because nothing has
overflowed — the node's geometry simply cannot be resolved. Positioned nodes must remain in their
containing box and must not overlap other non-background nodes (`MEDUI-E051` at the positioned
node's `position` field), except a node in a different child of a common `Overlay` (see "Overlap
and paint order"). Images render at intrinsic
dimensions. Text keys must
exist for every approved locale, and every static or bounded-dynamic text value must fit its box in
the worst approved case. Unknown theme tokens (`MEDUI-E030`), text keys (`MEDUI-E031`), CV
checks (`MEDUI-E071`), members outside a closed set (`MEDUI-E034`), and unknown image or template
identifiers (`MEDUI-E035`) fail compilation. An unknown `charset` is also fatal and has no code assigned
yet.

## Vertical screen layout

The rectangles pinned by compiled observables follow this arithmetic, integer and truncating
throughout:

- **Content box.** `padding` is removed on all four sides of the surface. A top-level positioned
  node's containing box is this content box.
- **Flow.** Children in flow are placed top to bottom from the content box's top, `spacing` between
  consecutive children. With `n` children in flow, `fixed` the sum of fixed heights and
  `fillCount` the number of `Fill` heights, each `Fill` height is
  `(contentHeight − spacing × (n − 1) − fixed) / fillCount`; the remainder of that division is left
  unused below the last child. A spacing total or fixed sum that does not fit, or a `Fill` that
  would receive nothing, is `MEDUI-E051` at the screen's `layout` keyword.
- **Width.** A `Fill` width is the content width. A fixed width is placed at the content box's
  leading edge; wider than the content box is `MEDUI-E052` at the width value.
- **Row.** A top-level `Row` is as wide as the content box and as tall as its `height` (`Fill` taking part in
  the flow above). Its children are placed left to right from its leading edge with its `spacing`,
  `Fill` widths dividing the remaining width by the same formula, and at its top. A child's `Fill`
  height is the row's height; a fixed height must not exceed it (`MEDUI-E051`). A `background`
  produces a `Panel` with the row's rectangle.

## Safety annotations

`@safety_critical(cv_check: [...])` marks a node for rendered-truth evidence (MEDUI-DEC-004). The
annotation **promotes `requirement` to required** on the node it annotates, whatever that
component's own row says: a `Button` or `TextInput`, where `requirement` is otherwise optional,
must carry one once annotated, and its absence reports `MEDUI-E070`.

The check list may be empty or omitted: `@safety_critical` alone and
`@safety_critical(cv_check: [])` select the node with a golden reference whose only check is
`Bounds`, and promote `requirement` as any annotation does (MEDUI-DEC-014).

A `Row` takes no `requirement`, so it cannot be annotated: an annotated `Row` is `MEDUI-E070` at
the annotation, and a `requirement` written on a `Row` is the unknown field `MEDUI-E013`, which is
then the only finding.

On every component that can be annotated, `MEDUI-E070` is only ever the promotion failure; its one
other use is the annotated `Row` above. A component whose own row already requires
`requirement` — `CriticalButton`, `NumericDisplay`, `StatusIndicator` — that omits it reports the
ordinary `MEDUI-E012` (missing required field), annotated or not; the annotation adds no obligation
it did not already have. So the two codes never both apply to the same node: `MEDUI-E070` is reachable
only where the schema made `requirement` optional and the annotation made it required, or on a `Row`,
which cannot take one.

Compiled output is a flat, locale-free sequence of nodes with absolute rectangles and a finite
draw budget. Implementation-specific output fields beyond these shared semantics are permitted.

## Compiled observables

MEDUI-DEC-009 makes the compiled screen observable in conformance cases through
`expected.compiled`:

- **Nodes.** Each compiled node has an `id`, a `kind` and an integer half-open rectangle
  `[x, y, width, height]` in authored surface pixels. The kind is the component name from the
  table above; a container's `background` produces a node of kind `Panel`, named
  `<container id>-background`, with the container's rectangle. `Panel` is a compiled kind only.
- **Order.** Node order is paint order and reverse node order is hit order. It is compared only
  between nodes whose rectangles share a pixel, and those pairs follow "Overlap and paint order"
  above: a background precedes every node it overlaps, even a positioned node written before its
  container, except where a later `Overlay` child covers it.
- **Goldens.** Each golden names a node and its checks, de-duplicated in the order `Bounds`,
  `ColorHash`. Goldens are compared as a set keyed by node.

A container itself is never a compiled node. A consumer claiming `layout` reproduces `surface` and
`nodes` exactly (ids, kinds, rectangles and the relative order of overlapping nodes); a consumer claiming `safety` reproduces `goldens` exactly. Both hold
wherever the member appears.
