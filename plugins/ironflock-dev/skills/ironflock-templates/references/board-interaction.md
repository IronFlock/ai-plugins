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
  job ("Maintenance assistant"), never the agent's key.
- **An empty tile says why and what to do**: `emptyText` ("No open alarms") on
  widget-label, widget-table (1.6.0), widget-sidenav (1.1.1) and widget-image
  (1.2.1). Only widget-label shows it while the data loads too, so word it to fit
  both. An empty text (`'$str:'`) shows nothing. widget-table's `emptyCellText`
  stands in cells without a value, a dash by default. A tile that means nothing without data can be hidden instead
  (`hideWhenEmpty`, board-layout-style.md).

## Buttons that follow the data

**A button in every row that writes** is a widget-table column of type `action`
(1.6.0), such as "Release" on an order. A click writes `action.value` (true
without one) into `targetColumn` for the record of that row:

```yaml
keyColumns:                                   # which record a row is; required
    - targetColumn: {tablename: orders, column: order_no, dataType: string}
      values: {tableRef: {tablename: orders, format: {value: order_no}, queryParams: {limit: 50, filterAnd: [{latest: true, column: '', operator: '=', value: '', dataType: boolean}]}}}
columns:
    - type: $str:string
      header: $str:Order
      values: {tableRef: {tablename: orders, format: {value: order_no}, queryParams: {limit: 50, filterAnd: [{latest: true, column: '', operator: '=', value: '', dataType: boolean}]}}}
    - type: $str:action
      header: $str:Release
      targetColumn: {tablename: orders, column: state, dataType: string}
      action: {label: $str:Release, value: $str:released, confirmText: '$str:Release {row}?'}
      values:
          tableRef:
              tablename: orders
              format: {visibleWhen: {value: state, oneOf: '$str:open,planned'}}
              queryParams: {limit: 50, filterAnd: [{latest: true, column: '', operator: '=', value: '', dataType: boolean}]}
```

`keyColumns` and all columns have the same table, filters and limit, so keys and
rows line up. Without the `latest` filter, old versions of a record are rows too
and keep their button. Use `confirmText` for what is hard to undo; `{row}` in it is
the row's value in the first text column, or in the one whose `styling.listRole`
is `$str:title`. `action` also takes `icon` and `color`, and `format.value` gives a row a label of
its own. For more than one value to enter, use an `edit` column and a form
(board-assets.md).

**A button that shows or works only in some states** has a rule: `visibleWhen`
hides it, `enabledWhen` greys it out. Both are `{value, oneOf}`: `value` is bound
to the state, `oneOf` is a comma-separated text of the states in which the rule
holds, compared exactly. An empty value matches nothing; without a list the rule
always holds.

| Where | The rule stands in | `value` is |
|---|---|---|
| widget-table (1.6.0): columns of type `action`, `button`, `edit`, `switch` | the row's `format` | a column of the same table |
| widget-toolbar (1.2.0) | the entry of `tools` | a valueRef |
| widget-form (2.6.0): the button that opens it, not with `openParameter` | the top level | a valueRef |

- **In a row's `format`, `oneOf` needs `$str:`.** Without it the list is read as
  the name of a column, and the whole table does not load.
- **A rule is display only.** The app's code still refuses what is not allowed in
  a state: somebody else may have changed it a second before.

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
default value, and saves when there is none (widget-form 2.6.0). So a scanner that
ends with Enter fills one field after another: put the fields in the order people
scan them, and give a default value to a field nobody scans. In a `textarea` Enter
is a new line. Escape cancels a dialog, after a question if something was entered.

What is typed or scanned during a save does not belong to that entry, and the form
says so. Once the entry is saved, it is not kept; after a refusal the field may
still hold it, so people check the field before they save again. If the save opens
another page, it is dropped without a message. With `autoSubmit` it is saved next.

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
