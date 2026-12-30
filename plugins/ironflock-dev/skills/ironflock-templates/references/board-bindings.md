# Data bindings

This reference covers how a widget of board-template.yml reads the app's data:
valueRef and tableRef, queryParams, filters (the latest row per entity, the
route, filter widgets, the delete flag), aggregation, what a binding can and
cannot read, buttons that write a row or follow a state, times in a plant's time
zone, dates without their year, long texts, large numbers and mostly empty columns
in a table, the filter widgets that set URL parameters and the order of their
choices, and the widget-embed binding that shows a device's web UI. It assumes
the board's anatomy and the literal prefixes (`$str:`, `$num:`, `$bool:`) from
board-template.md, "Anatomy" and "Literal values".

## Binding data

A property can hold a binding instead of a literal. The binding object has exactly
one key and replaces the whole value:

```yaml
value:                   # a single value  →  valueRef
    valueRef: {...}
data:                    # a list          →  tableRef
    tableRef: {...}
```

Use `widget.py` to see each property's type. **valueRef** goes where the schema
says string, number, boolean, color and so on. **tableRef** goes where it says
`array`, never as an element inside a list (`[ {tableRef} ]` is wrong). An object
property never takes a binding; bind its fields instead. Properties marked
`dataDrivenDisabled` take no binding at all.

### valueRef: one value

```yaml
valueRef:
    tablename: measurements    # a table or transform from data-template.yml
    column: temperature        # column id, or a json path: payload.sensor.value
    queryParams:
        limit: 1
```

This gives the newest value of the column after the filters are applied.
`queryParams` is optional (it defaults to `limit: 1`), but when present it needs a
`limit`.

### tableRef: a list

```yaml
data:
    tableRef:
        tablename: measurements
        format:                # one array item per row
            x: tsp
            y: temperature
            pivot: machine_id
        queryParams:
            limit: 500         # 1 to 3000; the newest rows are kept
```

- **`format` is the template for one array item.** It is shaped exactly like the
  `items` of that array in the widget's schema
  (`widget.py <pkg> --path dataseries.data`). For an array of objects it is an
  object. For an array of arrays, such as doughnut `sections`, it is a list.
- **Leaves are column ids or json paths**, or prefixed constants such as
  `iconName: $str:settings`. Only properties of the item are allowed. A path goes
  through objects only, not into a list ("JSON columns" below).
- **Rows arrive oldest first.**
- **`pivot` splits the rows** into one series, gauge or doughnut per distinct
  value. For example, `pivot: machine_id` draws one line per machine. Gauges and
  value tiles split only with `multiChart: $bool:true`, and then read `data`
  instead of `value`. A doughnut becomes one separate chart per value, never
  nested rings; bind the same pivot column on every slice of its format.
- **`limit` is required.** Charts usually want 500 to 3000; a list of entities as
  many as you expect.
- **A list can hold more rows than its `limit`.** The widget is handed the newest
  `limit` rows. A widget with a search field (a dropdown of widget-form, a
  widget-table or widget-sidenav with `searchField`) then lets the database
  search all rows the binding's filters leave, and a widget-table or
  widget-sidenav with `loadOnScroll` reads the rows after the limit as the
  viewer scrolls (the side navigation only with a `sortValue` bound to a column,
  which then orders the whole table). So a list of 5000 assets needs no
  `limit: 3000`: keep it at what the widget shows at first, such as 100. This
  needs an IronFlock release and widget versions that search lists; older ones
  search and show only the loaded rows.
- **`search.minScore` sets how exact that search is**, beside `queryParams`:

  ```yaml
  tableRef:
      tablename: assets
      format: {value: asset_id, displayLabel: name}
      queryParams: {limit: 100, filterAnd: [{latest: true}]}
      search: {minScore: 1}
  ```

  A row is always found when it contains the typed text, without regard to case
  and accents. A row with a similar text, such as a typing mistake ("pumb" for
  "Pump"), is found too when its similarity, from 0 to 1, is at least
  `minScore`. Leave `search` out for names and descriptions (the default is
  0.45). Set `minScore: 1` where only a row that contains the text is right:
  serial numbers, article numbers, IDs. A table sets it per column, since each
  column has its own binding. An aggregated list (`series`) is not searched.

### JSON columns

- **A path reads one field of an object**: `payload.sensor.value`. Bind such a path for each
  value you want to show. A widget-table shows it like the value of any other column.
- **A path cannot pick an entry of a list.** `attachments[0].name` stays empty when a table
  is read, although `attachments` holds a list.
- **A whole json column is not readable in a widget-table.** An object shows as
  `[object Object]`, a list of objects as that text once per entry, and a list of texts as
  the texts without a space between them. A widget-markdown shows the raw JSON.

To show a list, such as the files in `attachments` of `ai-messages`, make a transform that
turns it into rows or into a text, and bind the widget to that. This one gives a row per file:

```yaml
- tablename: attached_files
  private: true                        # the conversations are private as well
  materialize: false
  schedule: "*/5 * * * *"
  sql: |
    SELECT m.tsp, m.message_id, f->>'name' AS file_name, f->>'type' AS file_type
    FROM "ai-messages" m, jsonb_array_elements(m.attachments) f
    ORDER BY m.tsp DESC
  columns:
    - {id: tsp, name: Time, description: When the person sent the file (UTC), dataType: timestamp}
    - {id: message_id, name: Message, description: ID of the message with the file, dataType: string}
    - {id: file_name, name: File, description: Name of the file, dataType: string}
    - {id: file_type, name: Type, description: "MIME type, such as image/jpeg", dataType: string}
```

### queryParams

| Key | Meaning |
|---|---|
| `limit` | Maximum rows, 1 to 3000. Always set it. |
| `windowPeriod`, `windowLength`, `nowMinusPeriods` | Rolling time window, e.g. `hour`, `24`, `0` for the last 24 hours up to now. Periods: `second minute hour day week month year`. The window applies only when **all three** are set. |
| `timeStartParam`, `timeEndParam` | Names of URL parameters (a filter-calendar's `startKey`/`endKey`) whose values replace the window's start and end. They need a complete window. |
| `filterAnd` | List of filters, all of which must match. |
| `series` | Aggregation, see below. |

The order of application is: time window, then filters, then aggregation, then
limit. Never write `timeRange`, `columns` or `swarm_app_databackend_key`; the
platform derives or sets them. `search` is not a query parameter: it stands
beside `queryParams` in the `tableRef` ("tableRef: a list" above).

### Filters

```yaml
filterAnd:
    - column: machine_id
      operator: '='              # quote it: a bare = breaks some YAML parsers
      value: press-1
      dataType: string           # the column's dataType from data-template.yml
```

- **Operators:** `= != <> > >= < <= LIKE ILIKE NOT LIKE NOT ILIKE IN NOT IN IS NULL
  IS NOT NULL IS CURRENT USER`, in uppercase. `IN` takes a list as its value, and
  `IS NULL` and `IS CURRENT USER` take no value.
- **The person viewing the board:** `operator: IS CURRENT USER` keeps the rows
  whose column (string or bigint) is the viewer's account id, the id the platform
  stamps as `authid` on every row a person saves. The data backend fills it in
  for each read, so a widget can show the viewer their own record or their own
  saves; a visitor who is not signed in sees no row. The column must exist on the
  table (or transform) the binding reads, and the operator does nothing in alarms.

  ```yaml
  # The viewer's own user record, e.g. their name in a header label
  - {column: account_id, operator: IS CURRENT USER, dataType: string}
  # Rows the viewer saved through a form
  - {column: authid, operator: IS CURRENT USER, dataType: string}
  ```
- **`dataType` is required in practice.** Without it, the database does not apply
  the filter.
- **Latest row per entity:** on a table with `maintainLatestFlagFor`, this filter
  keeps only the newest row of each entity:

  ```yaml
  - {latest: true, column: '', operator: '=', value: '', dataType: boolean}
  ```

  The newest row is chosen by `tsp` each time the widget reads. On a table without
  an entity key, the filter keeps only the single newest row. Other conditions and
  the time window apply to those newest rows, so an entity whose newest row fails
  them is hidden. It is never replaced by an older row. There is no `latest_flag`
  column, so don't filter on one.

  The filter is live. The widget gets every new row of the table in realtime, in
  under a second, and a new row replaces the entity's previous row in the widget.
  So a table bound with this filter shows the current version of every entity,
  although the table keeps them all. No transform is needed for that, and one
  would only show the same rows later: on its schedule tick, or when the app's
  code refreshes it.

- **From the URL path:** `useRoute: true`, where `value` is the index of the route
  segment. On `/machines/press-1`, segment `'1'` is `machines` and `'2'` is
  `press-1`. See [board-navigation.md](board-navigation.md).
- **From a filter widget:** `useFilter: true`, where `value` is the URL parameter
  name, i.e. a filter-dropdown's `parameterKey`. When the parameter is absent, the
  filter is dropped, so the widget shows everything.
- **To show the parameter or the segment itself as text**, see "Showing a URL parameter
  as text" below.
- **OR logic:** `{combinator: OR, filters: [ ... ]}`.
- **A filter that is off until the user switches it on.** An unset `useFilter`
  parameter removes its predicate, also inside a group. So put the switchable
  predicate into an OR group with the default condition. This table shows the
  records that are not deleted, until a widget-filter-dropdown with
  `parameterKey: $str:show_deleted` and the option
  `{label: $str:Show deleted, value: $str:true}` sets the parameter:

  ```yaml
  filterAnd:
      - combinator: OR
        filters:
            - {column: deleted, operator: 'IS NULL', dataType: boolean}
            - {column: deleted, operator: '=', value: false, dataType: boolean}
            - {column: deleted, operator: '=', value: show_deleted, dataType: boolean, useFilter: true}
  ```

  With the latest filter in the same list, this is the live list of current
  records: a row with `deleted: true` removes its entity from the widget the
  moment it arrives, because the newest row per entity is picked first and this
  condition hides it afterwards. An older, undeleted row never comes back. Bind
  lists, menus and tables of records to the table this way, not to a transform.

- **Every list of a table with a delete flag filters on it.** When a table has a
  delete flag (a boolean `deleted` column, the column a delete form writes,
  board-assets.md), every widget that lists its entities hides the
  flagged ones: tables, sidenavs, navbar items, the options of a dropdown or of
  a form's dropdown field, markers on a map, any list. This holds for every list
  on the board, not only the one next to the edit form. Leave the filter out, or
  make it switchable as above, only where the user explicitly asks to see
  deleted entities.

### Aggregation

`series` makes the database compute one value per group instead of returning raw
rows:

```yaml
queryParams:
    limit: 3000
    windowPeriod: day
    windowLength: 7
    nowMinusPeriods: 0
    series:
        method: AVG              # AVG SUM COUNT MIN MAX FIRST LAST
        bucket:                  # a fixed interval: always for COUNT and SUM over time; otherwise omit for automatic
            length: 1
            period: hour         # second minute hour day week
```

The roles come from the format:

| Format | Result |
|---|---|
| `x: tsp` | A time series. Buckets are automatic (sized to the widget's width) or fixed by `bucket`; COUNT and SUM need a fixed bucket, at most 2,000 per window (board-charts.md). |
| `x: <other column>` | One value per category over the whole window. No `bucket`. |
| `pivot: <column>` | Each group aggregated separately, e.g. one line per machine. |
| every other column leaf | Aggregated with the method. |

Rules, which the validator enforces:

- Aggregation needs a complete time window. Without one, raw rows come back
  silently.
- `AVG` and `SUM` need numeric columns. `tsp` can only be counted: `y: tsp` with
  `COUNT` is the number of records.
- On a valueRef, aggregation means one value over the whole window. It needs
  `limit: 1` and no bucket. Example: readings today is
  `column: tsp, series: {method: COUNT}` with a 1-day window.
- There is one method per series. To show average and maximum, add two series.
- Transforms cannot be aggregated (see below).

## What a binding can and cannot read

You can read:

- **The app's own tables:** every column, plus `device_key` (the publishing device)
  and `authid`, which exist on every table. That includes tables and transforms
  marked `private: true`: users can't reach those directly, but the app's own
  board can. Users see whatever the board shows, so show only what they should see.
- **Transforms (SQL views):** only `limit`, `offset` and `filterAnd` work. There is
  no time window, no aggregation and no latest filter. The limit keeps the view's
  first rows, and the widget gets them in reverse order: a view ordered newest
  first arrives oldest first. board-charts.md, "Order", says how to order a
  ranking.
- **`error-logs`:** the app's error log, with columns `tsp msg user_message source
  level device_key scope recipient time_zone`. `source` is `app` for what the app reports with
  `report_error` and `system` for the platform's own errors, and `user_message` is
  the text for operators. A widget-toast shows the app's reports with `message`
  bound to `user_message`, `type` to `level` and `tsp` to `tsp`, all three
  filtered on `{column: source, operator: '=', value: app, dataType: string}`.
  The toast pops up only when message, type or tsp change (from widget-toast
  1.2.0), so without `tsp` the same report sent twice in a row shows once.
  The toast knows the types `success`, `error`, `info` and `warning`; `report_error` sends `error`,
  `warning`, `info` or `debug`, and the toast shows `debug` as `info`. SDK versions
  before 1.10.0 sent `warn` for `warning`, which the toast shows as `info` too.

  **Messages for one line or one person:** every toast shows every report unless its
  filters choose. `report_error` can say what a report is about (`scope`, such as the
  line's ID) and whom it is for (`recipient`, the account ID); both stay empty when it
  does not (app-architecture.md, "Messages for one line or one person"). Add the same
  filters to message, type and tsp:

  ```yaml
  # what is for everyone, and what is for the person viewing the board
  - combinator: OR
    filters:
        - {column: recipient, operator: IS NULL, dataType: string}
        - {column: recipient, operator: IS CURRENT USER, dataType: string}
  # on /line/*: only this line's
  - {column: scope, operator: '=', value: '2', dataType: string, useRoute: true}
  ```

  Use both filters: with `scope` alone, going from one line's page to another's pops up
  the last old report of that line. A report without a `scope` fails the last filter. Where the page should show those too,
  put it into an OR group with `{column: scope, operator: IS NULL, dataType: string}`.
  These filters choose what a tile shows and protect nothing: whoever can open the
  board can read every row. `time_zone` holds the zone to show the report's time in:
  bind a table's `timeZone` to it. The three columns need an IronFlock release that has
  them.
- **`ai-conversations` and `ai-messages`:** the app's AI conversations, which
  only the platform writes (app-architecture.md, "AI conversations"). Bind
  `ai-conversations` with `{latest: true}` and a filter on `deleted`. **A
  widget bound to them shows every user's conversations to everyone who can
  open the board**, so bind them only when that is intended. They are
  private: only the app's own board reads them, never a user's own dashboard
  or a share link. Neither can be a form's or a toolbar's target.
- **Another app's table:** add `provider_app: <app name in lowercase>` to the ref,
  and list that app under `consumes` in data-template.yml. Only that app's shared
  tables and transforms can be read. Its private ones are not shared.
- **The project's alarms:** `provider_app: alarms`, with `alarms` or `*` under
  `consumes`. `alarms` holds one row per version of an alarm; bind it with
  `{latest: true}` (entity key `alarm_key`) for the current state of each alarm,
  and filter on `deleted` like on any entity table: a deleted alarm keeps a
  last row with `deleted` true.
  `alarm_events` holds one row per status change, oldest first like every
  table. The validator knows both tables' columns (app-architecture.md,
  "Reading another app's data"). Neither can be a form's or a toolbar's target:
  only the platform writes them. A board reads production alarms, also while
  the app runs in development.

  ```yaml
  tableRef:
    tablename: alarm_events
    provider_app: alarms
    format: {time: tsp, alarm: display_name, status: to_status, device: device_name}
    queryParams:
      limit: 100
      windowPeriod: day
      windowLength: 1
      nowMinusPeriods: 0
  ```

There's no arithmetic, ratio, join or derived column in a binding, and no widget
computes those either. When a widget needs one, add a transform to
data-template.yml that computes it in SQL and bind to the transform. The same goes
for "latest value per machine, summed", or anything else that combines rows in a
way the aggregation table above cannot express. A transform reaches the board
on its schedule tick, or at once when the app's code calls `refresh_transform`
after writing the tables it reads (app-architecture.md, "Reading and writing
state with the SDK"). A filter on the table needs neither, so use a transform
only for what no filter can do. The current
row of each entity and the hiding of deleted records are filters (see above),
never a transform.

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
is `$str:title`. `action` also takes `icon` and `color`, and `format.value` gives a
row a label of its own. For more than one value to enter, use an `edit` column and a form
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
| widget-navbar (1.4.0) and widget-sidenav (1.3.0): an entry of the menu, `visibleWhen` only | the entry of `navItems`, or `format` when a table fills the menu | a valueRef; in `format` a column of the same table |

- **In a `format`, `oneOf` needs `$str:`.** Without it the list is read as
  the name of a column, and the whole table or menu does not load.
- **A rule is display only.** The app's code still refuses what is not allowed in
  a state: somebody else may have changed it a second before.

## Times in a plant's time zone

When viewers sit in other zones than the machines, `timeZone` shows a time in the
plant's zone. It takes an IANA name (`Europe/Berlin`), `UTC` or `GMT`, as a literal
or bound to a text column beside the time. An offset or an abbreviation (`+01:00`,
`CET`) has no effect.

`showTimeZone` says when the zone's short name (`CET`, `GMT+5:30`) stands beside the
time: `auto`, which is the default, only for viewers whose own clock shows another
time at that moment, `always`, or `never`. A date without a time of day never has
one. Leave it at `auto`, and use `always` where a time is passed on, such as in a
report. Before the versions in the last column the name is always there. Give a
table column about 75 px more for it, except with `never`.

| Widget | Where `timeZone` stands | `showTimeZone` and `showYear` |
|---|---|---|
| widget-table (1.6.0) | the row's `format`: a column, or `$str:Europe/Berlin` | the column's `styling` (1.7.0) |
| widget-markdown (1.1.5) | the `data[]` entry | the same entry (1.2.0) |
| widget-value (1.2.2) | the top level, for the subtitle | the top level (1.3.0) |
| widget-linechart (1.8.3), widget-statehistory (1.1.2) | `axis`, one zone per chart | `axis` (1.9.0 and 1.2.0) |
| widget-form (2.6.0) | a `datetime` field, which also reads what is typed in that zone (board-forms.md, "Dates and times in a plant's time zone") | the same field (2.7.0), `showTimeZone` only |

The day and week buckets of an aggregation still begin at the viewer's midnight.

**Dates without the year:** `showYear: $str:auto` leaves the year out while it is the
current one, with the separator beside it: `dd MMM yyyy HH:mm` reads `23 Dec 17:31`,
and `23 Dec 2025 17:31` for a year ago. It suits narrow lists of recent events and
works without a `timeZone` too. Keep `yyyy` in the format: a format without it never
shows a year, so an entry of last December looks like one of this December. The
default, `always`, writes what the format says.

## Long texts, large numbers and empty columns in a table

`columns[].styling.longText` (widget-table 1.6.0) is `wrap` for names, notes and
messages people read in full, or `ellipsis` to keep one line per row and show the
full text on demand; without it a text longer than its column is cut off without a
sign. With `horizontalOverflow` on, or the width `auto`, the column grows with its
text, so give it a `styling.width`. `styling.thousandsSeparator: $bool:true` groups
the digits of large amounts as the viewer's language does (not of order numbers or
years); so does `data[].thousandsSeparator` in widget-markdown (1.1.5). In a
`timestampFormat`, `MMM` is the month's short name in the viewer's language.

`columns[].hideWhenEmpty: $bool:true` (widget-table 1.7.0) leaves out a column, with
its header, while no row has a value in it, such as a note or an error text that is
rare. It appears with the first value.

## Words for codes, and tables that end after a whole row

An app stores codes (`in_progress`), people read words. `columns[].styling.valueMap`
(widget-table 1.8.0) says which word stands for which value, in the format of
`stateMap`, with no comma or colon in a value or a word:

```yaml
- header: $str:State
  type: $str:state
  styling:
      width: $str:160px                # room for the box and the word
      stateMap: "$str:'open': '#2563eb', 'in_progress': '#d97706', 'done': '#16a34a'"
      valueMap: "$str:'open': 'Open', 'in_progress': 'In progress', 'done': 'Done'"
```

- It works in `string`, `number`, `boolean`, `state` and `button` columns; for a
  `boolean` list `true` and `false`. A `state` column then shows the word beside its
  colour, so it needs no second column with the state.
- **Only what people see changes.** Filters, links, rules such as `visibleWhen`,
  `stateMap` and what a button writes keep using the stored value.
- A value without an entry shows as it is, so a forgotten code is visible. With an empty
  word (`'none': ''`) the cell shows nothing.
- Do not store the words themselves, and do not make a transform for them.
- Text and button columns sort by the word, numbers and booleans by the value, a
  `state` column in the order of its `stateMap`.

`wholeRows: $bool:true` at the top level (widget-table 1.8.0) ends a table or list after
a whole row, with a shadow where more rows follow, instead of cutting the last one in
half. Set it on tables that are longer than their tile, above all on a wall screen,
where nobody scrolls.

## Filter widgets

Filter widgets set URL parameters for other widgets to read:

- **widget-filter-dropdown:** set `parameterKey: $str:machine`. Each widget it
  should filter needs a filter with `useFilter: true, value: machine`.
- **widget-filter-calendar:** set `startKey` and `endKey`. Each widget it should
  filter needs `timeStartParam` and `timeEndParam` with those names, plus a
  complete time window, which serves as the default range.

**The order of the choices.** A bound list shows them as the rows arrive, oldest
first. `sortValues: $str:asc` or `$str:desc` orders them by the text people see, or by
`sortValue` where the choices have one, usually a column of the row:

```yaml
parameterKey: $str:order
sortValues: $str:desc                  # the newest order first
data:
    tableRef:
        tablename: orders
        format: {label: order_no, value: order_no, sortValue: created_at}
        queryParams: {limit: 200, filterAnd: [{latest: true, column: '', operator: '=', value: '', dataType: boolean}]}
```

Numbers go by size and dates by time; choices without a value come last. `sortValue`
alone changes nothing here, other than in a widget-sidenav. A list with more than ten
choices can be searched by typing, without a setting, so do not split a long list
only to make it shorter.

| Widget | `sortValues` | `sortValue` |
|---|---|---|
| widget-filter-dropdown (1.2.0) | the top level | a choice in `data` |
| widget-toolbar (1.3.0) | the entry of `tools`, a dropdown | a choice in `options` |
| widget-form (2.7.0; `sortValues` alone from 2.6.0) | the dropdown field | a choice in `values` |

A field of a form can filter the list of another field the same way
(`parameterKey`, board-forms.md, "Lists and fields that follow another field").

### Showing a URL parameter as text

- **The record the parameter names:** bind its name, or its key, with the filter
  `useFilter: true`, as the other widgets of the page do. This is the usual way: people read
  "Press 1", not a key.
- **The filter shows its own value.** A widget-filter-dropdown, a widget-filter-calendar and
  a widget-toolbar tool with a `parameterKey` show what is chosen, so a page with one of
  them needs no second text.
- **The bare value** is filled in only inside the `format` of a tableRef: a constant with
  `{{name}}` takes the parameter `name`, and one with `{segment-1}` the first segment of the
  path. The table only has to have a row. In a widget-markdown:

  ```yaml
  markdown: 'Period: **{{chosen}}**'
  data:
      tableRef:
          tablename: devices                       # any table with at least one row
          format: {label: $str:chosen, value: '$str:{{period}}'}
          queryParams: {limit: 1}
  ```

  All of the card's `data` comes from this one binding, so give the text a card of its own.
  Without the parameter in the address the card shows `{{period}}` as it is written, so use
  it only on a page that is always opened with the parameter.
- **In a widget's own texts `{{name}}` is not the parameter**, such as the `text` of a
  widget-label, a `title` or the `markdown`.

### Names Studio keeps for itself

Studio keeps these 13 URL parameter names for itself in a board's address:
`editor`, `chrome`, `testerview`, `ticket`, `share`, `ownertransfer`, `install`,
`ailayout`, `ph_distinct_id`, `ph_session_id`, `ph_ts`, `_ga` and `_gl`. Studio
takes them out of everything a board supplies: a filter, a link of any widget, also
one from a column of a table, and the page a tool of an agent names. A form in a
widget that would send one of them is not sent.

- **Never name a parameter like one of them:** a filter's `parameterKey`, a calendar's
  `startKey` or `endKey`, a switch or a tool of a toolbar, the `parameterKey` of a
  table's edit column, a form's `openParameter`, a field's `parameterKey`, or a
  parameter in a link. The filter would never get its value. The validator refuses
  them. A column of a table may have such a name; only the parameter may not.
- **A link of a widget cannot act on Studio.** It cannot open a shared board with its
  `share` token, hide Studio's frame with `chrome=off`, open an editor, or open the
  install dialog of an app: the app's page opens, the dialog does not. So write no
  such link, and tell the user when they ask for one.

## Embedding a web UI the app serves

A device's own web page (a live view, a machine's HMI) reaches the board through
the remote-access tunnel of its port: the app writes the tunnel's URL into the
device's row of an entity table (app-architecture.md, "Web UIs on the device"),
and a widget-embed on the device's page reads it:

```yaml
webUrl:
    valueRef:
        tablename: devices                   # maintainLatestFlagFor: [device_id]
        column: ui_url
        queryParams:
            limit: 1
            filterAnd:
                - {latest: true, column: '', operator: '=', value: '', dataType: boolean}
                - {column: device_id, operator: '=', value: '2', dataType: numeric, useRoute: true}
```

- Put it on the `*` page of a device list (board-navigation.md, pattern 2), whose items' routes are
  built from `device_id` (app-architecture.md, "Devices that register themselves"). The starter app's board in `assets/app-template/` has this page.
- Set `multiEmbed: $bool:false`. With `multiEmbed: $bool:true`, `data` takes a
  tableRef with the format `{url: ui_url, title: device_name}` and shows every
  device's page side by side, which suits a handful of devices.
- **An address that follows the page or a record** (widget-embed 1.2.2): `{{name}}`
  in `webUrl` or `data[].url` takes the entry of `variables` with that label
  (`{label: $str:order, value: <valueRef>}`), URL-encoded, and a path segment that
  is exactly `*` takes the segment at the same position of the board page's
  address. Both work only behind the host. Older versions load such an address as
  written, and from 1.2.2 on a `*` that is meant literally is `%2A`.
- A development run writes the URL of its own tunnel (its label ends in `-dev`),
  which only users with the Develop privilege on the device can open, unless its port
  is switched Public.
