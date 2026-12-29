---
name: ironflock-templates
description: "Build IronFlock apps: their architecture (edge containers that keep all state in the app's tables through the ironflock SDK, the board as the central UI, device web UIs embedded through tunnels), the interview and entity model an app starts from, a starter app, and the integration files in the app's .ironflock/ folder, with a validator. These are board-template.yml (widgets, data bindings, pages, layout), data-template.yml (tables and transforms), env-template.yml (parameters), port-template.yml (remote-access ports) and ai-template.yml (AI agents). Use this whenever you create, design, refactor or change an IronFlock app or its edge code, add or change a board, dashboard or widget, bind a widget to live data, add a table or column, expose a parameter or port, or define an app's AI agent or write its skills (procedures, fault codes). Also use it when the user mentions IronFlock, Reswarm or a .ironflock folder. To change a widget's own code (the @ironflock/widget-* packages), use ironflock-widgets instead."
metadata:
  mcp-tools: list_projects list_project_apps list_dashboards execute_sql check_app_status get_app_logs get_device_logs get_dev_dashboard_image get_dashboard_image
  min-api-version: 2.1.2
allowed-tools: Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/*), Bash(uv run --frozen ${CLAUDE_SKILL_DIR}/scripts/*)
---

# IronFlock apps and their templates

An IronFlock app is a container, or a Docker Compose stack, that runs on every
device the app is installed on, plus a `.ironflock/` folder that plugs it into the
platform. The containers talk to the platform only through the `ironflock` SDK,
and keep the app's state in its tables. The board, the app's central UI, is bound
to the same tables live, so the edge code and the UI never call each other. A web
UI that a container serves itself is reached through the port's remote-access
tunnel and embedded in the board.
[references/app-architecture.md](references/app-architecture.md) has the rules,
and `assets/app-template/` is a starter app that follows them.

### Release the starter from CI

For IronFlock Cloud, open the app's settings and add a trusted publisher. Select the provider, enter the repository path and choose an online build device. The registering account needs RELEASE on the app and DEVELOP on that device. For the starter's GitHub workflow set the workflow restriction to `.github/workflows/release.yml` and the ref to `refs/tags/v*`. Set the repository variable `IRONFLOCK_APP_KEY` to the numeric app key. Push the source to the app's configured repository before tagging it. The workflow builds its `master` branch by default. Set the reusable workflow input `branch` if the app uses another branch. Pushing a tag such as `v1.2.0` requests that version on the selected device.

For GitLab.com, register the project and its build device in the same settings. Include the [GitLab tag job](https://github.com/IronFlock/workflows/blob/a9df1084bb3765bbde69ed43f0ba75d35161b1e1/templates/gitlab/publish-app.yml) and set `IRONFLOCK_APP_KEY` in the project's CI variables. Both jobs verify the CLI signature and exchange their job identity for a short-lived credential. The Releases tab links each architecture to its CI run.

When a user installs the app in a project, the platform reads the `.ironflock/`
files. Each file is optional and independent:

| File | What the platform does with it |
|---|---|
| `data-template.yml` | Creates the app's tables in the project's database. The app fills them through the SDK. |
| `board-template.yml` | Installs the app's board (dashboard): widgets bound to those tables, laid out on pages. |
| `mobile-board-template.yml` | Installs the app's board for phones, next to that board: pages, widgets and layout of its own on a finer grid ([references/board-mobile.md](references/board-mobile.md)). |
| `env-template.yml` | Renders a parameters form per device or device group. Values reach the app as environment variables. |
| `port-template.yml` | Lists the ports the app serves, offered as remote-access tunnels. An install switches those of http and https ports on; a tcp or udp port starts off until a person switches it on. |
| `ai-template.yml` | Registers the app's AI agents with the IronFlock assistant and the board's chat tiles (widget-aichat). |
| `skills/<name>/SKILL.md` | App skills: instructions an agent of `ai-template.yml` loads only when a task needs them ("App skills" in app-templates.md). |

Give every `topic:` tool a human-readable `title` and `annotations`, following
"Tool titles and annotations" in app-templates.md. Check the handler's actual
effects: `readOnlyHint: true` only for reads; changing tools declare
`readOnlyHint: false` and whether they can delete, overwrite or act on hardware
(`destructiveHint`), whether repeating them has the same effect (`idempotentHint`),
and whether they interact beyond a closed local system (`openWorldHint`). These
are developer assertions, not a safety guarantee. Keep markings consistent for
every alias of the same topic across all agents; annotate the target tools,
never a `delegate:` tool. Recheck the markings whenever the handler changes.

Each file has a JSON Schema in `${CLAUDE_SKILL_DIR}/schemas/<name>/v1.yml`, the same
file that is published at `https://ironflock.com/schemas/<name>/v1.yml`. Every field
in it is described.

## Workflow

1. **Read before writing.** Look at the app's `design/` folder, when it has one,
   at the existing `.ironflock/` files and at the app's code. The code shows what the app actually publishes (`publish_to_table` calls)
   and which functions it registers (`register_device_function` calls). The templates
   have to agree with it. If templates already exist, run the validator (step 7)
   once before changing anything, so you can tell findings that were already there
   from ones you introduce. Before you design an app, write its edge code or change
   how its parts talk to each other, read
   [references/app-architecture.md](references/app-architecture.md).
2. **Ask before you build or refactor.** A new app, and a refactor (a new
   purpose, new entities, a new way the parts talk to each other), start with a
   short interview, before the first file. "Understanding the app first" in
   [references/app-architecture.md](references/app-architecture.md) has the
   questions: how much the user codes, what the app is for and what it gives
   its users, which entities it deals with and how each one is identified, and
   the follow-ups those answers call for, such as how its users sign in
   ([references/app-users.md](references/app-users.md)). Ask only what the request leaves
   open, all in one message, and wait for the answers. When the request already
   answers everything, write your understanding down in a few lines (users,
   goal, entities with their keys) and go on; the user corrects it at the
   cheapest moment. The answers go into the app's `design/` folder (step 3). A
   small change to an existing app needs no interview.
3. **Start a new app from the starter.** For a new app in an empty folder (or one
   holding only `.git`), scaffold it:

   ```bash
   python3 ${CLAUDE_SKILL_DIR}/scripts/new_app.py <app-name> --dest <dir>
   ```

   `<app-name>` is the app's name in IronFlock. The copy is a working app: a
   program that reads a machine (simulated) on every device, keeps each device's
   state and readings in tables, applies the limit users set on the board, and
   serves a live view that the board embeds, plus an AI agent with one app
   skill that diagnoses a machine. Keep its structure and replace its
   example: the data source in `read_machine()`, the tables, the board, the live
   view, the agent and its skill, and the `TODO:` texts in `README.md` (the app's description for its
   users), `CLAUDE.md` and the `design/` folder. `design/` holds the app's
   architecture and design documents: its purpose and users, the architecture,
   the entity model, the board's design and the decisions ("The design folder"
   in app-architecture.md). Rewrite each one for this app before the first
   template, and keep them current from then on. Delete what the app does not
   need, such as the live view and the port-template when it serves no web
   page, or `ai-template.yml` and `.ironflock/skills/` with the
   `current_reading` device function when it has no AI agent. Never scaffold over an existing app, including the demo app IronFlock
   puts into a new app's repository: use the starter's files as the reference
   for changing the app's own, and ask before replacing demo code. Such an app
   is new all the same, so give it a `design/` folder shaped like the
   starter's.
4. **Entities first, then the tables.** The entities from the interview are the
   app's model ("The entities" in app-architecture.md): one entity table per
   entity, keyed by an id the app generates for each asset users create (its
   name is a column, never the key), or by the key the hardware reports for
   what devices find, and tables of readings and events that carry those keys. For each entity, decide who writes it (the devices, the
   board's forms, a service) and what users do with it on the board: see it in
   a list, create it, change it, delete it. A board can only show what a table
   in `data-template.yml` holds, so design or extend the tables before the
   board. If the code doesn't publish the data yet, say so and change the code
   too. Write the model into `design/entities.md` and the tables with their
   writers into `design/architecture.md`. For each table, decide whether users of the app should work with it
   directly. Mark tables that only hold the app's internal details
   `private: true` (app-templates.md explains when).
5. **Design the board before you write it.** Read
   [references/board-design.md](references/board-design.md). Decide who looks
   at the board and where, what question each page answers, what people look for
   first, and which look is this app's own: the board's present one, that of the
   product it wraps, the user's brand, or one made for its users from the
   preset of the viewing situation. Apps should not all look the same. When
   nothing shows the direction, ask the user once, as "Pick a look" says. Then lay out the route tree
   with [references/board-route-tree.md](references/board-route-tree.md), before
   any page gets a widget: the pages follow
   the entity tree (a type segment and a key segment per entity, a child's
   pages below its parent's key, one page per entity, its events, settings and
   expert details as pages below it), and the brief decides what home answers
   and what each page shows. Write those decisions, the route tree one line per
   page, into `design/board.md`, and their short form into the board's comment
   header ("Designing a board" in
   [references/board-template.md](references/board-template.md) shows both).
   The interview decides which boards the app gets: a desktop board, a
   mobile board or both, confirmed by the user, one by default. A mobile
   board has a brief and a route tree of its own for the jobs people do on a
   phone, and the entity pages at the same routes:
   [references/board-mobile.md](references/board-mobile.md). The two boards
   are designed and changed independently, each for the people who use it
   (board-mobile.md, "Two boards, two kinds of use").
   Every entity users manage gets the shape that
   [references/board-assets.md](references/board-assets.md) describes (read it
   before a board gets a list, a form or a detail page of one): its list (a
   widget-sidenav as the way to
   each one, a widget-table as the overview) bound to the entity table itself,
   a "New" form that opens in a dialog on top of the list, and a detail page
   with the edit form and delete. One record shown rather than edited (an
   asset's current settings) is a widget-markdown card laid out in HTML, never
   a widget-table with one row. Figures are widget-markdown cards too, with
   formatted values; widget-value only averages readings or generates one
   readout per value of a column, and widget-label only shows a simple short
   text, such as a heading or a label on a widget-scada drawing. When the user
   wants to see the board before it exists and your environment has a design
   canvas (in Claude Code, the Artifact tool's Design type), sketch the pages
   as wireframes there first, as "Designing a board" in board-template.md
   describes. Otherwise write the band
   plan in text and go on.
6. **Write the file.** For the board, read
   [references/board-template.md](references/board-template.md) (its anatomy,
   literal values and checklist) and then only the references your task needs:

   | Task | Read only |
   |---|---|
   | Build a board from scratch | in this order: board-design.md, board-route-tree.md, board-assets.md when users manage entities, "Designing a board" in board-template.md, [references/example-board.yml](references/example-board.yml), board-navigation.md, board-bindings.md, board-layout-style.md, board-markdown.md, board-charts.md for every chart, board-forms.md and board-interaction.md when users create, edit or delete records or switch something, and board-critique.md, then board-look.md to look at the result before you report |
   | Change what one widget shows (table, columns, filters, time window, aggregation) | board-bindings.md; for a widget-markdown also board-markdown.md; for a chart also board-charts.md; for a table, a time or a time zone also board-design.md ("What goes where") |
   | Add a widget to a page | board-design.md ("What goes where"), board-bindings.md, board-layout-style.md, board-markdown.md for an HTML card, and board-charts.md for a chart or board-interaction.md for a form, a switch or a button |
   | Add a page or change a menu | board-route-tree.md, board-navigation.md, board-layout-style.md |
   | Let users create, edit and delete records | board-assets.md, board-forms.md, board-interaction.md, board-navigation.md, board-bindings.md |
   | Restyle or re-layout a board | board-design.md ("One colour, one meaning", "Pick a look"), board-layout-style.md, board-charts.md ("Colour") when the board has charts, board-interaction.md for a touch screen, and board-critique.md, then board-look.md to look at the result before you report |
   | A card with several values, or one record shown | board-markdown.md, board-bindings.md |
   | A SCADA page | "SCADA pages" in board-template.md, board-layout-style.md, board-bindings.md, board-navigation.md |
   | A form whose entry the app's code checks and may refuse | board-forms.md ("Waiting for the app's answer"), "Answering what the board writes" in app-architecture.md |
   | Buttons in the rows of a table, or a button that shows only in some states | board-bindings.md ("Buttons that follow the data"), board-interaction.md |
   | A filter dropdown or a date range | board-bindings.md for wiring, board-layout-style.md for placement and the tile background |
   | Show a device's web UI | board-bindings.md ("Embedding a web UI the app serves"), board-navigation.md |
   | Know who the users are: roles, who is signed in on a page the app serves itself, people's names, a sign-in of the app's own, inviting people from the board | [references/app-users.md](references/app-users.md), "Answering what the board writes" in app-architecture.md |
   | Let board users talk to an AI agent (widget-aichat), by voice, with answers as buttons, or so that it opens pages of the board | "AI chat tiles" in board-template.md with "A chat that leads people through a task", then "AI conversations" in app-architecture.md for the conversation row, the tables, the code and who is asking; "ai-template.yml" in app-templates.md for the agent |
   | Store files from the app's code, or read files people uploaded | "Storing files" in app-architecture.md |
   | Turn a recording into text (a voice note, a handover) | "Text from a recording" in app-architecture.md |
   | Build or change the board for phones (`mobile-board-template.yml`) | board-mobile.md and [references/example-mobile-board.yml](references/example-mobile-board.yml), then the references of the task as for the desktop board, and board-look.md with a `mobile` page |

   All of them are in `references/`; "Which file to read" in board-template.md
   says what each one holds. Choose widgets with
   [references/widget-catalog.md](references/widget-catalog.md), and look up
   each chosen widget's exact properties (see below). For the other four files
   and the app skills, read
   [references/app-templates.md](references/app-templates.md) and the file's
   schema.
7. **Validate, fix and repeat until there are no errors:**

   ```bash
   python3 ${CLAUDE_SKILL_DIR}/scripts/validate.py <app-dir>
   ```

   It checks every template against its schema, the rules the platform otherwise
   reports only at install time, and each board widget against the widget's
   published schema. It checks both boards, the mobile one on its own grid.
   Each finding names the file, line and path. If it reports a
   missing module, run it as `uv run --frozen ${CLAUDE_SKILL_DIR}/scripts/validate.py <app-dir>`,
   or install `pyyaml` and `jsonschema` as its message says. Warnings are judgment calls. Read each one
   and fix it unless it is deliberate. The validator has its own test suite, so a
   clean run is enough; there is no need to seed mistakes to test it.
8. **Report** what you created, the entities and their tables, which look you
   chose and why, which tables and widgets connect, which design documents you
   wrote or changed, and anything the app's code still has to do. Tell the user
   they can open the board in IronFlock's board editor to adjust it visually. The
   editor reads and writes the same `board-template.yml`, and
   `mobile-board-template.yml` for the board for phones. For a new app, add how
   to get it running: push it to the app's repository in IronFlock and run it on
   a device from the IDE. The http(s) ports of that development run get tunnels
   that are private to its developers, who open them from the IDE's
   side menu; the URL the app writes for the board is the run's own, ending in
   `-dev`. Its tcp and udp ports start off. Name every port that a person has to
   switch: a tcp or udp port on, the port of the app's own sign-in Public.

## Checking the app on a device

In a hosted IronFlock IDE working copy, use the `ironflock-dev-run` skill for
builds, build output, app logs and status, and to apply a changed
`data-template.yml` or a changed `ai-template.yml` or skill to the app's
development environment. Use the workspace MCP connection and explicit
`stage: "DEV"` for the app's logs and status.

For an installed release, select the instance before looking up a project. Name it in the findings and in any requested change. Use the cloud connection without an `instance` selector for cloud work. For a paired appliance through the cloud, use the online, cloud-enabled appliance’s identifier from the instance list, as a string, on every related call. On a direct appliance connection omit the selector. Project and device keys are local to each installation; resolve them again when the target changes. Ask if the target is ambiguous.

This plugin comes with the `ironflock` plugin and its connection to IronFlock.
When its tools are there, check an installed release of the app without leaving
the session: `check_app_status` for its state on each device and whether its
data arrives, then `get_app_logs` for the app's own log when it is not running
or its data does not arrive, then `get_device_logs` when that log is empty,
which means the container never started. Read the state before the logs, never
show log lines to the user, and explain the cause in your own words.

## Widget schemas

Every widget is an npm package whose `definition-schema.json` defines exactly what its
`chartconfig` may contain. Read it before configuring the widget, because property
names differ between widgets and change between releases:

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/widget.py widget-linechart            # outline of all properties
python3 ${CLAUDE_SKILL_DIR}/scripts/widget.py widget-linechart --path dataseries
python3 ${CLAUDE_SKILL_DIR}/scripts/widget.py widget-linechart --example  # a working config
python3 ${CLAUDE_SKILL_DIR}/scripts/widget.py widget-scada --symbols tank      # find SCADA symbols
python3 ${CLAUDE_SKILL_DIR}/scripts/widget.py widget-scada --when symbol=cylindrical-tank
```

The outline marks `dataDrivenDisabled` (cannot be bound to data), enums, defaults and
conditional fields. `--example` prints plain values. In a board template the same
config needs the literal prefixes described in board-template.md and the data
references described in board-bindings.md.

## IronFlock documentation

This skill covers the templates and how an app is built. For the rest of the
platform, look things up in the documentation at <https://ironflock.com/en/docs/>.
Don't answer from memory, because the platform changes faster than your training
data. Look it up when the task or the user's question involves:

- an SDK function, its options or its errors beyond what app-architecture.md shows,
  or the REST API;
- what users do in IronFlock: projects, connecting devices, installing apps, app
  settings, updates, privileges, alarms, boards in Board Studio, the AI assistant;
- remote access, tunnels, SSH and host access;
- developing and shipping an app: the cloud IDE, Git integration, releases, the App
  Store, pricing and billing;
- file storage, network shares, data from other apps, LoRaWAN, the collector apps;
- deployment options (cloud, appliance, private cloud), proxies, certificates,
  security and access control.

How to look something up:

1. Fetch <https://ironflock.com/llms.txt>. It lists every English docs page in
   sidebar order, each with a one-line description and a link to the page's
   Markdown.
2. Fetch the Markdown of the pages that match. Any docs URL has one: drop the
   trailing slash and add `.md` (`…/docs/app-development/data-backend/` →
   `…/docs/app-development/data-backend.md`). Links inside it point to other
   pages' Markdown.
3. When you pass on something from the docs, give the user the page's URL (the
   same path with its trailing slash, without `.md`).

For the syntax of the `.ironflock/` files, this skill's schemas and the validator
are authoritative. The docs explain what the files do, but some of their examples
lag behind, for instance older ones that omit required fields. If the docs and
this skill disagree on a template, follow the skill and mention the difference.
For SDK signatures, the SDK page links each SDK's README on GitHub, which is the
complete reference.

## Principles

- **The user's flow comes first, never the code's convenience.** Users only do
  what makes sense to them for what they want to get done. When a limit would
  make them do something illogical, remove the limit: change the code, the
  table, the data model, the SDK call or the widget (ironflock-widgets), even
  when that breaks old settings or an earlier design decision. Never pass the
  limit on to the user, and never offer a workaround flow as an option or as a
  decision for the user: simpler code, less work and keeping an earlier rule
  are no reasons for one. When a principle below and a logical flow seem to
  conflict, change the design until both hold; if they cannot, the flow wins,
  and `decisions.md` says which rule gave way and why. A workaround flow shows
  itself as the same value entered twice, two saves or two steps for one
  intent, a field for a concept the user does not have (a "type" when the app
  has one, a "connection" where the user knows only a machine), a rule the user
  has to know ("an empty list means all"), or leftovers the user deletes by
  hand. app-architecture.md, rule 8, has the rule.
- **Keep the app's state in its tables.** Devices write what they measure and the
  state they are in, the board writes what users decide, and each device follows
  that with `subscribe_to_table`, which also delivers what was saved while the
  device was offline. Neither side calls the other, nothing polls, and app code
  never touches the SDK's connection or sessions. app-architecture.md has the rules
  and the code patterns.
- **The design folder is the app's memory.** Every app keeps its architecture
  and design in `design/`: purpose and users, architecture, entity model,
  board, decisions. A new app gets it from the start. Read it before changing
  an app, and update the documents a change makes wrong in the same change (a
  table, an entity, a page or route, a parameter, port or device function);
  a choice between alternatives gets a dated entry in `decisions.md`. The
  documents say what holds now; README.md stays the description for the
  people who install the app. app-architecture.md, "The design folder", has
  the rules.
- **The entities are the app's backbone.** An app is shaped by what it deals
  with: a camera app by IPCs, cameras, streams, sources and AI models, a vehicle
  app by cars, drivers, routes and drives. Get that list, each entity's
  identifying key and the relations right before anything else, because every
  table, page and form, and most of the code, follow from them. Each entity gets
  its own entity table, keyed by what identifies it, and an entity users manage
  gets a list, a "New" form in a dialog, and a detail page with edit and delete
  on the board, all bound to the entity table itself. app-architecture.md, "The
  entities", has the rules.
- **Assets are identified by a generated id, never by their name.** The entity
  table of an app's assets is keyed by an id column (`camera_id`), and the
  name is an ordinary column users can change. The app generates the id when
  the asset is created (the "New" form in a hidden key field, code with a
  UUID); users never type it. Child tables, readings, filters and routes all
  use the id (`/camera/<camera_id>`, never `/camera/<name>`), and lists, menus
  and titles show the name. Only what devices find keeps the key the hardware
  reports (`device_id`, a serial number). app-architecture.md, "The entities",
  has the rules.
- **An entity table shows its current state live, without a view.** A table with
  `maintainLatestFlagFor` is a history: a change is a new row, a delete is a new
  row with `deleted: true`. A widget bound to that table with the
  `{latest: true}` filter and a filter on `deleted` shows exactly the current,
  undeleted entities, and follows every change in under a second: a new row
  replaces the entity's row, a deleting row removes it. Never add a transform to
  pick the newest row per entity or to hide deleted rows. A transform reaches
  the board on its schedule tick or when the app's code refreshes it, so it
  would only make the board late. app-architecture.md, "Entity tables", has the
  rules.
- **A master list reads the asset table, never a view.** The widget that lists
  the assets of a type is that type's master list: the widget-sidenav or
  data-driven widget-navbar that leads to each asset, and the overview
  widget-table. Bind it to the entity table itself, with `{latest: true}` and
  the filter on `deleted`, so that an asset created with the "New" form shows
  up in the list, and a deleted one leaves it, in under a second. A list bound
  to a transform changes only on the transform's schedule or when the app's
  code refreshes it, while the board's forms write the table directly, so users
  would create or delete an asset without seeing it happen. This holds even when a
  view with more columns exists: bind other widgets to the view, never the
  list. A status overview from a view (each asset's state and counts) is a
  second widget next to the master list, never instead of it and never where
  users open, edit or delete an asset. Nested lists are no exception: the table carries the keys of every
  entity above it.
- **A list's item routes are absolute, built from the keys in its row.** Every
  data-driven menu builds each item's route from its row's keys
  (`route: $str:/stream/{{stream}}` or `$str:/stream/{{stream}}/zone/{{zone}}`
  with `variables` bound to the key columns, board-route-tree.md, and
  board-navigation.md, patterns 2 and 3), never from the key column alone. A relative route replaces the last
  segment of the current address, so it only works on the type's page and the
  asset's own page: on an asset's tab page it opens a page that does not
  exist, and the list highlights nothing.
- **Refresh a transform through the SDK when a board needs the result of a write.**
  Wait for the write or batch to finish, then call `refreshTransform` in
  JavaScript (`refresh_transform` in Python) once per affected transform.
  For a board form, the app container following the table can make the call
  after applying the change. Keep the existing cron interval for periodic
  updates. Shortening it to make a board respond to a write adds recurring
  ticks even between writes. See [Reading and writing state with the SDK](references/app-architecture.md#reading-and-writing-state-with-the-sdk)
  for materialized and plain views.
- **Deleted entities stay out of every list.** When an entity table has a delete
  flag (its `deleted` column, the column a delete form writes),
  every widget that lists the table's entities filters on that flag: the
  widget-table, the widget-sidenav, a navbar's items, the options of a dropdown,
  the markers on a map, any list. Show deleted entities only where the user
  explicitly asks for them (a "Show deleted" switch, a recycle bin, an audit
  view).
- **Users delete what registered itself.** Edge code often registers its
  device, or the gateways it finds, in a `devices` or `gateways` table at start.
  A device can never unregister itself, because nothing can tell a device that
  is offline from one that was scrapped. So that table always has a `deleted`
  column, the device list on the board always has a delete icon or button, and
  nothing ever deletes or expires an entry automatically. Key the table by a
  column the device writes (`device_id`), not by `device_key`, which a
  board-written row cannot set. The registration row at start writes
  `deleted: False`, so a device that comes back reappears.
  app-architecture.md, "Devices that register themselves", has the rules.
- **Reach a device's web UI through its tunnel.** Declare the port in
  port-template.yml, write the URL from `getRemoteAccessUrlForPort` into a table,
  and bind widget-embed to it. Never hard-code a device's address, port or URL.
- **Users have IronFlock accounts, or the app signs them in itself.** An app takes one
  of the two ways, and the design names it. With IronFlock accounts, every save on the
  board carries the account id, the roles are the app's own, and its code checks them. A
  page the app serves itself reads the signed-in person with a function of the SDK.
  A sign-in of the app's own cannot use the private tunnel: the port has to be switched
  Public, the app then checks every request and every websocket itself, and the README
  tells the installer to switch the port. app-users.md has the rules.
- **One colour, one meaning.** The look's four state colours mark ok,
  warning, alarm and idle, with the same value on every widget. The board's chrome
  stays quiet, what people click may take one accent colour, chart series take
  board-charts.md's series colours, and nothing else is coloured. board-design.md, "One colour, one
  meaning", has the rules and the key each widget takes its colours from.
- **Bind, don't paste.** If a value lives in a table, bind the widget to it with a
  data reference. Pasted numbers go stale the moment the board is installed.
- **The route tree follows the entity tree and the intended UX.** Decide the
  pages before the widgets. Every entity users open has a type segment and a
  key segment (`/stream/<stream>`), the key segment holds the entity's id,
  never its name, a child's pages continue below its parent's
  key (`/stream/<stream>/zone/<zone>`), never two keys in a row, and each
  entity has one page that every link to it opens. Home answers the app's
  goal, an entity's events, settings and expert details are pages below it, an
  entity that belongs to no other is a root (`/model/<model>`), and a nested
  type users go to directly also gets a list at the top (`/zone`). The
  project's devices (the IronFlock IPCs, a `devices` or `gateways` table) are
  the exception: a technical detail, so they get their own branch
  (`/device/<device>`), and what belongs to a device starts its own branch
  (`/stream/<stream>`, never `/device/<device>/stream/<stream>`).
  board-route-tree.md has the rules and an example.
- **Make every page users see reachable by clicking, and the way there obvious.**
  People only click through a board; nobody types a route. Every page with widgets
  must be reachable from the home page and lead back to it. A page that only holds
  the pages below it (`/devices` above `/devices/*`, with `gridLayout: []`) need
  not be reachable itself, as long as those pages are. Pin widget-navbar and
  widget-sidenav 1.0.26 or later: they highlight only the most specific matching
  item, so a Home item, and an overview next to its sections, are highlighted on
  their own pages only (older versions light up an item for `/` on every page).
  **Every page also needs a way to close the board, and you choose the widget:**
  normally the main menu's last entry, on every page, is Close with
  `iconName: $str:close` and `route: $str:/close`, a reserved link, not a page. A
  page without that menu gets a widget-navbutton with the route. Do not count on
  Studio's own close button: it is an emergency exit, hidden at first and then on
  top of the tiles. Keep no tile free for it, and name no page at the board's root
  `close`, nor `invite`, which is a reserved link too (app-users.md).
  Never put two widget-navbars on top of each other: two rows of tabs confuse
  users. Make one of them a widget-sidenav, usually the main menu, and keep the
  navbar for the open entity's tabs.
  board-navigation.md has the rules and the patterns (sections, list and
  detail pages, records with edit pages), and the validator walks every link to
  check.
- **Give boards that manage assets one familiar shape.** The asset types are the
  main menu. An asset type's page lists its assets in a sidenav whose item
  routes are absolute, built from each asset's key, with a "New" floating
  action button on top. An asset opens its detail page with settings and
  delete, and further aspects go on tab pages. Sub-assets repeat this one level
  down. A full-width asset page needs a prominent back button in the top-left
  corner. board-assets.md has the details.
- **Use only names that exist.** Every table, column and widget property you write
  must exist in data-template.yml or the widget's schema. The platform ignores unknown
  keys silently, so an invented key renders as nothing rather than as an error.
- **Keep the schema line.** Start every template with
  `# yaml-language-server: $schema=https://ironflock.com/schemas/<name>/v1.yml`, so
  the developer's editor validates the file too. Older platform versions dropped
  comments from board-template.yml when the board was saved in the editor, so
  re-add the line there if it has gone missing.
- **Leave platform-only values to the board editor.** The numeric app and device keys
  that switch and SCADA actions target only exist in a running project. Leave them
  out and tell the user to pick them in the editor.
- **Don't touch what you weren't asked to change.** Existing boards can carry configs
  from older widget versions. Fix validator errors in widgets you add or edit. For
  errors in widgets you didn't touch, report them instead of rewriting them silently.
