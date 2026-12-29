<!-- Adapted from the skills ux-copy and accessibility-review of the design plugin, version 1.2.0, and from the frontend-design plugin, version 1.1.1, both by Anthropic, under the Apache License, Version 2.0; this file is under the same licence. Changed by Record Evolution GmbH in 2026: rewritten for the settings of IronFlock board widgets. The licence text and the notice are in LICENSE-APACHE-2.0.txt and NOTICE in the folder of the skill ironflock-templates (IronFlock/ai-plugins), and at https://www.apache.org/licenses/LICENSE-2.0 -->
# Boards people act on

The words, sizes, tiles and contrast of what people click. The forms are in
board-assets.md, colours and presets in board-design.md.

## Words

- **A button says what its click does**: verb and object ("Save limits";
  the verb alone if the title names the object), never "Submit", "OK"
  or "Reset". In German the object comes first ("Grenzwerte speichern").
  widget-form `buttonLabels.submitLabel`, `buttonLabels.resetLabel`,
  `formButtonStyle.label`. No `save` icon (a floppy disk) as
  `formButtonStyle.iconName`; `$str:none` (2.6.0) leaves the icon out of a
  button with text.
- **One word for one thing** on every page: menus, titles, buttons,
  widget-table `columns[].header`, messages.
- **A form's `title` names the task** ("New machine"). In a dialog it is the
  headline and the round button's name. From widget-form 2.6.0 on, title and
  `subTitle` take the record's name as `{{name}}` from `variables` ("Remove
  {{machine}}?"), and the dialog shows `subTitle` too.
- **Field labels** (`formFields[].label`) name the value and its unit
  ("Maximum temperature (°C)"), never a column name. `description` says
  what the user cannot know: the range, a format, what follows. `required`
  only on what the record needs; with `validation`, a `validationMessage`
  that says what to enter.
- **A delete states its consequence.** The delete form of board-assets.md,
  with what follows, as a fact, in the `description` of a `formFields`
  entry of type `section`, which writes nothing ("It leaves every list. Its recorded data is
  kept."). Write "cannot be undone" only when nothing brings it back. After
  the delete, `submitNavigationRoute` opens the list.
- **A switch acts at once.** Use widget-switch only where switching back
  undoes the action. A command that cannot be undone stays off the board,
  and the user is told why. Bind `dataseries[].value` to the state the
  device reports, so a failed command shows as the switch going back.
- **A message says what happened and what follows** ("Press 3 stopped: oil
  pressure low. Line 2 waits."). widget-toast shows `message` and
  `type` from rows the app writes. No codes, table or service names, no
  apology, no "Try again": say what the user can do.
- **A chat tile says what to tell the agent.** Boards have no assistant in
  view mode; a widget-aichat is how users talk to an agent there. Its
  `greeting` says what to tell the agent and what it does with it ("Describe
  what you see at the machine, and the assistant files a report."), its
  `placeholder` the task ("Describe the problem"), its `title` the agent's
  job ("Maintenance assistant"), never the agent's key. For people with no hand
  free it can listen, read its answers aloud and offer them as buttons
  (board-template.md, "A chat that leads people through a task").
- **An empty tile says why and what to do**: `emptyText` ("No open alarms") on
  widget-label, widget-table (1.6.0), widget-sidenav (1.1.1), widget-image
  (1.2.1) and widget-linechart (1.10.0). Only widget-label shows it while the data loads too, so word it to fit
  both. An empty text (`'$str:'`) shows nothing. widget-table's `emptyCellText`
  stands in cells without a value, a dash by default. A widget-markdown has
  `missingRecord` for it ("One record at a time" below). A tile that means
  nothing without data can be hidden instead (`hideWhenEmpty`,
  board-layout-style.md).

## Buttons that follow the data

- **A button in every row that writes**, such as "Release" on an order, is a
  widget-table column of type `action` (1.6.0): a click writes `action.value`
  into `targetColumn` of the row's record. `keyColumns` names the record, with
  the table, filters (`latest` too) and limit of the columns. `confirmText`
  asks before what is hard to undo.
- **A button for some states only** has a rule `{value, oneOf}`, the bound state
  and a comma-separated list: `visibleWhen` hides it, `enabledWhen` greys it
  out. It stands in a widget-table row's `format` (1.6.0; `oneOf` needs `$str:`
  there, or the table does not load), an entry of widget-toolbar `tools`
  (1.2.0), or a widget-form with a button (2.6.0). It is display only: the app's
  code still refuses what is not allowed.

The YAML of both is in board-bindings.md ("Buttons that follow the data").

## One record at a time

For a queue that people work off one by one, such as approvals on a phone, no list is
needed: a card (widget-markdown) shows the newest open record, a widget-toolbar below it has
large buttons for the answers, and after a tap both show the next record.

- **The table is an entity table** (`maintainLatestFlagFor`), with a column for the state.
- **Every binding of the card and of the toolbar reads the same rows**: the same table, `limit: 1`
  and the same filters, `{latest: true}` and the state that is still open, and
  `IS CURRENT USER` where everybody has a queue of their own. Then the card and the buttons
  always mean the same record.
- **The toolbar's `sharedColumns` carry the record's key**, bound with that query. Each
  button writes the new state through its `targetColumn`:

```yaml
size: $str:big
sharedColumns:
    - targetColumn: {tablename: requests, column: request_id, dataType: string}
      value:
          valueRef:
              tablename: requests
              column: request_id
              queryParams:
                  limit: 1
                  filterAnd:
                      - {latest: true, column: '', operator: '=', value: '', dataType: boolean}
                      - {column: state, operator: '=', value: open, dataType: string}
tools:
    - {label: $str:Approve, buttonValue: $str:approved, targetColumn: {tablename: requests, column: state, dataType: string}}
    - {label: $str:Reject, buttonValue: $str:rejected, targetColumn: {tablename: requests, column: state, dataType: string}}
```

The saved record no longer passes the filter, so the next one takes its place at once. A tap
counts for the next record only when it has been on the screen for 0.7 seconds, so nobody
decides on a record they have not seen. Up to IronFlock 1.7.57 the card can stay empty, or show
the old record, for some seconds after a tap.

**Build no guard of your own against fast taps.** From widget-toolbar 1.3.1 on, a press within a
second after another press on the same button does nothing, so a double tap writes once. Another
button of the toolbar is not held back: a "Stop" right after a "Start" counts. The row buttons of
a widget-table rest for a second after a write.

**After the last record** the buttons are grey, and the card needs a text. In a widget-markdown
that is `missingRecord` (1.3.0): its `text` takes the card's place while its `value` is empty.
Bind `value` to the record's key, with the same query as the rest of the card:

```yaml
missingRecord:
    text: $str:Nothing is waiting for your approval.
    value:
        valueRef:
            tablename: requests
            column: request_id
            queryParams:
                limit: 1
                filterAnd:
                    - {latest: true, column: '', operator: '=', value: '', dataType: boolean}
                    - {column: state, operator: '=', value: open, dataType: string}
```

Where the queue is a list, `emptyText` of the widget-table says it. A widget-markdown has no
`emptyText`, and a widget-table no `missingRecord`.

## Sizes on a board people touch

Only for touch screens. A finger needs 48 CSS pixels (8 to 9 mm on a 10 to
11 inch tablet). Set widget-form `formButtonStyle.size` `large` and
`fieldLayout.density` `comfortable`, widget-switch `size` `big`,
widget-navbutton `style.fontSize` 20 or more, widget-sidenav
`style.fontSize` 22, and on widget-table edit columns
`columns[].styling.fontSize` `24px`.

Give a button's tile `fixedWidth` and `fixedHeight`, a switch's
`fixedWidth`: their cells are then `cell_size` (12) px on every screen. Per
axis the tile needs ceil((control + 16 + grid_gap) / cell_size) cells, at
the default gap of 8 ceil((control + 24) / 12): 10 × 10 for the large round
button; for a large button with text 7 rows and ceil((label + 112) / 12)
columns, about 9 px per character. Recount them when `grid_gap` changes. A
"New" button on a list gets its own band above the list, not over its
items.

## A form in a dialog has no frame

A widget-form with `formButton: $bool:true` opens in a dialog: its tile shows
only the button, or nothing at all when it opens on `openParameter`. Give
that tile a transparent background and border in the widget's
`custom_style`, so the button stands on the board without an empty card
around it and the tile of a form that opens on a parameter is invisible:

```yaml
custom_style:
    tile_background_color: transparent
    tile_border_color: transparent
```

This holds for every form in a dialog: the "New" button, the red Delete
button, and the edit and delete forms opened from a table. Keep the frame
only where the user asks for one. A form shown in its tile
(`formButton: $bool:false`) keeps the preset's tile, like any other card.

## Keyboard and barcode scanner

In a form, Enter goes to the next empty text, number or secret field without a
default value, and saves when there is none (widget-form 2.6.0). For a scanner that
ends with Enter, put the fields in the order people scan them, and give a default
value to a field nobody scans. In a `textarea` Enter is a new line.

## Contrast

- Text needs 4.5:1 (from 24 px, or 19 px bold, 3:1), state colours, icons
  and field outlines 3:1; the presets meet this (`lobby` only over a dark
  picture, board-design.md).
- A brand colour behind text needs 4.5:1 with that text: widget-sidenav
  and widget-navbutton `style.backgroundColor` with `style.color`, a
  widget-navbar's `custom_style.tile_background_color` with
  `custom_style.text_color`. As widget-form `accentColor`, 3:1 against
  the tile.
- The Delete button and its dialog take the alarm red as
  `formButtonStyle.bgColor` and `accentColor`: `#b91c1c` on daylight,
  showroom, scada-grey and portal, `#dc2626` on office, `#f87171` on
  control-room and night-shift, `#fc8181` on lobby. Leave
  `formButtonStyle.color` unset on a button with text; the widget picks
  black or white.
