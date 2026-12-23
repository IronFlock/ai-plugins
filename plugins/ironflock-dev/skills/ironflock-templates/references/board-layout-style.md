# Layout and style

This reference covers the grid of each page in board-template.yml (positions,
filling the grid, fixed-size widgets, navigation tiles, layering) and the
board's `style` (theme, colours, tile frames, background, the presets in the
file). Which preset suits a board and the state colours that go with it are in
board-design.md, "Pick a look". It assumes the board's anatomy and the literal
prefixes (`$str:`, `$num:`, `$bool:`) from board-template.md, "Anatomy" and
"Literal values".

## Layout

The grid is `style.columns` × `style.rows`, by default 96 × 64. Positions are given
in cells: `x`, `y` from 0, and `w`, `h`. Without `overflow`, the whole grid is
scaled onto the screen, so the grid is the screen. The exception is a widget with a
fixed width or height (see below). The board for phones,
`mobile-board-template.yml`, follows the same rules with other defaults:
48 × 96 cells, a `cell_size` of 8 px, and pages that scroll
(board-mobile.md, "The mobile grid").

- **Fill every page completely.** Any cell no widget covers shows as empty screen,
  and users read that as unfinished. Plan bands whose heights add up to `rows` and
  split each band into widths that add up to `columns`. On a 96 × 64 grid:

  ```text
  nav    x=0  y=0  w=16 h=64 │ states x=16 y=0  w=44 h=36 │ gauges x=60 y=0  w=36 h=36
                             │ trend  x=16 y=36 w=56 h=28 │ power  x=72 y=36 w=24 h=28
  ```

- **Size for readability.** A chart below roughly 16 × 10 cells is too small to
  read. With few widgets, make them bigger rather than leaving space.
- **Give fixed-size widgets their size.** A widget whose catalog entry or
  `widget.py` output has a **Layout** line keeps a fixed height or width (a
  dropdown filter is about 48 px tall, a sidebar about 184 px wide). Set that
  flag on its position, `fixedHeight: true` or `fixedWidth: true`, and give the
  fixed axis `ceil((px + grid_gap) / cell_size)` cells; `widget.py` prints the
  number for the default style. Without the flag the widget scales with the
  screen: a sidebar grows wide on a large monitor and squeezes its labels on a
  laptop. With it, every column or row it spans is `style.cell_size` pixels
  (default 12) on any screen, and the other columns and rows share the rest.
  Other widgets in those columns or rows get the same fixed size, which keeps a
  button beside a navbar in line with it. A new `grid_gap` (a restyle to
  another preset) changes the count: recount. The validator warns about a
  missing flag or too few cells.

  ```yaml
  - {id: nav, x: 0, y: 0, w: 16, h: 64, fixedWidth: true}     # widget-sidenav, 184 px
  - {id: site, x: 16, y: 0, w: 20, h: 5, fixedHeight: true}   # widget-filter-dropdown, 48 px
  ```

- **Size filter controls to their contents.** Give widget-filter-dropdown room
  for a representative long selection and its arrow, and widget-filter-calendar
  room for the formatted date range. Keep their catalog height. Group them at
  the top of the data they filter. When the group would stretch across a wide
  page, put it beside the main content or stack the controls in a narrow column.
  Prefer a transparent tile background and border for each filter (the
  `custom_style` below). Keep the field outline, label and focus indicator
  legible on the page background. Use a contrasting tile on a busy background.

- **Let navigation blend in.** A widget-navbutton normally has no tile border, and
  often no tile background either, so it reads as a button and not as a tile with
  a button inside. Widgets in a top navbar band usually look better without a
  border too. This is a default, not a strict rule:

  ```yaml
  custom_style:
      tile_border_color: transparent
      tile_background_color: transparent   # optional
  ```

- **Keep everything inside the grid:** `x + w <= columns` and `y + h <= rows`.
- **Layering is allowed.** A small widget (a date picker, a button) may sit on top
  of a big one. `z` orders them, higher in front.

### Pages that scroll

A page scrolls or is fitted onto the screen. Its own `overflow` decides,
next to its `gridLayout`; without it the style's `overflow` does, and without
that a desktop board's pages are fitted and a mobile board's scroll. On a page
that scrolls every row is `cell_size` pixels high, the page is as long as its
tiles reach, it need not be filled, and a fixed-height widget needs only
enough rows, no `fixedHeight`. The rules above for filling the grid and
keeping inside its rows hold for fitted pages.

```yaml
layout:
    gridLayout: [...]          # fitted, as the board's style says
    subRoutes:
        log:
            overflow: true     # this page scrolls
            gridLayout: [...]
```

### Pinned tiles

A position with `pin: top` or `pin: bottom` stays at that edge of the screen
while the page scrolls, on fitted and scrolling pages and on both boards. It
keeps its columns (`x`, `w`), its height is `h × cell_size − grid_gap` pixels
on any page, and its `y` only orders the tiles pinned to the same edge (top
to bottom). `fixedHeight` and `fixedWidth` mean nothing on it; the validator
warns about them. A pinned tile is neither bounded by the rows nor counted
when the page is checked for filling.

- **Across the full width** (`x: 0`, `w` the board's columns) it reserves a
  band at its edge, and the page lies between the bands: a fitted page fits
  its grid into the space between them, a scrolling page scrolls between
  them. A filter bar pinned to the top of a long scrolling page stays in
  reach:

  ```yaml
  - {id: filters, x: 0, y: 0, w: 96, h: 6, pin: top}   # 6 rows of 12 px less the gap
  ```

- **Narrower**, it floats over the page at its edge and reserves nothing: a
  floating action button.

### Tiles hidden while empty

`hideWhenEmpty: true` on a position shows the tile only while a table its widget
reads has a row, such as a list of open alarms that is empty on most days. On a
mobile board the tiles below move up into its place; on a desktop board the place
stays empty, so use it there for a tile that floats over others or stands at an
edge. A form's dropdown tables count, so it does not hide a form with a filled
list, and it has no effect on a widget that reads no table. It needs an IronFlock
version whose board editor offers it; an older one shows the tile always.

## Style

`style` applies to the whole board. Every key is optional:

```yaml
style:
    theme: {theme_name: light}   # --- light dark chalk essos halloween infographic macarons
                                 # purple-passion roma shine vintage walden westeros wonderland
    background_color: '#fefefe'
    background_gradient_color: '#dfe6f5'   # optional: gradient from background_color to it
    background_gradient_angle: 135         # degrees, 180 is top to bottom
    text_color: '#334d5c'
    tile_background_color: '#ffffff80'
    tile_border_color: '#fefefe'
    tile_border_radius: 8px
    tile_style: outline          # frame of the tiles, see below
    tile_style_strength: 50      # strength of its shadow, edge or glow, 0-100
    grid_gap: 8                  # pixels between tiles
    columns: 96
    rows: 64
```

`tile_style` is what bounds the tiles:

- `outline` (the default): a 1 px line in `tile_border_color`.
- `shadow`: a faint hairline and a soft shadow below the tile, the card look of
  current interfaces. Cards look best on a page that differs from them: an opaque
  `tile_background_color` and a `background_color` a shade darker (lighter, on a
  dark board), with a `tile_border_radius` of 12px or more and a `grid_gap` of 12
  to 16.
- `flat`: neither line nor shadow. A tile shows by its background alone.
- `light-edge`: a line that is bright at the top and fades down the sides, as if
  lit from above. Made for dark boards, where a shadow does not show.
- `gradient-border`: a line in `tile_border_color` that is bright at the top
  left and fades out diagonally.
- `glow`: a line and a halo in `tile_border_color`. For dark boards; use it
  sparingly, it suits single widgets (an alarm in red) better than a whole board.
- `glass`: the tile blurs the board behind it and gets a bright edge and a soft
  shadow. It only shows on a board with something behind the tiles, a
  `background_gradient_color` or a `background_image`, and with a see-through
  `tile_background_color` (about 25% alpha, e.g. `'#ffffff40'` or `'#1e202940'`).
  The blur costs rendering time on every tile: leave it out for boards that run
  on weak panel PCs.

`tile_style_strength` sets how strong the shadow, the edge, the glow or the blur
is, from 0 (faint) to 100 (strong); the default is 50. `shadow` and `light-edge` do not
use `tile_border_color`; `gradient-border` and `glow` are drawn in it, so give it an
accent colour that shows on the background. `shadow`, `glow` and `glass` reach
beyond the tile: use them with grid snap on.

`background_image` is the address of an image that covers the board, above the
colour and the gradient. A template can only name an image that is already
online (an `https://` address); uploading one is done in the board's style
settings, and such an upload is served to signed-in members only. Keep
`background_color` close to the image's overall tone: the text colour and the
shadows are chosen against it.

A widget can take another frame with `custom_style.tile_style`, and give it a
strength of its own with `custom_style.tile_style_strength` (without one the
board's applies). Without a `tile_style` of its own, a
widget whose `custom_style` has its own `tile_border_color` stays an outline tile
on any board, and one with a transparent `tile_background_color` has no frame. So
the borderless buttons from "Let navigation blend in" (Layout, above) look the same under every
`tile_style`.

`overflow: true` makes the board's pages scroll (cells are then `cell_size` pixels)
instead of scaling to the screen. It is the default for the pages; a page's own
`overflow` wins ("Pages that scroll", above).

A style that names only a theme takes its four colours from the theme (its
background, title text and axis line colours), so `theme: {theme_name: dark}`
alone renders dark tiles. Set all four colours anyway: then the board looks the
same after a theme update, and the board editor stores all four on every save.
Without `style`, the platform defaults apply: `#fefefe` background, `#1a1430`
text, `#ffffff80` tiles with a `#fefefe` border.

### Presets

Eight presets, each a complete `style` block plus the four state colours for
the widgets, are in [board-design.md](board-design.md), "Pick a look", with the
situation each one is for and its values. They are starting points for a board
without a look of its own: pick one by the viewing situation, take all its
values into `style`, leave out the keys it marks `-` (on a restyle, remove
them), and make it the app's own as that section says. Two presets as they stand in the file: control-room, and showroom with
keys the first three leave out:

```yaml
style:                            # control-room
    theme: {theme_name: dark}
    background_color: '#0f172a'
    text_color: '#e2e8f0'
    tile_background_color: '#1e293b'
    tile_border_color: '#334155'
    tile_border_radius: 8px
    grid_gap: 8
    columns: 96
    rows: 64
# states: ok '#22c55e'  warning '#f59e0b'  alarm '#ef4444'  idle '#94a3b8'
```

```yaml
style:                            # showroom
    theme: {theme_name: light}
    background_color: '#e2e8f0'
    background_gradient_color: '#f1f5f9'
    background_gradient_angle: 180
    text_color: '#0f172a'
    tile_background_color: '#ffffff'
    tile_border_color: '#cbd5e1'
    tile_border_radius: 16px
    tile_style: shadow
    tile_style_strength: 40
    grid_gap: 16
    columns: 96
    rows: 64
# states: ok '#15803d'  warning '#b45309'  alarm '#b91c1c'  idle '#4b5563'
```

[example-board.yml](example-board.yml) carries the office preset.
