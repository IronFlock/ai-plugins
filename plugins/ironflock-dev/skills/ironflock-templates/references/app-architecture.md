# How an IronFlock app is built

The rules and patterns for an app's architecture: what to ask before building
it, how its entities become tables and pages, where its state lives, how its
parts talk to each other, and what the platform does with its containers. The
starter app in `assets/app-template/` follows all of them; scaffold it with
`scripts/new_app.py <name>` (see SKILL.md) and adapt it.

## Contents

1. [The parts of an app](#the-parts-of-an-app)
2. [Rules](#rules)
3. [Understanding the app first](#understanding-the-app-first)
4. [The design folder](#the-design-folder)
5. [The entities](#the-entities)
6. [Where each kind of data goes](#where-each-kind-of-data-goes)
7. [Reading and writing state with the SDK](#reading-and-writing-state-with-the-sdk)
8. [Storing files](#storing-files)
9. [Entity tables: current state, updates and deletes](#entity-tables-current-state-updates-and-deletes)
10. [Following what the board writes](#following-what-the-board-writes)
11. [Answering what the board writes](#answering-what-the-board-writes)
12. [Reading another app's data](#reading-another-apps-data)
13. [Commands, device functions and topics](#commands-device-functions-and-topics)
14. [AI conversations](#ai-conversations)
15. [Text from a recording](#text-from-a-recording)
16. [The container on the device](#the-container-on-the-device)
17. [Docker Compose](#docker-compose)
18. [Web UIs on the device](#web-uis-on-the-device)
19. [Several devices](#several-devices)
20. [Devices that register themselves](#devices-that-register-themselves)
21. [Checklist](#checklist)

## The parts of an app

An app runs on many devices at once, typically industrial PCs next to machines:

```text
 device 1 ┐                                               ┌─ board: the app's UI, in IronFlock
 device 2 ├─ container(s) ── SDK ── app realm ── tables ──┼─ alarms, AI agents
 device n ┘       │                                       └─ other apps (read only)
                  └─ web UI on a port ── remote-access tunnel ── browser, board embed
```

| Part | What it is | Declared in |
|---|---|---|
| Edge program | One container, or a Compose stack, on every device the app is installed on | `Dockerfile` or `docker-compose.yml` |
| SDK | The program's only link to the platform: tables, realtime feeds, device functions, files | the `ironflock` package (Python, JavaScript, Go) |
| Tables | The app's state, in the project's own database | `.ironflock/data-template.yml` |
| Board | The app's central UI: widgets bound live to the tables, for all devices | `.ironflock/board-template.yml` |
| Mobile board | Optional: the app's UI on phones, with pages of its own for the jobs people do there | `.ironflock/mobile-board-template.yml` |
| Parameters | Settings of one device or device group, made in its app settings | `.ironflock/env-template.yml` |
| Remote access | Tunnels to ports the containers serve, such as a web UI | `.ironflock/port-template.yml` |
| AI agents | Agents for the IronFlock assistant and the board's chat tiles, with device functions as tools | `.ironflock/ai-template.yml` |

Installing the app in a project creates its tables in that project's database,
installs its board, and opens a private messaging realm (WAMP, realtime pub/sub)
that connects the app's containers on all devices, its tables and its board. The
SDK joins that realm with the identity the device agent injects, so the code
needs no address and no credentials.

## Rules

1. **The entities come first.** What the app deals with, how each kind of thing
   is identified and how they relate decide the tables, the board's pages and
   the code. Settle that list before the first table (see
   [The entities](#the-entities)).
2. **The tables are the app's state.** Whatever the board, another device, a
   restarted container or an AI agent needs is in a table. A container keeps only
   what it can rebuild from the tables, such as an in-memory copy of its
   settings.
3. **The parts talk through the tables, not to each other.** A device writes
   what it measures and the state it is in, and the board shows it. The board
   writes what users decide, and the devices apply it. Neither calls the other,
   so the board works while devices are offline, and devices work while nobody
   has the board open. Device functions are for the few requests that need an
   answer from a device right now (see
   [Commands](#commands-device-functions-and-topics)).
4. **One writer per table.** Each table is written by the devices (each one about
   itself), by the board, or by one service. Say which in the table's
   `description`. Two writers of the same rows overwrite each other's changes.
5. **Desired state, not commands.** To change what devices do, write the target
   into a table (a limit, a setpoint, a recipe, a schedule) and let every device
   apply the newest row. A device that was offline applies it when it comes back,
   and applying it twice changes nothing.
6. **Write on change, follow live, never poll.** Write an entity's row when one
   of its values changes, and measurements at their sample rate. Readers follow
   the tables in realtime: the board's bindings, `subscribe_to_table` on a
   device, a websocket in a device's web UI. A timer that re-reads a table is
   always the wrong design.
7. **The board is the UI; a device's web UI adds to it.** Serve a web page from a
   device only for what a board cannot show: a machine's own HMI, video, a
   high-rate live view, an operator screen at the machine, or for users who are to
   have no IronFlock account (app-users.md). The board embeds what its own users need.
8. **The user's flow comes first, never the code's convenience.** Every flow on
   the board, in a device's web UI and with the app's AI agent asks users only
   for what makes sense to them: one intent, one step, in the words of what they
   know. When a widget, a form, the table layout, the SDK or an earlier design
   decision cannot do that, change it, even if old settings break, and write
   the change into `decisions.md`. A workaround flow is a defect to fix before
   you report, not a trade-off to offer: never present one as an option or ask
   the user to choose between it and the proper fix. Less code, less work or
   keeping an earlier rule of this skill are no reasons for one; when a rule and
   a logical flow conflict, find the design that keeps both, and if there is
   none, the flow wins. Typical workaround flows:
   - the same value typed twice, because a form writes one field into one column;
   - two saves or two steps for one intent (clear a mode, then pick another);
   - a field for a concept of the model that users do not have (a "type" in an
     app with only one, a "connection" where users know only a machine);
   - a rule users have to know ("an empty list means everything");
   - leftovers users have to delete by hand after a change.

## Understanding the app first

A new app, and a refactor that changes what an app is or does, start with a
short interview, before the first file. A wrong guess here costs the most to
undo, because everything below follows from the answers. Ask in one message,
only what the request leaves open, and wait:

- **How much does the user code?** Ask it plainly when the request does not
  show it: "Do you write code yourself, and in which language?" A developer
  gets the code, the design decisions and the trade-offs, in their language
  when the SDK has it (Python, JavaScript, Go). Someone who does not code gets
  a working app in Python, explanations in their own terms, and the steps to
  run it in IronFlock without touching a file; questions to them are about
  their work, never about tables or widgets.
- **What is the app for, and what does it give its users?** The goal in one
  sentence, and the value: what someone can see, decide or stop doing once the
  app runs. The board's home page answers that goal, and whatever does not
  serve it stays out of the first version.
- **What does the app deal with?** Its entities: the kinds of things it keeps
  track of, whether users create them or the devices find them. Ask for the
  list, what users call each one and what they record about it (a name, a
  number, an address), and how they relate (an IPC has cameras, a camera has
  one stream). Never ask users for an id: the app generates the id of what
  users create (see [The entities](#the-entities)). The next section turns the
  answer into tables and pages.
- **The follow-ups the answers call for**, as far as they still matter:
  - who uses the app, where and on what (an operator at a wall screen, a
    technician on a tablet, a manager at a desk), which is the board's brief
    in board-design.md;
  - **which boards the app gets: a desktop board, a mobile board, or both.**
    Ask it as a conclusion from the answers, never as a bare menu: "the
    technicians report at the machine on their phone and the planner works at
    a desk, so a board for phones and one for the desk?" The user confirms or
    drops one. One board is the default; two boards are twice the board work,
    so never build both unasked (board-mobile.md, "When to ship one");
  - **how the app's users sign in**, when it has to know who somebody is: for
    roles, for "my" records, or for a login of its own. Name the two ways and
    what they mean, as a conclusion from the answers: "the operators have
    IronFlock accounts, so the app can go by these; or does it need a sign-in
    of its own, on a port that is open to everybody and that the app
    guards itself?" [app-users.md](app-users.md) has both. Ask also which
    roles there are, who gives them, and whether everybody has an e-mail
    address;
  - where the data comes from: the machine, sensor or system, its protocol,
    the sample rate, what is read and what is computed;
  - what users set or change while the app runs, and what differs per device
    (a parameter) rather than per app (a settings table);
  - what the devices do on their own, and what waits for a user's decision;
  - what must be seen at a glance, what should raise an alarm, and how long
    data is kept;
  - whether a device serves a web page of its own, who may open it, and whether
    the page has to know who is signed in (app-users.md);
  - **whether an AI agent helps, and what it has to know.** Suggest one, as a
    conclusion from the answers, where users would ask why something happened
    or what to do next: "when a machine stops, the operator could ask why and
    be led through your fault procedure; do you want that?" Build none the
    user did not agree to. If they want it, ask where they would talk to it
    (the IronFlock assistant or a chat tile on the board), what it must never
    do or must confirm first, and which procedures, fault codes or manuals it
    should follow. Ask for that material itself and never make up a step, a
    code or a limit. The rules go into the agent's prompt, each procedure or
    reference into an app skill (app-templates.md, "App skills");
  - what exists already: code, tables, a board, data that must survive.

Write the answers down where the next person finds them: the users, the goal,
the value and what is left out in `design/README.md` (next section), what the
app does for its users in README.md ("What it does"), the entities with their
keys in `design/entities.md` and in the `description` of data-template.yml.
When the request already answers
the questions, state your understanding in a few lines (users, goal, entities
with their keys) and go on without waiting; the user corrects it at the
cheapest moment. A small change to an existing app needs no interview.

## The design folder

Every app keeps its architecture and design in a `design/` folder in its
repository, next to `.ironflock/`. It is where the next developer, and the next
coding agent, learn how the app is built and why, without reconstructing it from
the code. The starter app (`scripts/new_app.py`) comes with one, filled in for
its example, and every new app keeps these documents:

| Document | What it holds |
|---|---|
| `design/README.md` | The index, and the app's purpose: its users, the goal, the value, what this version leaves out |
| `design/architecture.md` | The parts (containers, the board, web UIs), what runs where, every table with its kind and its one writer, the data flows between devices and board, how users sign in, parameters, ports and tunnels, device functions and topics, the failure behaviour |
| `design/entities.md` | The entity model (below): each entity, its key, its table, who writes it, what users do with it on the board, and the relations |
| `design/board.md` | The board's design: the brief, the route tree with what each page shows and offers, the band plan of each page, the look and the state colours; the same for the mobile board, when the app has one |
| `design/decisions.md` | The decisions, newest first, dated: what was decided between which alternatives, why, and what was left out |

Further documents join when the app needs them (a protocol, a data source's
quirks, a sizing estimate); `design/README.md` lists every one.

**Keep it current.** The design folder describes the app as it is:

- Read it before changing an app that has one.
- A change that makes a document wrong updates that document in the same
  change: a new table, column or transform, a new entity or relation, a new page
  or route, a parameter, port, device function or topic, another look. A change
  that alters no document (a bug fix, a widget's colour) leaves them alone.
- A choice between alternatives with a reason worth keeping gets a dated entry
  in `decisions.md`. Entries stay as written; the other documents are rewritten
  to say what holds now, never patched with "update:" notes.
- A new app gets the folder from the start, filled from the interview before
  the first template. An existing app without one gets it when it is refactored
  (the interview case), written from its code and templates; a small change to
  such an app does not create it.
- The folder is for developers. README.md stays the description for the people
  who install the app, and CLAUDE.md points to `design/` instead of repeating it.

## The entities

An app is shaped by what it deals with. A camera app deals with IPCs, cameras,
streams, sources and AI models; a vehicle app with cars, drivers, routes and
drives; a maintenance app with machines, tasks and reports. That list, with
each entity's identifying key and the relations between them, is the app's
model. Every table, page and form, and most of the code, follow from it, so get
it right before anything else, and keep it in `design/entities.md` as a table:

| Entity | Key | Written by | On the board |
|---|---|---|---|
| IPC | `device_id`, the device's own key | the device, about itself | list, state, delete |
| camera | `camera_id`, generated by the "New" form; `name` is a column | the board's forms | list, new, edit, delete |
| camera state | `camera_id` | the device | the state next to each camera |
| model | `model_id`, generated by the "New" form | the board's forms | list, new, edit, delete |
| stream | `stream_id`, generated by the "New" form, with `camera_id` and `model_id` | the board's forms | list per camera, new, edit, delete |
| detection | `stream_id` + `tsp` | the device | chart and table per stream |

**From the entities to the tables:**

- **One entity table per entity**, named after it in the plural (`cameras`,
  `streams`), with `maintainLatestFlagFor` on the column(s) that identify it.
- **An asset is identified by an id the app generates, never by its name.**
  Each entity table of the app's assets is keyed by an id column named after
  the entity (`camera_id`, `stream_id`), and the asset's name is an ordinary
  column (`name`) that users can change like any other property. The app
  generates the id when the asset is created, and users never type or see
  it: the "New" form fills it with a new UUID in a hidden key field with
  `generateId: $bool:true` (widget-form 2.2.0 or later; board-assets.md,
  section 5), and code that creates an asset generates one itself (`uuid4()` in Python,
  `crypto.randomUUID()` in JavaScript, `uuid.NewString()` in Go). The edit and
  delete forms carry the id over from the record in a hidden field, so renaming
  an asset changes its `name` and nothing else. Everything that refers to the
  asset uses the id: the key columns of its children and readings, the routes
  (`/camera/<camera_id>`, never `/camera/<name>`), the filters on its pages and
  the variables a menu builds its routes from. Lists, menus, titles and
  breadcrumbs show the `name` column. A name as key breaks every reference
  when the asset is renamed, and two assets with the same name would become
  one.
- **What devices find keeps the key it comes with.** An entity that is the
  device itself is keyed by the device's own key in a `device_id` column (never
  the system column `device_key`, which a board-written row cannot set; see
  [Devices that register themselves](#devices-that-register-themselves)), and
  one that a device finds on the hardware (a gateway, a sensor, a PLC) by the
  identifier the hardware reports: a serial number, a MAC address, a bus
  address. That key is stable, the device writes it and no user ever types it.
  Its name is a column too.
- **Relations are key columns.** A child carries the keys of its parent and of
  every entity above it (`streams` has `camera_id`; a zone drawn on a stream
  has `camera_id` and `stream_id` besides its own `zone_id`), an assignment is
  a column on the entity that gets assigned to (`streams.model_id`), and a
  many-to-many is an entity of its own, keyed by both. What exists exactly
  once per parent and has no life of its own (one stream per camera) is no
  entity: its properties are columns of the parent (`cameras.model_id`). Give
  it a table of its own only when a parent can have several or it is created
  and deleted by itself, and then with its own key and `deleted` flag like any
  entity users manage. A binding cannot join,
  so the board shows a relation by filtering the child's table on a key from
  the route (pattern 2 in board-navigation.md), and builds the absolute route to
  each listed entity from the keys in its row (patterns 2 and 3). A transform
  joins only for what a filter cannot show.
- **Readings and events carry the entity's key.** `detections` has `stream_id`
  and `tsp`, `drives` has `car_id` and `driver_id`. These tables have no
  `maintainLatestFlagFor`, because every row counts.
- **One writer per entity table**, as everywhere. An entity users create and
  change (a camera's name and address, a model) is written by the board's
  forms and has a `deleted` column. An entity the device finds or watches is
  written by the device, keyed the same way. When both sides have something to
  say about one entity, split it: a definition table the board writes
  (`cameras`) and a state table the device writes (`camera_status`, keyed by
  `camera_id`), shown side by side.
- **The entity at each device** (the machine the device is attached to) is keyed
  by `device_id` and written by the device about itself (see
  [Several devices](#several-devices)). Its one exception to the single writer
  is the board's delete form, which writes the `deleted` flag (see
  [Devices that register themselves](#devices-that-register-themselves)).

**From the entities to the board.** The relations decide the board's pages
before any widget: a child's pages sit below its parent's key
(`/stream/<stream>/zone/<zone>`), an entity that belongs to no other is a
root (`/model/<model>`), and each entity has one page. The project's devices
are the exception: they get a branch of their own (`/device/<device>`), and
what belongs to a device starts its own branch (`/stream/<stream>`), with the
device's key as a column. board-route-tree.md derives the pages from the
model and the board's brief. Every entity users manage gets the shape that
board-assets.md describes:

| Users want to | Widget | Bound to |
|---|---|---|
| see the entities | widget-table as the overview on the type's page, widget-sidenav as the way to each one | the entity table itself, with `{latest: true}` and the filter on `deleted` |
| create one | widget-form with `formButton: $bool:true`: a floating action button over the list that opens the form in a dialog | the entity table; the fields are the hidden key field that generates the new id, the name, and what else a new entity needs |
| change one | an edit form prefilled from the record, the key a `hiddenField`: on the entity's detail page (`/cameras/*`, filled from the route), or as a dialog that an edit icon in the overview table opens (`openParameter`) | the same table |
| delete one | a delete form: a widget-form whose Submit says "Delete", with a hidden key field and a hidden checkbox on `deleted` (default true); a red button on the detail page with `submitNavigationRoute` back to the list, or a dialog that a delete icon in the overview table opens | the same table |

A form has no delete button or delete setting of its own (widget-form 2.0
dropped them): deleting is always a separate delete form (board-assets.md,
"Editing and deleting an asset"; board-forms.md has it in YAML). Rows written without the flag carry NULL, which the lists' filter
counts as not deleted. The lists, and a detail page's view of one entity, are bound
to the raw entity table with the two filters and never to a transform: a
transform changes only on its schedule tick or when the app's code refreshes
it, so the list would stop following a save or a delete live (see
[Entity tables](#entity-tables-current-state-updates-and-deletes)). An entity
the devices write is listed the same way, without the "New" and edit forms but
with the delete form: a device or gateway that registered itself can only be
removed by users (see
[Devices that register themselves](#devices-that-register-themselves)). Readings and
events are not listed as entities but shown as charts and tables over a time
window, filtered by the entity's key.

## Where each kind of data goes

| Data | Where | Written by | Read by |
|---|---|---|---|
| Readings over time | a table with `tsp` | `publish_to_table`, `publish_rows_to_table` | charts with time windows and aggregation |
| The current state of a device, machine or order | an entity table (`maintainLatestFlagFor`) | a row with the key, `tsp` and the changed columns | the `{latest: true}` filter |
| Limits, setpoints, recipes people set for the app | a table the board's widget-form writes | the form | every device, as in [Following what the board writes](#following-what-the-board-writes) |
| Records people create, edit and delete | an entity table with a `deleted` column | the forms; a delete form writes `deleted: true` | the `{latest: true}` filter plus a filter on `deleted`, live; see [Entity tables](#entity-tables-current-state-updates-and-deletes) |
| Errors and notices for operators, for all or for one line or person | the `error-logs` table | `report_error(error, user_message=...)` | widget-toast |
| Images, documents, recordings | the app's file storage (`flock.files`); see [Storing files](#storing-files) | `files.put`, a form's file or photo field | the file's URL in a column, shown by a widget; `files.get` in the code; what is said in a recording as text: [Text from a recording](#text-from-a-recording) |
| Passwords, API keys | a `secret: true` column | any table write | `reveal_secrets`, `verify_secret`, in the app's own containers only |
| One device's installation: a machine's address, a serial port | `env-template.yml` | the device's or group's app settings | the environment |
| Messages between parts that nobody needs later | the app's own topics | `publish` | `subscribe` |
| A request that needs one device's answer now | a device function | `register_device_function` | `call_device_function`, widget actions, AI tools |
| Conversations with the app's AI agents | `ai-conversations`, `ai-messages`, and a conversation row in a table of the app | the platform | the app's code with `subscribe_to_table`; see [AI conversations](#ai-conversations) |

**Parameters or a settings table?** Parameters belong to a device or a device
group: whoever installs or configures it sets them in IronFlock's app settings,
and the program reads them from its environment. Use them for what differs per
installation. What users change while the app runs (limits, recipes, schedules,
anything that applies to many devices) belongs in a table the board writes: the
board is where users work with the app, every device follows a change at once,
and the table keeps the history of who changed what and when (`authid`, `tsp`)
for the board, alarms and AI agents.

## Reading and writing state with the SDK

Install `ironflock` from PyPI or npm, or `github.com/ironflock/sdk-go`. The three
SDKs have the same functions; Python names are used here. JavaScript uses
camelCase (`publishToTable`), Go capitalises (`PublishToTable`) and takes a
`context.Context` first. In JavaScript a row stands in an array:
`appendToTable("readings", [{tsp: new Date().toISOString(), value: 4.2}])`.

```python
from ironflock import IronFlock

async def main():
    ...  # runs once the connection is up; it must not return

if __name__ == "__main__":
    flock = IronFlock(mainFunc=main)
    flock.run()
```

`run()` connects and then calls `main()`. When `main()` returns, the SDK closes
the connection, so a program that runs until it is stopped never returns from
`main()`.

| Operation | Python | What it does |
|---|---|---|
| Create, update | `append_to_table(table, row)`, or its alias `publish_to_table` | Writes a row and returns once it is stored; a refused row raises |
| Many rows at once | `append_rows_to_table`, `publish_rows_to_table` | One message, all or nothing |
| Read | `getHistory(table, {"limit": n, ...})` | The newest matching rows, oldest first |
| Read the current state | `getHistory(table, {"limit": n, "filterAnd": [{"latest": True}]})` | The newest row per entity |
| Read aggregated | `get_series_history(table, params)` | One row per time bucket |
| Follow | `subscribe_to_table(table, handler)` | Every new row, as the platform stores it, also across reconnects |
| Bring a transform up to date | `refresh_transform(transform)` | Refreshes it now and pushes its rows to the open boards |
| Report an error | `report_error(error, user_message=...)` | A row in `error-logs`, shown by widget-toast |
| Delete | a row with `deleted: True` | Rows are history; see below |

- **Every row needs a `tsp`**, an ISO 8601 timestamp with a time zone. A row
  without one is dropped, and only the app's `error-logs` table says so.
- **Every write carries the device's key and name.** The platform stores the key
  in `device_key`. A column with `path: kwargs.DEVICE_NAME` stores the device's
  name with no code at all. Rows the board writes have no device.
- **Reads return timestamps as epoch milliseconds** and numeric columns as
  numbers, from `getHistory` and in realtime events alike.
- **Update an entity with a partial row**: its key, a `tsp` and the columns that
  change. A column the row leaves out keeps its value; `None` clears it.
- **There is no delete.** Retire an entity by writing `deleted: True` and filter
  it out where it is read (on the board, a delete form writes the flag). Old rows age out with the table's `dropAfter`. The next
  section has the rules.
- **The SDK hides the connection.** The program calls everything on its
  `IronFlock` object and never deals with sessions: the SDK reconnects, restores
  subscriptions and device functions, and delivers to a table subscription the
  rows stored while the connection was down (`ironflock` 1.10.0 and later).
  Never reach into `flock.connection`.
- **A write rides out a restart, or raises.** `append_to_table` and
  `publish_to_table` are the same call (`ironflock` 1.10.0 and later): it waits
  up to a minute (`reconnect_window`) for a restarting platform, the router and
  the data backend alike, returns once the row is stored, and raises
  `RuntimeError` when the platform does not come back or refuses the row. Catch
  `RuntimeError` in a loop that must keep running, and buffer the rows if none
  may be lost. File calls raise `FileStoreError` instead ([Storing files](#storing-files)). Send high-rate readings in batches with `append_rows_to_table`.
- **Refresh a board's calculated values after writing their inputs.** Once the
  SDK confirms the write or batch, call `await ironflock.refresh_transform("station_state")`
  in Python (`ironflock` 1.11.0 and later), `await ironflock.refreshTransform("station_state")`
  in JavaScript, or `RefreshTransform(ctx, name)` in Go. Use the transform's
  declared `tablename`. One call covers the whole batch.
  - With `materialize: false`, the backend reads the plain view when it has
    subscribers. With `materialize: true`, it first refreshes the stored
    result if needed, which can take time. In both cases it publishes up to
    3000 rows to subscribed boards. The call works independently of the cron
    interval. Set that interval for the app's periodic work.
  - Refresh a stack of transforms from the bottom up: each one reads the one
    below as of that one's last refresh.
  - Rows the board's forms write reach a transform at once when a container
    follows the table (`subscribe_to_table`) and refreshes it after applying
    the change. Several devices may do so at the same time: calls that overlap
    share one refresh, and a refresh with nothing new to read is skipped.
  - Only the app's own containers can call it. It raises `RuntimeError` when
    the data backend refuses; `URI_REFRESH_IN_PROGRESS` means a scheduled
    refresh holds the view, so call again shortly.
  - It makes a transform as current as the code's writes, not live: a list of
    entities still binds to the entity table itself (next section), which
    follows every write, the board's own included, with no code in between.
- **A table's columns are its contract.** A key the code writes that no column
  declares is dropped, and a column nobody writes stays empty; neither raises.
  Keep data-template.yml and the code in step.

## Storing files

Every app has private file storage beside its tables, `flock.files`. A file has a key, which is
its path in the storage (`photos/press-1/0001.jpg`), and lies in a namespace. Store the file, and
write its key into a column, and its `url` too when a widget shows the file:

```python
from ironflock.filestore import FileStoreError

try:
    info = await flock.files.put(f"photos/{photo_id}.jpg", jpeg, content_type="image/jpeg")
except FileStoreError as err:
    print(f"Not stored: {err.code} {err.reason}")
else:
    await flock.append_to_table("photos", {"tsp": now(), "photo_id": photo_id, "file_key": info.key, "photo_url": info.url})
```

| Python (`flock.files`) | What it does |
|---|---|
| `put(key, data, namespace="default", content_type=None)` | Stores `bytes` and returns the file's info: `key`, `namespace`, `size`, `content_type`, `etag`, `last_modified`, `checksum_sha256`, `url`. Without `content_type` the file is `application/octet-stream`, which a namespace with `contentTypes` may refuse |
| `put_file(key, path, namespace="default", content_type=None)` | Stores a local file and returns its info |
| `get(key, namespace="default")` | Returns the content as `bytes` |
| `get_to_file(key, path, namespace="default")` | Writes the content to a local file, creates missing folders, and returns the info |
| `stat(key, namespace="default")` | Returns the info without the content; `NO_SUCH_OBJECT` when there is no such file |
| `exists(key, namespace="default")` | True or False; any other failure raises |
| `list(prefix="", namespace="default", limit=200, cursor="", delimiter=None)` | One page: `objects`, `prefixes` (the folders below), `is_truncated`, `cursor`. `delimiter=""` lists the files in subfolders too |
| `iter(prefix="", namespace="default")` | `async for` over every file under a prefix, in subfolders too. `iter("photos/")` takes a folder by its name; `list` refuses a prefix that ends in `/` |
| `delete(key, namespace="default")` | Deletes the file |
| `copy(key, to, namespace="default", to_namespace=None)`, `move(...)` | Copies or moves the file and returns the info of the new one. `move` copies and then deletes, so a failed delete leaves both |
| `url(key, namespace="default")` | The permanent address. Only people who are signed in and may read the app's data can open it. None on an appliance without HTTPS: read the file with `get` there |

| SDK | Calls | Error |
|---|---|---|
| JavaScript | `flock.files`: `put(key, data, {namespace, contentType})`, `get`, `stat`, `exists`, `delete`, `url` (each `(key, namespace)`), `list` and `iterate` (`{prefix, namespace}`), `copy`, `move`. No calls for local files: read and write them in the code | `FileStoreError` from `ironflock`, with `code` |
| Go | `flock.Files()`: `Put`, `PutReader`, `PutFile`, `Get`, `GetTo`, `GetToFile`, `Stat`, `Exists`, `List`, `Iter`, `Delete`, `Copy`, `Move`, `URL`, with options such as `filestore.Namespace("photos")` and `filestore.ContentType("image/jpeg")` | `*filestore.Error` with `Code`; constants such as `filestore.CodeNoSuchObject` |
| .NET | `flock.Files`: `PutAsync`, `PutStreamAsync`, `PutFileAsync`, `GetAsync`, `GetToAsync`, `GetToFileAsync`, `StatAsync`, `ExistsAsync`, `ListAsync`, `IterAsync`, `DeleteAsync`, `CopyAsync`, `MoveAsync`, `UrlAsync`, with `new ObjectOptions { Namespace, ContentType }` | `FileStoreException` with `Code`; constants in `FileStoreErrorCodes` |

- **`FileStoreError` is not a `RuntimeError`.** A loop that must keep running catches both:
  `except (RuntimeError, FileStoreError)`. Decide by `err.code`, never by the text in `err.reason`.
- **File calls are not repeated for you**, unlike table writes: a call waits up to 10 seconds
  for the connection. During a restart of the platform it can fail with `NOT_AVAILABLE`. Such a
  call did nothing, so try it again after a few seconds.
- **Size.** A file up to 6 MiB goes through the platform's router in one call. The SDK sends and
  reads a larger one directly at the object store, over HTTPS, by itself. The device has to reach
  that address too. Where it cannot, and on an appliance, reading still works in pieces, but
  storing a file over 6 MiB fails (`PRESIGN_UNREACHABLE`, on an appliance `TOO_LARGE`). A
  namespace takes files up to 100 MiB, or up to its `maxObjectBytes`, at most 5 GiB. For large
  files use `put_file` and `get_to_file`, which do not hold them in memory.
- **A key is a path inside the storage and cannot leave it.** It has no `/` at the start or the
  end, no empty, `.` or `..` segment, no segment that starts or ends with a space or ends with a
  dot, none of `\ : * ? " < > | ^ ~`, at most 900 bytes and at most 20 segments. So an ISO time
  with its colons is no key. Any call with another key fails with `INVALID_KEY`, or with
  `INTERNAL`, depending on the version of the platform. Build keys from IDs, not from what a
  person typed.

| `err.code` | What it means |
|---|---|
| `NO_SUCH_OBJECT` | no file with this key |
| `NO_SUCH_NAMESPACE` | data-template.yml does not declare the namespace; see below |
| `INVALID_KEY`, `INTERNAL` | a key that is not allowed, see above. `INTERNAL` is any other failure as well |
| `CONTENT_TYPE_NOT_ALLOWED` | the namespace does not take this `content_type` |
| `OBJECT_TOO_LARGE` | larger than the namespace's `maxObjectBytes` |
| `TOO_LARGE` | too large for the way it has to go, see "Size" |
| `QUOTA_EXCEEDED` | the app's storage is full: delete files, and tell the user |
| `NOT_AUTHORIZED` | the app may not do this |
| `NOT_AVAILABLE` | the file storage does not answer now: try again later |
| `PRESIGN_UNREACHABLE` | the device cannot reach the object store, for example behind a proxy |
| `CLOCK_SKEW` | the device's clock is more than 15 minutes wrong |

**Namespaces.** Without a `files:` section the app has one namespace, `default`, and every call
without `namespace` uses it. Declare namespaces in data-template.yml, next to `data:`, only when
files need rules of their own:

```yaml
files:
  namespaces:
    - name: default                    # keep it: see below
    - name: photos
      description: Photos of defects, one JPEG each.
      contentTypes: [image/jpeg]
      maxObjectBytes: 20971520         # 20 MiB
      retention: {deleteAfter: 90 days}
```

**`default` is gone as soon as the template declares a namespace of its own.** Then every call
without `namespace` fails with `NO_SUCH_NAMESPACE`, and `transcribe_file` with
`ironflock.ai.file_not_found`. Declare `default` as well, as above, or name the namespace in every
call.

## Entity tables: current state, updates and deletes

An entity table (`maintainLatestFlagFor`) is the history of its entities: every
change is a new row with the key, a `tsp` and the changed columns. The platform
never edits or deletes a row, and nothing has to, because the readers pick the
current state at read time:

- **Current state is a read mode, not a view.** The `{latest: true}` filter
  returns the newest row per entity key, chosen by `tsp` when the read runs.
  Board bindings and `getHistory` take it alike. The table keeps every version;
  the filter shows one per entity.
- **It is live.** A widget bound to the table with `{latest: true}` gets every
  new row in realtime, in under a second, and replaces the entity's row with
  it. The old version disappears from the widget the moment the new one arrives.
  Nothing has to be refreshed, recomputed or scheduled.
- **A delete is a column.** Give the table a boolean `deleted` column. Deleting
  writes a row with `deleted: true` (on the board a delete form does this: a
  widget-form with a hidden checkbox on the column, default true). An edit form
  with a hidden checkbox defaulting to false restores a record when it is saved. Readers filter on the column (the OR group in
  board-bindings.md, "Filters", which also lets users show deleted records).
  Every widget that lists the table's entities filters on it: tables,
  sidenavs, navbar items, dropdown options, map markers, any list. Only a list
  the user explicitly asks to include deleted entities leaves it out.
  The latest filter picks the newest row per entity first and applies the
  other conditions afterwards, so an entity whose newest row is deleted drops
  out of the widget as soon as that row arrives, and an older, undeleted row
  never takes its place.
- **A column left out of a new row keeps its value.** The platform takes it from
  the entity's row before, so a change writes only the key, `tsp` and what
  changed. To empty a column, write it as null. A row with only the key and
  `deleted: true` therefore still holds the record's old values: where a value
  has to go with the record, such as a person's name, write that column as null
  in the same row. The earlier rows keep it, because the table is a history.
- **Never build a transform for this.** A view that deduplicates an entity table
  by key or hides its deleted rows reproduces what the two filters do, but a
  transform reaches the board only on its `schedule` tick or when the app's
  code calls `refresh_transform`, so a change the board's forms make shows up
  late, while the filters follow every change by themselves. Transforms are
  for what a binding cannot compute: joins, arithmetic, aggregations over
  current rows. When such a
  transform needs the current state of entities, select it in its SQL with
  `DISTINCT ON (<key>) ... ORDER BY <key>, tsp DESC` and filter `deleted` there.
- **Code reads it the same way.** `getHistory(table, {"limit": 500, "filterAnd":
  [{"latest": True}, {"column": "deleted", "operator": "=", "value": False,
  "dataType": "boolean"}]})` gives the current, undeleted entities; `subscribe_to_table` delivers each new
  row, and a program applies it to its copy of the entity, or drops the entity
  when the row says `deleted`.

## Following what the board writes

A device that applies board-written state, such as a limit set on the board,
follows the table in three steps. The starter's `main.py` does all three:

1. **Subscribe first** with `subscribe_to_table`, so no row falls between the
   read and the subscription.
2. **Read the newest row** with `getHistory` and `{"latest": True}`, and apply it.
3. **Apply a row only if it is newer** (`tsp`) than the one in force. A row saved
   just as the program starts can arrive from the read and from the
   subscription.

Reconnects need nothing more. The router does not replay what was published
while a device was offline, so the SDK does it: after every reconnect, the
subscription's handler first gets the rows stored meanwhile, oldest first, and
then the rows that arrive live. A limit saved while a device was offline reaches
it as soon as it is back. The catch-up goes by `tsp`: it delivers the rows newer
than the newest one the handler got, at most 10000. Its read waits for the data
backend like any history read, up to the reconnect window, and when it fails,
those rows are not delivered and only a warning is logged. It came with
`ironflock` 1.10.0; with an older SDK such a row is lost until the next change or
restart.

```python
await flock.subscribe_to_table("settings", lambda row, *a, **kw: apply(row))
for row in await flock.getHistory("settings", {"limit": 1, "filterAnd": [{"latest": True}]}) or []:
    apply(row)
```

A table without an entity key holds one setting for all devices: the newest row
is in force. For settings per device or per machine, key the table by the target
(see [Several devices](#several-devices)).

## Answering what the board writes

When the code may refuse what a form saves, the form writes a request into a table
of its own, and the app answers each request in a table the board can read. The
form waits for that answer (board-forms.md, "Waiting for the app's answer"):

```yaml
- tablename: request_answers
  description: The app's answer to each request made on the board.
  maintainLatestFlagFor: [answer_key]
  columns:
    - {id: tsp, name: Timestamp, description: Time of the answer (UTC), dataType: timestamp}
    - {id: answer_key, name: Request, description: "Table and ID of the request, as part_requests:<request_id>", dataType: string}
    - {id: result, name: Result, description: "applied, refused or incomplete", dataType: string}
    - {id: reason, name: Reason, description: What the person is told, dataType: string}
    - {id: field, name: Field, description: Column of the request the reason is about, dataType: string}
    - {id: record_id, name: Record, description: ID of the record the request led to, dataType: string}
```

```python
one_at_a_time = asyncio.Lock()  # a request can come from the read and the subscription at once

async def find(table, column, value):
    return await flock.getHistory(table, {"limit": 1, "filterAnd": [{"column": column, "operator": "=", "value": value}]})

async def on_request(row, *args, **kwargs):
    request_id = row["request_id"]
    answer = {"answer_key": f"part_requests:{request_id}", "result": "applied", "record_id": request_id}
    async with one_at_a_time:
        if await find("request_answers", "answer_key", answer["answer_key"]):
            return  # answered already
        if not await find("bookings", "request_id", request_id):  # else booked before a restart
            if row["quantity"] > await in_stock(row["part_no"]):
                answer.update(result="refused", reason="There are not enough in stock.", field="quantity", record_id=None)
            else:
                await flock.publish_to_table("bookings", {"tsp": now(), "request_id": request_id, "part_no": row["part_no"], "quantity": row["quantity"]})
        await flock.publish_to_table("request_answers", {"tsp": now(), **answer})

async def follow_requests():  # at the start
    await flock.subscribe_to_table("part_requests", on_request)
    for row in await flock.getHistory("part_requests", {"limit": 200}) or []:
        await on_request(row)
```

`now()` is the starter's; `in_stock()` is the app's own and counts the bookings.

- **Exactly one answer per request**, for the whole save: `result` is `applied`,
  `refused` or, when a part was stored and nothing more will follow, `incomplete`.
  Any other text counts as no answer. `reason` is needed for the last two; `field`
  and `record_id` are optional.
- **Store the outcome under the request's ID first, then answer**, within 10
  seconds. The next page finds the record, and after a restart in between a second
  pass finds it too and only answers.
- **Every request counts, not only the newest** as with a setting: at the start, go
  through as many recent ones as can come in while the app is down. Do so again
  after an error in the handler, since the SDK does not deliver the row again.
- **The same row can come twice**, also because the form sends the same ID again
  when it got no answer. The first answer stands.
- **With several devices, exactly one answers a request**, such as the one it names
  in a column; the others return at once.
- **Everyone who can open the board can read the reasons**, through a share link
  too: no names, and nothing they may not see.

### Messages for one line or one person

A report from `report_error` pops up on every board that shows the app's reports. When
it concerns one line, or answers what one person did, say so:

```python
await flock.report_error(
    f"order {row['order_no']} refused: station {station} is closed",
    user_message="Station 4 is closed. Choose another station.",
    level="warning",
    scope=row["line_id"],            # what it is about
    recipient=row["authid"],         # whom it is for: who saved the row
    time_zone=plant["time_zone"],    # the zone boards show its time in
)
```

- **`recipient` is an account ID**, the `authid` the platform stamps on every row a
  person saves. Pass it on as it is. For a message to everyone leave it out.
- **The board chooses with its filters what it shows** (board-bindings.md,
  `error-logs`). Without them everybody still sees every report. It is no protection:
  whoever can open the board can read all rows, so no confidential text.
- Do not write the line into `msg` and keep a second table for it.
- The parameters need an `ironflock` release that has them (`time_zone` in Python,
  `timeZone` in JavaScript, `TimeZone` in Go and C#). An older data service stores the
  message without them.

## Reading another app's data

An app reads the shared tables of another app in the same project once it lists
that app under `consumes` in data-template.yml and the project's user has
granted the access. The code opens a read-only handle with `connect_to_app`
(`connectToApp` in JavaScript, `ConnectToApp` in Go) and reads and follows the
provider's tables through it with `get_history` and `subscribe_to_table`, as it
does its own. It cannot write them.

**The project's alarms** are such an app: every project has the built-in app
`alarms`, and a `*` under `consumes` includes it. The SDK names it with the
constant `ALARMS_APP` (`AlarmsApp` in Go).

```python
from ironflock import ALARMS_APP

alarms = await flock.connect_to_app(ALARMS_APP)
current = await alarms.get_history("alarms", {"limit": 100, "filterAnd": [{"latest": True}]})
await alarms.subscribe_to_table("alarm_events", lambda row, *a, **kw: on_alarm_event(row))
```

| Table | Rows | Columns |
|---|---|---|
| `alarms` | One per version of an alarm; `{"latest": True}` gives the current state of each (entity key `alarm_key`), and a filter on `deleted` leaves out the deleted ones | `tsp`, `alarm_key`, `alarm_name`, `display_name`, `status` (`OK`, `MINOR`, `MAJOR`, `CRITICAL`, empty while unknown), `status_tsp`, `status_row` (the values of the row that set the status), `observing`, `watched_app`, `watched_app_key`, `watched_backend_key`, `watched_table`, `auto_resolve`, `conditions`, `assessment`, `assigned_to`, `changed_by`, `deleted` (true in the last version of a deleted alarm, false otherwise) |
| `alarm_events` | One per status change, oldest first like every read | `tsp`, `event_id` (a UUID, to keep as a reference), `alarm_key`, `alarm_name`, `display_name`, `from_status`, `to_status`, `cause` (`data`, `reset`, `stopped`, `deleted`), `watched_app`, `watched_app_key`, `watched_table`, `device_name`, `row_tsp`, `row` (the values of the row that caused the change), `condition` (the condition that matched; empty when the status fell to OK), `changed_by` |

- Both tables also have `device_key` and `authid`. In `alarm_events`,
  `device_key` is the device that wrote the row.
- **Production only.** The alarms exist in production; a development run of the
  app reads the project's production alarms, and so does the board. This needs
  an SDK release that exports `ALARMS_APP`.
- **Read-only.** Only the platform writes these tables; an app that acts on an
  alarm writes to its own tables. The recipients of notifications are not
  readable.
- An event carries the row that caused it, so an app with access to `alarms`
  sees those values even without access to the watched app.

## Commands, device functions and topics

**Prefer state.** Most things users "command" are desired state: a setpoint, on
or off, a recipe. Write them into a table, as above.

**Commands that must run once** (print a label, start a cleaning cycle) are rows
with an id in a table the board writes. The device records the ids it has done
(an entity table keyed by the id, written by the device), so a command it gets
twice, from the read at start and from the subscription, runs once.

**Device functions** are procedures a device registers:
`await flock.register_device_function("set_lamp", handler)`. Use them when the
caller needs the device's answer now:

- AI agents: a tool with `topic: <name>` in ai-template.yml calls the function on
  the device the assistant picks (see app-templates.md).
- widget-switch and widget-scada actions. The board editor sets the app and
  device they call, and they work only while the device is online.
- Calls between your own containers or devices:
  `await flock.call_device_function(device_key, "name", args=[...])`.

The handler's return value goes to the caller, so return readable text or small
JSON, and return an expected failure (a machine that is off) as a result rather
than raising it. Register only through `register_device_function`; the platform
refuses other registrations.

**Topics** carry messages that nobody needs later, between your own parts:
`publish("myapp.events", ...)` and `subscribe("myapp.events", handler)`. Pick
names in your own namespace. Names that start with a digit, `sys.`, `wamp.`,
`bulk.`, `transformed.`, `databackend.errors.`, `files.`, `append.`,
`appendBulk.`, `history.` or `secret.` belong to the platform. The board cannot
subscribe to topics: whatever it shows must be in a table.

## AI conversations

The app's agents (ai-template.yml, app-templates.md) are reached in two ways:
the IronFlock assistant calls the `main: true` agent, and a widget-aichat on
the app's board talks to the agent its `agent` setting names
(board-template.md, "AI chat tiles"). Boards show no assistant in view mode,
so the chat tile is how board users talk to an agent. An agent that only a
chat tile talks to needs no `main: true`.

A conversation started by the app's chat tile, or by the app's code through
the SDK, belongs to the app. The platform records it in two tables of the
app's own data backend, and the app reads and follows them like its own
tables:

| Table | One row per | Columns |
|---|---|---|
| `ai-conversations` | version of a conversation, a new row on every change; `{"latest": True}` gives the current state of each (entity key `conversation_id`), and a filter on `deleted` leaves out the deleted ones | `tsp`, `conversation_id`, `state` (`THINKING`, `WAITING` for an answer or a confirmation, `IDLE`), `title`, `agent`, `agent_app_key`, `user_account_key`, `user_name`, `origin` (`widget` or `sdk`), `widget_key`, `scope` (json: the chat tile's extra column values, or the SDK's `scope`), `started_by_device_key`, `deleted` |
| `ai-messages` | finished message or tool call | `tsp`, `conversation_id`, `message_id`, `role` (`user`, `assistant`, `tool`, `question`, `confirmation` or `opening`), `text`, `agent`, `tool_name`, `tool_args` (json), `tool_status`, `attachments` (json) |

- Both also have `device_key` and `authid`, like every table. In
  `ai-messages`, `device_key` is the device a tool call ran on.
- **Only the platform writes them.** A write from the app's code, a form or a
  toolbar is refused. They are empty until the app has a conversation.
- **They hold what belongs to the app:** the users' prompts, state changes and
  deletions, the agent's questions and confirmations, calls of the app's own
  tools, and the answers of the app's own agents. They never hold the
  IronFlock assistant's answers or anything another app's agent says.
- **They are private:** only the app's code, its transforms and its own
  board's bindings read them. Users' own dashboards, other apps (not even
  through `consumes`), share links and the `data_access` tools of AI agents,
  the app's own included, cannot.
- **A board widget bound to them shows every user's conversations to everyone
  who can open the board.** The chat tile lists only each viewer's own
  conversations; a widget-table bound to `ai-messages` lists all of them. Bind
  them on a board only when that is intended.
- **What people attached** is in `attachments` of their `user` row: a list with
  one `{path, namespace, name, type}` per file the tile stored (its
  `fileNamespace`; board-template.md, "AI chat tiles"), `[]` without one, and
  null in rows from before the column existed. A turn that is only a photo has
  the text `""`:

  ```python
  for a in row["attachments"] or []:
      photo = await flock.files.get(a["path"], namespace=a["namespace"])
  ```

- **A question with answers to choose from** is a row with the role `question`:
  the question in `text`, `tool_name` `ask_user`, and the labels in `tool_args`
  (`{"options": ["OK", "Not OK"]}`). The answer is the next `user` row of the
  conversation. Its `text` is the chosen label, or what the person said instead.
- **What the agent spoke first on** is a row with the role `opening` and the
  tile's `openingPrompt` in `text`. No person wrote it, so leave it out wherever
  `user` rows are read as what people said. The chat hides the prompt, but it is
  not secret.
- **Streamed text is not stored.** A message appears once it is finished;
  progress shows as `state` changes. A conversation the user deletes gets a
  last version with `deleted` true, and its messages stay.
- **Tool calls are recorded under the conversation's `conversation_id`**, also
  those of the sub-agents it delegated to, with the agent's name in `agent`.

**The conversation row.** A chat tile writes one row per new conversation
into a table of the app, the handle table its `handle` settings name. The
platform writes it before the conversation starts, with the ID and the
columns the tile binds; on a custom board only when the person who last saved
the tile may write the app's data. Who can chat is in
board-template.md ("AI chat tiles"). Declare the table in data-template.yml
as a plain log of conversations, one column per handle setting, **without an entity key**
(`maintainLatestFlagFor`): in an entity table, the scope columns a chat binds
would write a new latest row of an entity, such as the machine the page
shows, and so overwrite its state. `user` is an SQL reserved word and cannot
be a column name:

```yaml
- tablename: machine_conversations
  description: One row per AI conversation started on a machine page, written by the platform when it starts.
  columns:
    - {id: tsp, name: Started, description: Time the conversation started (UTC), dataType: timestamp}
    - {id: conversation_id, name: Conversation, description: The conversation's ID, dataType: string}
    - {id: user_key, name: User, description: Account key of the user who started it, dataType: bigint}
    - {id: prompt, name: Request, description: The conversation's first message, dataType: string}
    - {id: machine_id, name: Machine, description: The machine the conversation is about, dataType: string}
```

**Following conversations.** Subscribe to the tables, and read them with
`getHistory`. The latest version of a conversation tells whether its agent is
still at work (`THINKING`) or done for now (`IDLE`, or `WAITING` for the
user):

```python
async def on_conversation(row, *args, **kwargs):
    if row["state"] == "IDLE" and not row["deleted"]:
        messages = await flock.getHistory("ai-messages", {
            "limit": 500,
            "filterAnd": [{"column": "conversation_id", "operator": "=",
                           "value": row["conversation_id"], "dataType": "string"}],
        })
        ...  # e.g. check what the agent filed

await flock.subscribe_to_table("ai-conversations", on_conversation)
```

**Starting a conversation from the code: a run nobody attends**, such as a
report every night or a check of each new row. The SDK starts conversations
that belong to the app, with one of the app's own agents, on behalf of a
project member:

| Python | What it does |
|---|---|
| `create_conversation(user, agent, scope=None, context=None)` | Starts a conversation and returns its ID. `user` is the account key of a member of the project, as an `int`; any other account is refused. `agent` is the name of one of the app's own agents and has no default: the IronFlock assistant and other apps' agents are refused. `scope` is stored in the `scope` column. |
| `send_prompt(conversation_id, text, wait=True)` | Sends a prompt. With `wait=True` it returns when the agent's turn ends (`{"success": True, "response": ...}`); with `wait=False`, or while a turn runs, it answers `{"queued": True}`. Check `success`. |
| `cancel_conversation(conversation_id)` | Stops the agent's running turn. The conversation takes further prompts. |

- **`user` is a number, but the platform gives account ids as text**: `account_id` of the
  call context, `authid` on the rows and `get_signed_in_account` are texts, and a text as
  `user` raises `TypeError`. Write `user=int(ctx["account_id"])`. A parameter arrives as text
  too.
- Only the app that started a conversation, in the same stage, can send to
  it or cancel it. It cannot write into a conversation a person started in a
  chat tile.
- `user` owns the project or has the Read right on it, and the agent's tools run
  with that person's rights. Somebody who was only given the app is refused. A
  development run needs the developer who runs it. Nothing proves that the
  person is there or knows of the run. The project's owner pays its AI credits.
- **An app that takes `user` from a parameter** of env-template.yml needs one more step
  for its development run: that run gets only the parameter's `defaultValue`, and only the
  developer who runs it may be the `user`. So write the developer's own account key into
  `defaultValue` for the test, and take it out before the release. The key is the `authid`
  of a row they saved on the development board. With an empty parameter, let the app start
  no run and say so in its log.
- An agent may ask here too, with `ask_user`: the turn ends with a `question`
  row, and the app answers with `send_prompt`. In the agent's instructions, say
  what it does without an answer.
- No person sees such a conversation, so nothing in it can be confirmed: a
  tool that needs a person's confirmation is refused, also in the agents it
  delegates to, and the agent is told that the tool needs a person.
- Each app and stage may start at most 10 such conversations a minute, send 30
  prompts a minute and run 5 of them at once. A call beyond that fails with the
  error `ironflock.ai.rate_limited` (a `RuntimeError` in Python); wait and try
  again later.
- The three calls need `ironflock` 1.12.0 or later. An older app may name an older one in
  its requirements.txt: raise it there first.
- From IronFlock 1.7.58 on they also need the app's own
  credential (`APP_AUTH_ID`), as `transcribe_file` does. The device agent gives it
  to the container from version 0.20.14 on, and the SDK uses it by itself, so there
  is nothing to configure in the app.
- When the platform refuses one of them, the error's name tells what to do. In
  Python it is a `RuntimeError`, and `wamp_error_uri(err)` gives the name; the table
  of SDKs in "Text from a recording" has the other languages:

  | Error name | What it means |
  |---|---|
  | `wamp.error.not_authorized` | one of two: the IronFlock version has no conversations from code yet; or the app's container has no credential of its own. Then update the device agent to 0.20.14 or later, build the app with a current SDK and start it again. Everything else in such an app works, so do not look for the fault in its rights |
  | `wamp.error.authorization_failed` | the platform could not check the credential just now: try again a little later |
  | `ironflock.ai.rate_limited` | over one of the limits above |

### Knowing who is asking

When an agent's tool calls a device function, the SDK's call context tells the
handler, in three texts, who the call is for:

| Value | What it is |
|---|---|
| `conversation_id` | the conversation the person started, also when a sub-agent made the call: the ID in `ai-conversations`, in `ai-messages` and in the conversation row |
| `agent` | the name in ai-template.yml of the agent that has the tool, also when the IronFlock assistant asked it |
| `account_id` | the person of the conversation: the same ID as `authid` on the rows they save, and as `get_signed_in_account` returns |

`call_context()` returns a dictionary, or None when no agent called:

```python
from ironflock import call_context

async def create_report(machine_id: str, text: str):
    ctx = call_context() or {}
    await flock.append_to_table("reports", {
        "tsp": datetime.now(timezone.utc).isoformat(),
        "report_id": str(uuid4()),
        "machine_id": machine_id,
        "text": text,
        "conversation_id": ctx.get("conversation_id"),
        "reported_by": ctx.get("account_id"),
    })
    return "The report is filed."

await flock.register_device_function("create_report", create_report)
```

| SDK | Call | Outside a tool call |
|---|---|---|
| JavaScript | `callContext()`, before the first `await`: only Node 22.3 or later keeps it across one | `null` |
| Go | `ironflock.CallContextFrom(ctx)`: `ConversationID`, `Agent`, `AccountID`, `""` for a missing one | `nil` |
| .NET | `IronFlockClient.CurrentCallContext`, or `CallContext` of the invocation: `ConversationId`, `Agent`, `AccountId` | `null` |

- **Take the person from `account_id`, never from a tool's parameter.** A model
  writes the parameters, and a person can talk it into any name. The platform
  sets the context, and no other caller can. It says who the person is; what
  they may do is still the app's to check (app-users.md).
- **The conversation need not be one of the app's.** The IronFlock assistant and
  the chat tiles of other apps call the function too, and then
  `ai-conversations` has no such row. Do not refuse a call because of it.
- **In a run nobody attends**, `account_id` is the person the app named.
- Without a context, or without `account_id` (None or `null`, in Go `""`), treat the
  caller as unknown, and refuse what only certain people may do. None does not prove
  that no agent called: an older platform sends no context.
- In Python, read it in the handler itself, not in a thread that
  `run_in_executor` starts.

The call context, `attachments` and the role `opening` need IronFlock 1.7.58 or
later. The call context also needs version 1.14.0 or later of the SDK. With an
older one the import fails, so raise the version in requirements.txt first when an
older app names one.

## Text from a recording

`transcribe_file` turns the speech in an audio file into text: a voice note, the recording
of a shift handover. The file is in the app's own file storage (`flock.files`), and the
platform reads it there. **An app that needs a recording as text uses this call**, with no
speech service and no key of its own. Do not give the recording to an AI agent instead: the
agents' models read images, PDFs and text, but no sound. An agent can work with the text.

```python
result = await flock.transcribe_file(path, namespace="default", language=None, speakers=False)
```

The answer is `{text, language, duration, segments: [{start, end, speaker, text}]}`:

- `duration`, `start` and `end` are seconds. A segment is what is said between two pauses.
- `language` is the one you named or the one the platform found, and None when nobody speaks.
  Name it when you know it (`"en"`, `"de"`, `"de-CH"`).
- `speaker` is there only with `speakers=True`: a whole number from 0, no name. It means the
  same voice within one file only. Without it a segment in Python has no such key, so read it
  with `segment.get("speaker")`.

**What to know before you build on it:**

- **Formats:** MP3, MP2, M4A, MP4, AAC (ADTS), WAV, FLAC, Ogg (Opus, Vorbis) and WebM. The
  content of the file counts, not its name. Raw PCM without a header does not work.
- **A file** has at most 60 MiB and 60 minutes. An hour of MP3 at 128 kbit/s fits. An uncompressed
  WAV file (16 kHz, 16 bit, mono) reaches 60 MiB after about 32 minutes, so compress long recordings.
- **How much at once:** for each app and stage in a project 10 calls a minute, 3 at the same time,
  and 600 minutes of recordings in any 60 minutes. All apps in all projects of one owner have 4
  calls at the same time together, so another app can take the places. All devices of the app count
  together. An appliance has limits of its own on top, for all its apps together: 3 files at the
  same time, 20 files a minute and 1,200 minutes of recordings in any 60 minutes.
- **Put the files in a queue and plan with these limits.** Send one after the other, never all at
  once, such as after a night offline. An app whose machines record more than 600 minutes an hour
  cannot turn all of it into text: tell the user before you build it.
- **Price:** 0.33 AI credits for each started minute, rounded up to whole credits once per
  file: 1 credit for 3 minutes, 20 for an hour. The project's owner pays. A call the platform
  refuses costs nothing. Tell the user before you build it in.
- **It can take minutes.** The platform gives up after 4 minutes, and the SDK waits up to 300
  seconds. So let the code that stores or follows the recordings make the call, not a device
  function that a person or an agent waits for.
- **Never send it again after a timeout, a cancelled call or a lost connection without checking.**
  The platform may still have finished the text, and every text it finishes is paid. The SDK does
  not repeat such a call either. Write down in a table what was sent, before you send it.
- **On an appliance it needs the connection to the IronFlock cloud.** The app's code, the answer
  and the price are the same. The appliance hands the recording to the cloud, which has it turned
  into text by the speech service Deepgram, keeps it only until then and does not store the text.
  So the recording leaves the plant: tell the user before you build it in. Without the
  connection the call fails with `ironflock.ai.unavailable`. An app that also runs on appliances
  without it needs a way that works without the text. Agree on it with the user.

**Example.** A form on the board uploads a recording into the namespace `recordings`, whose
`contentTypes` take audio, and writes its key into the table `recordings` (board-forms.md,
"Uploading files with a form"). The app writes the text into a table of its own, which the
board shows:

```yaml
- tablename: transcripts
  description: The text of each recording, written by the app.
  maintainLatestFlagFor: [recording_id]
  columns:
    - {id: tsp, name: Timestamp, description: Time of the change (UTC), dataType: timestamp}
    - {id: recording_id, name: Recording, description: ID of the recording, dataType: string}
    - {id: state, name: State, description: "sent, waiting, done or failed", dataType: string}
    - {id: text, name: Text, description: What is said in the recording, dataType: string}
    - {id: language, name: Language, description: "Language of the text, such as en", dataType: string}
    - {id: seconds, name: Length, description: Length of the recording in seconds, dataType: numeric}
    - {id: problem, name: Problem, description: Why there is no text, dataType: string}
```

```python
from ironflock import wamp_error_uri

one_at_a_time = asyncio.Lock()  # the queue; a row can also come from the read and the subscription at once

async def on_recording(row, *args, **kwargs):
    recording = {"recording_id": row["recording_id"]}
    async with one_at_a_time:
        known = await find("transcripts", "recording_id", row["recording_id"])
        if known and known[0]["state"] != "waiting":
            return  # sent before: a second call would be paid again
        while True:
            await flock.append_to_table("transcripts", {"tsp": now(), **recording, "state": "sent"})
            try:
                result = await flock.transcribe_file(row["file_key"], namespace="recordings")
                break
            except RuntimeError as err:
                if wamp_error_uri(err) != "ironflock.ai.rate_limited":
                    await flock.append_to_table("transcripts", {"tsp": now(), **recording, "state": "failed", "problem": str(err)})
                    return
            # over a limit: the platform did not start, so the same file may be sent again
            await flock.append_to_table("transcripts", {"tsp": now(), **recording, "state": "waiting"})
            await asyncio.sleep(300)
        await flock.append_to_table("transcripts", {
            "tsp": now(), **recording, "state": "done", "text": result["text"],
            "language": result["language"], "seconds": result["duration"],
        })
```

`now()` and `find()` are those of [Answering what the board writes](#answering-what-the-board-writes),
and the app follows `recordings` as `follow_requests()` does there. A row that is still `sent` after
a restart has an unknown end, so a person decides about it. **With several devices, exactly one sends
a recording**, such as the one that made it or the one the row names. Otherwise each device sends it,
and each call is paid. A recording that people attach in a chat tile is in `attachments` of
`ai-messages` ([AI conversations](#ai-conversations)).

| SDK | Call | Error |
|---|---|---|
| Python | `transcribe_file(path, namespace=, language=, speakers=)` | `RuntimeError`; `wamp_error_uri(err)` gives the name |
| JavaScript | `transcribeFile(path, {namespace, language, speakers})` | `WampError` with the name in `error`; no answer in time: an `Error` with the `name` `TimeoutError` |
| Go | `TranscribeFile(ctx, path, &ironflock.TranscribeOptions{Namespace, Language, Speakers})`, or `nil`; `Speaker` is a pointer, nil without `Speakers` | `ironflock.WampURI(err)`; constants such as `URIAINotAudio` |
| .NET | `TranscribeFileAsync(path, new TranscribeOptions { Namespace, Language, Speakers })` | `OperationFailedException` with `WampErrorUri`; constants in `AiConversationErrors` |

- **No language found** is None or `null`, and in Go `""`.
- **To stop waiting earlier**, end the `ctx` in Go or pass a `cancellationToken` in .NET. JavaScript
  has no way to stop before the 300 seconds. In no language does this stop the transcription: it may
  still be made and paid.

| Error name | What it means |
|---|---|
| `ironflock.ai.file_not_found` | no such file or namespace. Without `namespace` also: the app declares namespaces, but not `default` ([Storing files](#storing-files)) |
| `ironflock.ai.not_audio` | no audio file, or none of the formats above |
| `ironflock.ai.file_too_large`, `ironflock.ai.audio_too_long` | over 60 MiB, over 60 minutes |
| `wamp.error.invalid_argument` | a `path` that cannot be a key, such as one with `../` or with a `/` at the start ("The path has to name a file in the app's own storage, …"); a `namespace` that cannot be a name; a wrong `speakers`; or a language the platform does not know |
| `wamp.error.not_authorized` | one of three: the app may not read the file; the IronFlock version has no speech to text yet; or the app's container has no credential of its own, because the device agent is older than 0.20.14 and has to be updated |
| `ironflock.ai.rate_limited` | over one of the limits above, or the platform is busy: try again in a minute, or later when the 600 minutes are used up |
| `ironflock.ai.no_credits` | the project has no AI credits left |
| `wamp.error.authorization_failed` | the platform could not check the app's credential just now: try again a little later |
| `ironflock.ai.unavailable` | the speech service or the storage does not answer now; the text was not ready within 4 minutes; or the recording gave more text than one call takes, so split it. On an appliance also: it has no connection to the IronFlock cloud, or the recording could not be read from it. The message says which, so keep it (`problem` in the example) |
| `wamp.error.no_such_procedure` | the platform's service or the app's data backend does not run, or does not know the call yet. The SDK has tried for 60 seconds. In JavaScript it is an `Error` without the name, and its message says that the procedure is not registered |

None of these is paid. A call that failed after the whole file was sent (it ran into the 4 minutes,
lost the connection, or the speech service failed) can still count 60 of the 600 minutes. A recording
that gave too much text counts by the size of its file, at least 60 minutes, and a large one uses up
the 600. So split a long recording before you send it again. Any other error without a
name, and `wamp.error.canceled`, say nothing about whether the text was made, so let a person decide
whether to send the recording again.

It needs IronFlock 1.7.58 or later, version 1.14.0 or later of the SDK, and on the device an
agent of version 0.20.14 or later, which gives the app its own credential. On an older IronFlock
version, tell the user, and leave the call out.

## The container on the device

What the device agent gives a container and expects from it:

- **Identity.** The agent sets `DEVICE_KEY`, `DEVICE_NAME`,
  `DEVICE_SERIAL_NUMBER`, `DEVICE_TIME_ZONE`, `SWARM_KEY`, `APP_KEY`, `APP_NAME`,
  `ENV` (`DEV` or `PROD`), `TUNNEL_DOMAIN`, `DEVICE_LAN_IP` and `DEVICE_PORT_FOR_<port>`, and the
  app's own credential for the SDK. It keeps current copies under `/data/env`,
  which only root can read. The SDK reads all it needs; never hard-code any of
  them.
- **The device's time zone** is `DEVICE_TIME_ZONE`, an IANA name such as
  `Europe/Berlin`, in the SDK `flock.device_time_zone` (in releases
  that have it). Take it as the default for a
  plant's zone instead of a parameter that everybody has to fill in. **A device nobody
  set up says UTC** (`Etc/UTC`), which looks like a real answer: let users change the zone on the
  board. The variable is missing where the device does not know its zone, on Windows,
  and with an older device agent, so handle that too. A changed zone reaches the app
  when it is stopped and started.
- **Parameters.** A production install gets the values users set, and the
  template's `defaultValue` for the rest. A development run gets only the
  defaults. For a parameter that names the `user` of a run nobody attends, see
  [AI conversations](#ai-conversations).
- **Files.** A single-image app gets `/data`, private to the app and kept across
  restarts and updates (deleted with the app), and `/shared`, shared by all apps
  on the device. Keep the app's state in tables anyway, and use these for files
  that belong to the device, such as a downloaded model or a cache.
- **Hardware.** A single-image container runs on Docker's bridge network with
  Docker's defaults: no `/dev`, no extra capabilities, no host D-Bus. To reach
  hardware (a serial port, USB, GPIO, CAN, BLE), declare `privileged.reason` in
  data-template.yml (app-templates.md). The user consents at install and at
  update, and can revoke it in the app's project settings. With the grant the
  container runs privileged, with the device's `/dev`, all capabilities and the
  host D-Bus; without it, with Docker's defaults. Without the declaration the
  release still publishes, with a warning in the build log, and runs with
  Docker's defaults. A development run needs no grant and follows the
  declaration: its build runs privileged exactly when
  `.ironflock/data-template.yml` declares `privileged`. Apps published before
  the declaration existed keep running privileged until a user revokes it. To
  ask for less than everything, use a one-service docker-compose.yml with
  `devices: [/dev/ttyUSB0]` (see Docker Compose below).
- **Logs.** Everything the program writes to stdout and stderr is the app's log
  in IronFlock. Write it unbuffered (`python -u`). From device agent 1.6.25 on,
  registry credentials, sign-in tokens and passwords in addresses are shown as
  `[redacted]` in app and build logs; never print the app's own secrets, which the
  platform does not recognise.
- **Start.** The container must be running 30 seconds after it starts, or the
  start counts as failed.
- **Crashes.** When a production app exits, the agent starts it again, waiting
  longer after each failure. A development run is not restarted. So handle
  expected failures (a sensor that does not answer, a lost connection) in the
  program, and let it exit on errors it cannot recover from.
- **Stop.** The program is the container's PID 1, which ignores SIGTERM unless it
  handles the signal. Exit on SIGTERM, or stopping the app waits until Docker
  kills it. Start it in exec form (`CMD ["python", "-u", "main.py"]`), never
  through a shell.
- **Development runs.** Running the app from the IDE is a development run (`ENV`
  is `DEV`): it writes to the app's development tables and gets default
  parameters. Its ports have tunnels of their own, whose labels end in `-dev`, so
  they never collide with the production install's. An http(s) one starts on and
  is private: only users with the Develop privilege on the device open it, from
  the IDE's side menu or at the URL `getRemoteAccessUrlForPort` returns. A
  tcp/udp one has no login, so it starts off; once somebody switched it on,
  `getRemoteAccessUrlForPort` returns its address when it is up. Switching a
  run's tunnel on or off, or its port Public, takes the Develop and the
  "Manage network" privilege on the device, both. The switches keep their
  setting from run to run.
- **Architectures.** Devices are arm64, amd64 or armv7. A `Dockerfile.<arch>`
  next to the `Dockerfile` overrides it for one architecture.

## Docker Compose

Use a `docker-compose.yml` when the app runs several processes, or bundles
third-party services (an MQTT broker, a database, a vendor's server) next to its
own code. It sits at the repository root. The whole stack starts and stops as
one app. What changes compared with a single image:

- **Every service gets the injected environment.** The agent gives each service
  its own `env_file` with the variables above: an `env_file:` you write is
  replaced, and a `${VAR}` in the file resolves against the injected values.
- **No `/data`.** Services get only `/data/env`, read-only. Keep files in named
  volumes: they survive stops and updates and are deleted when the app is
  removed from the device.
- **Published ports are remapped.** Each `ports:` entry with a host port gets a
  free host port on all interfaces (a host IP such as `127.0.0.1` is dropped),
  and `DEVICE_PORT_FOR_<port>` gives the real one. The port-template refers to
  the host port as written in the file. Publish only what users should reach,
  and let services talk to each other over the Compose network by service name.
  A `${VAR}` host port is not managed: it gets no remapping and no tunnel.
- **Privileged settings need a declaration and the user's grant.** The agent
  adds no privileges and no devices; a service gets what the file declares.
  These settings count as privileged: `privileged`, `cap_add`, `devices`,
  `device_cgroup_rules`, `security_opt` other than `no-new-privileges`,
  `network_mode`, `pid`, `ipc`, `uts`, `userns_mode` or `cgroup` set to `host`
  or `container:…`, `cgroup_parent`, bind mounts of host paths or of paths
  outside the app's folder (except read-only `/etc/localtime` and
  `/etc/timezone`), named pipes, `volumes_from: container:…`, top-level volumes
  with `driver_opts`, `external` or `name`, top-level networks with a `driver`
  other than `bridge` (`macvlan`, `ipvlan`, `host`), `driver_opts`, `external`
  or `name`, and secrets or configs read from a file outside the app's folder.
  A file that uses any of them needs `privileged.reason` in data-template.yml,
  and one that uses none must not declare it: the publish fails otherwise, and
  the validator reports both. `include`, and `extends` with a `file`, fail the
  publish with or without the declaration: a release carries only
  docker-compose.yml, so merge the files into it. A development build needs no
  grant: it runs with these settings when the declaration is there, and fails
  like a publish when the file uses them without it. In production the user
  consents at install and at update, and can revoke it in the app's project
  settings. Without the grant the agent removes these settings from the file
  before it starts the app, and writes to
  the app's log what it removed, so the app has to start without them. A
  `${VAR}` in these settings is allowed and counts as privileged, such as a
  serial port users choose with a parameter:
  `devices: ["${SERIAL_PORT}:/dev/ttyS0"]`. Apps published before the
  declaration existed keep their settings until a user revokes the grant.
  Request the minimum:
  `devices: [/dev/ttyUSB0]`, not `privileged: true`. A `devices:` entry names
  hardware that must exist, or the container does not start;
  `device_cgroup_rules` with a `/dev` volume works on every device.
- **No `profiles:`.** A service with profiles is left out of the release.
- **The same start rule.** Within 30 seconds every container must be running or
  have exited with code 0, and at least one must be running. Give long-running
  services `restart: unless-stopped`.
- **Each of your services is a part of the app.** A service of your own that
  talks to the platform has its own SDK session, and reaches the app's other
  services through the tables, device functions or topics, like any other part.

## Web UIs on the device

A web server in the container becomes reachable from anywhere through the
remote-access tunnel of its port:

1. **Serve on a fixed port** (bind `0.0.0.0`) and declare it in
   port-template.yml with `protocol: http`. A production install switches the
   tunnel of an http or https port on, and serves it as HTTPS with websockets.
2. **Write its URL into a table.** `getRemoteAccessUrlForPort(port)` gives the
   tunnel's URL. Write it into the device's row of the device table (keyed by
   `device_id`, see [Devices that register themselves](#devices-that-register-themselves)),
   at start. A development run writes the URL of its own tunnel
   (its label ends in `-dev`) into the development tables, and only users with
   the Develop privilege on the device can open it, unless the port is
   switched Public. `ironflock` 1.11.0 and
   earlier give a development run the production install's URL instead.
3. **Embed it in the board.** Bind widget-embed's `webUrl` to that column,
   filtered to one device (board-bindings.md, "Embedding a web UI the app
   serves").

**Design of the page.** When the app serves web pages of its own, design them
with Anthropic's `frontend-design` plugin (skill `frontend-design`) if it is
installed. If it is not, tell the user that they can install it with
`claude plugin install frontend-design@claude-plugins-official`, and design
the page without it until they have. The board is not built with it: a board
is made of widgets and follows the board references.

Rules for the page:

- **Who can open it.** An http tunnel is private: only people who are signed in to
  IronFlock and have access to the device open it, unless a user switches the port
  to Public. On the device's network it is open to everyone at
  `http://DEVICE_LAN_IP:DEVICE_PORT_FOR_<port>`. Show nothing there that the
  plant's network may not see. Anything that changes state needs a person the app
  knows: somebody signed in to IronFlock (next rule), or a login of your own. For
  people who have only a login of the app, the tunnel is no way in: the port has
  to be Public, and the app then checks every request and every websocket itself
  (app-users.md, "The app's own sign-in").
- **Who is signed in.** Behind the private tunnel the page's server reads the person's
  account id with `get_signed_in_account` (Python) or `getSignedInAccount`
  (JavaScript), `ironflock` 1.13.0 and later, on every request. On the plant network
  and on a Public port nobody is signed in, and the page has to work for that too.
  app-users.md, "Who is signed in on the app's own page", has an example and the
  rules; read them before you build such a page.
- **Relative URLs.** Load assets, call the API and open the websocket relative to
  the page, so it works on the device's network, through the tunnel and behind a
  reverse proxy path.
- **Push, never poll.** Send updates over a websocket; the tunnel carries it.
- **It fits where it is shown.** Embedded in the board, the page takes the
  board's colours and leaves out a header of its own. A page that opens inside
  another app's screen takes that screen's look, repeats nothing the screen
  already shows, and learns from a parameter in its address where it is.
- **It brings everything along.** Fonts, icons, scripts and pictures come from
  the container, never from the internet: the network of a plant may have none.
- **It suits the hands that use it.** On a touch screen the sizes of
  board-interaction.md hold. For work with gloves start at 56 px with 12 px
  between two targets, without hover, drag or small close crosses, and have it
  tried with the gloves people wear there.
- **No platform credentials in the browser.** The page talks to its own server,
  and the server holds the SDK session.
- **A machine's own HMI.** To show the web HMI a machine serves on the plant
  network, reverse-proxy it from a container on a declared port (see the
  IronFlock docs, "Embedding external HMIs").

## Several devices

- **Every row carries its device**: `device_key` is set on every row a device
  writes. Readings store the name with `path: kwargs.DEVICE_NAME` and pivot
  charts by it. The device table itself is keyed by a `device_id` column the
  device writes with its own key, because users delete its entries from the
  board (see the next section).
- **A device list and a page per device**: a data-driven menu over the device
  table whose item routes are built from the key
  (`route: $str:/devices/{{device}}` with
  `variables: [{label: $str:device, value: device_id}]`), and on the `*` page
  a filter `{column: device_id, operator: '=', value: '2', dataType: numeric, useRoute: true}`
  (board-navigation.md, pattern 2); the device's readings filter `device_key`
  the same way, since it holds the same number. The starter's board does this.
- **Settings per device or per machine**: key the settings table by a column
  that names the target (the board's rows have no `device_key`), and fill it in
  the form from the page's route, as a hidden field. Each device applies the
  newest row for its own key.
- **A device that leaves** keeps its rows, and users remove it from the lists by
  hand; see the next section.

## Devices that register themselves

Edge code usually announces the device it runs on, or the gateways, PLCs and
sensors it finds, by writing a row about it at start: a `devices` or `gateways`
table that fills itself. Such a device can never unregister itself. Silence
looks the same whether it is switched off for the weekend, cut off from the
network or scrapped, so neither the device nor the app can tell "offline" from
"gone". Only the people who run the devices know, and the board lets them say so:

- **Every self-registration table has a `deleted` column, and the board can
  delete each entry.** The device list gets a delete icon in its overview table
  or a "Delete" button on the device's page: the delete form of
  board-assets.md, "Editing and deleting an asset", writing the entry's key and `deleted: true`. The
  lists filter on `deleted` as every entity list does. Not optional: without it,
  every device that ever ran the app stays in the lists forever.
- **Never expire, hide or delete an entry automatically.** No "offline for 7
  days" rule, no code that writes `deleted`, no function a device calls to
  unregister. Show when each entry last reported (its `tsp`, or a heartbeat
  column it updates now and then) next to its state, so users can see which ones
  have gone quiet and decide.
- **Key the table by a column the device fills itself, never by `device_key`.**
  The platform stamps `device_key` from the writer: a device's rows carry its
  key, but a row the board writes has none, so a delete form on a table keyed by
  `device_key` writes its row to no device and hides nothing. Declare a key
  column (`device_id`, or `gateway_id` for what the device finds) and write it
  on every row: the device's own `int(os.environ["DEVICE_KEY"])`, or the serial
  number, MAC address or name the gateway reports. Route and filter by that
  column. Readings keep their `device_key`, which holds the same number for the
  device itself.
- **The device writes its other columns as plain values.** A column with
  `path: kwargs.DEVICE_NAME` takes its value from the writer too, so the board's
  delete row would clear it. Let the device write `device_name` from its
  environment like any other column; the delete row leaves it out, and the
  entry keeps its name.
- **Registration says `deleted: False`; nothing else the device writes does.**
  A row that leaves a column out keeps its value, so the device's later state
  rows keep a deletion in force: a device deleted while still running stays out
  of the lists until it starts the app again. Its registration at start writes
  `deleted: False`, so a device that is reinstalled, or comes back after all,
  reappears by itself. Say so in the delete dialog ("It reappears when it starts
  the app again").

## Checklist

1. The entity model is written down in `design/entities.md`: each entity has
   its own entity table, keyed by what identifies it, relations and readings carry
   those keys, and every entity users manage has a list, a "New" form in a
   dialog, and a detail page with edit and delete on the board, bound to the
   table itself. The board's routes follow the entity tree, except that what
   belongs to a device starts its own branch (board-route-tree.md, rule 6). Every table that devices or gateways register themselves
   in has a `deleted` column and a delete form on the board, is keyed by a
   column the device writes (not `device_key`), and its registration row writes
   `deleted: False`; nothing deletes an entry automatically.
2. All state is in tables, each with one writer named in its description, and
   every column the code writes is declared in data-template.yml.
3. Every row has a `tsp`; state rows are written on change and hold only the key
   and the changed columns. Entity tables are read with `{latest: true}` and a
   filter on `deleted`, never through a transform that deduplicates or cleans
   them. The one exception is a table with the users' roles: it is private, only
   the app's code writes it, and the board shows it through a private transform
   (app-users.md).
4. Board-written state is followed in the three steps above, with `ironflock`
   1.10.0 or later; the code never touches `flock.connection`, and `main()` never
   returns.
5. Table writes in long-running loops catch `RuntimeError`; expected failures
   are handled in the program and reported with `report_error` and a
   `user_message`. Recordings go to `transcribe_file` through one queue, each
   marked as sent before the call.
6. The program exits on SIGTERM, starts in exec form and logs unbuffered.
7. Nothing polls: the board binds, devices subscribe, web UIs push.
8. Each served port is declared in port-template.yml, its URL comes from
   `getRemoteAccessUrlForPort` and is written to a table, and the board embeds it
   from there. README.md names every port the installer has to switch: a tcp or
   udp port on, the port of the app's own sign-in Public. A page that needs to know
   the person asks the SDK on every request and treats a visitor from the plant
   network as not signed in (app-users.md).
9. A Compose app follows the rules above: no `env_file:`, no `profiles:`, no
   `${VAR}` host ports, named volumes for files, and only the ports users need
   published.
10. `design/` describes the app as it is now: its purpose, architecture, the way
    its users sign in (app-users.md), entity model, board and decisions match the code and the templates, and the
    starter's `TODO:` comments are gone.
11. Where board users talk to an agent, a widget-aichat writes its
    conversation row into a table of the app; the code follows the
    conversations in `ai-conversations` and `ai-messages`, and tools take the
    conversation and the person from `call_context()`. No board widget
    binds those two tables unless every viewer may see every conversation.
12. No flow makes users work around the code (rule 8): every intent takes one
    step, no value is entered twice, no field shows a concept users do not
    have, no rule has to be known and nothing is left to clean up by hand.
13. `scripts/validate.py <app-dir>` reports no errors.
