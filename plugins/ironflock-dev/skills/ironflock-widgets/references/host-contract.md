# What Studio gives a widget, and what it expects

Studio is the IronFlock frontend that renders boards. It is the only host widgets
have: the board view, the board editor, the Widget Editor's preview, the style
dialog's demo tiles and the AI chat all render widgets through the same
`widget-item` element. This file describes that contract as the platform
implements it.

## Contents

1. [Loading](#loading)
2. [Properties](#properties)
3. [The tile and its size](#the-tile-and-its-size)
4. [Theming](#theming)
5. [Events](#events)
6. [Where a widget renders](#where-a-widget-renders)
7. [Versions](#versions)
8. [Things a widget must never assume](#things-a-widget-must-never-assume)

## Loading

- A board stores, for every tile, a `package_name` (`widget-gauge`) and a pinned
  `version`. Studio imports the bundle by its path in the published package:
  `https://cdn.jsdelivr.net/npm/@ironflock/<package_name>@<version>/dist/<package_name>.min.js`,
  which jsDelivr minifies from `dist/<package_name>.js`, then that file as built
  from unpkg. Last it tries the bare package URL, where the CDN serves the file
  named by `main` in `package.json`: old versions were built to other paths. So
  the build must write `dist/<package_name>.js`, and `main` must name it.
- Studio then renders `<${package_name}-${version}>` and waits until that tag is
  registered. A bundle that registers any other name leaves the tile spinning
  forever, without an error anywhere.
- That file must be **an ES module that loads alone**: no static relative
  import, and no asset URL (`new URL('x.svg', import.meta.url)`). On the bare
  package URL those resolve outside the package. Inline assets as strings, or get
  a base URL from the host (widget-scada's `baseUrl`).
- Code that only some configs need can be a **chunk the entry loads with
  `import()`**: the build writes it next to the entry, and the browser fetches it
  from there. The widget must work without it
  ([component.md](component.md#code-loaded-on-demand)).
- **Bare imports resolve through Studio's import map**, which gives every widget
  the same instance of the shared libraries. It maps:

  | Specifier | Version |
  |---|---|
  | `lit`, `lit/…`, `lit-html`, `lit-element/…`, `@lit/reactive-element` | lit 3.3.3 |
  | `@material/web/…` | 2.4.1 |
  | `echarts/core`, `echarts/charts`, `echarts/components`, `echarts/renderers`, `echarts/features`, `zrender/…` | 6.1.0 (bare `echarts` is **not** mapped) |
  | `@vaadin/grid`, `@vaadin/text-field`, `@vaadin/checkbox` and their bases | 25.1.3 |
  | `flatpickr`, `lit-flatpickr` | 4.6.13, 0.4.1 |
  | `tslib`, `tinycolor2`, `@open-wc/dedupe-mixin` | 2.8.1, 1.6.0, 1.4.0 |

  The map is part of Studio's page. Any other bare specifier left in the bundle
  fails to resolve on cloud, and the tile never appears.
- Besides `main`, Studio fetches `src/definition-schema.json` and
  `src/default-data.json` of the pinned version (both are required, or the widget
  cannot be added or edited), and `thumbnail.webp`, then `thumbnail.png`, for the
  palette. So `files` in `package.json` must ship `dist`, `src` and the
  thumbnails.
- **Dev mode** (Studio's Vite dev server): bare `widget-*` imports are aliased to
  the sibling folders `../ironflock-widgets/widget-*`, which resolve to their
  built `dist/`. Studio dedupes lit, `@material/web` and vaadin, and points
  echarts at `widget-gauge/node_modules/echarts`. The pinned version is rendered
  as is, so the local build must register exactly the version the board pins.
- **Appliance builds** bundle each widget package at the version Studio's lockfile
  installs, and render that build whatever version a board pins.

## Properties

Studio sets these properties (never attributes) on the element before its first
update:

| Property | Content |
|---|---|
| `inputData` | The tile's config, shaped by `definition-schema.json`, with every data binding replaced by data. |
| `theme` | `{ theme_name, theme_object }`. |
| `route` | The current page path relative to the board root, including `?query`. |
| `timeRange` | `{ start?, end? }`: the URL parameters a calendar filter set, as strings of epoch milliseconds. |
| `dataReady` | `boolean`. `false` until every bound table was read once with all its columns, and again after a page change or an edit that gives the tile other bindings. A failed read leaves it `false`. `undefined` in an older Studio: treat it as `true`. |
| `dataFailed` | `string[] \| undefined`: the settings whose tables could not be read, as paths into `inputData` such as `formFields.2.values`. Set only when every read was answered. Studio tries again by itself; when that works, both properties change in one update. |
| `dataMore` | `string[] \| undefined`: the lists that may hold more rows in the database than `inputData` brings, as paths like those of `dataFailed`. A binding's read was filled up to its `limit`. The widget can ask for further rows of these with `data-query`. The same array stays while it names the same lists. `undefined` in an older Studio, and when every list came whole. |
| `baseUrl` | widget-scada only: where its symbol SVGs are. |
| `accessToken` | widget-mapbox only: the Mapbox token. |

These names are taken: don't use them for anything else. Studio also binds the
element's `class` and `style` attributes, so never overwrite them on `this`.

### inputData

- **A new object arrives on every data update**: when the tile mounts, when its
  config or the route changes, and on every row the device publishes. Realtime
  rows are not throttled. Studio never mutates an object it already handed over,
  and it shares rows with other tiles, so the widget must never mutate it
  either.
- **Bindings are already resolved.** A `tableRef` at an array position becomes
  an array of rows shaped by the binding's `format` (the schema's `items`),
  **oldest row first**. A `valueRef` becomes the newest value of its column, or
  `null`. A missing table gives `[]`.
- **Constants arrive as plain values.** The `$str:`, `$num:` and `$bool:`
  prefixes a board stores are parsed away. A number field the user cleared is
  left out of an object and is `null` in an array.
- **Timestamps arrive as epoch milliseconds** (numbers): `tsp` and every other
  timestamp column. A static config can hold ISO strings instead.
- **Secret columns arrive masked** as `'••••••••'`.
- **Studio removes keys the pinned version's schema does not declare, and `null`
  values, inside declared object settings** before the widget sees them.
  Undeclared top-level keys and keys directly in list items pass through. Either
  way, a setting that is not in the schema is invisible in the editor and rejected
  by the AI: don't rely on one.
- **Studio does not apply `default` values or evaluate `condition`s.** A key whose
  condition is not met still arrives, until someone opens the tile in the editor
  and saves.
- **It can be `{}` or hold only a part of the data**: right after a drop, when the
  data layer is slow (Studio renders anyway after 15 s), and in the AI chat. While
  `dataReady` is `false`, a missing value means "not known yet": show no "no data"
  text, and do not let people save over a record the widget has not read. Any field can be missing,
  `null`, `''` or of an unexpected type, because boards keep configs written for
  older versions and board templates are written by hand.
- When the data layer fails, or the viewer lacks access, Studio shows its own
  notice and does not render the widget at all. When only some tables of a drawn
  widget cannot be read, `dataFailed` names them: a form whose dropdown list
  failed stays usable, one whose stored values failed does not.

### theme

- `theme_object` is an ECharts theme (keys such as `color`, `backgroundColor`,
  `title.textStyle.color`, `title.subtextStyle.color`). Studio ships 14: light,
  dark, chalk, essos, halloween, infographic, macarons, purple-passion, roma,
  shine, vintage, walden, westeros, wonderland.
- `theme_object` is **undefined** on boards without a theme (`---`, and every new
  board) and in the AI chat.
- `theme_object` is loaded asynchronously and **merged into the same object**, so
  its arrival does not change the `theme` property. Read it at the point of use
  (in `render()`), not only when `theme` changes.
- Only `theme_name` is stored with the board.

### route and timeRange

- `route` is `''` at the board root, has no leading slash guarantee, and is
  undefined outside boards (Widget Editor, style demo, AI chat). Hidden pages that
  stay mounted get their own route. Never read `window.location`.
- `timeRange` is only set when the config has bindings with query parameters.
  Parse its values with `Number()`.

## The tile and its size

- Studio's `widget-item` paints the tile: `background-color:
  var(--re-tile-background-color, #ffffff80)`, a 1 px border
  (`--re-tile-border-color`), a radius (`--re-tile-border-radius`, default 8px)
  and `color: var(--re-text-color, #333)`. It clips overflow.
- The widget element gets `width: 100%; height: 100%` and no `display`. A custom
  element is `display: inline` by default, so the widget's `:host` must set
  `display: block` (or flex or grid). There is no padding.
- Sizes are real layout sizes, not CSS transforms, and they change all the time:
  window resizes, zoom (0.25× to 3× in edit mode), style changes, layout edits.
  A new tile is about 200 × 150 px. Tiles can be as small as 20 × 20 px, and
  pages that were visited stay mounted with `display: none` (up to 6), so a
  widget keeps receiving data at **0 × 0**.
- Other places: the Widget Editor preview is a user-resizable box (minimum
  100 × 24), the style dialog's demo tiles are 292 × 250, the AI chat 600 × 350.
- Each tile is its own stacking context and clips its content. A menu, dialog or
  tooltip that has to extend beyond the tile must use the top layer (a `<dialog>`,
  the popover API, or a Material component that uses it).
- **The screen is not always the window.** The top layer spans the browser
  window, but a board can be shown in a part of it: the board editor draws a
  mobile board on a phone-sized canvas in the middle of a desktop window, and a
  board view has Studio's bar above it. Studio sets the rectangle of the screen
  the board is shown on as CSS custom properties, in CSS pixels relative to the
  window: `--re-screen-left`, `--re-screen-top`, `--re-screen-width` and
  `--re-screen-height`, and its corner radius as `--re-screen-radius` (the
  editor's phone canvas has rounded corners, a real screen none). They inherit
  into the widget's shadow tree and into its top-layer elements. A panel that
  belongs to the screen (a drawer, a bottom sheet, a full-screen view, the
  scrim behind them) is drawn inside a box of exactly that rectangle, with that
  radius and `overflow: hidden`, so it slides in from the screen's edge and
  nothing of it shows outside the screen, and a widget that picks a form by the screen's size (a bottom sheet
  below 600 px) reads the width from `--re-screen-width`, not from
  `window.innerWidth` or a media query. Read them with `getComputedStyle(this)`
  when the panel opens. Where they are not set (Studio before mobile boards,
  the Widget Editor's preview, the AI chat) use the window: fall back with
  `var(--re-screen-left, 0px)` and so on.
- Layout positions can carry `fixedWidth`/`fixedHeight` (the tile keeps a pixel
  size; a widget asks for it with the root `layout` of its schema, see
  [config-schema.md](config-schema.md#layout)) and `aspectRatio` (widget-scada: the tile keeps the symbol's shape, and
  its background, border and radius are made transparent).

## Theming

CSS custom properties are set on the board and, for a tile with its own colours
(`custom_style`), on that tile's `widget-item`. They inherit into the widget's
shadow tree:

| Property | Default | Notes |
|---|---|---|
| `--re-text-color` | `#334d5c` | Overrides the theme's text colour. |
| `--re-background-color` | `#fefefe` | The board background, behind the tiles. |
| `--re-tile-background-color` | `#ffffff80` | Translucent by default, transparent with the light theme. |
| `--re-tile-border-color` | `#fefefe` | |
| `--re-tile-border-radius` | `8px` | |

- When a user picks a theme, Studio overwrites the board colours from it: the
  background and tile background from `backgroundColor`, the text from
  `title.textStyle.color`, the tile border from
  `timeAxis.splitLine.lineStyle.color[0]`.
- A board style edit only changes these custom properties; the widget is not
  told. A per-tile style change additionally calls `requestUpdate('theme')` on
  the element. A widget that resolves colours through `var()` chains needs
  neither.
- Never set by Studio, so don't rely on them: `--re-primary-color`,
  `--re-accent-color`, `--re-hover-color`, `--re-border-color`.
- Fonts: the page loads Roboto and Material Symbols Outlined (used by
  `md-icon`). There is no font variable for widgets.

## Events

The only way a widget acts on the platform is by dispatching an event on itself.
Studio listens on the element, so bubbling is not required; navigation widgets
dispatch with `bubbles: true, composed: true` anyway.

| Event | `detail` | What Studio does |
|---|---|---|
| `nav-submit` | `{ path }` | Opens a board page. `/x` is relative to the board root, anything else to the current page's parent. A `?query` in the path is merged into the URL (`'undefined'`, `'null'` or `''` delete a key). An empty path opens `/`. `/close` closes the board, in a release that knows it: hand it on unchanged, too. `/@<app name>/<path>` opens another app's board in the same project, with only the path's own parameters; hand it on unchanged (a `*` filled from the current URL is off by one segment there). |
| `param-submit` | `{ params: { [key]: string \| undefined } }` | Merges the parameters into the URL of the current page. `undefined` or `null` deletes a key. Widgets bound with `useFilter` filters re-query. |
| `action-submit` | `{ actionApp, actionDevice, actionTopic, args }` | Calls the device function `<swarm>.<actionDevice>.<app>.<stage>.<actionTopic>` with `[args]`. `actionApp` is the numeric app key and must match exactly. The result is discarded; failures show a toast. Without `actionApp` or `actionTopic` nothing happens. |
| `data-submit` | An array of `{ swarm_app_databackend_key, table_name, column_name, value }` | Groups the items into one row per table, adds `tsp` (now), turns `NaN` into `null` and publishes the row to the app's table. Items without a key or table are skipped. |
| `form-data-submit` | `{ items, waitUntil, answer? }`: `data-submit` items | Claims the event by calling `waitUntil(promise)` during the dispatch and writes the rows as for `data-submit`. The promise resolves once they are stored and rejects with an `Error` whose message (localized) says why; `column` (`{ swarm_app_databackend_key, table_name, column_name }`) names the refused column where the database did. An older Studio does not claim it: send `data-submit` then. |
| `file-data-submit` | `{ items, waitUntil }`: `data-submit` items plus file items `{ swarm_app_databackend_key, table_name, column_name, file: File, namespace, contentType }` | Studio after 3.5.8 only. Claims the event by calling `waitUntil(promise)` during the dispatch. Uploads each file into the FleetFiles namespace of the item's app under a key of its own (`<YYYY-MM-DD>/<random>/<file name>`), puts the key in as the item's value, then writes the rows as for `data-submit`. If an upload fails, no row is written. The promise resolves once the rows are written and rejects with an `Error` whose message (localized) says why, which the widget shows. |
| `media-data-submit` | `{ items, waitUntil, progress }`: `data-submit` items and file items as for `file-data-submit`, each with an optional `row` (the index of its row within its table; absent: the table's one row), and on a file item `id` (the same on every retry), an optional `key` (stored by an earlier attempt) and an optional `urlColumn` (`{ swarm_app_databackend_key, table_name, column_name }`, same table and row) | Studio with media support only (widget-form's media field). Claims the event by calling `waitUntil(promise)` during the dispatch. Stores each file item without a `key`, one after another, calling `progress(id, 'uploading')` before and `progress(id, 'stored', key)` after; an item with a `key` is not uploaded again and is reported `stored` at once. A failed upload is reported `failed` and rejects the promise; no row is written. Then it puts each key in as its item's value and the object's URL (or `null`) into `urlColumn`, groups the items into rows by databackend, table and `row`, each with `tsp`, a later item for a column winning, and writes the tables in the order their first item appears. A table with several rows goes out as one acknowledged publish on `bulk.<swarm_key>.<app_key>.<table>` (rows in `args[0]`), which fleetdb inserts all or none; where the router refuses that topic to board sessions (`not_authorized`, a router before the `board_writer` bulk rule) Studio publishes the rows one by one, leaving the earlier ones written if one fails. It stops at the first table that fails; the promise then rejects. A widget that retries sends the same row values (ids, stored keys), so entity tables keyed by those ids take the retry as an update. |
| `data-query` | `{ paths, search?, where?, orderBy?, offset?, limit?, count?, before?, respondWith }` | Studio with list search only. Claims the event by calling `respondWith(promise)` during the dispatch and reads rows of the lists at `paths` from the database: the ones that match a search, the ones after those in `inputData`, or the ones that hold a value. See "Rows beyond the ones in inputData". |
| `ai-connect` | `{ settings, provide }`: `settings` is the tile's `inputData`; `provide(el: HTMLElement)` hands the widget an element | Studio with AI chat tiles only (widget-aichat). On a board tile, Studio answers during the dispatch with `provide(<its chat element>)`: the list of the viewer's conversations of this tile, the messages, the message field and the microphone. The widget mounts that element and keeps it until a later dispatch is answered; an answer to an older dispatch is ignored. Dispatch it once in `firstUpdated()` and again when the settings change, with `bubbles: true, composed: true`. Studio takes the agent and the conversation row from the widget's stored settings and the scope from the tile's resolved data, not from `detail.settings`. Nobody answers outside a board tile (the demo, the AI chat, an older Studio): show a static preview with one sentence saying the chat works on a board. |
| `widget-defaults` | A config object | Widget Editor only: replaces the defaults the form fills in (widget-scada sends the selected symbol's defaults). Needs `bubbles: true, composed: true`. |

- `nav-submit` and `param-submit` only work on boards. In the Widget Editor and the
  AI chat nothing handles them.
- Neither can set a parameter Studio keeps for itself: `editor`, `chrome`, `testerview`,
  `ticket`, `share`, `ownertransfer`, `install`, `ailayout`, `ph_distinct_id`,
  `ph_session_id`, `ph_ts`, `_ga` and `_gl`. Studio drops them, also from a link the widget
  draws, and does not send a form that would set one. So a widget needs another name for a
  parameter of its own.
- `action-submit`, `data-submit`, `form-data-submit`, `file-data-submit` and `media-data-submit` work everywhere,
  **including the Widget Editor's preview and the AI chat**: a click there switches
  a real device, writes a real row or stores a real file.
- `data-query` only reads, and reads what the tile's own bindings read: the
  widget names settings, never a table or a column, and the viewer's session
  does the read. It works wherever the tile has data.
- `ai-connect` is the only way a widget offers AI chat. The host mounts its own
  chat element; a widget never calls the AI, writes a conversation or reads
  one.
- Any other event name is ignored. That is what makes a new event safe to add: a
  widget that sends one must check that a host handled it (`form-data-submit`,
  `file-data-submit`, `media-data-submit`: nobody called `waitUntil`) and tell the user when none did, because an older
  Studio, or an appliance build that bundles one, silently drops it. For
  `data-query` nobody called `respondWith`: the widget then goes on with the rows
  it has and tells nobody.
- Never put a `File`, `Blob` or other object into a `data-submit` value: Studio
  publishes it as JSON (`{}`), which lands in the column as garbage.

### Rows beyond the ones in inputData

A list bound with a `tableRef` arrives as the newest rows up to the binding's
`limit`. The table may hold thousands more. `dataMore` names the lists for which
that may be so, and `data-query` reads further rows of them:

```js
const detail = {
    paths: ['formFields.2.values'],
    search: { term: 'pump', in: [{ path: 'formFields.2.values', key: 'displayLabel' }] },
    limit: 50,
    respondWith: (promise) => (answer = promise)
}
let answer
this.dispatchEvent(new CustomEvent('data-query', { detail, bubbles: true, composed: true }))
if (!answer) return searchTheRowsIHave()   // an older Studio, the demo
const { items, more, at, total } = await answer
```

| Member of `detail` | Meaning |
|---|---|
| `paths` | The settings to get rows for, as in `dataMore`. Several paths must be bindings of one table with the same filters, limit and window, as the columns of a table are. |
| `search` | `{ term, in: [{ path, key }] }`: what the viewer typed, and where to look for it. `key` is the key of the list's items that holds the text, such as `displayLabel`; leave it out for a list of plain values. An entry whose key holds no text (a timestamp, a constant) is left out. An empty term searches nothing. |
| `where` | `{ path, key, values }`: only the rows whose `key` holds one of the values. For the label of a stored choice that is not among the loaded rows, and to check whether a value exists. |
| `orderBy` | `[{ path, key, direction }]`, `'asc'` (default) or `'desc'`. The database orders by the stored value: text without case and accents and with numbers by size ("Line 2" before "Line 10"), empty values last. |
| `offset`, `limit` | Which rows of the result: leave out `offset` rows, then at most `limit` (default 50, at most 3000). |
| `count` | `true`: also answer with `total`, the number of rows of the whole result. It costs a second query: ask for it on the first page only. |
| `before` | The `at` of the first page's answer, on every later page. Rows written since then do not count, so the pages do not shift. |

The promise resolves with `{ items, more, at, total? }`. `items` has one array per
path, shaped like that list in `inputData`, and all in the same order, so the
entries at one index are one row. `more` says whether rows follow. The rows come
**first row first** in the order asked for, not oldest first as in `inputData`:
with a term the rows that contain it, then the similar ones, best first; then
`orderBy`; without both, the newest first. The binding's filters apply, with the
page's parameters and route segments as for `inputData`, so a dependent dropdown
is searched within its parent's choice.

The promise rejects with an `Error` that has a `reason`:

| `reason` | Meaning | What the widget does |
|---|---|---|
| `'unsupported'` | This list cannot be asked that: the project's data backend is older (an appliance that was not updated), the path is no bound list, or a column holds nothing to search or order by. | Goes on with the rows it has, for this list. |
| `'mixed'` | The paths are bindings of more than one table or query. | The same. It is a mistake of the board or the widget. |
| `'failed'` | The read went wrong this time, or the tile got other bindings meanwhile (a page change). | Keeps what it shows and asks again when the person goes on. |

Rules for a widget that uses it:

- **Ask only for lists in `dataMore`.** A list that came whole is searched and
  sorted in the browser, at once and without a request.
- **Wait until the person stops typing** (250 ms) and ignore an answer to an
  older question: answers can overtake each other.
- **A row can come twice** when rows are written while the person scrolls. A
  widget that lists records leaves out the ones it has, by their key.
- **Keep `inputData` as the truth for what is stored.** Rows from `data-query`
  are a snapshot: they do not update when the table changes. A table that shows
  them reads its pages again when a new `inputData` arrives, at most every few
  seconds.
- **Without an answer the widget still works**: nobody claimed the event, or the
  promise rejected. It searches and shows the rows of `inputData`, as before.
- How similar a text must be to count as found is the board author's setting on
  the binding (`search.minScore`), not the widget's.

### The app's answer to a save

An app applies a saved row after it was stored, and may still refuse it. A widget
that waits for that adds `answer` to the detail of `form-data-submit`,
`file-data-submit` or `media-data-submit`:

```ts
answer: { swarm_app_databackend_key, tablename, key: '<table>:<id>' }
```

`tablename` is the table the app publishes its answers in. `key` names the saved
row: its table and the ID the widget generated for it, which one of the items must
write. Use it only where an ID is used once, not where a record is saved again
under the same ID. One answer covers the whole save. Rows beside the answered one
need IDs of their own, or a second try can store them twice.

The app publishes one row per saved row: `answer_key` (the same `<table>:<id>`),
`result` (`applied`, `refused` or `incomplete`), `reason` (text for the person),
and optionally `field` (the refused column) and `record_id`.

Studio writes the answered row last and waits up to 10 seconds. The promise
resolves with `{ outcome: 'applied', recordId? }` or rejects with an `Error` that
has an `outcome`:

| `outcome` | Meaning | Next try |
|---|---|---|
| `refused` | The app did not carry it out. `column` names the field, if the app did. | with a new ID |
| `incomplete` | The app stored a part; nothing more follows. | none |
| `unconfirmed` | No answer yet. The app may still carry it out. | the same ID and the same items; lock the fields until then |
| `notSaved` | The app got nothing: the rows were refused, an upload failed, or the answers cannot be read. | the same ID, also with other values |
| `alreadySent` | The ID was used before with other values. Nothing was written. | none |

- An app counts an ID once, a refused one too. That is why a corrected save needs
  a new ID, and why an unconfirmed one must not change.
- `unconfirmed` comes with `later`, a promise that settles like the save when the
  app answers after all, for up to 10 minutes. Follow it and unlock the fields
  then. If it ends with `unconfirmed` again, keep the message and the lock.
- Closing or resetting the form starts a new entry with a new ID. Both must work
  while the fields are locked.
- For a second try of an upload pass the same `File` object: Studio takes over one
  that is still on its way instead of sending the file twice.
- An older Studio ignores `answer` and resolves with `undefined` once the rows are
  stored. Only `outcome === 'applied'` means that the app has accepted.
- Show the message as text, in the form, and bring it into view
  (`scrollIntoView({ block: 'nearest' })`). Studio shows it itself only when the
  person does not see the tile; `boardLeft` on the error says that it has.

## Where a widget renders

| Context | Notes |
|---|---|
| Board, view mode | The normal case. |
| Board, edit mode | The element gets `style="pointer-events: none"`; Studio draws its own handles over the tile. The widget is not told that it is in edit mode. |
| Widget Editor preview | Live data from the unsaved config; every form change sends a new `inputData`. No `route`. |
| Style dialog demo | widget-gauge, widget-value and widget-linechart only: `default-data.json` is passed raw as `inputData`. |
| AI chat | The AI shows widgets it built; it can disable them, which removes the element. |
| Screenshots | A headless browser loads the board for reports, waits until the data is loaded plus about 5 s, fires a `resize`, and captures. The widget should reach its final look on its own, without hover or clicks. |

There is no "editing" property. A widget must look and behave the same in all of
them.

## Versions

- npm versions are immutable, and a board's pinned version is never rewritten. A
  widget dropped from the palette, or created or edited by the AI, gets the
  version the platform registered as current. Existing tiles move to a new version
  only when someone picks it in the Widget Editor's version list.
- So every released version keeps rendering for years, with configs written for
  it, and a new version receives configs written for every older one.
- For crash-class fixes Studio can set a minimum version per widget: on cloud,
  older pins render that version instead. Appliances always render
  the version they bundle.

## Things a widget must never assume

- That `inputData` is complete, current-schema, or safe to mutate, or that an
  empty list means there is no data while `dataReady` is `false`.
- That `theme` or `theme_object` is defined, or that a new `theme_object` comes
  with a new `theme` object.
- That `route` is defined, or that `window.location` describes its page.
- That the tile background is opaque, or that the widget should paint it.
- That it is visible, large, or mounted only once. Studio reorders tiles by moving
  their DOM nodes, which disconnects and reconnects the element in one task.
- That it is the only version of itself on the page.
- That it can tell the editor or a preview from the live board.
- That `nav-submit` navigates everywhere, or that `action-submit` returns a
  result.
- That an exception stays inside the tile. There is no error boundary; a throw in
  a lifecycle method can blank the tile or break the board.
