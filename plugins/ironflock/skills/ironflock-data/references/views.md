# Boards and charts in the chat

How to show a board of a project, or one chart you compose from its data,
inside the conversation: when a view helps, `show_board`, the steps of a
chart with `describe_chart_types` and `show_chart`, bound data or rows,
the limits, refusals, and what the answer says.

The three tools exist in the IronFlock cloud only. On an appliance, and for
a project reached through the cloud with an `instance`, they are not
offered: answer in text there, and when the person wants to see a board,
`get_dashboard_image` gives you a picture of it.

## When a view helps

Show a view when:

- the person asks to see a board, a page of one, or asks you to "show" a
  figure;
- the answer is figures over time (a course, a trend, a day's output per
  hour) or across categories (per machine, per cause, per shift), which a
  chart makes clear at a glance where a list of numbers does not;
- a board of the project already shows what they ask about: show that board
  rather than composing a chart of the same data.

Answer in text, without a view, when:

- the answer is one figure, a few figures, a yes or no, or a list of names;
- the person asked for the number itself, the SQL, or a table to copy;
- you know that the client shows no views (Claude Code, a terminal) and the
  person did not ask for one: the link alone is then the way to the board.

A view never replaces the answer. Write the figures that answer the
question in text as well, briefly, with their units and time range.

## The view is the person's, not yours

- You do not see the view. Do not describe how it looks, and do not call
  `get_dashboard_image` to check a board you showed; look only when the
  person asks how it looks or says something is wrong.
- Not every client shows views. Some show a picture of the board, or a
  chart's rows as a table; some show only your text. So every answer gives
  the link from the result (`studio_url`).
- A view only shows. Nothing in it changes anything in IronFlock. When the
  person wants to change a board or act on a machine, that happens in
  Studio, or through the tools of `ironflock-fleet` with their agreement.
- A view reads with the rights of the person's sign-in or key, in this one
  project, and only the installed apps' data. What they may not read, it
  does not show.

## Show a board

1. `list_dashboards` for the project; `search` narrows it by name. Pick the
   board by its display name and take its `dashboard_key`. When several
   could be meant, name them and ask.
2. Call `show_board` with `swarm_key` and `dashboard_key`.
   - Leave `board` out (it means `auto`): the phone board in the
     conversation, and the board that fits the space in full screen. Write
     `mobile` or `desktop` only when the person asks for one of them.
   - `page` opens a page other than the home page, named as
     `get_dashboard_image` reports a board's pages (`"line 1"`,
     `"devices/12"`). Without it the board opens on its home page.
3. Answer with the board's name, the page, and the `studio_url`. Say that
   the chat's full-screen button shows the larger board.

A board that does not exist and one the person may not read are answered
alike, as not found: say that you could not find it, and offer the boards
`list_dashboards` lists.

## Compose a chart

1. **The data.** `get_schema` for the project, or for the app you know holds
   the data. Note the table or transform, its columns, and the
   `databackend_key` of the app's data. Use only names it lists.
2. **Bound or rows.** Decide as the next section says.
3. **The type.** `describe_chart_types` with `swarm_key` lists the chart
   types the chat draws now, each with what it shows and when to use it.
   Pick one by the shape of the data. Then call `describe_chart_types`
   again with that `widget_type`. Its answer has:
   - `settings`: the type's settings (its `config`) as a JSON Schema;
   - `how_to_bind`: how to bind data, and the bounds of a chart;
   - `guidance`: the rules for a good chart (title, scale, order, how many
     series, colours), under a preface that says how they apply in the
     chat. Follow it.

   Read the answer for every chart: types, versions and rules change with
   IronFlock releases.
4. **The settings.** Write `config` as JSON, shaped as `settings` describes
   it. Settings you leave out take their defaults; settings the type does
   not have are refused.
5. **The call.** `show_chart` with `swarm_key`, `widget_type`, `config` and a
   `title` that names what is measured, of what ("Output, line 2").
6. **The answer**, as the last section says.

### Bound or rows

| The data | What to do |
| --- | --- |
| A table or transform of an installed app, and the person wants it current | Bind it. The chart is live: it updates as new rows arrive. |
| A figure only a query gives (a ratio across columns, a join, per shift, top N), and it should stay live | A chart cannot bind a query. Save the query as a transform first ("Transforms: when to save one" and "Save a transform" in SKILL.md, with the person's yes), then bind the transform. |
| A result you already have, for example from `execute_sql`, for a one-off question | Carry the rows: write them into the list setting itself. The chart is a snapshot and does not update; say so in the answer, with the time the data is from. |

How a binding is written:

- `{"tableRef": {...}}` stands in place of a setting that is a list, and
  `{"valueRef": {...}}` in place of a single value, each alone in its
  object. An object setting never takes a binding: bind its fields.
- A `tableRef` holds `swarm_app_databackend_key` (the `databackend_key`
  from `get_schema`), `tablename`, `format` (one item of the list, its
  leaves column names) and `queryParams` with a `limit` of 1 to 3000.
  A rolling time range is `windowPeriod`, `windowLength` and
  `nowMinusPeriods` together in `queryParams` (`"hour"`, `24`, `0`: the
  last 24 hours).
- A `valueRef` holds `swarm_app_databackend_key`, `tablename` and
  `column`.
- Only the installed apps' data can be bound: not an app's development
  data, not a table the app keeps private, and the data of at most 10 apps
  in one chart.

How values are written in `config`:

- A constant is the plain JSON value: `"bar"`, `5`, `true`. Only inside a
  `tableRef`'s `format` are constants written `"$str:bar"`, `"$num:5"` and
  `"$bool:true"`, because there a bare text names a column. The `guidance`
  comes from the rules for app boards and writes every constant in that
  form; in `config`, outside a `format`, drop the prefix.
- Colours, sizes and other style settings take a plain value
  (`"#2563eb"`, `"12px"`) and are never bound. The chat sets the light or
  dark look, so give each series its colours.
- A chart in the chat has no calendar (`timeStartParam` and `timeEndParam`
  are refused), and shows no images, links or buttons.

A line chart bound to a table, for the last 24 hours (the names of the
settings are those of `widget-linechart`; take them from `settings`):

```json
{
  "swarm_key": 42,
  "widget_type": "widget-linechart",
  "title": "Temperature, press 3",
  "config": {
    "subTitle": "°C, last 24 h",
    "axis": {"timeseries": true, "yAxisLabel": "Temperature (°C)"},
    "dataseries": [{
      "label": "Temperature",
      "type": "line",
      "borderColor": "#2563eb",
      "backgroundColor": "#2563eb",
      "data": {"tableRef": {
        "swarm_app_databackend_key": 123,
        "tablename": "measurements",
        "format": {"x": "tsp", "y": "temperature"},
        "queryParams": {"limit": 3000, "windowPeriod": "hour", "windowLength": 24, "nowMinusPeriods": 0}
      }}
    }]
  }
}
```

With rows instead, `data` is the list itself:
`"data": [{"x": "Press 1", "y": 412}, {"x": "Press 2", "y": 388}]`.

## Limits

A chart holds at most:

| What | At most |
| --- | --- |
| Series | 24 in a chart; with a pivot anywhere, 4 in each data series |
| Distinct pivot values written in the settings | 24 |
| Columns of a table | 50 |
| Slices in one row of a doughnut | 12 |
| Rows carried in the settings | 20,000 list items in all, and 256 KB of settings |
| Rows of one binding that are drawn | 3,000 |
| Points along one line of a grouped series | 2,000 |
| Apps whose data one chart binds | 10 |
| Title | 200 characters |

A `tableRef` in place of one of these lists counts as its `limit`, so give
it a limit within the bound (24 for series, 50 for columns, 12 for a
doughnut row, 4 for series with a pivot). Data can still make more than the
settings promise, for example a series grouped by a column with many
distinct values. The chart then draws the first ones up to the limit and
says so in a note in the chart. Keep within the limits from the start:
aggregate in SQL or in a transform, show the top N, or use a table.

## When `show_chart` refuses

A refused chart is not shown, and the result says why in one sentence. It
names the setting by its path (`config.dataseries[0].data.tableRef...`) and
what to write instead.

- **A setting is wrong.** Correct exactly that setting as the sentence says
  and call `show_chart` again. Do not switch to another chart type for it.
- **Too much.** More series, columns, slices, list items or bytes than a
  chart takes: aggregate, show the top N, bind the data instead of carrying
  it, or use a table.
- **The data backend or table.** "does not exist in this project" or "has
  no table or transform": check the `databackend_key` and the name in
  `get_schema`. "keeps ... private": the app keeps that data to itself;
  tell the person, and do not look for another way to show it.
- **The type.** "not available in the chat at the moment" or "does not draw
  the version": use another type that fits the data.
- **No views or charts here.** "Views are not available here" or "Charts
  are not available here": answer in text.

After two refusals of the same chart, stop and answer in text with the
figures, and say that the chart could not be shown.

## The answer

Write, in text:

- what the view shows: the board and its page, or the chart's title, with
  the time range;
- for a chart, whether it is live or a snapshot of the rows you had;
- the figures that answer the question, when you have them;
- the link from `studio_url`. For a board it opens the same page in
  Studio. For a chart it opens the project in IronFlock, not the chart
  itself: say so.
