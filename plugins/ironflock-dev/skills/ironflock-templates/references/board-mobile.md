# The mobile board

This reference covers the board an app ships for phones: when to ship one, its
file, its grid, how a user gets it and how links behave, how
to design for a phone, and how to look at it. Everything else about boards
(the anatomy, literal values, bindings, navigation, forms, markdown, the look)
holds for it as for the desktop board, in the references board-template.md
names.

## When to ship one

An app can ship a second board, for phones, next to its board for desktops and
tablets. It is a board of its own, not a smaller copy: its own pages, route
tree, widgets, layout and style. It reads the same tables and transforms,
writes through forms, uploads files and photos, and needs the same right to
the app as the desktop board.

Ship one when people use the app on a phone: at the machine, on a round
through the hall, away from any station. On a phone they do other jobs than
at a desk: report a problem with photos, look up one asset, confirm a task,
check whether a machine runs. Those jobs get the mobile board's pages. The
desktop board keeps the overviews, the wide tables, the charts and the
settings.

An app without a mobile board shows its desktop board on phones too, scaled
onto the screen, as before. Tablets always get the desktop board. An app may
also ship only a mobile board.

**Ask before building one.** Which boards an app gets (desktop, mobile or
both) is the user's decision. Propose it as a conclusion from what they told
you about who works where ("they report at the machine on a phone, the
planner works at a desk, so both?"), and build what they confirm. One board
is the default. Two boards are two boards to design, build and look after,
so never add the second one unasked, and never add one to an existing app
without asking.

## The file

`.ironflock/mobile-board-template.yml`, next to `.ironflock/board-template.yml`.
Both files are optional and independent. The mobile file has the same schema,
so it starts with the same schema line and has the same top-level keys
(`name`, `widgets`, `layout`, `style`):

```yaml
# yaml-language-server: $schema=https://ironflock.com/schemas/board-template/v1.yml
name: machine-monitor
widgets: [...]
layout:                        # its own home page (route /) and page tree
    gridLayout: [...]
    subRoutes: {...}
style: {...}                   # its own style; no columns or rows needed
```

Nothing is shared with the desktop board: each board's widgets, `layout_id`s,
pages and style are its own. A widget the phone needs too (a menu, a card) is a
widget of the mobile file, configured for a narrow tile. Write the mobile
board's brief and route tree into `design/board.md` beside the desktop
board's, and their short form into the mobile file's comment header
(board-template.md, "Designing a board").

[example-mobile-board.yml](example-mobile-board.yml) is a complete, valid
mobile board: the phone side of the app whose desktop board is
example-board.yml.

## The mobile grid

A mobile board is a board like the desktop board, with other default numbers.
Everything board-layout-style.md says holds for it, the per-page `overflow`
and pinned tiles included; only the defaults differ:

| | Desktop board | Mobile board |
|---|---|---|
| `style.columns` | 96 | 48 |
| `style.rows` | 64 | 96 |
| `style.cell_size` | 12 px | 8 px |
| `style.grid_gap` | 8 px | 8 px |
| a page without `overflow` | fitted onto the screen | scrolls |

- **Pages scroll.** A page of a mobile board scrolls unless it sets
  `overflow: false` (or the board's style does): every row is `cell_size`
  pixels high, 8 px, the page is as long as its tiles reach, and it need not
  fill the screen. Keep every position inside the 48 columns; a full-width
  tile is `w: 48`, half the width `w: 24`.
- **Finer than the desktop grid**, because on a narrow screen a few pixels
  decide whether two tiles line up.
- **A fitted page** (`overflow: false` on the page) is scaled onto the space
  between the bars, as a desktop page is onto the screen: fill all 96 rows
  and keep every tile inside them; the validator checks both. Use it for a
  page whose content scrolls inside its tile, such as a list.
- **Fixed sizes.** On a page that scrolls every row is 8 px already, so a
  widget with a Layout line (`widget.py <package>`) that keeps a fixed height
  needs only enough rows, `ceil((px + grid_gap) / 8)`: a navbutton (48 px)
  `h: 7`, a navbar (52 px) `h: 8`. On a fitted page it needs `fixedHeight` as
  well, as on the desktop board. A fixed width needs `fixedWidth` and its
  columns, `w: 24` for a widget-sidenav (184 px), unless the tile spans the
  whole width: it then takes the screen's width, which is what it is placed
  for.
- **Every style key means the same as on the desktop board**: `overflow`
  (the default for the board's pages), `overflowX`, `scaleToFit`,
  `aspect_ratio`, `rows` and `gridSnap`. Take the look's colours as
  board-design.md, "Pick a look", says, without its `columns` and `rows`.
- **On a phone held on its side** a fitted mobile page keeps the height it
  has upright and scrolls, instead of squeezing its rows.

### Bars and buttons that stay on the screen

A position with `pin: bottom` (or `pin: top`) stays at that edge of the
screen while the page scrolls. Its height is `h × cell_size − grid_gap`
pixels on any page, `fixedHeight` and `fixedWidth` mean nothing on it, and
its `y` only orders the tiles pinned to the same edge.

- **A bottom navigation bar** is a widget-navbar pinned to the bottom across
  the full width (`x: 0`, `w: 48`). It reserves a band at the lower edge, and
  the page lies above it.
- **A top bar** (a title, a filter) is pinned to the top the same way.
- **A floating action button** is a narrow tile pinned to the bottom: a
  widget-navbutton, or a widget-form with `formButton: $bool:true`. It floats
  over the page and reserves nothing.
- On a phone the bottom band keeps clear of the home indicator, and tiles
  pinned to the bottom are hidden while the on-screen keyboard is open.

```yaml
report:                                       # scrolls: the form is as long as it needs
    gridLayout:
        - {id: report-form, x: 0, y: 0, w: 48, h: 88}
        - {id: bar, x: 0, y: 88, w: 48, h: 8, pin: bottom}    # widget-navbar, 52 px
machines:
    overflow: false                           # fitted between the bars
    gridLayout:
        - {id: machine-list, x: 0, y: 0, w: 48, h: 96}       # scrolls inside its tile
        - {id: bar, x: 0, y: 96, w: 48, h: 8, pin: bottom}
```

Lists, tables and forms scroll inside their own tile. A list page is
therefore best fitted, with the list filling the space between the bars; a
page of cards, a form or a record's details simply scrolls.

## How a user gets it

The app keeps one address, one share link and one set of rights for both
boards. The segment after the board's address names which board is shown:

| Address | Board shown |
|---|---|
| `<board>/home/<route>` | Studio picks by the space available |
| `<board>/mobile/<route>` | the mobile board |
| `<board>/desktop/<route>` | the desktop board |

- **`home` picks by the shorter side of the space available.** Up to 500 px
  it is the mobile board, so a phone gets it upright and turned; tablets and
  desktops get the desktop board. It picks again when the window is resized,
  and the address stays `home`.
- **`mobile` and `desktop`** name one board explicitly, for a link built on
  purpose or a user who switches by hand.
- **An app that ships only one board always shows that one**, whatever the
  address names.
- Share links, notifications and e-mails use `home`, so the person who opens
  them gets the board that fits their screen.

### Links

- **A board's links stay on that board.** Routes are resolved below the
  segment the user came in with, so a navbutton's `/machines` on the mobile
  board opens the mobile board's `/machines` page. No widget links from one
  board to the other; the user switches in Studio.
- **A link whose route the picked board does not have opens its home page**, or, in
  newer IronFlock releases, a note that the page has no version for phones. On a
  phone, a link to `/machines/press-1/history` copied on a laptop does so when the
  mobile board has no such page.
- **So where both boards show the same entity, give its page the same route.** When an entity's page
  is `/machines/<machine_id>` (or `/order/<order_id>`) on both boards, every
  link to it works on both: from a share link, a notification, an e-mail or
  the AI assistant. The pages around it may differ: the mobile board needs no
  `/machines/*/settings`.
- **Route parameters and filter values are in the address**, so they carry
  over the same way. Thirteen URL parameter names, such as `editor` and `share`,
  belong to Studio: no filter, switch, toolbar, table edit column, form or link
  may use them, on either board. The validator refuses them (board-bindings.md,
  "Names Studio keeps for itself").

## Two boards, two kinds of use

The two boards are designed and changed independently. Each follows the
people who use it and what they do with it: in a case management app the
inspectors in the field report and look up cases on the mobile board, the
managers in the office review, assign and analyse on the desktop board. Their
pages, routes, widgets and functions differ accordingly. Never mirror a page,
a route or a field onto the other board for the sake of symmetry.

When you change an app that has both boards:

- **Decide per board** from its brief whether the change belongs there: a new
  field may matter to the inspectors' form and not to the managers' overview,
  or the other way round. Say in your answer which board you changed.
- **A removed table or column** breaks the bindings of whichever board reads
  it: the validator checks each board on its own and reports them.
- **Where both boards have a page for the same thing,** the same route lets a
  shared link or a notification open it on either ("Links", above). That is a
  reason to align those two routes, never a reason to add a page.

## Designing for a phone

Apply what you know about designing for phones (one job per screen, the
frequent actions within the thumb's reach at the bottom, clear and large
targets, nothing that needs hover, short text), within the rules of a board
below: a board is a grid of widget tiles, and the patterns of a phone app are
made from pinned tiles and widget settings.

Start with the brief (board-design.md, "The brief") for the phone: who uses
it, where, and which jobs they do there. Then its route tree
(board-route-tree.md): usually short, the jobs at the top, and the entity
pages at the same routes as on the desktop board. The validator checks
reachability and every route on each board separately.

```text
/                  two large buttons: Report a problem, Machines
/report            the report form: machine, what happened, photos
/machines          the machines as a list; a whole row is the link
/machines/<id>     one machine: its state and its reports (the desktop board's route)
```

- **Other jobs, other pages.** A page answers one job on a phone. Do not move
  the desktop pages over; leave out what nobody does on a phone.
- **One column, mostly.** Give tiles the full width (`w: 48`) and stack them.
  Two tiles side by side (`w: 24` each) only for small things, such as two
  figures.
- **Large touch targets, at least 44 px**, which is at least 7 rows of 8 px
  with the default gap. The widgets give their own controls 44 px hit areas
  (toolbar tools, switch rows, sidenav rows, the filters' whole tile). A
  navbutton gets at least `h: 7`; widget-form `fieldLayout.density:
  comfortable`; widget-switch `size: big` where switching is the job
  (board-interaction.md, "Sizes on a board people touch").
- **Big buttons for the jobs.** The home page offers the jobs as large
  widget-navbuttons with `style.fillTile: $bool:true`: the button fills its
  tile, with the icon above the label from 96 px of height.
- **A bottom bar for the frequent pages.** A widget-navbar pinned to the
  bottom ("Bars and buttons that stay on the screen", above), on every page, with
  three to five items: Home, the jobs, and last Close (icon `close`, route
  `/close`), which closes the board, so no tile is kept free for a close button. A
  page without the bar gets a widget-navbutton to `/close`. `labels: below` (icon
  with a short label under it; about 60 px, `h: 9`; labels beside the icons need
  too much width for four items) or `labels: none` (icons only), and
  `indicator: top` or `pill`, so the mark of the current page does not sit
  against the screen's edge.
- **A conversation in place of a long form.** For a task at the machine with one
  hand free, a widget-aichat in talk mode asks one question at a time, offers
  answers as large buttons and opens the next page (board-template.md, "A chat
  that leads people through a task"). Give it the full width and most of the
  page's height. The pages it opens must be on this board, not only on the
  desktop board.
- **A drawer for the rare pages.** Settings, help and the rarely used pages
  go into a widget-sidenav with `presentation: drawer`: the tile is a menu
  button (about 48 × 48 px, wider with `title`), typically in a bar pinned to
  the top, and a tap slides the list in from the side of the screen. Never a
  widget-sidenav as an open side menu on a phone: it would take half the
  screen.
- **A list in place of a wide table.** widget-table with `rendition: list`
  (or `auto`, which turns into the list when the tile is narrower than its
  columns) shows an entry per row: per column `styling.listRole` says what it
  is in the entry (`title`, `detail`, `badge`, `hidden`; at most two details),
  and `styling.rowAction: $bool:true` on a link or edit column makes the whole
  entry the link or the edit button. A data-driven widget-sidenav at the full
  width, a whole row the link (board-navigation.md, pattern 2), still does
  for a plain list of names.
- **Forms usable at 360 px.** Fields take the full width, which they do by
  default (`fieldLayout.defaultWidth` full, and two fields side by side need
  at least twice the 180 px of `minFieldWidth`). A form that is the job
  (report a problem) is the page itself (`formButton: $bool:false`, on a page
  that scrolls) and goes back with `submitNavigationRoute` after the save.
  Photos come from the camera with a media field and `cameraCapture`
  (board-forms.md, "Photos with a form"). A form that opens as a dialog
  (`formButton`) opens as a sheet from the bottom on a phone by itself, as do
  widget-toolbar's menus.
- **Photos as a strip.** widget-image with `multiImageLayout: strip` (a row
  that scrolls sideways) and `enlargeOnTap: $bool:true` (a full-screen view
  with previous and next).
- **Readings as cards.** A state or a figure is a widget-markdown card at the
  full width (board-markdown.md). A chart needs the full width and some 25
  rows; show a short time window.

Widgets are the same on both boards and adapt to the width of their tile, not
to the device: a narrow tile on a desktop board gets the same rendition.

The settings above (`labels`, `indicator`, `presentation`, `fillTile`,
`rendition`, `listRole`, `rowAction`, `multiImageLayout`, `enlargeOnTap`) came
with the widget versions released together with mobile boards. A tile is
checked against the version it pins, so pin the newest version (widget.py
prints it); an older pinned version does not know them.

## Looking at it

The image tools (board-look.md) show a mobile page when `page` starts with
`mobile`: `get_dev_dashboard_image` with `page: mobile` for the home page,
`page: mobile/report` or `page: mobile/machines/press-1` for others. Without
`width` and `height` the picture is 390 × 844, a phone held upright; add
`full_page` to see a page that scrolls in its whole length. `desktop` names
the desktop board the same way. Without a segment the tool's window decides, which at its
default size is the desktop board.

The Close entry is not in a picture: there is nothing to close there.

Look at every page of a new mobile board once, and check what board-critique.md
asks with a phone in mind: one column, nothing cut off, fitted pages filled,
buttons and rows large enough to touch, and the bars at their edges.
