# Designing a board

This reference covers the brief, what goes where, the one meaning of each
colour, and the look with its eight style presets. The checks of a finished
board are in board-critique.md, pages and routes in board-route-tree.md, and
the standard board for managing assets in board-assets.md.

Configuration fragments in this reference write constants with their type
prefix (`$str:`, `$num:`, `$bool:`). Whether a constant needs the prefix where
you write it is in the instructions of your surface; the fields and their
values are the same either way.

A board is glanced at, not studied. Before you place a widget, decide what the
board is for, and keep that decision where the next person who edits the board
finds it (your surface's instructions say where).

## The brief

Answer these before the first widget, each in a line or two:

- **Who looks at the board, where, and from how far.** Operators glancing at a
  wall screen in the hall from ten metres, a supervisor at a laptop, a
  technician on a tablet next to the machine. This decides the look, how many
  tiles a page can carry, and how big the numbers have to be.
- **What question each page answers.** The home page answers "is everything all
  right, and if not, where?". Every other page answers one question of its own:
  "how did press-1 run today?", "what are the settings?". A page with two jobs
  becomes two pages.
- **What people look for first.** On the home page that is usually a state (how
  many machines run, which one has a fault) or one headline figure. It gets the
  most prominent place and the biggest tile.
- **What users change on the board**, if anything: the settings a form writes,
  the functions a switch calls. Controls get a page or a corner of their own,
  never a place between the readings.
- **The states that matter and their colours** (see "One colour, one meaning"
  below).

A brief, written down:

```text
Viewers: operators on the wall screen in the hall, from the line (control-room
preset: dark, few big tiles); the shift supervisor opens it on a laptop too.
/          is every machine running? the states first, then the temperature
           and vibration trends and the power draw right now
/machine   the list; /machine/<machine> one machine's readings and its target speed
States: RUNNING green, IDLE grey, FAULT red, the same on every widget.
```

## What goes where

- **States first, then the headline figure, then trends, then detail.** Readers
  scan from the top left. The top band holds the states (widget-signal, or a
  short widget-table of one row per machine with its state, which is seen at a
  glance rather than read) and the headline figure (a widget-markdown card, or
  widget-gauge when the figure only means something against limits). Trends
  (widget-linechart, widget-statehistory) go below. Everything that has to be
  read rather than seen (tables of many rows or columns, forms, texts) goes on
  a page of its own.
- **Size follows importance.** What people look for first is the biggest tile
  on the page. Tiles of the same kind get the same size. A tile nobody can read
  from where they stand (a table or a form on a wall screen) does not belong on
  that page.
- **Fewer, bigger tiles.** A wall screen carries six to nine tiles, a tablet
  next to the machine six to eight. A page read at a desk carries up to about
  twelve. Even a page within that count can feel crowded. Combine readings
  people compare in one card with a shared heading. Give the chart or table
  the extra width. If filters, a status summary and several narrow cards
  compete on one row, move the summary beside its readings or start a new row.
  Beyond that, split the page by question
  and link the pages through the board's menu. Every page still fills its whole
  grid: a cell no widget covers shows as empty screen, and users read that as
  unfinished.
- **Text big enough for the distance.** Give text a font size of at least
  1/150 of the viewing distance, live values and states 1/120, titles and
  headline figures 1/80 (the minimum symbol heights of 16, 20 and 30 minutes
  of arc in FHWA-RD-98-057, chapter 3, with capitals at 0.7 of the font
  size). Convert with the screen's millimetres per CSS pixel: a live value
  read from 1 m needs 8.3 mm, 43 to 49 px on a 10 to 11 inch tablet (0.17 to
  0.19 mm per pixel) and 13 px on a 55 inch 1080p wall screen (0.63 mm). Set
  it with widget-label `fontSize`, widget-textbox `title.fontSize`,
  `subTitle.fontSize` and `body.fontSize` (CSS lengths, such as `24px`),
  widget-table `styling.headerFontSize` and `columns[].styling.fontSize`,
  widget-toast `fontSize`, widget-navbar and widget-sidenav
  `style.fontSize`, and in widget-markdown with container units
  (board-markdown.md), which grow with the tile.
- **One widget per data shape.** Choose the widget from the data, with the
  widget catalog: one figure, or figures that belong together → a
  widget-markdown card; a figure against limits → widget-gauge; a state →
  widget-signal; change over time → widget-linechart; states over time →
  widget-statehistory; several fields of many entities → widget-table; several
  fields of one record (an asset's current settings, the selected machine) →
  widget-markdown laid out in HTML; a simple short text → widget-label. Never
  show the same value twice on one page.
- **One record is not a table.** A result of one row (a tableRef with `limit:
  1`, a filter on the record's key) is a widget-markdown card laid out for what
  the record is (a settings card, a nameplate, a status panel), never a
  widget-table, even when the user asked for "a table"; say so in your report.
- **Figures are cards: markdown before widget-value and widget-label.** Those
  two let a person in the board editor show one value without markup. An agent
  writes HTML: a KPI, one machine's readings or a shift's output against its
  target go into a widget-markdown card with their context (label, unit,
  period, target, time of the reading, a state as a coloured badge), grouped in
  one tile. This outranks their "Use when" lines in the widget catalog.
  widget-value is left for the average of the latest readings
  (`advanced.averageLatest`) and one readout per value of a column
  (`multiChart` with `pivot`). widget-label stays the light choice for a simple
  short text: a heading, a caption, a label on a widget-scada drawing (a part's
  name, or one short reading beside its symbol), fixed or bound.
- **Table texts stay readable.** A text longer than its column is cut off
  without a sign. From widget-table 1.6.0 on, `columns[].styling.longText` is
  `wrap` for names, notes and messages people read in full, or `ellipsis` to
  keep one line per row and show the full text on demand. With `horizontalOverflow`
  on, or the width `auto`, the column grows with its text: give it a `styling.width`. `styling.thousandsSeparator: $bool:true` groups the digits of
  large amounts as the viewer's language does (not of order numbers or years);
  so does `data[].thousandsSeparator` in widget-markdown 1.1.5.
- **Times and dates are always formatted.** Every time or date on a board
  reads as a date and time in the viewer's time zone, never as a raw value
  (epoch milliseconds, or ISO 8601 in UTC such as `2026-11-15T13:32:05.000Z`).
  A widget-table column of a timestamp has `type: $str:timestamp`, a
  `styling.timestampFormat` and a `styling.width` that fits it: `yyyy-MM-dd
  HH:mm` as a rule, `dd.MM.yyyy HH:mm` on a German board, `HH:mm:ss` where all
  rows fall on one day, `yyyy-MM-dd` for a date; `MMM` is the month's short name
  in the viewer's language (widget-table 1.6.0). Never show a timestamp column
  as `type: $str:string`. In widget-markdown a time is a `data[]` entry with
  `valueType: $str:timestamp`, and a widget-value subtitle bound to a time has
  `subTitleType: $str:timestamp`. Keep times as timestamp columns in transforms
  and let the widget format them: text made in SQL (`to_char`) shows the
  database's time zone, not the viewer's.
- **A plant's own time zone** goes into `timeZone`, where viewers sit in other
  zones than the machines: an IANA name (`Europe/Berlin`), `UTC` or `GMT`, fixed
  or bound to a text column beside the time. An offset or an abbreviation (`+01:00`, `CET`)
  has no effect. The zone's name then stands behind the time, so give a table
  column about 75 px more. It is a key of the row's `format` in widget-table
  (1.6.0; `$str:Europe/Berlin` when fixed), of the `data[]` entry in
  widget-markdown (1.1.5), of widget-value (1.2.2, for the subtitle) and of
  `axis` in widget-linechart (1.8.3) and widget-statehistory (1.1.2): one zone
  per chart. The day and week buckets of an aggregation still begin at the
  viewer's midnight. A form field takes it too and reads what is typed in that
  zone (board-forms.md, "Dates and times in a plant's time zone").
- **An agent to talk to is a tile.** A board shows no AI assistant in view
  mode. Where its users should talk to an agent, such as dictating a report
  at the machine, place a widget-aichat on the page of what the talk is
  about (board-template.md, "AI chat tiles"). It is read and typed into like
  a form, so it does not belong on a wall screen.
- **Repeat the same shape for the same thing.** One gauge per machine, all the
  same size, in one row, in the same order as the machine list and the table.

## One colour, one meaning

Colour on a board carries state, and in a chart which series is which. The
board's chrome (the four style colours) is quiet, what people click may take the
one accent colour of the app's look ("Pick a look"), chart series take the
series colours of board-charts.md, and a state colour appears only where it
means something:

- **Pick the four state colours once** (each preset below suggests a set) and
  write the same value for the same meaning into every widget: widget-signal
  `signals[].colorMap[].color`, widget-table `stateMap` (a string of pairs,
  `$str:'RUNNING': '#22c55e', 'IDLE': '#94a3b8', 'FAULT': '#ef4444'`),
  widget-statehistory `stateMap[].color`, widget-gauge
  `sections.sectionLimits[].sectionColor`, and widget-toast's severity colours.
  A fault that is red in the table and orange on the signal is two states to
  the reader.
- **Nothing else gets a state colour.** Text stays in the board's text colour
  (no `fontColor`, `valueColor` or `labelColor` unless the colour is a state),
  tiles keep the preset's tile colour (a widget's own `custom_style` colours
  only where a tile must blend in: navigation widgets, and the transparent
  tiles of forms in a dialog of board-interaction.md), and decorative colours
  are left out. On a board where everything is coloured, nothing is an alarm.
  The alarm red also marks an action that destroys something: the Delete
  button and its dialog (board-interaction.md has its red per preset).
- **Limits are shown, not told.** A figure that has limits is a gauge whose
  sections carry the limits in the state colours. A legend such as "red =
  fault" is only needed where a state has no widget of its own.
- **Never colour alone.** A state shows as a word as well as a colour:
  widget-signal `signals[].colorMap[].statusLabel` for each condition
  ("Running", "Fault"). A widget-table `state` column draws only a coloured
  box: put a `string` column beside it, bound to the state in words that the
  app or a transform writes, never to the raw code (such as `TOO_HOT`). A
  badge in widget-markdown shows the state's word on its colour.
- **Colours in markup are frozen.** HTML in widget-markdown keeps the colours
  written into it on every theme, so a state colour goes in there only as a
  bound column (a column that holds the colour), never as a literal.

## Pick a look

A board looks like the app it belongs to. Apps for different people and
subjects should not come out looking alike, so take the look from the first of
these that exists:

1. **The board's own look.** A change or a refactor keeps the board's style and
   the colours of its widgets, unless the user asks for a new look.
2. **The product the app wraps.** When the app brings an existing product with a
   web UI of its own, the board follows that UI: page and tile colours, corners,
   shadow, text and brand colour, read from its theme in the source.
3. **The brand or the look the user names.**
4. **A look for this app**, when none of these exists: start from the preset of
   the viewing situation below, and make it the app's own (next paragraph).

The eight presets are checked starting points, not the look of every app: their
values read well in their situation. What makes a board the app's own is the
accent colour on what people click, the corners and the tile style, where the
menu stands, and above all pages built around the job this app does. The layouts
in these references are examples of a sound arrangement, so never copy one only
because it is there. An accent suits the app's subject, stays clear of the hues
of the state colours, reads at 3:1 or better against the tile and at 4.5:1 with
the text on it, and appears only on buttons, forms and the menu. `design/board.md`
says where the look comes from.

A look of the app's own keeps what the presets guarantee: text at 4.5:1 or
better against page and tile, four state colours that differ from each other and
from the accent, each at 3:1 or better against the tile, and series colours by
the rules of board-charts.md. Calculate the ratios, do not judge them by eye. The
rest of this section says how to choose and use a preset. Choose it by the design
direction: who looks at the board and where, light or dark, and brand colours.

| Preset | For | Not for: take instead |
|---|---|---|
| control-room | wall screens and HMIs, read from a distance, often under harsh light: dark, few tiles, big numbers | |
| office | desks and laptops, an overview with more tiles and tables: light, soft contrast | |
| daylight | tablets and panels next to the machine, bright halls, outdoors: highest contrast, hard edges | |
| night-shift | wall screens and HMIs in rooms kept dim at night: dark, only the alarm is bright | a lit hall: control-room |
| showroom | boards shown to management or customers on a meeting-room screen or projector: cards with a shadow | daily work at a desk: office |
| scada-grey | panels beside plant operator screens that are grey and show colour only for abnormal states | a board on its own: office |
| portal | boards embedded in a customer's or machine builder's web portal, in its brand colour | boards opened in IronFlock itself: office |
| lobby | reception and visitor screens: glass tiles over a dark picture the user supplies | no such picture, weak panel PCs: showroom |

Look for the direction before you ask for it. It can come from:

- the request, or what the user said earlier;
- the app: its description, and its other boards with their style (a board
  that sits beside them takes their preset unless the user asks for another
  look); an app for an HMI next to a machine, an andon board or a shop-floor
  display points at a wall screen or a panel;
- a brand the user or the app names, with its colours.

When none of these shows the direction, ask the user before you build: in your
reply, together with any other open question, or, where you cannot write to the
user yourself, as your surface's instructions say. Ask once per board, in one
question with concrete choices: the viewing situations, each naming its preset
and whether it is light or dark; an answer that leaves the choice to you; and
room for brand colours. Offer at most four situations, those the app makes
likely, the desk always among them; never list the eight names. `portal` and
`lobby` need a brand colour or a picture's address, which a bare choice cannot
carry: offer them only by saying that the user can write that instead of
choosing. A user who names another situation gets its preset. When the user
does not answer, or leaves the choice to you, take `office`: most boards are
opened at a desk or on a laptop. Ask only for a new board or a restyle (a
change to the look or the layout of a whole board or page), never for a change
that keeps the board's look, such as what one widget shows. An answer, or no
answer, settles the look: do not ask again for that board.

When the user wants a dark board at a desk, or a light one on a wall screen,
take the preset of that theme that is closest to the viewing situation:
`control-room` for dark, `office` for light at a desk, `daylight` for light in
a bright place.

Start from all of the preset's style values (a key marked `-` is left out, and
removed on a restyle), and take its state colours into the widgets. Then change
what the app's own look needs, and check the contrast of every pair you changed.
On a restyle to another preset, the chart series take that preset's series
colours too (board-charts.md, "Colour"): the old ones lose their contrast on
the new tiles. A restyle of an existing board keeps the board's grid (`columns`
and `rows`), because its widgets are placed on it; when it changes `grid_gap`,
recount the cells of every fixed-size widget (board-layout-style.md, "Layout").
When you report the board, say which preset you took and why: the user's
answer, what the request, the app or its other boards showed, or `office`
because nothing showed the direction.

On a preset, brand colours go to the navigation band, the tile border and, as
the accent, to buttons and forms, never to a state; the preset's text, tile and
state colours stay. On the band
(board-interaction.md, "Contrast"), the label takes the preset's text colour or
white, whichever reads better, at 4.5:1 or better, else the band stays neutral.
The tile border takes the brand colour only at 3:1 or better against the page,
and never when it has the hue of one of the preset's state colours (red, amber
or orange, green, and teal where the preset's ok is teal): such a colour goes
on the band only, and your report says that it is close to a state colour.
`portal` is made for this; without a brand colour it keeps its neutral band
and border, and your report says so.

`lobby` needs the `https://` address of a picture the user supplies
(`background_image`, board-layout-style.md). Its see-through tiles take their
contrast from the picture: over a light part (such as `#d8dee8`) a state colour
can vanish. So take it only over a picture no lighter than `#1b2d4f` wherever
tiles sit, draw nothing that carries a state outside a tile, and take
`showroom` when there is no picture or nobody knows that it is that dark.

Their values: the style keys (`-`: left out; `columns` 96 and `rows` 64 in
all), the state colours, and the 1st series colour of charts (the 2nd is
`text_color`; board-charts.md, "Colour"):

| Value | control-room | office | daylight | night-shift | showroom | scada-grey | portal | lobby |
|---|---|---|---|---|---|---|---|---|
| `theme.theme_name` | dark | light | light | dark | light | light | light | dark |
| `background_color` | #0f172a | #f1f5f9 | #ffffff | #0c0a09 | #e2e8f0 | #d1d5db | #ffffff | #1b2d4f |
| `background_gradient_color` | - | - | - | - | #f1f5f9 | - | - | #0b1324 |
| `background_gradient_angle` | - | - | - | - | 180 | - | - | 180 |
| `background_image` | - | - | - | - | - | - | - | the picture |
| `text_color` | #e2e8f0 | #1e293b | #111827 | #d6d3d1 | #0f172a | #111827 | #1f2937 | #f8fafc |
| `tile_background_color` | #1e293b | #ffffff | #f8fafc | #1c1917 | #ffffff | #e5e7eb | #ffffff | #0f172a40 |
| `tile_border_color` | #334155 | #e2e8f0 | #9ca3af | #292524 | #cbd5e1 | #6b7280 | #d1d5db or brand | #cbd5e1 |
| `tile_border_radius` | 8px | 12px | 4px | 6px | 16px | 0px | 6px | 16px |
| `tile_style` | - | - | - | flat | shadow | - | - | glass |
| `tile_style_strength` | - | - | - | - | 40 | - | - | 50 |
| `grid_gap` | 8 | 8 | 8 | 8 | 16 | 6 | 8 | 12 |
| ok | #22c55e | #16a34a | #15803d | #0f766e | #15803d | #0f766e | #15803d | #22c55e |
| warning | #f59e0b | #d97706 | #b45309 | #d97706 | #b45309 | #b45309 | #b45309 | #f59e0b |
| alarm | #ef4444 | #dc2626 | #b91c1c | #ef4444 | #b91c1c | #b91c1c | #b91c1c | #ef4444 |
| idle | #94a3b8 | #64748b | #4b5563 | #78716c | #4b5563 | #4b5563 | #4b5563 | #94a3b8 |
| 1st series | #60a5fa | #2563eb | #1d4ed8 | #818cf8 | #1d4ed8 | #4338ca | #1d4ed8 | #60a5fa |

In every preset the text reads at 11:1 or better against the tiles and each
state colour at 3:1 or better, so they stay legible on cheap screens; in
`lobby` only where the picture behind the tiles is no lighter than its
`background_color` `#1b2d4f`.
