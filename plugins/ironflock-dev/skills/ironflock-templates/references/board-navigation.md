# Pages and navigation

This reference covers the page tree of board-template.yml (`layout` and its
`subRoutes`) and how users move between the pages: reachability, the link that
closes the board (`/close`, on every page), how menus highlight their items, how a
link resolves, and the navigation patterns. Which
pages a board has is decided first, with board-route-tree.md. The forms of
boards on which users create, edit and delete records are in board-forms.md. It
assumes the board's anatomy and the literal prefixes (`$str:`, `$num:`,
`$bool:`) from board-template.md, "Anatomy" and "Literal values".

## The page tree

`layout` is a tree of pages:

```yaml
layout:                         # /
    gridLayout: [...]
    subRoutes:
        machines:               # /machines
            gridLayout: [...]
            subRoutes:
                '*':            # /machines/<anything>: one page for every machine
                    gridLayout: [...]
```

- **Page names** use letters, digits, `.`, `_`, `-` and `*`. A `*` page matches any
  segment, and the widgets on it read the segment with `useRoute` filters.
- **Every page needs a `gridLayout`.** It may also carry `overflow: true` or
  `false`: the page scrolls or is fitted onto the screen (board-layout-style.md,
  "Pages that scroll").
- **A widget is on a page** when that page's `gridLayout` has an entry whose `id`
  is the widget's `layout_id`.
- **Shared widgets:** to show the same widget on several pages (a menu, say), add
  the same id to each page. Give it the same position on every page, because moving
  it in the editor moves it everywhere.

## Every page users see is reached by clicking

People move through a board only by clicking: nobody types a route, and a kiosk
screen has no address bar. So:

- **Every page users see must be reachable from the home page** (`/`) through a
  series of clicks, and **must lead back home.** A page that nothing links to
  cannot be opened, and a page without a way back traps its user. The validator
  follows every link from the home page the way the board does, and reports each
  such page it cannot reach, and each page with no way back, as an error.
- **A page that only holds the pages below it need not be reachable.** The route
  `/devices/*` needs a `devices` page above it, but users may open each device
  straight from a menu on another page and never see `/devices` itself. Give such
  a transient page no widgets (`gridLayout: []`), and the validator skips it. A
  page with widgets is one users see, so it must be reachable. If a link opens an
  empty page after all, the validator warns, because users see a blank screen.
  A data-driven menu's item routes are absolute, built from the key
  (`route: $str:/devices/{{device}}`, pattern 2), so the menu reaches
  `/devices/*` from any page: a relative route from `/` would open
  `/<device_key>`.
- **These widgets move between pages**, and the validator follows all of them:
  - the navigation widgets: widget-navbar, widget-sidenav and widget-navbutton;
  - a widget-table `button` or `image` column, from version 1.4.0 on: a `link`
    without a scheme (`/machines/press-1`) opens that page in place, and with
    `styling.rowAction: $bool:true` the whole row does (a `button` or `edit`
    column);
  - a link in a widget-markdown card (`<a href="/settings">`), from version 1.1.5
    on; one with `target` or `download` stays with the browser;
  - a widget-form's `submitNavigationRoute`, after a save. It can name the record
    just saved (board-forms.md, "Waiting for the app's answer").

  A link with a scheme (`https:`) in a cell opens in a new browser tab. Older
  versions of widget-table and widget-markdown look for every link at the root of
  the site, where a board page is not found. Menus stay the way around the board:
  use links in cells and cards for the records and details they show.
- **Put the same menu on every page of one level, at the same position**, so it
  reads as the board's menu. Its last entry closes the board (next section).

## Every page closes the board

**You choose the widget that closes the board, and every page with widgets needs
one.** Nothing else does it for you. Normally it is the last entry of the main menu,
which is on every page:

```yaml
navItems:
    - {label: $str:Machines, iconName: $str:precision_manufacturing, route: $str:/machines}
    - {label: $str:Close, iconName: $str:close, route: $str:/close}     # always the last entry
```

`/close` is a reserved link, not a page: a click closes the board. A board fills the
screen, and an installed app has no Back button, so without this entry people do not
find the way out.

- **Do not count on Studio's own close button.** It is only an emergency exit for
  boards without the link: hidden until somebody moves the mouse or touches the
  screen, and then on top of the tiles. A page that leaves closing to it is not
  finished. On a page with the link it does not appear, so leave no tile empty for it.
- **The link works in every widget that opens pages:** an entry of a widget-navbar or
  widget-sidenav, a widget-navbutton, a link in a table cell or a card, the page a
  form opens after a save. Write exactly `/close`, without anything behind it.
- **What counts as the way out of a page** is a menu entry, a widget-navbutton, or a
  link in a card, as `<a href="/close">Close</a>` or `[Close](/close)`. An entry with a rule
  counts too ("Entries for some people only", below). What is there
  only sometimes does not: a link in a table's rows, the page after a save, or a tile
  with `hideWhenEmpty`.
- **A menu filled from a table cannot hold a fixed entry.** Where it is the only
  menu on a page, a widget-navbutton does it (`title: $str:Close`,
  `iconName: $str:close`, `route: $str:/close`). So does one on a page without a
  menu.
- **Where there is nothing to close**, on a kiosk screen, in a board opened by a
  share link or embedded in another page, and in a picture of the board, the entry is
  left out of the menu, a button for it is not drawn, and other links to it do
  nothing. So keep the entry on a board for a kiosk as well, and do not take a
  picture without it for a mistake.
- **Do not name a page at the root of the board `close`:** the link would open that
  page and no longer close the board. A page further down (`/shift/close`) is
  fine.
- **It needs an IronFlock release that knows the link.** An older one opens the
  board's home page instead, which does no harm.

A board for phones follows the same rule, with the entry in its bottom bar
(board-mobile.md). The validator warns about pages without such a link, and
about a board with a page of that name.

## How menu items are highlighted

widget-navbar and widget-sidenav (version 1.0.26 and later) compare an item's
route with the current route **segment by segment**, after filling in its
`{{variables}}` and `*` segments, and of all items that match they highlight
only **the most specific**:

- **An absolute item matches its page and every page below it.** `/machines`
  matches `/machines/press-1` too. An item for the home page (`/`) matches only
  the home page.
- **A relative item** (no leading `/`) matches a page whose route ends with it.
  An item `press-1` matches `/machines/press-1`, but not its tab page
  `/machines/press-1/history`, where the absolute item `/machines/press-1`
  stays highlighted. That is one reason why data-driven menus use absolute item
  routes (pattern 2).
- **The most specific match wins.** An item that names the current page beats
  one that names a section it is in, and a deeper section beats a shallower one.
  On `/reports/daily`, only `/reports/daily` is highlighted, not `/reports`.
  Segments are compared whole, so `/line` does not match `/lines`, and
  `/line/LINE-1` does not match `/line/LINE-10`.
- **Query parameters count.** An item route with `?state=open` matches only
  while the URL carries that parameter with that value, and beats the same route
  without it.
- **Two items with the same route are always highlighted together.** The
  validator warns about them.

What follows for menus:

1. **A Home item works.** It is highlighted on the home page only. The menu's
   **title** links home as well (`title: $str:Machine Monitor`,
   `route: $str:/`); the title is never highlighted.
2. **An overview can sit next to its sections.** A tab bar may hold "Overview"
   (`/line/*`) next to "Andon" (`/line/*/andon`): each is highlighted on its own
   page.
3. **A section's item stays highlighted on the pages below it**, as long as no
   more specific item of the same menu matches there. Use that: give each
   section one item, and connect the pages inside a section with their own links
   (see the patterns below).

**Versions before 1.0.26** compare by characters and highlight every item whose
route starts the current route. On them, an item for `/` is highlighted on every
page, `/reports` together with `/reports/daily`, `/line` on `/lines`, and the
data-driven item `/line/LINE-1` on `LINE-10`'s pages. Pin 1.0.26 or later for
the board's menus. Where a board keeps an older version, link home only from the
title, keep a route that starts another item's route out of the same menu, and
give data-driven ids the same number of digits (`LINE-01` … `LINE-24`). The
validator checks the first two against the pinned version.

widget-navbutton is never highlighted. That makes it the right widget for a single
link such as "Home", "Back to the list" or "Manage documents".

**The colour of the open page's entry** (widget-navbar 1.3.0, widget-sidenav 1.2.0):
`style.activeColor` colours its word and icon, `style.markColor` its mark. A line takes
the mark's colour as it is; a highlight or a pill takes a light tint of it, so on a dark
bar an amber pill looks olive, and a line shows the colour better. Without a `markColor`
the mark takes the `activeColor`, and without both everything keeps the colour of the
other entries. Choose the board's accent colour, never a state colour, and
the same one in the main menu and in the bar for phones.

## Entries that do something, and headings in a long menu

- **An entry that does something**, such as "Report a problem" or "Stop the line", gets
  `look: $str:outlined` or `look: $str:filled` (widget-navbar 1.3.0): it looks like a
  button among the pages. Use it for one or two entries of a bar, `filled` for one at
  most. Such an entry is never highlighted, so do not give it to a page people stay on,
  and in the "More" menu it looks like the others.
- **Headings** (widget-sidenav 1.2.0): entries next to each other with the same `group`
  stand below one heading, such as "Plant" and "People". They pay from about ten
  entries on, with two to four groups. The menu does not move an entry to its group:
  a new heading begins wherever the group changes. A menu filled from a table binds
  `group` to a column and needs a `sortValue` that keeps each group together. Leave
  Close without a group: it then stands last, below a thin line. Each heading takes
  about 20 px, so check that the menu still fits its tile. A rail of icons shows the
  line only.

## Entries for some people only

An entry with the rule `visibleWhen` shows only while a value is one of a list, such as
the Team page in the menu of a lead. Bind `value` to the role in the viewer's own row.
Here `current_roles` is the private transform over the app's table of roles, with one row
for each person (its SQL is in app-users.md, "IronFlock accounts"). The table of roles
itself is never bound on a board:

```yaml
- label: $str:Team
  iconName: $str:group
  route: $str:/team
  visibleWhen:
      value:
          valueRef:
              tablename: current_roles
              column: role
              queryParams:
                  limit: 1
                  filterAnd:
                      - {column: account_id, operator: IS CURRENT USER, dataType: string}
      oneOf: $str:lead,admin
```

- **It hides the entry and protects nothing.** Whoever knows the link opens the page and
  reads its data. The app's code refuses what is not allowed.
- **Nobody's role is known at first**, and somebody without a row never has one: until the
  value arrives, and while it is empty, the entry is hidden and takes no space. Upper and
  lower case count.
- **In a menu filled from a table**, `value` is a column of that table and `oneOf` needs its
  `$str:`. To give each person other entries there, filter the table instead.
- **The entry for `/close` may have a rule as well.** Where it is hidden, Studio shows its own
  close button.
- It needs widget-navbar 1.4.0 or widget-sidenav 1.3.0, or a later version.

## A bar with more entries than fit

From widget-navbar 1.2.0 on, a bar whose entries do not fit its width first makes the
gaps between them smaller (not with `labels: below`) and then moves the last entries
into a "More" menu, which shows them with icon and label. The entry of the page shown
and the one for `/close` stay in the bar. So put the entries people need most first.
In older versions the last entries, and with them Close, are scrolled out of sight
at the end of the bar; with `labels: $str:auto` entries first lose their labels.
There, keep to as many as fit the narrowest screen, and use a widget-sidenav for
more.

## How a link resolves

- **`/machines` is absolute**, from the board's home.
- **`press-2`, with no leading slash, replaces the last segment** of the current
  URL. From `/machines/press-1` it goes to `/machines/press-2`. From
  `/machines/press-1/history` it goes to `/machines/press-1/press-2`, which has
  no page, so the board opens its home page. From `/machines` (no trailing
  slash) it goes to `/press-2`; only from `/machines/` would it reach
  `/machines/press-2`. A relative route therefore works only on the pages that
  sit next to its target, which is why the items of a data-driven menu are
  always absolute, built from the row's keys (pattern 2), and never the key
  column alone. A trailing slash only changes where a relative link on that
  page leads; link pages without one (`/machines`).
- **A segment that is exactly `*`** is replaced by the current URL's segment at
  that position, and `{{name}}` by the item's `variables` entry with `label: name`.
  A `*` needs a segment at its position: on `/machines`, the route
  `/machines/*/trend` has no second segment to copy, so the link opens
  `/machines/trend`.
- **Cells and cards open a link as it is written.** They fill in no `*`, and a
  cell no `{{name}}` either: bind its `link` to a column that holds the whole
  address (below). A card's `{{name}}` takes the value of its `data` entry.
- **`/close` closes the board** ("Every page closes the board", above).
- **`/invite` invites a person to the app**, and `/invite?table=<table>` also tells the
  app. It is an action like `/close`, not a page, works in every widget that opens
  pages, and is no way back to another page. Do not name a page at the root of the
  board `invite`. The table has fixed columns, is private, and must be used by a widget
  on the board (app-users.md, "A link that invites a person").
- **`/@<app name>/<path>` opens a page of another app's board** in the same
  project, such as `/@line_monitor/line/4`, with the name as in `provider_app`. It
  works in every widget that opens pages and needs an IronFlock version that knows
  it. Only the link's own parameters go along; a `?`, `/` or `#` inside a value has
  to be URL-encoded. Fill in a key with `{{name}}`, never with `*`: the app's name
  in front moves every segment by one. On a development board the link opens
  another app in development, and shared and embedded boards do not follow it.
  The validator cannot check that the page exists.
- **A link cannot set Studio's own parameters**, such as `share`, `chrome` or `editor`:
  Studio leaves them out, and the validator refuses them (board-bindings.md, "Names
  Studio keeps for itself").
- **Any other link stays on its board.** An app's desktop board and its board for
  phones (board-mobile.md) each resolve their links against their own pages: a
  route the board does not have opens that board's home page. Where both
  boards have a page for the same entity, give it the same route there.
- **A route that contains `*` loses its trailing slash.** `/line/*/andon/` opens
  `/line/LINE-1/andon`, so relative links on that page lead next to it
  (`/line/LINE-1/<id>`), never below it. Item routes built from the row's keys
  (patterns 2 and 3) are not affected.

## Links whose address comes from a column

A table's `link` is usually a column of the row, and so may be a button's `route`
or a card's `href="{{page}}"`. The app's code writes the whole address
there (`/machines/press-1`), or a transform puts it together from string literals
(`'/machines/' || machine_id AS page_route`). The validator reads a transform's
SQL, but it cannot know what the code writes. Name the pages in a comment on the
column in data-template.yml, behind its `id` or on the line above the column:

```yaml
columns:
    - id: page_route   # opens: /machines/{machine_id}
      name: Page
      description: Address of the machine's page on the board
      dataType: string
```

- `{…}` stands for one segment with a value. Separate several addresses with commas:
  `# opens: /machines/{machine_id}, /machines/{machine_id}/alarms`.
- A column of web addresses, such as the `file_url` of an upload, gets
  `# opens: https:`.
- A transform that only passes such a column on needs the comment on its own
  column as well: the validator does not look it up in the table the SQL reads.
- The platform ignores the comment. The validator then follows the link, and warns
  when the board has none of the pages. Without it, a page that only such links may
  open is a warning instead of an error, and nobody checks the way there.

## Never two rows of tabs

Never put two widget-navbars on top of each other. Two rows of tabs look alike,
so users cannot tell which row is the board's menu and which belongs to the
page, or which of the two highlighted tabs says where they are. When a page
needs two menus, make one of them a widget-sidenav: usually the main menu goes
down the left side on every page, and the one widget-navbar holds the tabs of
the open entity, above that entity's content (pattern 4). The other way round, a
main menu across the top with the entity's pages in a widget-sidenav, works too.
On a board for phones, the main menu is the bar pinned to the bottom
(board-mobile.md); it is not a second row above the tabs.

Decide this before you place the main menu: when any entity of the board gets
tab pages, start with a widget-sidenav as the main menu, since the menu has to
keep its position on every page.

## Navigation patterns

1. **Sections.** One widget-sidenav or widget-navbar on every page. Its title links
   home, and each item opens one section (`/machines`, `/alarms`, `/settings`);
   the last item is Close (`/close`).
   Where entities have a tab bar (pattern 4), it is the widget-sidenav.

2. **A list and its detail pages** (`/machines` and `/machines/*`). A data-driven
   menu lists one item per row. Build each item's absolute route in the item's
   `format`: a constant route with a `{{label}}` placeholder for the key, and a
   `variables` list that binds the placeholder to the key column of the row.
   The widget puts each row's value in (URL-encoded), so the menu stays bound to
   the entity table and is live:

   ```yaml
   navItems:
       tableRef:
           tablename: machines
           format:
               label: name                               # what users see
               iconName: $str:precision_manufacturing    # Material icon name
               route: $str:/machines/{{machine}}         # absolute: /machines/<id>
               variables:
                   - {label: $str:machine, value: machine_id}   # the generated id
           queryParams:
               limit: 50
               filterAnd:
                   - {latest: true, column: '', operator: '=', value: '', dataType: boolean}
   ```

   The items stand in the order of the rows' `tsp`, so they move when a record is
   saved. From widget-sidenav 1.1.1 on, `sortValue: name` in the format sorts them
   (numbers by size, texts as people sort them; items without a value come last).

   Never bind `route` to the key column alone (`route: machine_id`). That is a
   relative route, which replaces the last segment of the current address: it
   works on `/machines/` and `/machines/press-1`, but on a tab page of the
   machine (`/machines/press-1/history`) a click opens
   `/machines/press-1/press-2`, which has no page, and no item is highlighted.
   An absolute route works on every page, also when tab pages are added later.

   Put this menu on `/machines`, on `/machines/*` and on the pages below it, and
   link to the list as `/machines`, without `*`. On the `*` page, filter every
   widget with `{column: machine_id, operator: '=', value: '2', dataType: string, useRoute: true}`.

3. **Detail pages below a `*` page** (`/line/*/andon/*`), from a menu anywhere.
   The route holds every key on the way, each with its own placeholder and
   variable:

   ```yaml
   navItems:
       tableRef:
           tablename: andon_requests          # carries line_id and request_no
           format:
               label: request_no
               route: $str:/line/{{line}}/andon/{{request}}
               variables:
                   - {label: $str:line, value: line_id}
                   - {label: $str:request, value: request_no}
           queryParams:
               limit: 50
               filterAnd:
                   - {latest: true, column: '', operator: '=', value: '', dataType: boolean}
                   - {column: line_id, operator: '=', value: '2', dataType: string, useRoute: true}
   ```

   On a page below `/line/*`, the line's key is in the URL as well, so
   `route: $str:/line/*/andon/{{request}}` with only the `request` variable
   leads to the same pages. A menu that lists entities of several parents (all
   andon requests of all lines) needs every key in the route as a variable. The
   table has to carry the keys of all entities above it in the route
   (app-architecture.md, "The entities"). Add a missing key column to the table
   rather than computing the route in a transform: a transform follows new and
   deleted entities only on its schedule tick or when the app's code refreshes
   it, never by itself.

4. **An entity with an overview and sections** (`/line/*`, with `/line/*/andon`,
   `/line/*/reports` and so on below it). A widget-navbar is the entity's tab
   bar, and the main menu is then a widget-sidenav, never a second navbar above
   the tabs ("Never two rows of tabs"). The tab bar's title is bound to the
   entity's name and links to the overview (`route: $str:/line/*`), and its
   items open the sections (`/line/*/andon`). An "Overview" item for `/line/*`
   may sit next to them (rule 2; before version 1.0.26 leave it out, the title
   is the way there).
   When the tab bar is the only menu on these pages, put a widget-navbutton next
   to it as the way home (`title: $str:Home`, `iconName: $str:home`,
   `route: $str:/`), and make Close the tab bar's last item.

5. **Pages within a section** (`/line/*/sop` and `/line/*/sop/manage`). Connect
   them with widget-navbutton ("Manage documents", "Back to documents"). The
   section's item stays highlighted on both.

6. **Records that users create, edit and delete** (master data, settings). A
   data-driven widget-sidenav lists the records (pattern 2 or 3) and opens one
   page per record (`/settings/machines/*`). A "New" form, an edit form and a
   separate delete form do the rest: board-assets.md has the rules, and
   board-forms.md the delete form in YAML and how the patterns above serve a
   board that manages assets.
