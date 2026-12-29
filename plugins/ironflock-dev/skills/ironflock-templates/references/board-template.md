# board-template.yml

The board is the app's dashboard. The platform installs it into every project the
app is installed in, and binds its widgets to that project's copy of the app's
tables. Developers usually build it in the board editor of the IronFlock studio,
which reads and writes this file. Writing it by hand is fine, and the editor picks
up your version.

Structure is defined by `schemas/board-template/v1.yml`. Each widget's own settings
are defined by its published definition schema (`scripts/widget.py <package>`).

## Which file to read

The board's reference is split by task, so that a change reads only what it
needs. Every task needs this file: its [Anatomy](#anatomy) and
[Literal values](#literal-values), and its [Checklist](#checklist) before you
run the validator. Beyond that, read only the files your task needs: the
table in step 6 of the skill's SKILL.md names them for each task.

What each file holds:

- [board-design.md](board-design.md), [board-route-tree.md](board-route-tree.md)
  and [board-assets.md](board-assets.md): the design rules (the brief, what
  goes where, colours, the look and its presets; the route tree; boards that
  manage assets). They describe boards, pages and widget settings and hold for
  every way a board is built, so their fragments are JSON, which is valid YAML
  as it stands.
- [board-bindings.md](board-bindings.md): valueRef, tableRef, queryParams,
  filters, aggregation, what a binding can and cannot read, buttons in table
  rows and buttons that show by state, the time zone of a plant,
  long texts and large numbers in a table, filter widgets, embedding a web UI the app serves.
- [board-navigation.md](board-navigation.md): the page tree, reachability,
  highlighting, how a link resolves, the navigation patterns.
- [board-forms.md](board-forms.md): the file side of boards that manage
  records: the delete form in YAML, lists and fields that follow another field,
  times in a plant's time zone, forms that wait for the app's answer, the page after a save, uploading files and photos with a form.
- [board-layout-style.md](board-layout-style.md): the grid, fixed-size
  widgets, layering, pages that scroll, pinned tiles, tiles hidden while empty,
  the `style` keys, tile frames, the presets in the file.
- [board-markdown.md](board-markdown.md): widget-markdown placeholders and
  HTML, one record as a card, how a value is shown, figures as cards.
- [board-charts.md](board-charts.md): charts: when a chart and when a card,
  the order of ranked categories, scales, how many series, titles and axis
  labels, the series colours per preset.
- [board-interaction.md](board-interaction.md): the words on buttons, forms,
  confirmations, switches, messages and empty tiles; buttons in table rows and
  buttons that show by state; touch sizes and tiles;
  contrast of controls and brand colours behind text.
- [board-critique.md](board-critique.md): five checks to run once on a
  finished or restyled board before you report it, with one round of
  corrections.
- [board-mobile.md](board-mobile.md): the board for phones in
  `mobile-board-template.yml`: when to ship one, its grid, pages that scroll
  and pinned bars,
  which board a user gets and how links behave, designing for a phone.
- This file: [Anatomy](#anatomy), [Literal values](#literal-values),
  [Designing a board](#designing-a-board) (where the design is written, a
  sketch on a design canvas), [SCADA pages](#scada-pages),
  [AI chat tiles](#ai-chat-tiles),
  [Left to the board editor](#left-to-the-board-editor) and the
  [Checklist](#checklist).

[example-board.yml](example-board.yml) is a complete, valid three-page board. It
has navigation, a data-driven machine menu, route filtering, aggregation and a
latest-per-machine table. Read it before writing your first board.
[example-mobile-board.yml](example-mobile-board.yml) is the same app's board for
phones.

Everything in this file holds for both of an app's boards: `board-template.yml`
for desktops and tablets, and `mobile-board-template.yml` for phones, which has
the same schema and anatomy on a grid of its own (board-mobile.md).

## Anatomy

```yaml
# yaml-language-server: $schema=https://ironflock.com/schemas/board-template/v1.yml
name: machine-monitor                # the app name
widgets:
    - layout_id: temperature         # this widget's id on the board
      package_name: widget-value     # widget type
      version: 1.1.39                # pin the version whose schema you used
      chartconfig:                   # the widget's settings
          title: $str:Temperature
          dataseries:
              - label: $str:Press 1
                unit: $str:°C
                value:
                    valueRef:
                        tablename: measurements
                        column: temperature
                        queryParams:
                            limit: 1
      custom_style:                  # optional: this tile's colours
          tile_background_color: '#e8f5e9'
layout:                              # the home page (route /)
    gridLayout:
        - {id: temperature, x: 0, y: 0, w: 96, h: 64}
style:
    columns: 96
    rows: 64
```

- **`name`**: write the app name. The editor overwrites it with the app name on
  every save anyway. It may only contain letters, digits, spaces, `.`, `_` and `-`,
  and can be at most 40 characters.
- **`layout_id`**: a string that is unique on the board. It appears in URLs, so no
  `/`, `?` or `#`. Use short readable ids such as `temperature-trend`. Quote ids
  that look like numbers (`'1'`), because an unquoted number is not a string and
  the editor would not show the widget.
- **`version`**: set it to the version `widget.py` printed. The board renders
  exactly the pinned version, so it should be the version whose schema you checked
  against. Without a pin, the platform uses the newest version at install time.
- **`chartconfig`**: only properties from the widget's definition schema. Unknown
  keys are silently ignored, so an invented key does nothing.
- **`custom_style`**: `text_color`, `tile_background_color`, `tile_border_color`,
  `tile_border_radius` (e.g. `8px`), `tile_style` (the tile's frame, board-layout-style.md, "Style") and
  `tile_style_strength` for that frame.

Start the file with the schema line shown above, like the other templates. The
editor rewrites the file when someone saves the board: it sorts widgets by
`layout_id` and pins versions, but keeps comments, including the schema line and
any comment above a widget. Older platform versions dropped comments on save, so
re-add the schema line if it has gone missing.

## Literal values

Write every constant in `chartconfig` with its type prefix, the way the editor
does:

| Value | Write |
|---|---|
| text | `$str:Line 3` |
| empty text | `'$str:'` |
| number | `$num:12.5` / `$num:0` |
| boolean | `$bool:true` / `$bool:false` |
| colour | `$str:#4caf50` |

The prefixes matter because:

- **Inside a tableRef `format`, an unprefixed string is a column name.** A constant
  there must carry a prefix. A raw number or boolean in a format makes the whole
  item null.
- **Outside a format, unprefixed values work.** When someone opens the widget in
  the editor and saves, a raw `false` or `0` is stored as `$bool:false` or
  `$num:0` and keeps its value. Studio 3.5.2 and earlier replaced a raw `false`,
  `0` or `''` with the widget's default.
- **The prefix is found anywhere in a string**, not only at the start. Never put
  `$str:`, `$num:` or `$bool:` inside a text such as a markdown body, because
  everything before the prefix would be cut off.

Long multi-line text such as `markdown: |` can stay unprefixed. To leave a setting
unset, omit the key rather than writing `null`.

Boards the editor saved also contain:

- **`'$num:'`, a number field someone cleared.** The board treats it as unset:
  the widget gets no value for the key and uses its own default, and in a list
  that item is `null`. Studio 3.5.7 and earlier read it as 0, so write `$num:0`
  for zero and omit the key for the default. `'$str:'`, by contrast, is a real
  empty text.
- **The settings each dropped widget starts with**, with their text, colour,
  number and boolean values prefixed. They are the
  widget's example (`widget.py <package> --example`), and a `0`, `false` or `''`
  among them is kept as `$num:0`, `$bool:false` or `'$str:'`. Studio 3.5.7 and
  earlier stored those three as `null`.

## Designing a board

The design rules are in three references of their own. They describe boards,
pages, routes and widget settings, and hold for every way a board is built:

- [board-design.md](board-design.md): the brief, what goes where on a page,
  one colour for one meaning, and the look, with the eight style presets.
- [board-route-tree.md](board-route-tree.md): the route tree, how the pages
  and routes follow the entity model (app-architecture.md, "The entities"),
  and how menus and tab bars build their routes.
- [board-assets.md](board-assets.md): the one familiar shape of boards that
  manage assets: the asset types as the main menu, each type's list with a
  "New" button on top, the edit and delete forms, detail and tab pages,
  sub-assets, and the tiling of an asset's page.

Read board-design.md and board-route-tree.md before you place the first
widget, and board-assets.md before a board gets a list, a form or a detail
page of an entity users manage. Their configuration fragments are written as
JSON, which is valid YAML as it stands. This section says how the design goes
into the app's files.

### Where the design is written

The full design goes into the app's `design/board.md` (app-architecture.md,
"The design folder"): the brief, the route tree with what each page shows and
offers, the band plan of each page, the look. The comment header at the top of
board-template.yml, under the schema line, carries the short version (the
brief and the route tree, one line each) and points to `design/board.md`, so
someone who opens only the template in the board editor finds it too. Keep the
two in step.

Answer the questions of the brief (board-design.md, "The brief") in
`design/board.md`, and in the header one line each:

```yaml
# yaml-language-server: $schema=https://ironflock.com/schemas/board-template/v1.yml
# Board of machine-monitor, bound to measurements and machine_status.
# Design: design/board.md (keep both in step).
# Viewers: operators on the wall screen in the hall, from the line (control-room
# preset: dark, few big tiles); the shift supervisor opens it on a laptop too.
# /           is every machine running? the states first, then the temperature
#             and vibration trends and the power draw right now
# /machines   the list; /machines/* one machine's readings and its target speed
# States: RUNNING green, IDLE grey, FAULT red, the same on every widget.
```

Write the route tree (board-route-tree.md) into `design/board.md`, one line
per route with the page's name, what it shows and its main action, and its
short form into the header. Then build the pages one by one, each answering
its line. The video analytics tree of board-route-tree.md, "An example", as it
stands in the header:

```yaml
# /                                  Now: summary strip, snapshot wall, streams needing attention, latest events
# /stream                            Streams: all streams on all devices, "Add stream" (device in the form)
# /stream/<stream>                   Stream: live view, its device, zones table, recent events
#   .../zone                         Zones and lines: click to draw, "New line or zone"
#   .../zone/<zone>                  Zone: draw the zone, edit form, "Delete"
#   .../events                       the stream's events: date filter, events table, crossings charts
#   .../settings                     Stream settings: basic and advanced forms, "Delete stream"
# /detections                        Detections: crossings and occupancy on all devices, events
# /model                             Models: standard and custom models, "Register a custom model"
# /model/<model>                     Model: details, readiness per device
# /model/<model>/settings            custom model settings (custom models only)
# /device                            Devices: the list of devices, when each last reported
# /device/<device>                   Device: detected cameras, the streams it runs, "Remove device"
# /device/<device>/details           technical details (experts)
# Route segments: stream, model and device '2', zone '4'.
```

In `layout`, each type segment is a named page under `subRoutes`, and each
`<key>` is a `'*'` page below it (`stream` → `'*'` → `zone` → `'*'`).
[board-navigation.md](board-navigation.md) has the patterns that turn the
tree into menus and tab bars.

### Sketch it first, when there is a canvas

When the user wants to see the board before it exists, or asks for a mockup or a
design, and your environment has a design canvas (in Claude Code, the Artifact
tool's Design type), draw a wireframe before writing YAML:

- **One artboard per page, 1440 × 960 px.** That is the 3:2 of the default
  96 × 64 grid, so one cell is 15 px. Draw each tile as a rectangle at its grid
  position (`x`, `y`, `w`, `h` times 15), in the preset's tile colour with the
  preset's border on the preset's background, and write into it the widget type,
  the title and the table and column it binds
  (`widget-gauge · Temperature · measurements.temperature`). Signals and gauge
  sections take the state colours.
- **One swatch artboard.** The four board colours and the four state colours as
  labelled squares, each with the style key or the state it stands for.
- **Nothing a widget cannot render.** No typography, shadows, icons or components
  of your own. The artboard is the plan for the grid, not a picture to rebuild in
  widget-markdown.

Show it, take the user's changes on the artboard, then transcribe the approved
artboard tile by tile (`x = left / 15`, `w = width / 15`, rounded to whole cells)
and the swatches into `style` and the widgets' colour keys. Without a canvas, or
when the user did not ask to see the board first, write the band plan in text (as
in board-layout-style.md, "Layout") and go on. The sketch never blocks the work.

## SCADA pages

widget-scada draws one industrial symbol (a tank, pump, valve, pipe and so on) per
widget, stretched to its tile:

- **Find symbols** with `widget.py widget-scada --symbols <word>`, which prints each
  symbol's id, natural size, aspect ratio (height/width) and bindings.
- **Read one symbol's settings** with `widget.py widget-scada --when symbol=<id>`.
- **Give each SCADA position** `aspectRatio: <the symbol's aspectRatio>`,
  `fixedWidth: true` and `fixedHeight: true`, as the editor does. Size it in the
  proportion of its `widgetSize`.
- **Put symbols on a page of their own.** Arrange them like the process, not like a
  tiled dashboard: a SCADA page does not need to fill the screen. Ask the user to
  check the proportions in the board editor, because grid cells are not square.

## AI chat tiles

A board shows no AI assistant in view mode. To let its users talk to an AI
agent, place a widget-aichat: a chat in the tile, with the list of the
viewer's own conversations of this tile, a "New" button and a microphone for
dictation. IronFlock draws the chat.

**Who can chat:** the members of the project, in every chat tile. Somebody who
was only given the app ("Use App") can chat on the app's own board, with the
app's own agents: not with the IronFlock assistant or another app's agent, and
not on a custom or a development board. Anyone else sees the tile disabled. The
project's owner pays the AI credits, whoever chats.

**Limits for people who are not members of the project.** They count for each person
in a project, over all its chat tiles, and an hour and a day are any 60 minutes and
any 24 hours:

| Somebody who was only given the app | a minute | an hour | 24 hours |
|---|---|---|---|
| Conversations started | 10 | 60 | 200 |
| Messages sent | 20 | 400 | 3,000 |
| Openings (`openingPrompt`, below) | 20 | 60 | 200 |
| PDF files sent | no limit | 20 | 60 |

- At most 5 answers run at once, all text files of one message together have at most
  150 x 1024 characters, and all its PDF files together at most 5 MB.
- Beyond a limit the chat says so in a sentence and when to try again. Beyond the one
  for openings the tile shows its `greeting` instead, without an error.
- **Members have none of these limits but one:** 20 openings a minute. A message, and
  each text file attached to it, has at most 150 x 1024 characters, whoever sends it.
- **The microphone** starts at most 30 times a minute and 600 times an hour for each
  account, members too. An hour in talk mode uses about 80, so people do not meet it.

An app for many people who are not members is designed for these limits:

- **No opening on a page that people look at often or only pass through.** Each one counts,
  and the owner pays for it. Give the tile a `greeting`, which costs nothing, and use an
  `openingPrompt` only on a page people open to do the task.
- **One conversation for a round, not one for each record.** With a scope column for the
  record (`extraColumns`), every new record starts a new conversation. Who checks more
  than 60 machines in an hour reaches the limit, so scope the tile to the round or the
  shift there, and let the agent ask for the machine.
- **Large numbers of entries belong in a form**, not in a chat (board-forms.md).
- **Give each person an account of their own.** People who share one share its limits, too.

**The agent's tools run with the rights of the person who chats.** For somebody
who was only given the app, the agent gets no list of the project's devices, no
SQL (`data_access`) and no logs. The app's own functions work, but each call
needs the key of the device it goes to.

**The device key.** For a member, the agent looks the device up in the project's
list. For somebody who was only given the app, it has the key only from one of
these, so choose one before you plan a chat for such people:

- **The address of the page**, the best one for most apps. With each message of the
  person, the agent also gets the address of the page they look at, its path and its
  parameters. So put the key into the address, as in `/machine?device_key=11` or
  `/devices/11`, and say in `system_prompt` where it stands: "The parameter
  `device_key` in the address of the page is the device to use." A list that links to
  the page takes the key from the row's `device_key`, which is the device that wrote
  the row.
- **The agent's instructions**, only for an app made for one project whose devices do
  not change. An app that is installed in several projects cannot know the keys.
- **The conversation**, when people know the key and can say it.

The run of an `openingPrompt` gets no address, because the person has not said
anything yet. For such a person it can call a function only with a key from the
instructions. So let the agent greet and ask first, and call functions from the
person's first message on.

- **`agent`**: the name of an agent in the app's `ai-template.yml` (its key,
  such as `$str:maintenance`). Leave it out, or empty, for the IronFlock
  assistant. An agent that a chat tile talks to needs no `main: true`.
- **`agentApp`**: leave it out. Empty means the app whose table holds the
  conversation row, so the app's own board needs only `agent`. Another app's
  agent is picked in the board editor (see [Left to the board
  editor](#left-to-the-board-editor)).
- **`handle`**: the conversation row. When a user starts a conversation, the
  platform writes one row with its ID into a table of the app, so the app can
  follow the conversation (app-architecture.md, "AI conversations"). The
  platform writes it from the settings stored with the board, not the
  browser, so viewers who may only read the board can chat too. On a custom
  board it writes the row only when the person who last saved the tile
  may write the app's data; otherwise the chat cannot start. Each column
  is written like widget-form's `targetColumn`
  (`{tablename, column, dataType}`):
  - `conversationIdColumn`, **required**: a string column that gets the
    conversation's ID. Without it the chat stays off.
  - `userColumn`, `agentColumn`, `promptColumn`, optional: the account key of
    the user who started it (a `bigint` column, so a binding can filter it
    with `IS CURRENT USER`), the agent's name, and the first message.
  - `extraColumns`, optional: a list of `{targetColumn, value}`. `value` is a
    constant or bound, such as the record the page shows (a `valueRef`
    filtered with `useRoute`). These values are the conversation's **scope**:
    the tile lists only the conversations started with the same values, and
    the app finds them in the `scope` column of `ai-conversations`. It opens
    the viewer's latest one with its messages, so **to let people continue a
    conversation**, bind a scope column to the ID of the thing they come back
    to, such as a session. The agent is not told the scope.
  - All of them are columns of **one table of the app's own
    data-template.yml**, the table of `conversationIdColumn`: no
    `provider_app`, no transform, no system table, and no `device_key` or
    `authid`. The platform skips a column of another table.
  - That table is a plain log of conversations, **not an entity table**
    (no `maintainLatestFlagFor`): there, the scope columns would write a new
    latest row of the entity the page shows and overwrite its state.
- **`fileNamespace`**: a namespace from `files.namespaces` in data-template.yml.
  `default` exists only when none are declared, or when it is declared too
  (app-architecture.md, "Storing files"). The files people attach are then stored
  there, the app finds them in `attachments` of `ai-messages`, and phones and
  tablets show a camera button. For photos the namespace has to take image
  types, such as `image/jpeg`. Only people who may write the app's data can
  store a file. Without the setting the agent sees the files and nothing keeps
  them. The agent cannot listen to a recording: the app's code turns it into text
  (app-architecture.md, "Text from a recording").
- **`talkMode`**, **`talkPause`**, **`followRoutes`**, **`openingPrompt`**: see
  [A chat that leads people through a
  task](#a-chat-that-leads-people-through-a-task).
- **No column can be named `user`**: it is an SQL reserved word, and the
  platform refuses the table. Name it `user_key`.
- **A chat is not a list of messages.** To show conversations or messages
  elsewhere on the board, bind the tables `ai-conversations` and
  `ai-messages`, and mind that they show every user's conversations to
  everyone who can open the board (app-architecture.md, "AI conversations").

A machine page whose chat talks to the app's agent `maintenance` and keeps
the conversations of each machine apart:

```yaml
- layout_id: machine-chat
  package_name: widget-aichat
  chartconfig:
      title: $str:Maintenance assistant
      agent: $str:maintenance
      placeholder: $str:Describe the problem
      greeting: $str:Describe what you see at the machine, and the assistant files a report.
      handle:
          conversationIdColumn: {tablename: machine_conversations, column: conversation_id, dataType: string}
          userColumn: {tablename: machine_conversations, column: user_key, dataType: bigint}
          promptColumn: {tablename: machine_conversations, column: prompt, dataType: string}
          extraColumns:
              - targetColumn: {tablename: machine_conversations, column: machine_id, dataType: string}
                value:
                    valueRef:
                        tablename: machines
                        column: machine_id
                        queryParams:
                            limit: 1
                            filterAnd:
                                - {column: machine_id, operator: '=', value: '2', dataType: string, useRoute: true}
```

The validator checks that the agent is in `ai-template.yml`, that
`conversationIdColumn` is set and a string column, that every handle
column is a declared column of that one table, and warns when that table
has an entity key. It refuses values of the wrong type in the four settings
below.

### A chat that leads people through a task

For a task with fixed steps, such as a check at a machine with a phone in one
hand, the agent can speak first, listen and read its answers aloud, offer
answers as buttons, and open the next page. Four parts work together.

**1. The agent** (ai-template.yml). `ask_user` is a tool the platform gives the
agent of a chat tile, so do not declare it, but say when to use it:

```yaml
check:
  system_prompt: >-
    You lead a technician through the check of one machine. Ask one question at a
    time, in one short sentence, because it is read aloud. When you need a choice
    between a few fixed answers, ask with ask_user and short labels, such as "OK"
    and "Not OK". Ask for the machine first, then whether it is OK. Then call
    finish_check, say in one short sentence that the check is saved, and ask nothing more.
  tools:
    finish_check:
      title: Finish the check
      topic: finish_check
      description: Saves the result of a check and opens its page. Call it once per check, with the answer the technician gave.
      parameters:
        type: object
        properties:
          machine_id: {type: string, description: "The machine, such as press-1"}
          result: {type: string, enum: [OK, Not OK], description: The technician's answer}
        required: [machine_id, result]
      annotations: {readOnlyHint: false, destructiveHint: false, idempotentHint: false, openWorldHint: false}
  max_context_tokens: 32000
  messages_after_summary: 10
  max_iterations: 12
```

**2. The function in the app's code.** It returns an object. The field
`ironflock_route` names the page to open, and the agent never sees it: what the
agent has to know stands in another field. The field counts only at the top level
of the one object the function returns. In a list, in an object inside it or in
JSON text it opens nothing, and the agent reads it as data.

```python
from urllib.parse import urlencode

async def finish_check(machine_id: str, result: str):
    check_id = str(uuid4())
    await flock.append_to_table("machine_checks", {
        "tsp": datetime.now(timezone.utc).isoformat(),
        "check_id": check_id, "machine_id": machine_id, "result": result,
    })
    return {"saved": f"{machine_id}: {result}", "ironflock_route": "/check/result?" + urlencode({"check": check_id})}

await flock.register_device_function("finish_check", finish_check)
```

**3. The tile**, on the page `/check` of the board for phones:

```yaml
- layout_id: check-chat
  package_name: widget-aichat
  chartconfig:
      agent: $str:check
      talkMode: $bool:true
      talkPause: $num:3
      followRoutes: $bool:true
      openingPrompt: $str:Greet the technician and ask which machine they are at.
      handle:
          conversationIdColumn: {tablename: check_conversations, column: conversation_id, dataType: string}
```

**4. The page `/check/result`** on the same board, with widgets that read the
parameter: `{column: check_id, operator: '=', value: check, dataType: string, useFilter: true}`.

- **Answers as buttons.** A question with one answer to choose, 2 to 12 of them,
  stands in the tile as large buttons, and one tap sends the label. A question
  with several answers to tick, and a confirmation, keep a Send button. People
  can always say or type something else, so the agent's instructions must not
  count on the exact label. There is no setting for it.
- **Mark a tool that only adds a row `destructiveHint: false`.** With `true`, or
  with `readOnlyHint: false` alone, the platform asks the person to confirm each
  call before it runs.
- **`talkMode`** shows a large microphone button. One tap starts the
  conversation, a pause sends what was said, and the answer is read aloud and
  stands in large type. It is read in English, German, Spanish, French, Italian,
  Dutch and Japanese; in other languages it is only shown. `talkPause` is that
  pause in seconds, 1 to 5 (1.2 without it): give people who think while they
  speak 3. The speech is billed to the AI credits of the project's owner. The
  button is missing, and people type, without a connection to the speech service,
  on a board that is not opened over HTTPS, and in a browser that cannot record. So
  give the tile a `placeholder` as well.
- **`followRoutes`** opens the page a tool names in `ironflock_route`, after the
  agent has answered, and in talk mode after the answer was read aloud. The route
  is written like a link of a widget: it starts with one `/`, without `//`, `..`,
  `#`, a backslash or a control character. Encode its values with `urlencode`, as above:
  `quote` leaves a `/` as it is, and a route with `//` anywhere is dropped. So is one with
  an encoded slash (`%2F`) in its path: a value that can hold a slash belongs in a
  parameter. Studio leaves its own parameters, such as `editor` and `share`, out of a
  route (the list is in board-bindings.md, "Names Studio keeps for itself"). When a turn has several routes, the last one counts. A spoken conversation ends
  when the page opens.
- **What it does not open:** `/close`, `/invite`, another app's board or a web
  address; a page the board does not have, and on a phone that is the board for
  phones; and a route from a tool that the agent did not call itself but through
  a `delegate:` tool. The browser's console says why only when the board refused a
  page, such as one it does not have. Every other route is dropped before it
  reaches the browser. The app is told in neither case, so try each route in the tile.
- **When it does not open one:** in a turn that ends with an open `ask_user`
  question or a confirmation, and not later either, so the agent must not ask one after
  such a tool; as long as the person has said nothing in the conversation, so an
  opening alone moves nobody; and in a browser tab nobody looks at.
- **A tool that ends a step does two things:** it returns the route, and it tells the
  agent in another field what happened, so that the agent says so in its turn. A person
  whose page stays where it is then still knows that the step is done. **No step may
  depend on a route from the opening:** put the tile on the page where the task starts.
- **Link the page elsewhere, too**, for example from a list of the checks. People
  want to go back to it, and the validator counts only pages that can be reached by
  clicking.
- **`openingPrompt`** lets the agent speak first: when a person opens the tile and
  has no conversation in it yet, the agent runs with this text and its answer is
  the first thing on the screen. It runs only once the tile is on the screen and every
  scope column (`extraColumns`) has a value, and once for each person, tile and scope:
  whoever has a conversation goes on with it. The person does not see the text, but
  it is no secret: every browser loads it with the board, and the app's `ai-messages`
  has it under the role `opening`. So no password, key or internal remark in it. How many
  openings a person can have is in the table above; after that the tile shows its `greeting`.
  `{{variables}}` in it are not filled in. The language of the text sets the language of
  the agent's first turn, so write it in the one people use IronFlock in. The opening is
  shown and not read aloud: in talk mode it stands in large type, and the first tap on
  the microphone starts listening. Each opening is an agent run the project's owner pays,
  also when nobody answers, so do not put it on a page that people only pass through.
  "New" shows the `greeting` instead, so give the tile one as well.
- **All of this works on the app's own board and its development board, with one of
  the app's own agents**, except talk mode, which every chat tile can have. On a
  custom board the tile shows its greeting and stays on its page.
- **For people who are not members of the project**, give the agent the key of the
  device as "The device key" above says. In the example, `finish_check` runs on a
  device that the agent looks up, and only for a member can it do that.
- **The function learns who is asking** from the call context, never from a
  parameter (app-architecture.md, "Knowing who is asking").

The four settings, large buttons for answers, the camera button, `attachments`
and chatting without being a member of the project need IronFlock 1.7.58 or
later, and the four settings widget-aichat 1.2.0 or later.
`scripts/widget.py widget-aichat` lists them.

## Left to the board editor

Some values only exist inside a running platform, and a template cannot know them:

- **`actionApp` / `actionDevice`** in switch and SCADA actions are numeric keys of
  an app and a device. Leave them out, and tell the user to pick them in the editor.
  On a data-bound list of devices, `actionDevice` can come from the `device_key`
  column.
- **`agentApp`** of a widget-aichat that talks to another app's agent. On the
  app's own board, leave it out.
- **Uploaded images** (`useUpload`). Use an image URL instead, or let the user
  upload.

## Checklist

1. Every `tablename` and column exists in data-template.yml (or under
   `provider_app` in a consumed app, such as the built-in `alarms` with its
   tables `alarms` and `alarm_events`), and the app's code actually publishes it.
2. Every chartconfig key comes from the pinned widget version's schema, and every
   constant is prefixed.
3. Bindings (board-bindings.md) sit at the right kind of property (valueRef on single values, tableRef
   on lists), each tableRef has a `limit` and a `format` shaped like its items, and
   aggregations have a complete window. Entity tables are bound with
   `{latest: true}`, and every list of a table with a delete flag (tables,
   sidenavs, navbar items, dropdown options, map markers) filters on that flag
   unless the user explicitly asked to see deleted entities. No transform
   deduplicates or cleans them.
4. The header holds the route tree (board-route-tree.md), and `layout`
   follows it (board-navigation.md): every key segment
   comes after a type segment, a child's pages sit below its parent's key, each
   entity has one page, and its aspects (events, settings, details) are pages
   below it. Every page fills the grid. Every page can be reached from the home
   page by clicking and leads back to it, and every route leads to a page. Every
   page has an entry or a button for `/close`, which closes the board, normally the
   last entry of the main menu (board-navigation.md, "Every page closes the
   board"), and no tile is kept free for a close button. The
   items of every data-driven menu have absolute routes built from the row's
   keys with `format.variables`, never the key column alone. Menus
   pin widget-navbar and widget-sidenav 1.0.26 or later, and no two items of a
   menu share a route; on an older version, no item links to `/` and no item's
   route starts another item's in the same menu.
5. Every widget with a Layout line has its `fixedHeight` or `fixedWidth` and
   enough cells for it (on a page that scrolls and on a pinned tile, enough
   rows without the flag; no flag at all on a pinned tile), and navbuttons
   have no tile border, unless there is a reason to do otherwise
   (board-layout-style.md, "Layout").
6. `design/board.md` holds the board's design and matches the board; the header
   says who looks at the board and where, and which look was chosen.
   `style` holds the app's own look, with the contrast that board-design.md,
   "Pick a look", asks for; brand and accent colours stand only where that
   section allows them. Every state colour means one
   thing on every widget, and nothing else is coloured (board-design.md;
   the `style` keys in board-layout-style.md).
7. In widget-markdown (board-markdown.md), every `{{placeholder}}` has a `data` entry, values in CSS are
   plain CSS values, and the markup has no scripts or event handlers. HTML has no
   blank line followed by a line indented by four spaces or more. No widget-table
   shows a single record: one record is a widget-markdown card. Figures are
   widget-markdown cards with `valueType: $str:number` and a `precision`, live
   readings with `tsp` and `maxLatency`; widget-value only averages or generates
   one readout per value of a column, and widget-label shows only a simple short
   text, such as a heading or a label on a widget-scada drawing (board-design.md,
   "What goes where").
8. A mobile board, when people use the app on a phone (board-mobile.md), has a
   brief and route tree of its own, the entity pages at the desktop board's
   routes, one column of tiles (`w: 48`), touch targets of at least 44 px (7
   rows of 8 px), a bottom bar pinned to the bottom (`pin: bottom`), fitted
   pages (`overflow: false`) only where the content scrolls inside its tile,
   and no `columns` or `rows` in its style.
9. `scripts/validate.py <app-dir>` (run it as SKILL.md shows) reports no errors.
