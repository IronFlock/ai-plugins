"""Board-template checks for validate.py.

The board schema (schemas/board-template/v1.yml) checks structure. This module
checks what a structural schema cannot see:

- each widget's chartconfig against the definition schema of the widget version
  it pins (unknown properties, value types, enums, where data bindings may go,
  the shape of a tableRef's format),
- every data binding against data-template.yml (tables, columns, transforms,
  consumed apps) and the query rules fleetdb applies (time window, aggregation),
- the layout: ids, pages, positions, screen coverage, navigation routes, the
  fixed height or width a widget declares (`layout` in its definition schema),
  and filter widgets wired to the widgets they are meant to filter,
- the mobile board (mobile-board-template.yml): the same checks, on its own
  default grid,
- widget-aichat: its agent in ai-template.yml, its conversation row (handle) in
  one table of the app, and the settings of talk mode, followRoutes and
  openingPrompt; no widget writes the platform's AI tables,
- URL parameters: none may take a name Studio keeps for itself (RESERVED_PARAMS), nor may a link,
  and a form's parameterKey belongs to one field of a page,
- the rules that show or enable a button or show a menu entry, a display's time zone, and the
  {{name}} placeholders of forms and embedded addresses,
- navigation: menu items that would be highlighted together with others, and
  whether every page can be reached from the home page by clicking, and left
  again, following links the way the widgets and the board navigator resolve them,
- the reserved link /close, which closes the board: every page has one,
- the reserved link /invite, which invites a person to the app: the table it
  tells the app in,
- subtitles that repeat the title or only explain a click,
- widget-markdown bodies: markup that renders broken, such as a {{placeholder}}
  inside a tag or HTML that Markdown turns into a code block (markdown_markup.py).

The rules follow what the board actually does when it renders a widget and
queries its data, not the stricter or looser habits of other validators.
"""

from __future__ import annotations

import difflib
import math
import re
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from functools import lru_cache, reduce
from typing import Any
from urllib.parse import parse_qs, unquote
from zoneinfo import available_timezones

import markdown_markup
import widget as widget_lib

PREFIXES = ("$str:", "$num:", "$bool:")
SCALAR_TYPES = {"string", "number", "integer", "boolean", "color", "textarea", "image", "actionApp", "actionDevice", "aiAgent"}
TEXT_TYPES = {"string", "color", "textarea", "image", "aiAgent"}
NUMERIC = {"numeric", "bigint"}
ORDERABLE = {"numeric", "bigint", "string", "timestamp"}
PATTERN_OPERATORS = {"LIKE", "ILIKE", "NOT LIKE", "NOT ILIKE"}
WINDOW_KEYS = ("windowPeriod", "windowLength", "nowMinusPeriods")
NAV_WIDGETS = {"widget-navbar", "widget-sidenav", "widget-navbutton"}

#: The rules that show or enable a button, or show an entry of a menu: {value, oneOf}.
RULES = ("visibleWhen", "enabledWhen")
RULE_KEYS = ("value", "oneOf")
#: A time zone's name, as the widgets take it.
ZONE_NAME = re.compile(r"[a-z_]+/|(?:UTC|GMT)$", re.I)

#: The first widget-markdown version whose links open pages of the board. Up to
#: the one before, the browser follows them from the root of the site.
CARD_LINKS_SINCE = (1, 1, 5)

#: Widgets whose content holds links, with the version from which a link without
#: a scheme opens a page of the board.
CONTENT_LINKS_SINCE = {"widget-table": (1, 4, 0), "widget-markdown": CARD_LINKS_SINCE}

#: The reserved links, in every widget that opens pages: one closes the board, one
#: invites a person to the app. They are no pages: a board's own page of that name
#: at the root takes the link's place.
CLOSE_ROUTE = "/close"
INVITE_ROUTE = "/invite"
#: How to write each of them.
RESERVED_ROUTES = {
    CLOSE_ROUTE: f"The link that closes the board is written exactly {CLOSE_ROUTE}",
    INVITE_ROUTE: f"The link that invites a person is written exactly {INVITE_ROUTE}, or {INVITE_ROUTE}?table=<table>",
}
#: The row about an invited person that Studio saves into the link's table.
INVITE_COLUMNS = {"account_id": "string", "email": "string", "invited": "boolean"}
#: What a text card shows as a link to CLOSE_ROUTE, in HTML and in Markdown, and
#: what it does not show as markup: comments, fenced code and code in a line.
CLOSE_IN_CARD = re.compile(r"""(?i:<a\b[^>]*\shref)\s*=\s*(?:"/close"|'/close'|/close(?=[\s>]))|\]\(\s*/close(?=[\s)])""")
NOT_MARKUP = re.compile(r"<!--.*?(?:-->|\Z)|^ {0,3}(```+|~~~+).*?(?:^ {0,3}\1|\Z)|(`+)[^`].*?\2", re.S | re.M)
#: A route meant as one of RESERVED_ROUTES, written in a way that opens a page.
NEARLY_RESERVED = re.compile(r"/?(close|invite)/?(?:[?#].*)?", re.I)

#: The first widget-form that fills its own fields into submitNavigationRoute.
OWN_FIELDS_IN_ROUTE_SINCE = (2, 6, 0)

#: Every widget that moves the board to another page; a form does after a save.
LINK_WIDGETS = NAV_WIDGETS | set(CONTENT_LINKS_SINCE) | {"widget-form"}
SYSTEM_TABLES = {
    "error-logs": {
        "tsp": "timestamp",
        "msg": "string",
        "source": "string",
        "level": "string",
        "device_key": "bigint",
        "user_message": "string",
        "scope": "string",
        "recipient": "string",
        "time_zone": "string",
    },
    # The app's AI conversations: one row per version of a conversation
    # (entity key conversation_id, read with the latest filter) ...
    "ai-conversations": {
        "tsp": "timestamp",
        "conversation_id": "string",
        "state": "string",
        "title": "string",
        "agent": "string",
        "agent_app_key": "numeric",
        "user_account_key": "numeric",
        "user_name": "string",
        "origin": "string",
        "widget_key": "numeric",
        "scope": "json",
        "started_by_device_key": "numeric",
        "deleted": "boolean",
        "device_key": "bigint",
        "authid": "string",
    },
    # ... and one row per finished message or tool call; device_key is the
    # device a tool call ran on.
    "ai-messages": {
        "tsp": "timestamp",
        "conversation_id": "string",
        "message_id": "string",
        "role": "string",
        "text": "string",
        "agent": "string",
        "tool_name": "string",
        "tool_args": "json",
        "tool_status": "string",
        "attachments": "json",
        "device_key": "bigint",
        "authid": "string",
    },
}
#: The system tables only the platform writes: no form, toolbar or chat tile
#: can write into them.
PLATFORM_WRITTEN = {"ai-conversations", "ai-messages"}
#: Columns every table has but no template declares. The platform writes only
#: declared columns into a chat tile's conversation row.
UNDECLARED_COLUMNS = {"device_key", "authid"}
#: The built-in alarms app that every project has. Boards read its tables
#: through provider_app: alarms (with alarms or * under consumes), read-only and
#: from production. Its third table, the notification recipients, is not
#: readable. Both tables carry the system columns device_key and authid.
ALARMS_APP = "alarms"
ALARMS_TABLES = {
    "alarms": {
        "tsp": "timestamp",
        "alarm_key": "bigint",
        "alarm_name": "string",
        "display_name": "string",
        "status": "string",
        "status_tsp": "timestamp",
        "status_row": "json",
        "observing": "boolean",
        "watched_app": "string",
        "watched_app_key": "bigint",
        "watched_backend_key": "bigint",
        "watched_table": "string",
        "auto_resolve": "boolean",
        "conditions": "json",
        "assessment": "json",
        "assigned_to": "bigint",
        "changed_by": "string",
        "deleted": "boolean",
        "device_key": "bigint",
        "authid": "string",
    },
    "alarm_events": {
        "tsp": "timestamp",
        "event_id": "string",
        "alarm_key": "bigint",
        "alarm_name": "string",
        "display_name": "string",
        "from_status": "string",
        "to_status": "string",
        "cause": "string",
        "watched_app": "string",
        "watched_app_key": "bigint",
        "watched_table": "string",
        "device_name": "string",
        "row_tsp": "timestamp",
        "row": "json",
        "condition": "json",
        "changed_by": "string",
        "device_key": "bigint",
        "authid": "string",
    },
}
#: Entity keys of the alarms app's tables: {latest: true} on alarms gives the
#: current state of each alarm; alarm_events has none.
ALARMS_ENTITY_KEYS = {"alarms": ["alarm_key"]}
ALARMS_UNREADABLE = {"alarm_notifications"}
#: Pixels between tiles when the style names none, on both boards.
DEFAULT_GRID_GAP = 8


@dataclass(frozen=True)
class Grid:
    """What style.columns, style.rows and style.cell_size are when the style
    names none, and whether a page scrolls when neither it nor the style says
    (overflow). The only difference between an app's two boards."""

    columns: int
    rows: int
    cell_size: int
    scrolls: bool


#: DEFAULT_DASHBOARD_STYLE in Studio's src/types/dashboard.ts.
DESKTOP_GRID = Grid(columns=96, rows=64, cell_size=12, scrolls=False)
#: MOBILE_COLUMNS, MOBILE_ROWS and MOBILE_CELL_SIZE in Studio's
#: src/modules/dashboard/board-variant.ts: mobile-board-template.yml. Its
#: pages scroll unless they or the style say otherwise.
MOBILE_GRID = Grid(columns=48, rows=96, cell_size=8, scrolls=True)
#: The screen edges a position may be pinned to (pin).
PIN_EDGES = ("top", "bottom")
#: Query parameters Studio keeps for itself in a board's address, and why
#: (STUDIO_PARAMS in Studio's src/modules/dashboard/board-address.ts). Studio
#: drops one that a widget, a link or the data of a board sets. In capitals they
#: are ordinary names.
RESERVED_PARAMS = {
    "editor": "the board editor opens its panels with it",
    "chrome": "it shows the board without Studio's chrome",
    "testerview": "it opens a development board for a tester",
    "ticket": "it signs a page in",
    "share": "a share link carries its token in it",
    "ownertransfer": "it says how a change of the project's owner ended",
    "install": "it opens the install dialog of an app",
    "ailayout": "it holds the layout of the AI assistant",
    "ph_distinct_id": "Studio's usage statistics use it",
    "ph_session_id": "Studio's usage statistics use it",
    "ph_ts": "Studio's usage statistics use it",
    "_ga": "Studio takes it out of every address",
    "_gl": "Studio takes it out of every address",
}
COVERAGE_TARGET = 0.9
#: What JavaScript's trim() and Number() skip as whitespace, which is not quite
#: Python's: U+FEFF is in, U+001C-U+001F and U+0085 are out.
JS_SPACE = "\t\n\v\f\r \u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000\ufeff"


# --------------------------------------------------------------------------
# Literal values
# --------------------------------------------------------------------------


def decode(value: str) -> tuple[str | None, Any]:
    """Decode a constant the way the renderer does (WidgetDataEngine.parseConst):
    the FIRST prefix found anywhere in the string wins, and the value is the text
    between it and any second occurrence. A blank '$num:' decodes to None (see
    is_unset)."""
    for prefix in PREFIXES:
        if prefix in value:
            raw = value.split(prefix)[1]
            kind = prefix[1:-1]
            if kind == "num":
                return kind, js_number(raw)
            if kind == "bool":
                return kind, raw.lower() == "true"
            return kind, raw
    return None, value


def is_unset(value: Any) -> bool:
    """A constant that decodes to nothing (WidgetDataEngine.isUnsetConst): a '$num:'
    with nothing but blanks after it, which is how the editor stores a number field
    someone cleared. The renderer leaves it out of an object and puts null in its
    place in a list, so it counts as a missing key or null. '$num:0' is 0, and
    '$str:' is a real empty text."""
    return isinstance(value, str) and decode(value)[1] is None


def js_number(raw: str) -> float | None:
    """The text after '$num:' as the renderer reads it: None when it is blank (unset,
    where Number('') would be 0), else a float, NaN when it is not a number."""
    text = raw.strip(JS_SPACE)
    if text == "":
        return None
    try:
        if re.fullmatch(r"[+-]?0[xX][0-9a-fA-F]+", text):
            return float(int(text, 16))
        if re.fullmatch(r"[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?", text):
            return float(text)
    except ValueError:
        pass
    return math.nan


def same(a: Any, b: Any) -> bool:
    """JavaScript ===, which never equates true with 1 the way Python does."""
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b
    return type(a) is type(b) and a == b


def format_roles(fmt: Any) -> dict:
    """Aggregation roles the renderer derives from a format: x and pivot group,
    every other column leaf is a value to aggregate."""
    roles: dict = {"x": None, "pivot": [], "metrics": []}

    def walk(value: Any, key: Any) -> None:
        if isinstance(value, dict):
            for k, v in value.items():
                walk(v, k)
        elif isinstance(value, list):
            for v in value:
                walk(v, key)
        elif isinstance(value, str) and value and decode(value)[0] is None:
            if key == "x":
                roles["x"] = value
            elif key == "pivot":
                roles["pivot"].append(value)
            else:
                roles["metrics"].append(value)

    walk(fmt, None)
    return roles


def has_binding(value: Any) -> bool:
    if isinstance(value, dict):
        return is_ref(value) or any(has_binding(v) for v in value.values())
    if isinstance(value, list):
        return any(has_binding(v) for v in value)
    return False


def is_ref(value: Any) -> bool:
    return isinstance(value, dict) and ("valueRef" in value or "tableRef" in value)


def schema_type(node: dict) -> str | None:
    t = node.get("type")
    if isinstance(t, list):
        t = next((x for x in t if x != "null"), None)
    if t is None and isinstance(node.get("properties"), dict):
        return "object"
    if t is None and isinstance(node.get("items"), dict):
        return "array"
    return t


# --------------------------------------------------------------------------
# Context
# --------------------------------------------------------------------------


@dataclass
class Board:
    doc: Any
    report: Any
    data: Any
    grid: Grid = DESKTOP_GRID  # MOBILE_GRID for mobile-board-template.yml
    # The agent names of the app's ai-template.yml; None when they cannot be
    # known (the file is there but did not load).
    agents: set[str] | None = None
    # The app's own tables that a widget on one of its boards uses (bound_tables).
    bound: set[str] = field(default_factory=set)
    filter_params_used: dict[str, list] = field(default_factory=dict)
    time_params_used: dict[str, list] = field(default_factory=dict)
    filter_params_offered: dict[str, list] = field(default_factory=dict)
    # URL parameters a widget-table 'edit' column sets, and the ones a
    # widget-form opens on (openParameter), by name.
    params_set: dict[str, list] = field(default_factory=dict)
    params_opening: dict[str, list] = field(default_factory=dict)
    # The forms that open on a parameter and read neither it nor the route.
    opens_blind: list[tuple[str, list, bool]] = field(default_factory=list)
    # URL parameters the fields of a widget-form set (parameterKey), by name.
    params_of_fields: dict[str, list] = field(default_factory=dict)
    nav_routes: list[tuple[list, str, str]] = field(default_factory=list)  # (path, route, layout_id)
    # Widget index -> the version that renders it: pinned, or else the latest
    # (missing when that is not known, as with --offline).
    versions: dict[int, str] = field(default_factory=dict)

    def error(self, path: list, message: str) -> None:
        self.report.error(self.doc, path, message)

    def warn(self, path: list, message: str) -> None:
        self.report.warn(self.doc, path, message)

    def refuse(self, path: list, message: str) -> None:
        """An error, unless the widget's schema has already given one at this path."""
        if not any(i.level == "ERROR" and i.file == self.doc.file and i.path == path for i in self.report.issues):
            self.error(path, message)

    def columns_of(self, table: str, provider: str | None) -> dict[str, str] | None:
        """Column -> dataType for a table this board may read, or None when the
        columns cannot be known here (another app's table, except the built-in
        alarms app's)."""
        if not isinstance(table, str):
            return None
        if provider:
            return ALARMS_TABLES.get(table) if is_alarms(provider) else None
        if table in SYSTEM_TABLES:
            return SYSTEM_TABLES[table]
        return self.data.tables.get(table)


def is_alarms(provider: Any) -> bool:
    """Whether a provider_app names the built-in alarms app."""
    return isinstance(provider, str) and provider.lower() == ALARMS_APP


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------


def check_board(doc, report, data, offline: bool, mobile: bool = False, agents: set[str] | None = None,
                bound: set[str] = frozenset()) -> None:
    """One board: the desktop board (board-template.yml), or with mobile the
    board for phones (mobile-board-template.yml), which has the same schema
    and the same checks, with its own default grid. agents: the agent names
    of the app's ai-template.yml (empty without one, None when unknown).
    bound: the tables the app's boards use (bound_tables)."""
    board = Board(doc, report, data, grid=MOBILE_GRID if mobile else DESKTOP_GRID, agents=agents, bound=bound)
    tpl = doc.data if isinstance(doc.data, dict) else {}
    widgets = tpl.get("widgets") if isinstance(tpl.get("widgets"), list) else []
    layout = tpl.get("layout") if isinstance(tpl.get("layout"), dict) else None

    name = tpl.get("name")
    if isinstance(name, str) and len(name.strip()) > 30:
        board.warn(["name"], "long board names can exceed the platform's 40-character limit once it adds the board key")

    if not data.present and any(has_binding(w.get("chartconfig")) for w in widgets if isinstance(w, dict)):
        board.warn([], "no data-template.yml next to this board, so table and column names cannot be checked")

    ids: dict[str, int] = {}
    for i, w in enumerate(widgets):
        if not isinstance(w, dict):
            continue
        lid = w.get("layout_id")
        if isinstance(lid, str):
            if lid in ids:
                board.error(["widgets", i, "layout_id"], f"layout_id '{lid}' is already used by widgets[{ids[lid]}]")
            ids.setdefault(lid, i)

    style = tpl.get("style") if isinstance(tpl.get("style"), dict) else {}
    placements = check_layout(board, layout, ids, style) if layout else {}

    schema_cache: dict[tuple[str, str | None], tuple[str | None, dict | None, str | None]] = {}
    for i, w in enumerate(widgets):
        if isinstance(w, dict):
            check_widget(board, i, w, offline, schema_cache, placements)
    if layout:
        check_fixed_sizes(board, layout, widgets, style, schema_cache)

    check_routes(board, layout, placements)
    check_page_links(board, layout, placements)
    check_navigation(board, layout, placements)
    check_closing(board, layout)
    check_inviting(board, layout)
    check_list_item_routes(board, layout, placements)
    check_filter_wiring(board, placements)
    if offline:
        board.warn([], "--offline: widget configs were not checked against their definition schemas")


# --------------------------------------------------------------------------
# Layout
# --------------------------------------------------------------------------


def iter_pages(page: dict, route: list[str], path: list):
    yield route, page, path
    subs = page.get("subRoutes")
    if isinstance(subs, dict):
        for name, child in subs.items():
            if isinstance(child, dict):
                yield from iter_pages(child, route + [str(name)], path + ["subRoutes", name])


def is_transient(route: list, page: dict) -> bool:
    """A page that only holds the pages below it: it has no widgets of its own,
    and users open the pages below it directly, so it need not be reachable.
    The home page is never one: the board opens on it."""
    subs = page.get("subRoutes")
    return bool(route) and not page.get("gridLayout") and isinstance(subs, dict) and any(
        isinstance(child, dict) for child in subs.values()
    )


def check_layout(board: Board, layout: dict, widget_ids: dict[str, int], style: dict) -> dict[str, list[list[str]]]:
    """Returns layout_id -> routes of the pages it is placed on."""
    placements: dict[str, list[list[str]]] = {}
    orphans: dict[str, list] = {}  # layout_id without a widget -> paths of its slots
    columns, rows = grid_size(style, board.grid)
    snapped = style.get("gridSnap") is not False
    overflow_x = bool(style.get("overflowX"))

    for route, page, path in iter_pages(layout, [], ["layout"]):
        label = "/" + "/".join(route)
        overflow_y = page_scrolls(page, style, board.grid)
        grid = page.get("gridLayout") if isinstance(page.get("gridLayout"), list) else []
        seen: set[str] = set()
        boxes = []
        has_aspect = False
        for j, pos in enumerate(grid):
            if not isinstance(pos, dict):
                continue
            ppath = path + ["gridLayout", j]
            pid = pos.get("id")
            if not isinstance(pid, str):
                continue
            if pid in seen:
                board.error(ppath + ["id"], f"'{pid}' is placed twice on page {label}")
            seen.add(pid)
            if pid not in widget_ids:
                orphans.setdefault(pid, []).append(ppath + ["id"])
                continue  # an empty slot renders nothing: no geometry to judge
            placements.setdefault(pid, []).append(route)
            if pos.get("hideWhenEmpty") is True and not has_binding(board.doc.data["widgets"][widget_ids[pid]]):
                board.warn(ppath + ["hideWhenEmpty"], f"hideWhenEmpty has no effect: '{pid}' reads no table, so the tile always shows")
            if pos.get("aspectRatio"):
                has_aspect = True
            # A pinned tile stays at its screen edge, h rows of cell_size
            # pixels high: its y only orders the tiles pinned to that edge, so
            # it is neither bounded by the rows nor part of the page's grid.
            pin = pos.get("pin") if pos.get("pin") in PIN_EDGES else None
            if pin:
                for flag in ("fixedHeight", "fixedWidth"):
                    if pos.get(flag) is True:
                        board.warn(
                            ppath + [flag],
                            f"{flag} has no effect on a tile pinned to the {pin}: its height is h × cell_size − grid_gap "
                            "pixels and its width its columns' share of the screen; remove it",
                        )
            if all(isinstance(pos.get(k), (int, float)) for k in "xywh"):
                x, y, w, h = (pos[k] for k in "xywh")
                if snapped and not overflow_x and x + w > columns:
                    board.warn(ppath, f"reaches column {x + w:g} but the grid has {columns:g}; the widget is cut off")
                if snapped and not overflow_y and not pin and y + h > rows:
                    board.warn(ppath, f"reaches row {y + h:g} but the grid has {rows:g}; the widget is cut off")
                if not pin:
                    boxes.append((x, y, w, h, ppath))

        if not grid:
            if not is_transient(route, page):  # check_navigation warns if users reach it
                board.warn(path + ["gridLayout"], f"page {label} has no widgets")
            continue
        if snapped and not overflow_y and not overflow_x and not has_aspect and columns * rows <= 1_000_000:
            coverage = covered_fraction(boxes, int(columns), int(rows))
            if coverage < COVERAGE_TARGET:
                board.warn(
                    path + ["gridLayout"],
                    f"widgets cover {coverage:.0%} of page {label} ({columns:g}x{rows:g} grid); a page without "
                    "overflow is scaled onto the whole screen, so the rest shows as empty space",
                )

    for pid, paths in orphans.items():
        where = f"{len(paths)} page slots refer" if len(paths) > 1 else "a page slot refers"
        board.warn(paths[0], f"{where} to layout_id '{pid}', but no widget has it, so it renders nothing")
    for lid, idx in widget_ids.items():
        if lid not in placements:
            board.warn(["widgets", idx, "layout_id"], f"widget '{lid}' is not placed on any page, so it is never shown")
    return placements


def number(value: Any, default: float) -> float:
    """A positive style number, or the default when it is unset or not one."""
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0 else default


def grid_size(style: dict, grid: Grid) -> tuple[float, float]:
    """The board's columns and rows."""
    return number(style.get("columns"), grid.columns), number(style.get("rows"), grid.rows)


def page_scrolls(page: dict, style: dict, grid: Grid) -> bool:
    """Whether a page scrolls (its rows cell_size pixels high) or is fitted onto
    the screen: its own overflow, else the style's, else the board's default."""
    for value in (page.get("overflow"), style.get("overflow")):
        if isinstance(value, bool):
            return value
    return grid.scrolls


def fixed_cells(px: float, style: dict, grid: Grid) -> int:
    """Grid cells a fixed axis of px pixels takes: with grid snap each such cell
    is cell_size pixels, and a tile loses grid_gap (gridToPixel in Studio)."""
    cell = number(style.get("cell_size"), grid.cell_size)
    gap = style.get("grid_gap")
    gap = gap if isinstance(gap, (int, float)) and not isinstance(gap, bool) and gap >= 0 else DEFAULT_GRID_GAP
    return max(1, math.ceil((px + gap) / cell))


def check_fixed_sizes(board: Board, layout: dict, widgets: list, style: dict, cache: dict) -> None:
    """A widget whose schema declares `layout: {fixedHeight: true, height: <px>}`
    (or fixedWidth / width) keeps that size: its positions need the flag, and
    enough cells for it. Without grid snap and overflow Studio ignores the flags.
    A position that spans the whole width (or height) of the grid needs no
    flag: it takes the screen's width there, which is what it is placed for,
    and the flag would only make it columns × cell_size pixels wide. On a page
    that scrolls, and on a pinned tile, every row is cell_size pixels already,
    so a fixed height needs only enough rows; a pinned tile's width is its
    columns' share of the screen, which no flag changes."""
    snapped = style.get("gridSnap") is not False
    span = dict(zip("wh", grid_size(style, board.grid)))
    hints: dict[str, tuple[str, list[tuple[str, str, str, float]]]] = {}
    for w in widgets:
        if not isinstance(w, dict) or not isinstance(w.get("layout_id"), str):
            continue
        version = w.get("version")
        entry = cache.get((w.get("package_name"), version if isinstance(version, str) else None))
        block = entry[1].get("layout") if entry and isinstance(entry[1], dict) else None
        if not isinstance(block, dict):
            continue
        axes = [
            (flag, size, key, block[size])
            for flag, size, key in (("fixedHeight", "height", "h"), ("fixedWidth", "width", "w"))
            if block.get(flag) is True
            and isinstance(block.get(size), (int, float))
            and not isinstance(block.get(size), bool)
            and block[size] > 0
        ]
        if axes:
            hints[w["layout_id"]] = (str(w.get("package_name")), axes)

    for _route, page, path in iter_pages(layout, [], ["layout"]):
        grid = page.get("gridLayout") if isinstance(page.get("gridLayout"), list) else []
        overflow = {"h": page_scrolls(page, style, board.grid), "w": bool(style.get("overflowX"))}
        for j, pos in enumerate(grid):
            if not isinstance(pos, dict) or pos.get("aspectRatio") or pos.get("id") not in hints:
                continue
            package, axes = hints[pos["id"]]
            pinned = pos.get("pin") in PIN_EDGES
            for flag, size, key, px in axes:
                if not (snapped or overflow[key]) or (pinned and key == "w"):
                    continue
                cells = fixed_cells(px, style, board.grid)
                pixel_rows = key == "h" and (pinned or overflow["h"])
                if pos.get(flag) is not True and not pixel_rows:
                    start = pos.get("x" if key == "w" else "y")
                    if start == 0 and isinstance(pos.get(key), (int, float)) and pos[key] >= span[key]:
                        continue  # the whole width (height) of the screen
                    board.warn(
                        path + ["gridLayout", j],
                        f"{package} keeps a fixed {size} of about {px:g} px: set {flag}: true "
                        f"and {key}: {cells}, or it scales with the screen",
                    )
                elif isinstance(pos.get(key), (int, float)) and pos[key] < cells:
                    how = "pinned" if pinned and key == "h" else "on a page that scrolls" if pixel_rows else f"with {flag}"
                    board.warn(
                        path + ["gridLayout", j, key],
                        f"{package} needs about {px:g} px, which is {key}: {cells} {how}; "
                        f"{key}: {pos[key]:g} cuts it off",
                    )


def covered_fraction(boxes: list, columns: int, rows: int) -> float:
    covered = [[False] * columns for _ in range(rows)]
    for x, y, w, h, _ in boxes:
        for r in range(max(0, math.floor(y)), min(rows, math.ceil(y + h))):
            row = covered[r]
            for c in range(max(0, math.floor(x)), min(columns, math.ceil(x + w))):
                row[c] = True
    return sum(map(sum, covered)) / float(columns * rows)


# --------------------------------------------------------------------------
# Widgets
# --------------------------------------------------------------------------


def check_widget(board: Board, i: int, w: dict, offline: bool, cache: dict, placements: dict) -> None:
    wpath = ["widgets", i]
    package = w.get("package_name")
    config, cpath = w.get("chartconfig"), wpath + ["chartconfig"]
    version = w.get("version")
    if config is None and isinstance(w.get("widget_config"), dict):
        board.warn(wpath + ["widget_config"], "legacy widget_config wrapper; write chartconfig, custom_style and version directly on the widget")
        config, cpath = w["widget_config"].get("chartconfig"), wpath + ["widget_config", "chartconfig"]
        version = version or w["widget_config"].get("version")
    if not isinstance(package, str):
        return
    if version is not None and not isinstance(version, str):
        board.error(
            wpath + ["version"],
            f"the version of {package} is read as {version}, not as text (1.10 becomes the number 1.1): write all three numbers in "
            "quotes, such as '1.10.0'",
        )

    if isinstance(version, str):
        board.versions[i] = version
    schema = None
    if not offline:
        key = (package, version if isinstance(version, str) else None)
        if key not in cache:
            try:
                resolved = key[1] or widget_lib.latest_version(package)
                cache[key] = (resolved, widget_lib.widget_file(package, resolved, "definition-schema.json"), None)
            except widget_lib.FetchError as exc:
                cache[key] = (None, None, str(exc))
        resolved, schema, problem = cache[key]
        if resolved:
            board.versions[i] = resolved
        if problem:
            if key[1] and "404" in problem:
                board.error(wpath + ["version"], f"{package}@{key[1]} is not published; the board cannot load it")
            elif "404" in problem:
                board.error(wpath + ["package_name"], f"there is no widget package '{package}'")
            else:
                board.warn(wpath, f"could not fetch the schema of {package}: {problem}")

    label = f"{package}@{cache.get((package, version if isinstance(version, str) else None), (None,))[0] or '?'}"
    walker = Walker(board, package, label, schema, w.get("layout_id"), placements)
    if isinstance(config, dict):
        if schema is not None:
            walker.check_object(config, schema, cpath, [config])
        else:
            walker.check_refs_only(config, cpath)
    if isinstance(config, dict):
        check_button_rules(board, config, cpath)
        check_time_zones(board, config, cpath)
        check_time_display(board, config, cpath, config)
        if package in CHOICE_WIDGETS:
            check_choice_order(board, config, cpath)
        check_subtitle(board, config, cpath)
    if package == "widget-embed" and isinstance(config, dict):
        check_embed_names(board, config, cpath)
    if package == "widget-form" and isinstance(config, dict):
        check_form_targets(board, config, cpath)
        check_form_parameters(board, config, cpath)
        check_form_answer(board, config, cpath)
        check_form_route(board, config, cpath)
        check_names(board, [(cpath + [key], config.get(key)) for key in ("title", "subTitle")], config)
        check_open_parameter(board, config, cpath)
        check_dialog_form_tile(board, w, config, wpath)
    if package == "widget-toolbar" and isinstance(config, dict):
        check_toolbar_targets(board, config, cpath)
    if package == CHAT_WIDGET and isinstance(config, dict):
        check_chat(board, config, cpath)
    if package == "widget-table" and isinstance(config, dict):
        check_single_record_table(board, config, cpath)
        check_edit_columns(board, config, cpath)
        check_table_times(board, config, cpath)
        check_table_targets(board, config, cpath)
    if package == "widget-markdown" and isinstance(config, dict):
        rendered = cache.get((package, version if isinstance(version, str) else None), (None,))[0]
        check_markdown(board, config, cpath, rendered or (version if isinstance(version, str) else None))
    if package == "widget-value" and isinstance(config, dict):
        check_plain_value(board, config, cpath)


class Walker:
    def __init__(self, board: Board, package: str, label: str, schema: dict | None, layout_id: Any, placements: dict):
        self.board = board
        self.package = package
        self.label = label
        self.schema = schema
        self.layout_id = layout_id
        self.placements = placements

    # -- chartconfig against the widget's definition schema ------------------

    def check_object(self, obj: dict, node: dict, path: list, stack: list) -> None:
        props = node.get("properties") if isinstance(node.get("properties"), dict) else None
        if props is None:
            return  # free-form object (e.g. a font): nothing to check against
        for key, value in obj.items():
            ppath = path + [key]
            if key not in props:
                hint = difflib.get_close_matches(str(key), list(props), n=1)
                more = f" (did you mean '{hint[0]}'?)" if hint else ""
                self.board.error(ppath, f"{self.label} has no property '{key}' here{more}; the widget ignores it")
                continue
            child = props[key] if isinstance(props[key], dict) else {}
            self.check_condition(key, value, child, ppath, stack)
            self.check_value(value, child, ppath, stack + [value] if isinstance(value, (dict, list)) else stack)

    def check_value(self, value: Any, node: dict, path: list, stack: list) -> None:
        t = schema_type(node)
        if is_ref(value):
            self.check_binding(value, node, t, path)
            return
        if value is None:
            return
        if isinstance(value, dict):
            if t in SCALAR_TYPES or t == "array":
                self.board.error(path, f"expected {t}, found an object")
            elif t == "object" or node.get("properties"):
                self.check_object(value, node, path, stack)
            return
        if isinstance(value, list):
            if t != "array":
                if t is not None:
                    self.board.error(path, f"expected {t}, found a list")
                return
            items = node.get("items") if isinstance(node.get("items"), dict) else {}
            for k, item in enumerate(value):
                self.check_value(item, items, path + [k], stack + [item] if isinstance(item, (dict, list)) else stack)
            return
        self.check_literal(value, node, t, path)

    def check_literal(self, value: Any, node: dict, t: str | None, path: list) -> None:
        if t in ("array", "object"):
            self.board.error(path, f"expected {t}, found {value!r}")
            return
        kind, decoded = decode(value) if isinstance(value, str) else (None, value)
        if isinstance(value, str) and kind is not None:
            prefix = f"${kind}:"
            if not value.startswith(prefix):
                self.board.warn(path, f"'{prefix}' is decoded wherever it appears, so the text before it is dropped")
        if is_unset(value):
            return  # unset: the widget gets nothing here, as for a missing key or null
        if t in ("number", "integer"):
            if kind == "num" and math.isnan(decoded):
                self.board.error(path, f"{value!r} is not a number")
            elif kind in ("str", "bool") or (kind is None and isinstance(value, str)):
                self.board.warn(path, f"number property holds {value!r}; write $num:<value>")
            elif value == 0 and not isinstance(value, bool) and kind is None:
                self.board.warn(path, "write $num:0; studio 3.5.2 and earlier replaces a raw 0 with the default when it saves")
        elif t == "boolean":
            if kind == "bool" and isinstance(value, str) and value.split("$bool:")[1].lower() not in ("true", "false"):
                self.board.warn(path, f"{value!r} decodes to false; only $bool:true is true")
            elif kind in ("str", "num") or (kind is None and isinstance(value, str)):
                self.board.warn(path, f"boolean property holds {value!r}; write $bool:true or $bool:false")
            elif value is False:
                self.board.warn(path, "write $bool:false; studio 3.5.2 and earlier replaces a raw false with the default when it saves")
        elif t in TEXT_TYPES:
            if kind in ("num", "bool") or isinstance(value, bool) or (isinstance(value, (int, float)) and t != "image"):
                self.board.warn(path, f"text property holds {value!r}; write $str:<text>")
        elif t in ("actionApp", "actionDevice"):
            ok = (kind == "num" and not math.isnan(decoded) and float(decoded).is_integer()) or (
                isinstance(value, int) and not isinstance(value, bool)
            )
            if not ok:
                self.board.error(path, f"{t} must be $num:<key> (a numeric key picked in the board editor)")
        enum = node.get("enum")
        # Skip '': a cleared text field ('$str:') arrives as '', which widgets read as
        # unset, and an enum select has no empty option it could match.
        if isinstance(enum, list) and enum and decoded != "" and not any(same(decoded, e) for e in enum):
            self.board.error(path, f"{decoded!r} is not one of {enum}")

    def check_condition(self, key: str, value: Any, node: dict, path: list, stack: list) -> None:
        cond = node.get("condition")
        if not isinstance(cond, dict) or not cond.get("relativePath") or value is None or is_unset(value):
            return
        allowed = cond.get("showIfValueIn")
        if not isinstance(allowed, list):
            return
        # stack[-1] is the object holding the property; each `..` steps out one
        # level starting from the property itself, so k dots land on stack[-k].
        parts = [p for p in str(cond["relativePath"]).split("/") if p not in ("", ".")]
        dots = 0
        while parts and parts[0] == "..":
            parts.pop(0)
            dots += 1
        if dots == 0 or dots > len(stack):
            return
        cursor: Any = stack[len(stack) - dots]
        for part in parts:
            if not isinstance(cursor, dict):
                return
            cursor = cursor.get(part)
        if is_ref(cursor):
            return
        # The editor's SchemaObject.typedValue: unset (missing, null or '$num:') is false.
        source = decode(cursor)[1] if isinstance(cursor, str) else cursor
        if source is None:
            source = False
        if not any(same(source, a) for a in allowed):
            self.board.warn(
                path,
                f"'{key}' is only used when {cond['relativePath']} is one of {allowed}; it is {source!r} here, "
                "so the board editor drops this setting",
            )

    # -- data bindings --------------------------------------------------------

    def check_binding(self, value: dict, node: dict, t: str | None, path: list) -> None:
        if "valueRef" in value and "tableRef" in value:
            self.board.error(path, "a binding holds either valueRef or tableRef, not both")
            return
        if node.get("dataDrivenDisabled"):
            self.board.error(path, "this property cannot be bound to data (dataDrivenDisabled); write a literal value")
        if "tableRef" in value:
            ref = value["tableRef"] if isinstance(value["tableRef"], dict) else {}
            rpath = path + ["tableRef"]
            if t is not None and t != "array":
                where = "an object: bind its fields instead" if t == "object" else f"a single {t}: use valueRef"
                self.board.error(path, f"tableRef replaces a list, but this property is {where}")
            columns = self.check_ref_common(ref, rpath, kind="tableRef")
            items = node.get("items") if t == "array" and isinstance(node.get("items"), dict) else None
            fmt = ref.get("format")
            if fmt is not None:
                self.check_format(fmt, items, rpath + ["format"], columns, ref.get("tablename"), top=True)
            self.check_series(ref, rpath, columns, kind="tableRef", roles=format_roles(fmt))
            qp = ref.get("queryParams") if isinstance(ref.get("queryParams"), dict) else {}
            if "search" in ref and isinstance(qp.get("series"), dict):
                self.board.warn(rpath + ["search"], "an aggregated list is not searched; remove search, or the aggregation")
        else:
            ref = value["valueRef"] if isinstance(value["valueRef"], dict) else {}
            rpath = path + ["valueRef"]
            if t == "array":
                self.board.error(path, "valueRef gives one value, but this property is a list: use tableRef")
            elif t == "object":
                self.board.error(path, "valueRef gives one value, but this property is an object: bind its fields instead")
            columns = self.check_ref_common(ref, rpath, kind="valueRef")
            column = ref.get("column")
            if isinstance(column, str) and columns is not None and "{" not in column:
                self.check_column(column, columns, ref.get("tablename"), rpath + ["column"])
            self.check_series(ref, rpath, columns, kind="valueRef", roles={"x": None, "pivot": [], "metrics": [column]})

    def check_refs_only(self, obj: Any, path: list) -> None:
        """Without the widget schema, still check every binding's data side."""
        if is_ref(obj):
            self.check_binding(obj, {}, None, path)
        elif isinstance(obj, dict):
            for k, v in obj.items():
                self.check_refs_only(v, path + [k])
        elif isinstance(obj, list):
            for k, v in enumerate(obj):
                self.check_refs_only(v, path + [k])

    def check_ref_common(self, ref: dict, path: list, kind: str) -> dict[str, str] | None:
        board = self.board
        table = ref.get("tablename")
        provider = ref.get("provider_app")
        if "swarm_app_databackend_key" in ref:
            board.warn(path + ["swarm_app_databackend_key"], "remove it: the platform sets the backend key itself")
        qp = ref.get("queryParams") if isinstance(ref.get("queryParams"), dict) else {}
        if "timeRange" in qp:
            board.warn(path + ["queryParams", "timeRange"], "timeRange is derived from the window at runtime; remove it")
        if provider:
            consumes = board.data.consumes
            if board.data.present and provider.lower() not in consumes and "*" not in consumes:
                board.error(path + ["provider_app"], f"reads app '{provider}', which data-template.yml does not list under consumes")
        columns = None
        if isinstance(table, str) and is_alarms(provider):
            columns = board.columns_of(table, provider)
            if table in ALARMS_UNREADABLE:
                board.error(path + ["tablename"], f"'{table}' of the alarms app holds the notification recipients and is not readable; bind alarms or alarm_events")
            elif columns is None:
                hint = difflib.get_close_matches(table, list(ALARMS_TABLES), n=1)
                more = f" (did you mean '{hint[0]}'?)" if hint else ""
                board.error(path + ["tablename"], f"the alarms app has no table '{table}'{more}; it offers alarms and alarm_events")
        if isinstance(table, str) and provider and not is_alarms(provider) and table in SYSTEM_TABLES:
            board.error(path + ["tablename"], f"'{table}' is private to the app '{provider}'; no other app's board can read it")
        if isinstance(table, str) and not provider:
            columns = board.columns_of(table, None)
            if columns is None and board.data.present:
                known = sorted(set(board.data.tables) | set(SYSTEM_TABLES))
                hint = difflib.get_close_matches(table, known, n=1)
                more = f" (did you mean '{hint[0]}'?)" if hint else ""
                board.error(path + ["tablename"], f"there is no table or transform '{table}' in data-template.yml{more}")
        is_transform = isinstance(table, str) and table in board.data.transforms and not provider
        self.check_query(qp, path + ["queryParams"], columns, is_transform, kind, table)
        return columns

    def check_column(self, column: str, columns: dict[str, str], table: Any, path: list) -> None:
        base = re.split(r"[.\[]", column, maxsplit=1)[0]
        if base and base not in columns:
            hint = difflib.get_close_matches(base, list(columns), n=1)
            more = f" (did you mean '{hint[0]}'?)" if hint else ""
            self.board.error(path, f"table '{table}' has no column '{base}'{more}; the query fails and the widget stays empty")

    def check_query(self, qp: dict, path: list, columns: dict | None, is_transform: bool, kind: str, table: Any) -> None:
        board = self.board
        window = [qp.get(k) for k in WINDOW_KEYS]
        complete = qp.get("windowPeriod") and qp.get("windowLength") and qp.get("nowMinusPeriods") is not None
        if any(v is not None for v in window) and not complete:
            board.warn(path, "the time window applies only when windowPeriod, windowLength and nowMinusPeriods are all set")
        for key in ("timeStartParam", "timeEndParam"):
            if qp.get(key) and not complete:
                board.warn(path + [key], f"{key} only takes effect together with a complete time window")
            if isinstance(qp.get(key), str) and qp.get(key):
                board.time_params_used.setdefault(qp[key], []).append(path + [key])
        if is_transform:
            dead = [k for k in (*WINDOW_KEYS, "timeStartParam", "timeEndParam", "series") if qp.get(k) is not None]
            if dead:
                board.error(path + [dead[0]], f"{', '.join(dead)}: no effect on a transform; only limit, offset and filterAnd apply")
        filters = qp.get("filterAnd") if isinstance(qp.get("filterAnd"), list) else []
        for k, f in enumerate(filters):
            self.check_filter(f, path + ["filterAnd", k], columns, is_transform, bool(qp.get("series")), table)

    def check_filter(self, f: Any, path: list, columns: dict | None, is_transform: bool, aggregated: bool, table: Any = None) -> None:
        board = self.board
        if not isinstance(f, dict):
            return
        if isinstance(f.get("filters"), list):
            for k, sub in enumerate(f["filters"]):
                self.check_filter(sub, path + ["filters", k], columns, is_transform, aggregated, table)
            return
        if f.get("latest"):
            if is_transform:
                board.error(path, "the latest filter does not work on a transform: let its SQL pick the newest row per key, "
                            "with SELECT DISTINCT ON (<key>) ... ORDER BY <key>, tsp DESC")
            elif aggregated:
                board.warn(path, "the latest filter is ignored when the binding aggregates (series)")
            return
        column, op, value = f.get("column"), f.get("operator"), f.get("value")
        if column == "latest_flag":
            board.warn(path, "legacy latest_flag filter (still migrated by the platform); write {latest: true} instead")
            return
        if isinstance(column, str) and columns is not None and "{" not in column:
            self.check_column(column, columns, table, path + ["column"])
            base = re.split(r"[.\[]", column, maxsplit=1)[0]
            actual, declared = columns.get(base), f.get("dataType")
            if actual and declared and actual != declared and actual != "json" and {actual, declared} != {"numeric", "bigint"}:
                board.warn(path + ["dataType"], f"column '{base}' is {actual}, but the filter says {declared}")
            if op in PATTERN_OPERATORS and actual and actual != "string":
                board.warn(path + ["operator"], f"{op} only works on text columns; it is dropped for {actual}")
        if op == "IS CURRENT USER":
            if f.get("useFilter") or f.get("useRoute"):
                board.error(path, "IS CURRENT USER takes no value, so useFilter and useRoute have nothing to bind")
            if isinstance(column, str) and columns is not None and "{" not in column:
                base = re.split(r"[.\[]", column, maxsplit=1)[0]
                actual = columns.get(base)
                if actual and actual not in ("string", "bigint"):
                    board.error(path + ["operator"], f"IS CURRENT USER compares with an account id; column '{base}' is {actual}, not string or bigint")
        if f.get("useFilter") and f.get("useRoute"):
            board.error(path, "use either useFilter or useRoute, not both")
        if f.get("useRoute"):
            if not (isinstance(value, int) or (isinstance(value, str) and value.isdigit())):
                board.error(path + ["value"], "with useRoute, value is the index of a route segment, e.g. '2'")
            else:
                pages = self.placements.get(self.layout_id) or []
                idx = int(value)
                if pages and all(idx > len(r) for r in pages):
                    board.warn(path + ["value"], f"segment {idx} does not exist on the pages this widget is on")
        elif f.get("useFilter"):
            if isinstance(value, str) and value:
                board.filter_params_used.setdefault(value, []).append(path + ["value"])
            else:
                board.error(path + ["value"], "with useFilter, value is the name of the URL parameter to read")
        elif op in ("IS NULL", "IS NOT NULL"):
            if value not in (None, ""):
                board.warn(path + ["value"], f"{op} takes no value")
        elif op == "IS CURRENT USER":
            if value not in (None, ""):
                board.warn(path + ["value"], "IS CURRENT USER takes no value: the viewer's account id is the value")
        elif op in ("IN", "NOT IN"):
            if not isinstance(value, (list, str)):
                board.error(path + ["value"], f"{op} needs a list of values")

    def check_format(self, fmt: Any, node: dict | None, path: list, columns: dict | None, table: Any, top: bool) -> None:
        board = self.board
        t = schema_type(node) if node else None
        if node is not None and top:
            if t == "array" and not isinstance(fmt, list):
                board.error(path, "the bound items are lists, so format must be a list (one entry per element)")
                return
            if t in ("object", None) and node.get("properties") and not isinstance(fmt, dict):
                board.error(path, "the bound items are objects, so format must be an object")
                return
        if isinstance(fmt, dict):
            props = node.get("properties") if node and isinstance(node.get("properties"), dict) else None
            for key, leaf in fmt.items():
                lpath = path + [key]
                child = None
                if props is not None:
                    if key not in props:
                        hint = difflib.get_close_matches(str(key), list(props), n=1)
                        more = f" (did you mean '{hint[0]}'?)" if hint else ""
                        board.error(lpath, f"{self.label}: the items here have no property '{key}'{more}")
                        continue
                    child = props[key] if isinstance(props[key], dict) else {}
                    if child.get("dataDrivenDisabled") and not is_rule_list(lpath) and isinstance(leaf, str) and decode(leaf)[0] is None:
                        board.warn(lpath, f"'{key}' is a fixed setting (dataDrivenDisabled); give it a $-prefixed constant")
                self.check_format_leaf(leaf, child, lpath, columns, table)
        elif isinstance(fmt, list):
            items = node.get("items") if node and isinstance(node.get("items"), dict) else None
            for k, leaf in enumerate(fmt):
                self.check_format_leaf(leaf, items, path + [k], columns, table)

    def check_format_leaf(self, leaf: Any, node: dict | None, path: list, columns: dict | None, table: Any) -> None:
        if isinstance(leaf, list) and is_rule_list(path):
            self.board.error(path, f"write $str:{','.join(map(str, leaf))}: the list is one text with commas, not a YAML list")
            return
        if isinstance(leaf, (dict, list)):
            self.check_format(leaf, node, path, columns, table, top=False)
            return
        if not isinstance(leaf, str):
            return  # raw numbers/booleans are rejected by the board schema
        kind, decoded = decode(leaf)
        if kind is None:
            if is_rule_list(path) and leaf.strip():
                self.board.error(path, f"write $str:{leaf}: without $str: the list is read as the name of a column, so "
                                 "the table does not load, or the rule compares with that column's value")
            elif leaf == "":
                self.board.warn(path, "an empty string reads no column; use '$str:' for an empty constant")
            elif columns is not None and "{" not in leaf:
                self.check_column(leaf, columns, table, path)
            return
        if node:
            self.check_literal(leaf, node, schema_type(node), path)

    def check_series(self, ref: dict, path: list, columns: dict | None, kind: str, roles: dict) -> None:
        board = self.board
        qp = ref.get("queryParams") if isinstance(ref.get("queryParams"), dict) else {}
        series = qp.get("series")
        if not isinstance(series, dict):
            return
        spath = path + ["queryParams", "series"]
        method = series.get("method")
        complete = qp.get("windowPeriod") and qp.get("windowLength") and qp.get("nowMinusPeriods") is not None
        if not complete:
            board.error(spath, "aggregation needs a complete time window (windowPeriod, windowLength, nowMinusPeriods); without one the widget gets raw rows")
        bucket = series.get("bucket")
        if kind == "valueRef":
            if bucket:
                board.error(spath + ["bucket"], "a valueRef aggregates over the whole window; remove bucket")
            if qp.get("limit") != 1:
                board.error(path + ["queryParams", "limit"], "an aggregated valueRef needs limit: 1")
        else:
            x = roles.get("x")
            if bucket and x is not None and x != "tsp":
                board.error(spath + ["bucket"], f"x is the category column '{x}', which has no time buckets; remove bucket or map x to tsp")
            if bucket and x is None:
                board.error(spath + ["bucket"], "fixed buckets need x mapped to tsp")
            if x is None and not roles.get("pivot"):
                board.warn(spath, "nothing to group by (no x and no pivot), so the platform returns raw rows instead")
        metrics = [m for m in roles.get("metrics") or [] if isinstance(m, str)]
        if kind == "tableRef" and not metrics:
            board.error(spath, "no value column to aggregate (map y or another value field to a column)")
        for metric in metrics:
            base = re.split(r"[.\[]", metric, maxsplit=1)[0]
            dtype = (columns or {}).get(base)
            if base == "tsp" and method != "COUNT":
                board.error(spath + ["method"], "tsp can only be counted (method COUNT)")
            elif dtype and method in ("AVG", "SUM") and dtype not in NUMERIC and dtype != "json":
                board.error(spath + ["method"], f"{method} needs a numeric column; '{base}' is {dtype}")
            elif dtype and method in ("MIN", "MAX") and dtype not in ORDERABLE and dtype != "json":
                board.error(spath + ["method"], f"{method} does not work on {dtype} column '{base}'")
            if isinstance(method, str) and len(f"{method}:{metric}".encode()) > 63:
                board.error(spath, f"'{method}:{metric}' is longer than 63 bytes; shorten the column path")


# --------------------------------------------------------------------------
# Forms, routes, filters
# --------------------------------------------------------------------------


def check_form_targets(board: Board, config: dict, path: list) -> None:
    fields = config.get("formFields") if isinstance(config.get("formFields"), list) else []
    targets = [(path + ["formFields", k, "targetColumn"], f.get("targetColumn")) for k, f in enumerate(fields) if isinstance(f, dict)]
    targets += [
        (path + ["formFields", k, key], f.get(key))
        for k, f in enumerate(fields)
        if isinstance(f, dict) and constant(f.get("type")) == "file"
        for key in FILE_COLUMNS
    ]
    targets += [
        (path + ["formFields", k, key], f.get(key))
        for k, f in enumerate(fields)
        if isinstance(f, dict) and constant(f.get("type")) == "media"
        for key in MEDIA_COLUMNS
    ]
    for k, f in enumerate(fields):
        if isinstance(f, dict) and constant(f.get("type")) == "file":
            check_file_field(board, f, path + ["formFields", k])
        elif isinstance(f, dict) and constant(f.get("type")) == "media":
            check_media_field(board, f, path + ["formFields", k], fields)
        elif isinstance(f, dict) and constant(f.get("type")) == "date":
            check_date_field(board, f, path + ["formFields", k])
    check_write_targets(board, targets, "form")


def check_date_field(board: Board, f: dict, path: list) -> None:
    """A 'date' field stores a day as the text YYYY-MM-DD. In a timestamp column it
    becomes a moment, which is the day before for viewers west of UTC."""
    target = f.get("targetColumn")
    if not isinstance(target, dict) or not isinstance(target.get("tablename"), str):
        return
    kind = (board.columns_of(target["tablename"], target.get("provider_app")) or {}).get(target.get("column"))
    if kind == "timestamp":
        board.warn(path + ["targetColumn"], f"'{target['column']}' is a timestamp, so the day becomes the start of that day in UTC, which other "
                   "widgets show as the day before to viewers west of UTC: write a date into a string column")
    elif kind not in (None, "string"):
        board.error(path + ["targetColumn"], f"a 'date' field stores a text such as 2027-03-31; '{target['column']}' is {kind}, not string")


def check_toolbar_targets(board: Board, config: dict, path: list) -> None:
    """A widget-toolbar writes a row per click: the tool's targetColumn, its
    extraColumns and the sharedColumns of the same table."""
    targets = []
    shared = config.get("sharedColumns") if isinstance(config.get("sharedColumns"), list) else []
    targets += [(path + ["sharedColumns", k, "targetColumn"], s.get("targetColumn")) for k, s in enumerate(shared) if isinstance(s, dict)]
    tools = config.get("tools") if isinstance(config.get("tools"), list) else []
    for k, t in enumerate(tools):
        if not isinstance(t, dict):
            continue
        targets.append((path + ["tools", k, "targetColumn"], t.get("targetColumn")))
        extra = t.get("extraColumns") if isinstance(t.get("extraColumns"), list) else []
        targets += [
            (path + ["tools", k, "extraColumns", j, "targetColumn"], e.get("targetColumn"))
            for j, e in enumerate(extra)
            if isinstance(e, dict)
        ]
    check_write_targets(board, targets, "toolbar")


#: The AI chat tile.
CHAT_WIDGET = "widget-aichat"
#: The columns of widget-aichat's conversation row (handle) beside its extra
#: columns: what the platform writes into each, and the dataTypes that hold it.
CHAT_COLUMNS = {
    "conversationIdColumn": ({"string"}, "the conversation's ID, a string"),
    "userColumn": (NUMERIC | {"string"}, "the user's account key, a number"),
    "agentColumn": ({"string"}, "the agent's name, a string"),
    "promptColumn": ({"string"}, "the first message, a string"),
}


def own_app_agent(config: dict) -> str | None:
    """The agent a widget-aichat config names in its own app's ai-template.yml:
    `agent` set and `agentApp` empty (the app of the conversation row). None
    for the IronFlock assistant, another app's agent, or a bound value."""
    agent, app = constant(config.get("agent")), config.get("agentApp")
    if not isinstance(agent, str) or not agent.strip():
        return None
    if app is not None and not is_unset(app) and constant(app) not in ("", 0):
        return None
    return agent.strip()


def chat_agents(boards: list) -> set[str]:
    """The agents of the app that a widget-aichat on one of its boards talks to."""
    names = set()
    for doc in boards:
        tpl = doc.data if isinstance(doc.data, dict) else {}
        for w in tpl.get("widgets") if isinstance(tpl.get("widgets"), list) else []:
            if isinstance(w, dict) and w.get("package_name") == CHAT_WIDGET and isinstance(w.get("chartconfig"), dict):
                name = own_app_agent(w["chartconfig"])
                if name:
                    names.add(name)
    return names


#: The settings of widget-aichat that are on or off. The tile takes nothing but
#: true for on, so a text such as 'true' leaves it off without a word.
CHAT_SWITCHES = ("talkMode", "followRoutes")
#: The seconds that talkPause can have; with any other value the tile takes PAUSE_UNSET.
TALK_PAUSE = (1, 5)
PAUSE_UNSET = 1.2


def check_chat_settings(board: Board, config: dict, path: list) -> None:
    """widget-aichat: the types of talkMode, talkPause, followRoutes and
    openingPrompt, and settings that do nothing on this tile."""
    given = {key: config.get(key) for key in (*CHAT_SWITCHES, "talkPause", "openingPrompt")}
    given = {key: value for key, value in given.items() if value is not None and not is_unset(value)}
    for key in CHAT_SWITCHES:
        value = given.get(key)
        text = value.split("$bool:")[-1].lower() if isinstance(value, str) and decode(value)[0] == "bool" else None
        if key in given and not (isinstance(value, bool) or text in ("true", "false")):
            board.refuse(path + [key], f"{key} is true or false, not {value!r}, and anything but true leaves it off: write $bool:true or $bool:false")
    pause = constant(given.get("talkPause"))
    if "talkPause" in given:
        low, high = TALK_PAUSE
        if isinstance(pause, bool) or not isinstance(pause, (int, float)) or math.isnan(pause):
            board.refuse(path + ["talkPause"], f"talkPause is a number of seconds, not {given['talkPause']!r}: write $num:3")
        elif not low <= pause <= high:
            board.warn(path + ["talkPause"], f"talkPause goes from {low} to {high} seconds; with {pause:g} the tile waits {PAUSE_UNSET} seconds, as without the setting")
        elif constant(given.get("talkMode")) is not True:
            board.warn(path + ["talkPause"], "talkPause is only for talk mode: set talkMode: $bool:true, or leave it out")
    prompt = constant(given.get("openingPrompt"))
    if "openingPrompt" in given and not isinstance(prompt, str):
        board.refuse(path + ["openingPrompt"], f"openingPrompt is a text, not {given['openingPrompt']!r}: write $str:<what the agent does first>")
    elif isinstance(prompt, str) and "{{" in prompt:
        board.warn(path + ["openingPrompt"], "openingPrompt has no {{variables}}: the agent gets the braces as they stand. Its tools find the "
                   "record through the call context (app-architecture.md, \"Knowing who is asking\")")
    if own_app_agent(config) or is_ref(config.get("agent")):
        return
    used = [key for key, on in (("followRoutes", constant(given.get("followRoutes")) is True), ("openingPrompt", isinstance(prompt, str) and prompt.strip())) if on]
    for key in used:
        board.warn(path + [key], f"{key} works only with an agent of this app: name one in agent and leave agentApp out")


def check_chat(board: Board, config: dict, path: list) -> None:
    """widget-aichat: the agent it talks to, and the conversation row the
    platform writes when a conversation starts (handle). Every handle column
    is a declared column of the one table of handle.conversationIdColumn, a
    table of this app's data-template.yml, a log without an entity key."""
    check_chat_settings(board, config, path)
    agent = own_app_agent(config)
    if agent and board.agents is not None and agent not in board.agents:
        if board.agents:
            hint = difflib.get_close_matches(agent, sorted(board.agents), n=1)
            more = f" (did you mean '{hint[0]}'?)" if hint else ""
            where = f"ai-template.yml has no agent '{agent}'{more}"
        else:
            where = f"the app has no ai-template.yml, so there is no agent '{agent}'"
        board.error(path + ["agent"], f"{where}; the chat cannot start. Leave agent empty for the IronFlock assistant")

    handle = config.get("handle") if isinstance(config.get("handle"), dict) else {}
    hpath = path + ["handle"]
    id_ref = handle.get("conversationIdColumn")
    if not (isinstance(id_ref, dict) and id_ref.get("tablename") and id_ref.get("column")):
        board.error(
            hpath + ["conversationIdColumn"],
            "widget-aichat needs handle.conversationIdColumn, a string column of one of the app's tables that gets "
            "each new conversation's ID; without it the chat stays off",
        )
        return
    table = id_ref.get("tablename")
    targets = [(hpath + [key], handle.get(key)) for key in CHAT_COLUMNS]
    extra = handle.get("extraColumns") if isinstance(handle.get("extraColumns"), list) else []
    targets += [(hpath + ["extraColumns", k, "targetColumn"], e.get("targetColumn")) for k, e in enumerate(extra) if isinstance(e, dict)]
    own = []
    for tpath, target in targets:
        if not isinstance(target, dict) or not target.get("tablename"):
            continue
        if target.get("provider_app"):
            board.error(tpath + ["provider_app"], "the conversation row goes into a table of this app, not of another app")
        elif target.get("tablename") != table:
            board.error(
                tpath + ["tablename"],
                f"'{target.get('tablename')}' is not the table of handle.conversationIdColumn ('{table}'); "
                "the platform writes only that table's columns and skips this one",
            )
        elif target.get("column") in UNDECLARED_COLUMNS:
            board.error(tpath + ["column"], f"'{target.get('column')}' is a system column; the conversation row gets only columns data-template.yml declares")
        else:
            own.append((tpath, target))
    if table == "error-logs":
        board.error(hpath + ["conversationIdColumn", "tablename"], "error-logs is the platform's error log; the conversation row goes into a table of data-template.yml")
        return
    check_write_targets(board, own, "chat")
    keys = board.data.entity_keys.get(table)
    if keys:
        board.warn(
            hpath + ["conversationIdColumn", "tablename"],
            f"'{table}' is an entity table (maintainLatestFlagFor: {', '.join(keys)}), so each conversation row "
            "becomes the latest row of an entity, and the scope columns can overwrite an entity's state; "
            "write the conversation rows into a table without an entity key",
        )
    columns = board.columns_of(table, None)
    if columns is None or table in board.data.transforms:
        return
    for key, (types, what) in CHAT_COLUMNS.items():
        target = handle.get(key)
        if not isinstance(target, dict) or target.get("tablename") != table or target.get("provider_app"):
            continue
        actual = columns.get(target.get("column"))
        if actual and actual not in types:
            message = f"{key} gets {what}, but column '{target.get('column')}' is {actual}"
            if key == "conversationIdColumn":
                board.error(hpath + [key, "column"], message)
            else:
                board.warn(hpath + [key, "column"], message)


def check_write_targets(board: Board, targets: list, writer: str) -> None:
    """Every targetColumn a widget writes names a column of a table (not a
    transform) in data-template.yml, of the type it claims."""
    for tpath, target in targets:
        if not isinstance(target, dict) or not target.get("tablename"):
            continue
        if not isinstance(target["tablename"], str):
            board.error(tpath + ["tablename"], f"the name of a table is a text, not {target['tablename']!r}")
            continue
        if not isinstance(target.get("column"), (str, type(None))):
            board.error(tpath + ["column"], f"the name of a column is a text, not {target['column']!r}")
            continue
        table, column = target.get("tablename"), target.get("column")
        if is_alarms(target.get("provider_app")):
            board.error(tpath + ["provider_app"], f"the {writer} writes to the alarms app, whose tables are read-only")
            continue
        if table in PLATFORM_WRITTEN and not target.get("provider_app"):
            board.error(tpath + ["tablename"], f"the {writer} writes to '{table}', which only the platform writes")
            continue
        columns = board.columns_of(table, None)
        if columns is None:
            if board.data.present:
                board.error(tpath + ["tablename"], f"the {writer} writes to '{table}', which is not a table in data-template.yml")
            continue
        if table in board.data.transforms:
            board.error(tpath + ["tablename"], f"'{table}' is a transform; a {writer} can only write to tables")
        if column not in columns:
            board.error(tpath + ["column"], f"table '{table}' has no column '{column}'")
        elif target.get("dataType") and columns[column] != target.get("dataType"):
            board.warn(tpath + ["dataType"], f"column '{column}' is {columns[column]}, not {target.get('dataType')}")


def filter_params_in(value: Any) -> set[str]:
    """The URL parameters the bindings inside `value` read (useFilter filters)."""
    found: set[str] = set()
    if isinstance(value, dict):
        if value.get("useFilter") and isinstance(value.get("value"), str):
            found.add(value["value"])
        for v in value.values():
            found |= filter_params_in(v)
    elif isinstance(value, list):
        for v in value:
            found |= filter_params_in(v)
    return found


#: A parameter in a link and what follows it: a placeholder ('?edit={{id}}'), the
#: end of an SQL text that goes on with a column ('?edit=' || id), or a constant.
LINK_PARAM = re.compile(r"[?&]([A-Za-z0-9_.-]+)=(\{\{|$)?")
#: A link that leaves this board: a web address, or another app's board.
LINK_AWAY = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*:|//|/@")
#: The links in a text of a card: an href, or the address of a Markdown link.
TEXT_LINKS = re.compile(r"""href\s*=\s*["']?([^"'\s>]+)|\]\(\s*<?([^)\s>]+)""", re.IGNORECASE)
SQL_TEXT = re.compile(r"'((?:[^']|'')*)'")


def params_of_link(link: str) -> dict[str, bool]:
    """The URL parameters a link sets on this board, each with whether it takes a record's value."""
    link = link.strip()
    if LINK_AWAY.match(link):
        return {}
    return merged_params({name: bool(value)} for name, value in LINK_PARAM.findall(link))


def params_in_links(value: Any) -> dict[str, bool]:
    """The URL parameters that the links in `value` (a board, or a part of it)
    set, however deep they are, each with whether a link gives it a record's
    value. In a text with words, only its links count."""
    if isinstance(value, str):
        text = re.sub(r"^\$str:", "", value).strip()
        links = [a or b for a, b in TEXT_LINKS.findall(text)] if re.search(r"[\s<\]]", text) else [text]
        return merged_params(params_of_link(link) for link in links)
    children = value.values() if isinstance(value, dict) else value if isinstance(value, list) else ()
    return merged_params(params_in_links(v) for v in children)


def params_in_sql(sql: Any) -> dict[str, bool]:
    """The same for the links that a transform puts together from texts."""
    return merged_params(params_of_link(text) for text in SQL_TEXT.findall(sql)) if isinstance(sql, str) else {}


def merged_params(found: Iterable[dict[str, bool]]) -> dict[str, bool]:
    merged: dict[str, bool] = {}
    for params in found:
        for name, record in params.items():
            merged[name] = merged.get(name, False) or record
    return merged


def reads_route(value: Any) -> bool:
    """Whether a binding inside `value` is filtered by the page's route (useRoute)."""
    if isinstance(value, dict):
        return bool(value.get("useRoute")) or any(reads_route(v) for v in value.values())
    return isinstance(value, list) and any(reads_route(v) for v in value)


def is_rule_list(path: list) -> bool:
    """Whether a path is the list of a rule that shows or enables a button."""
    return len(path) > 1 and path[-1] == "oneOf" and path[-2] in RULES


def check_button_rules(board: Board, node: Any, path: list) -> None:
    """visibleWhen and enabledWhen are {value, oneOf} and hold while `value` is one
    of `oneOf`. Without a list the rule always holds, without a value it never
    does. Anything else in the rule's place is no rule: the button or the menu
    entry always shows."""
    for key, child in node.items() if isinstance(node, dict) else enumerate(node) if isinstance(node, list) else ():
        cpath = path + [key]
        if key in RULES and child is not None and not is_unset(child):
            shape = f"'{key}' is an object with value (the column that holds the state) and oneOf ($str:open,planned)"
            if not isinstance(child, dict) or is_ref(child):
                board.refuse(cpath, f"{shape}, not {'a binding' if is_ref(child) else 'a list' if isinstance(child, list) else repr(child)}")
                continue
            for name in child:
                if name not in RULE_KEYS:
                    board.refuse(cpath + [name], f"{shape}; it has no '{name}'")
            value, one_of = (constant(child.get(k)) not in (None, "") for k in ("value", "oneOf"))
            if value and not one_of:
                board.warn(cpath, f"'{key}' has no list, so it always holds: give it oneOf, such as $str:open,planned")
            elif one_of and not value:
                board.warn(cpath, f"'{key}' has no value to check, so it never holds: bind value to the column that holds the state")
        else:
            check_button_rules(board, child, cpath)


@lru_cache(maxsize=None)
def zone_names() -> frozenset[str]:
    """The time zones this machine knows, in lower case; none without a zone database."""
    return frozenset(zone.lower() for zone in available_timezones())


def check_time_zones(board: Board, node: Any, path: list, row: bool = False) -> None:
    """A fixed timeZone is an IANA name. The widgets take no offset and no
    abbreviation and show the time as without the setting. row: inside a row
    format, where a text without $str: names a column."""
    for key, child in node.items() if isinstance(node, dict) else enumerate(node) if isinstance(node, list) else ():
        cpath = path + [key]
        if key != "timeZone" or not isinstance(child, str):
            check_time_zones(board, child, cpath, row or key == "format")
            continue
        kind, name = decode(child)
        if (kind is None and row) or not isinstance(name, str) or not name.strip():
            continue
        name = name.strip()
        known = zone_names()
        if not ZONE_NAME.match(name) or (known and name.lower() not in known):
            board.warn(cpath, f"'{name}' is not the name of a time zone, so it has no effect: write an IANA name such as $str:Europe/Berlin")


def names_zone(node: Any) -> bool:
    """Whether a timeZone is set or bound somewhere in a setting."""
    if isinstance(node, dict):
        return any(key == "timeZone" and constant(child) not in (None, "") or names_zone(child) for key, child in node.items())
    return isinstance(node, list) and any(map(names_zone, node))


def check_time_display(board: Board, node: Any, path: list, owner: Any) -> None:
    """showTimeZone names the zone that timeZone gives, and showYear leaves out the
    year a format writes; without those they do nothing. owner: the setting that
    holds the zone as well, which in a table is the column around `styling`."""
    if isinstance(node, dict):
        if constant(node.get("showTimeZone")) == "always" and not names_zone(owner):
            board.warn(path + ["showTimeZone"], "there is no zone to name: showTimeZone needs a timeZone (board-bindings.md, \"Times in a plant's time zone\")")
        fmt = constant(node.get("timestampFormat"))
        if constant(node.get("showYear")) == "auto" and isinstance(fmt, str) and fmt.strip() and "yyyy" not in fmt:
            board.warn(path + ["showYear"], f"showYear: $str:auto leaves out the year of this year's dates, and '{fmt}' writes none: add yyyy to the "
                       "format, so that dates of another year show theirs")
    for key, child in node.items() if isinstance(node, dict) else enumerate(node) if isinstance(node, list) else ():
        check_time_display(board, child, path + [key], node if key == "styling" else child)


#: The widgets with lists of choices, and the setting that holds one in each.
CHOICE_WIDGETS = {"widget-form": "values", "widget-filter-dropdown": "data", "widget-toolbar": "options"}


def check_choice_order(board: Board, node: Any, path: list) -> None:
    """A list of choices goes by its sortValue only when sortValues says how; in a
    widget-sidenav, which has no sortValues, sortValue alone sorts."""
    for key, child in node.items() if isinstance(node, dict) else enumerate(node) if isinstance(node, list) else ():
        cpath = path + [key]
        if key in CHOICE_WIDGETS.values() and isinstance(node, dict) and constant(node.get("sortValues")) in (None, "", "none"):
            ref = child.get("tableRef") if isinstance(child, dict) else None
            rows = [ref.get("format")] if isinstance(ref, dict) else child if isinstance(child, list) else []
            if any(isinstance(row, dict) and constant(row.get("sortValue")) not in (None, "") for row in rows):
                board.warn(cpath, "the choices have a sortValue, but keep the order of the list: set sortValues beside "
                           f"'{key}' to $str:asc or $str:desc")
        check_choice_order(board, child, cpath)


#: A subtitle that only explains a click: one sentence, in English or German,
#: that says what to click and at most what for. One with a comma, a condition or
#: a second sentence says more, and one about picking goods or tapping a badge is
#: about the work, so neither gets a warning.
_THING = r"(?:an?|any|one|the|on|in|its|each|every|your)\b[\w\s'’-]{0,50}?"
_DING = r"(?:auf |in )?(?:ein|eine|einen|der|die|das|den)\b[\w\s-]{0,50}?"
_WOZU = r"(?:um|für|zum)\b[\w\s-]*"
CLICK_ONLY = re.compile(
    r"(?:please )?(?:click|tap)(?: or (?:click|tap))?(?: on)?"
    rf"(?: (?:an?|any|the|each) (?:row|entry|line|name|bar)|(?: {_THING})? (?:to (?:open|see|view|show|edit|change)|for (?:more|details))\b[\w\s'’-]*)"
    rf"|(?:please )?(?:select|choose|pick) {_THING} to (?:open|see|view)\b[\w\s'’-]*"
    rf"|(?:bitte )?(?:klicken|tippen)(?: sie)? {_DING},? {_WOZU}"
    rf"|{_DING} (?:an)?(?:klicken|tippen),? {_WOZU}"
    r"|(?:auf )?(?:eine |die )?(?:zeile|eintrag|einen eintrag) (?:an)?(?:klicken|tippen)"
    r"|zum (?:öffnen|bearbeiten|anzeigen) [\w\s-]{0,50}(?:klicken|tippen)",
    re.I,
)
ARTICLES = {"a", "an", "the", "der", "die", "das", "den", "dem", "des", "ein", "eine", "einen", "einer"}


def check_subtitle(board: Board, config: dict, path: list) -> None:
    """A subTitle takes height from the content of its tile. One that says only
    what the title says, or only that a row can be clicked, is not worth it. A
    bound one, or one with a placeholder, says something the title does not."""
    title, subtitle = (constant(config.get(key)) for key in ("title", "subTitle"))
    if isinstance(title, str):  # a value the subtitle does not repeat
        title = re.sub(r"\{\{.*?\}\}", " ", title)
    if not isinstance(subtitle, str) or "{{" in subtitle:
        return
    words = [set(re.findall(r"\w+", text.lower())) - ARTICLES if isinstance(text, str) else set() for text in (title, subtitle)]
    fix = "it takes height from the content, so leave it out, or say what the tile does not show, such as a filter or a period"
    if words[1] and words[1] <= words[0]:
        board.warn(path + ["subTitle"], f"the subtitle '{subtitle}' repeats the title: {fix}")
    elif CLICK_ONLY.fullmatch(subtitle.strip().rstrip(".!")):
        board.warn(path + ["subTitle"], f"the subtitle '{subtitle}' only explains a click: {fix}")


def variable_labels(config: dict) -> set[str] | None:
    """The labels of a widget's `variables`; None when they are bound."""
    entries = config.get("variables")
    if isinstance(entries, dict):
        return None
    return {str(constant(e.get("label"))).strip() for e in entries if isinstance(e, dict)} if isinstance(entries, list) else set()


def check_names(board: Board, texts: list, config: dict) -> None:
    """Every {{name}} in the texts of a widget is the label of one of its
    `variables`; any other stays in the text as it is written."""
    labels = variable_labels(config)
    if labels is None:
        return
    for path, raw in texts:
        text = constant(raw)
        for name in re.findall(r"\{\{([^{}]*)\}\}", text) if isinstance(text, str) else ():
            if name.strip() not in labels:
                board.warn(path, f"nothing fills in {{{{{name}}}}}: give variables an entry with label: $str:{name.strip()}")


def check_embed_names(board: Board, config: dict, path: list) -> None:
    data = config.get("data") if isinstance(config.get("data"), list) else []
    texts = [(path + ["webUrl"], config.get("webUrl"))]
    texts += [(path + ["data", k, "url"], d.get("url")) for k, d in enumerate(data) if isinstance(d, dict)]
    check_names(board, texts, config)


def check_form_parameters(board: Board, config: dict, path: list) -> None:
    """A field's parameterKey writes its value into a URL parameter, by which the
    list of another dropdown is filtered. Recorded for check_filter_wiring."""
    fields = config.get("formFields") if isinstance(config.get("formFields"), list) else []
    for k, f in enumerate(fields):
        name = constant(f.get("parameterKey")) if isinstance(f, dict) else None
        if isinstance(name, str) and name.strip():
            board.params_of_fields.setdefault(name.strip(), []).append(path + ["formFields", k, "parameterKey"])


def check_form_answer(board: Board, config: dict, path: list) -> None:
    """A form's `answer`, the answer_key column of the table in which the app
    answers what the form saved: the form knows its row by the ID it makes."""
    answer = config.get("answer")
    if not isinstance(answer, dict) or not answer.get("tablename"):
        return
    apath = path + ["answer"]
    fields = config.get("formFields") if isinstance(config.get("formFields"), list) else []
    made = [f for f in fields if isinstance(f, dict) and constant(f.get("generateId")) is True and constant(f.get("hiddenField")) is True]
    target = made[0].get("targetColumn") if made else None
    if not opens_after_save(config):
        board.error(apath, "answer has no effect in a form with autoSubmit: it saves without asking the app")
    elif not isinstance(target, dict) or not target.get("tablename"):
        board.error(apath, "answer needs a hiddenField with generateId that writes the key of the row the app checks; without one the form does not ask the app")
    table, column = answer["tablename"], answer.get("column")
    if column != "answer_key":
        board.error(apath + ["column"], f"answer points to the column answer_key of the table with the app's answers, not to '{column}'")
    if answer.get("provider_app"):
        return
    columns = board.columns_of(table, None)
    if columns is None:
        if board.data.present:
            board.error(apath + ["tablename"], f"'{table}' is not a table in data-template.yml")
        return
    missing = [c for c in ("answer_key", "result") if c not in columns]
    if "reason" not in columns:
        board.warn(apath + ["tablename"], f"table '{table}' has no column reason, so the form cannot say why an entry was refused")
    if missing:
        board.error(apath + ["tablename"], f"table '{table}' has no column {' and no column '.join(missing)}, which the form reads the app's answer from")


def check_form_route(board: Board, config: dict, path: list) -> None:
    """Each {{name}} in a form's submitNavigationRoute is a variable, a field of
    the form whose value is saved as it is, or the record the app's answer names."""
    route, variables = constant(config.get("submitNavigationRoute")), variable_labels(config)
    if not isinstance(route, str) or variables is None or not opens_after_save(config):
        return
    fields = config.get("formFields") if isinstance(config.get("formFields"), list) else []
    own = {
        str(constant(f.get("label"))).strip()
        for f in fields
        if isinstance(f, dict) and f.get("targetColumn") and constant(f.get("type")) not in ("file", "media", "secret", "section")
    }
    for name in re.findall(r"\{\{([^{}]*)\}\}", route):
        if name.strip() in variables:
            continue
        if name.strip() in own or (name.strip() == "record_id" and config.get("answer")):
            if not markdown_markup.at_least(board.versions.get(path[1]), OWN_FIELDS_IN_ROUTE_SINCE):
                board.warn(path + ["submitNavigationRoute"], f"nothing fills in {{{{{name}}}}}: widget-form takes the form's own fields and "
                           f"record_id from {'.'.join(map(str, OWN_FIELDS_IN_ROUTE_SINCE))} on. Pin a newer version, or use a variable")
            continue
        why = "only the app's answer names it, so the form needs `answer`" if name.strip() == "record_id" else (
            "it is the label of no variable and of no field whose value can be used (file, photo and secret fields cannot)"
        )
        board.warn(path + ["submitNavigationRoute"], f"nothing fills in {{{{{name}}}}}, so the page stays after a save: {why}")


def check_table_targets(board: Board, config: dict, path: list) -> None:
    """The columns the switches and buttons of a widget-table's rows write. A
    button writes only with a target and the key of its row in the same table."""
    columns = config.get("columns") if isinstance(config.get("columns"), list) else []
    keys = config.get("keyColumns") if isinstance(config.get("keyColumns"), list) else []
    targets = [(path + ["keyColumns", k, "targetColumn"], key.get("targetColumn")) for k, key in enumerate(keys) if isinstance(key, dict)]
    keyed = [t.get("tablename") for _, t in targets if isinstance(t, dict)]
    for k, col in enumerate(columns):
        if not isinstance(col, dict) or constant(col.get("type")) not in ("switch", "action"):
            continue
        target = col.get("targetColumn")
        targets.append((path + ["columns", k, "targetColumn"], target))
        if constant(col.get("type")) != "action":
            continue
        if not isinstance(target, dict) or not target.get("tablename"):
            board.error(path + ["columns", k], "an 'action' column needs a targetColumn, the column a click writes; without it its buttons are disabled")
        elif target["tablename"] not in keyed:
            board.error(path + ["columns", k, "targetColumn"], f"the table has no keyColumns entry in '{target['tablename']}', so the buttons "
                        "do not know which record to write and are disabled")
    check_write_targets(board, targets, "table")


def check_edit_columns(board: Board, config: dict, path: list) -> None:
    """A widget-table column of type 'edit' shows one button per row (a pen, or
    the icon styling.iconName names, such as a delete column's) that writes the
    row's value, the record key, into the URL parameter styling.parameterKey
    names, as a filter widget does. Recorded for check_filter_wiring."""
    columns = config.get("columns") if isinstance(config.get("columns"), list) else []
    for k, col in enumerate(columns):
        if not isinstance(col, dict) or constant(col.get("type")) != "edit":
            continue
        cpath = path + ["columns", k]
        styling = col.get("styling") if isinstance(col.get("styling"), dict) else {}
        raw = styling.get("parameterKey")
        if isinstance(raw, dict):
            continue  # bound: cannot be followed
        name = constant(raw)
        if not isinstance(name, str) or not name.strip():
            board.warn(
                cpath + ["styling", "parameterKey"] if isinstance(col.get("styling"), dict) else cpath,
                "an 'edit' column needs styling.parameterKey, the URL parameter its buttons set to the row's value; "
                "without it the buttons are disabled",
            )
            continue
        board.params_set.setdefault(name.strip(), []).append(cpath + ["styling", "parameterKey"])


def check_table_times(board: Board, config: dict, path: list) -> None:
    """Every time on a board is formatted (board-design.md, "Times and dates are
    always formatted"): a widget-table 'timestamp' column has a timestampFormat
    (empty shows ISO 8601 in UTC), and a column bound to a timestamp column of a
    known table is a 'timestamp' column, not text or a number."""
    columns = config.get("columns") if isinstance(config.get("columns"), list) else []
    for k, col in enumerate(columns):
        if not isinstance(col, dict):
            continue
        cpath = path + ["columns", k]
        kind = constant(col.get("type"))
        styling = col.get("styling") if isinstance(col.get("styling"), dict) else {}
        if kind == "timestamp":
            raw = styling.get("timestampFormat")
            if isinstance(raw, dict):
                continue  # bound: cannot be known
            fmt = constant(raw)
            if not isinstance(fmt, str) or not fmt.strip():
                board.warn(
                    cpath + ["styling"] if isinstance(col.get("styling"), dict) else cpath,
                    "a 'timestamp' column needs styling.timestampFormat (such as $str:yyyy-MM-dd HH:mm) and a styling.width "
                    "that fits it; without one it shows ISO 8601 in UTC (2026-11-15T13:32:05.000Z)",
                )
            continue
        if kind not in ("string", "number"):
            continue
        values = col.get("values")
        ref = values.get("tableRef") if isinstance(values, dict) else None
        if not isinstance(ref, dict) or not isinstance(ref.get("tablename"), str):
            continue
        fmt = ref.get("format")
        column = fmt.get("value") if isinstance(fmt, dict) else fmt
        known = board.columns_of(ref["tablename"], ref.get("provider_app"))
        if isinstance(column, str) and known and known.get(column) == "timestamp":
            board.warn(
                cpath + ["type"],
                f"'{column}' is a timestamp shown as {kind}: make it type: $str:timestamp with a styling.timestampFormat "
                "(such as $str:yyyy-MM-dd HH:mm), so it reads as a date and time in the viewer's time zone",
            )


def check_plain_value(board: Board, config: dict, path: list) -> None:
    """widget-value is left for a figure averaged over its latest readings
    (advanced.averageLatest above 1) and one readout per distinct value of a
    column (multiChart); every other figure is a widget-markdown card
    (board-design.md, "Figures are cards")."""
    series = config.get("dataseries")
    if not isinstance(series, list) or not series:
        return
    for entry in series:
        if not isinstance(entry, dict):
            return  # cannot be judged
        multi, advanced = entry.get("multiChart"), entry.get("advanced")
        average = advanced.get("averageLatest") if isinstance(advanced, dict) else None
        if isinstance(multi, dict) or isinstance(average, dict):
            return  # bound: cannot be known
        if constant(multi) is True:
            return
        n = constant(average)
        if isinstance(n, (int, float)) and not isinstance(n, bool) and n > 1:
            return
    board.warn(
        path,
        "a figure is a widget-markdown card laid out with its label, unit and context (valueType number, precision, "
        "tsp and maxLatency); widget-value is left for averaging the latest readings (advanced.averageLatest) and "
        "one readout per value of a column (multiChart with pivot), or where the user asked for a widget-value",
    )


def is_transparent(colour: Any) -> bool:
    """Whether a colour is written as one that shows nothing: transparent, or a hex colour with no opacity."""
    # As it is: Studio reads no $str: in custom_style, and '$str:transparent' draws a border.
    text = str(colour or "").strip().lower()
    return text == "transparent" or re.fullmatch(r"#(?:[0-9a-f]{3}0|[0-9a-f]{6}00)", text) is not None


def check_dialog_form_tile(board: Board, w: dict, config: dict, wpath: list) -> None:
    """A widget-form in a dialog (formButton true) shows only its button, or
    nothing when it opens on openParameter; its tile gets a transparent
    background and border (board-interaction.md, "A form in a dialog has no
    frame")."""
    if constant(config.get("formButton")) is not True:
        return
    style, spath = w.get("custom_style"), wpath + ["custom_style"]
    if style is None and isinstance(w.get("widget_config"), dict):
        style, spath = w["widget_config"].get("custom_style"), wpath + ["widget_config", "custom_style"]
    style = style if isinstance(style, dict) else {}
    framed = [key for key in ("tile_background_color", "tile_border_color") if not is_transparent(style.get(key))]
    if framed:
        board.warn(
            spath if style else wpath,
            f"a form in a dialog shows only its button on the board: set {' and '.join(framed)} to transparent in custom_style, "
            "so it stands without an empty frame (keep the frame only where the user asked for one)",
        )


def check_open_parameter(board: Board, config: dict, path: list) -> None:
    """A widget-form with openParameter opens its dialog while the URL carries
    that parameter (a widget-table 'edit' column sets it to a record's key) and
    shows no button on a board; its fields follow the record through useFilter
    bindings on the same parameter. A form that reads none of it is recorded
    apart, with whether it reads the page's route: check_filter_wiring reports it
    when a table's column or a link sets the record. One that a constant opens
    ('?new=1') makes a new record or finds its own by the route. Recorded for check_filter_wiring. Without
    formButton: $bool:true the setting does nothing; the widget's schema says so
    (openParameter's condition), so that is not reported here again."""
    raw = config.get("openParameter")
    if isinstance(raw, dict):
        return
    name = constant(raw)
    if not isinstance(name, str) or not name.strip():
        return
    name = name.strip()
    opath = path + ["openParameter"]
    if constant(config.get("formButton")) is not True:
        return
    board.params_opening.setdefault(name, []).append(opath)
    fields = config.get("formFields")
    if name not in filter_params_in(fields):
        board.opens_blind.append((name, opath, reads_route(fields)))


def check_markdown(board: Board, config: dict, path: list, version: str | None) -> None:
    """A widget-markdown body against what the version that renders it does with
    it: where its placeholders work, and Markdown's rules for HTML blocks (see
    markdown_markup). version None (offline, nothing pinned) means the latest."""
    body = config.get("markdown")
    if not isinstance(body, str):
        return  # unset, or bound to data
    data = config.get("data")
    if isinstance(data, list):
        data = [
            {key: constant(item.get(key)) for key in ("label", "value")} if isinstance(item, dict) else item
            for item in data
        ]
    for finding in markdown_markup.check(constant(body), data, version):
        (board.error if finding.level == "error" else board.warn)(path + list(finding.path), finding.message)


def check_single_record_table(board: Board, config: dict, path: list) -> None:
    """A widget-table whose every column yields at most one row shows one record,
    which reads like a spreadsheet cell under a header. One record belongs in a
    widget-markdown card (board-markdown.md, One record as a card)."""
    columns = config.get("columns")
    if not isinstance(columns, list):
        return
    reasons = []
    for column in columns:
        values = column.get("values") if isinstance(column, dict) else None
        if values is None:
            continue
        if isinstance(values, list):
            if len(values) > 1:
                return
            reasons.append("one row of constants")
            continue
        ref = values.get("tableRef") if isinstance(values, dict) else None
        reason = one_row_reason(board, ref) if isinstance(ref, dict) else None
        if reason is None:
            return
        reasons.append(reason)
    if reasons:
        board.warn(
            path + ["columns"],
            f"this table shows a single record ({reasons[0]}); show one record as a widget-markdown card "
            "with a data entry per field, not as a table of one row",
        )


def one_row_reason(board: Board, ref: dict) -> str | None:
    """Why a tableRef returns at most one row, or None when it can return more."""
    qp = ref.get("queryParams") if isinstance(ref.get("queryParams"), dict) else {}
    if qp.get("series"):
        return None  # aggregated: one row per bucket or category
    limit = constant(qp.get("limit"))
    if not isinstance(limit, bool) and isinstance(limit, (int, float)) and limit == 1:
        return "limit 1"
    table = ref.get("tablename")
    alarms = is_alarms(ref.get("provider_app"))
    if alarms:
        if table not in ALARMS_TABLES:
            return None
    elif ref.get("provider_app") or not isinstance(table, str) or table not in board.data.tables:
        return None  # another app's table or a transform: its entity key is unknown here
    filters = qp.get("filterAnd") if isinstance(qp.get("filterAnd"), list) else []
    if not any(isinstance(f, dict) and f.get("latest") for f in filters):
        return None
    keys = ALARMS_ENTITY_KEYS.get(table) if alarms else board.data.entity_keys.get(table)
    if not keys:
        return f"the latest filter on '{table}', which has no entity key, keeps its single newest row"
    pinned = {
        f.get("column") for f in filters
        if isinstance(f, dict) and f.get("operator") == "=" and not f.get("latest") and not f.get("useFilter")
    }  # a useFilter condition is dropped while its parameter is unset, so it pins nothing
    if all(k in pinned for k in keys):
        return f"the newest row of one {', '.join(keys)}"
    return None


# The columns a file field writes beside the key, with the dataTypes that can hold them.
FILE_COLUMNS = {
    "fileNameColumn": ({"string"}, "the file name"),
    "fileSizeColumn": (NUMERIC, "the size in bytes"),
    "fileTypeColumn": ({"string"}, "the content type"),
}
MIB = 1024 * 1024


def constant(value: Any) -> Any:
    """A literal setting's value, with its $str:/$num:/$bool: prefix decoded."""
    return decode(value)[1] if isinstance(value, str) else value


def type_covers(pattern: str, content_type: str) -> bool:
    """FleetFiles' match (internal/dataplane/ops.go): exact, */*, or a trailing /*."""
    if pattern in ("*/*", content_type):
        return True
    return pattern.endswith("/*") and len(pattern) > 2 and content_type.startswith(pattern[:-1]) and len(content_type) > len(pattern) - 1


def check_file_field(board: Board, f: dict, fpath: list) -> None:
    """A widget-form field of type 'file': it uploads into a FleetFiles namespace of
    the app that owns the target table, and writes the stored key into the target
    column. The namespace must exist, the accepted types must be ones the
    namespace takes, and the key and companion columns must hold what they get."""
    target = f.get("targetColumn")
    if isinstance(target, dict) and target.get("tablename"):
        columns = board.columns_of(target.get("tablename"), None)
        kind = (columns or {}).get(target.get("column"))
        if kind and kind != "string":
            board.error(fpath + ["targetColumn", "column"], f"a file field writes the file's key, a string, but column '{target.get('column')}' is {kind}")
        for key, (kinds, what) in FILE_COLUMNS.items():
            ref = f.get(key)
            if not isinstance(ref, dict) or not ref.get("tablename"):
                continue
            if ref.get("tablename") != target.get("tablename"):
                board.warn(fpath + [key, "tablename"], f"{key} writes to '{ref.get('tablename')}', not the target column's table '{target.get('tablename')}', so it lands in a separate row")
            ckind = (board.columns_of(ref.get("tablename"), None) or {}).get(ref.get("column"))
            if ckind and ckind not in kinds:
                board.error(fpath + [key, "column"], f"{key} gets {what}, which column '{ref.get('column')}' ({ckind}) cannot hold; use a {' or '.join(sorted(kinds))} column")

    found = field_namespace(board, f, fpath, "file")
    if found is None:
        return
    namespace, declared = found
    allowed = declared["contentTypes"]
    accepted = accepted_types(f)
    if not accepted and allowed != ["*/*"]:
        board.warn(fpath + ["fileNamespace"], f"no acceptedFileTypes, so the picker offers every file, but namespace '{namespace}' takes only {', '.join(allowed)}; list them in acceptedFileTypes")
    for t in accepted:
        if any(type_covers(p, t) for p in allowed):
            continue
        if t.endswith("/*") and any(p.startswith(t[:-1]) for p in allowed):
            board.warn(fpath + ["acceptedFileTypes"], f"'{t}' is broader than namespace '{namespace}' ({', '.join(allowed)}); the upload refuses the rest")
        else:
            board.error(fpath + ["acceptedFileTypes"], f"namespace '{namespace}' does not take '{t}' (it takes {', '.join(allowed)})")
    check_file_size(board, f, fpath, namespace, declared)


def field_namespace(board: Board, f: dict, fpath: list, kind: str) -> tuple[str, dict] | None:
    """The FleetFiles namespace a file or media field stores into, with what
    data-template.yml declares for it; None (after reporting it) when it is
    missing or unknown, or when it cannot be checked here."""
    namespace = constant(f.get("fileNamespace"))
    namespace = namespace.strip() if isinstance(namespace, str) else ""
    if not namespace:
        board.error(fpath + ["type"], f"a {kind} field needs a fileNamespace: a namespace from files.namespaces in data-template.yml ('default' when none are declared)")
        return None
    namespaces = board.data.namespaces
    target = f.get("targetColumn")
    if namespaces is None or (isinstance(target, dict) and target.get("provider_app")):
        return None  # no data template here, or another app's files
    declared = namespaces.get(namespace)
    if declared is None:
        names = ", ".join(sorted(namespaces))
        board.error(fpath + ["fileNamespace"], f"data-template.yml has no files namespace '{namespace}' (it has: {names})")
        return None
    return namespace, declared


def accepted_types(f: dict) -> list[str]:
    raw = constant(f.get("acceptedFileTypes"))
    return [t.strip().lower() for t in raw.split(",") if t.strip()] if isinstance(raw, str) else []


def check_file_size(board: Board, f: dict, fpath: list, namespace: str, declared: dict) -> None:
    size = constant(f.get("maxFileSizeMB"))
    if isinstance(size, (int, float)) and not isinstance(size, bool) and size * MIB > declared["maxObjectBytes"]:
        board.warn(fpath + ["maxFileSizeMB"], f"{size:g} MB is more than namespace '{namespace}' takes ({declared['maxObjectBytes'] / MIB:g} MB, its maxObjectBytes)")


# The columns a media field writes into each photo row beside the key, with the
# dataTypes that can hold them (None: whatever the mediaLinkField holds).
MEDIA_COLUMNS = {
    "mediaIdColumn": ({"string"}, "the photo's ID, a UUID"),
    "mediaLinkColumn": (None, "the value of the mediaLinkField"),
    **FILE_COLUMNS,
    "fileUrlColumn": ({"string"}, "the stored photo's URL"),
    "capturedAtColumn": ({"timestamp"}, "the time the photo was taken"),
    "latitudeColumn": ({"numeric"}, "the latitude in decimal degrees"),
    "longitudeColumn": ({"numeric"}, "the longitude in decimal degrees"),
    "altitudeColumn": ({"numeric"}, "the altitude in metres"),
    "positionSourceColumn": ({"string"}, "where the position came from, 'exif' or 'device'"),
}
# What a media field stores every photo it can decode as.
PHOTO_TYPE = "image/jpeg"


def check_media_field(board: Board, f: dict, fpath: list, fields: list) -> None:
    """A widget-form field of type 'media' (widget-form 2.3.0 and later): several
    photos per save, each resized to a JPEG, stored in a FleetFiles namespace and
    written as a row of its own into the table of the target column (the photo
    table), together with its companion columns and every other field of the
    form that targets that table. The namespace must take image/jpeg, the
    companion columns must be in the photo table and hold what they get, and
    the rows need an ID of their own and a link to their record."""
    target = f.get("targetColumn")
    photos = target.get("tablename") if isinstance(target, dict) else None
    columns = board.columns_of(photos, None) if isinstance(photos, str) else None
    if isinstance(target, dict) and photos:
        kind = (columns or {}).get(target.get("column"))
        if kind and kind != "string":
            board.error(fpath + ["targetColumn", "column"], f"a media field writes each photo's key, a string, but column '{target.get('column')}' is {kind}")
        for key, (kinds, what) in MEDIA_COLUMNS.items():
            ref = f.get(key)
            if not isinstance(ref, dict) or not ref.get("tablename"):
                continue
            if ref.get("tablename") != photos:
                board.warn(fpath + [key, "tablename"], f"{key} writes to '{ref.get('tablename')}', not the photo table '{photos}' (the target column's table), so it lands outside the photo rows")
            ckind = (board.columns_of(ref.get("tablename"), None) or {}).get(ref.get("column"))
            if kinds and ckind and ckind not in kinds:
                board.error(fpath + [key, "column"], f"{key} gets {what}, which column '{ref.get('column')}' ({ckind}) cannot hold; use a {' or '.join(sorted(kinds))} column")

    check_media_rows(board, f, fpath, fields, photos)

    found = field_namespace(board, f, fpath, "media")
    if found is None:
        return
    namespace, declared = found
    allowed = declared["contentTypes"]
    if not any(type_covers(p, PHOTO_TYPE) for p in allowed):
        board.error(fpath + ["fileNamespace"], f"namespace '{namespace}' does not take {PHOTO_TYPE} (it takes {', '.join(allowed)}), the type a media field stores its photos as; add {PHOTO_TYPE} to its contentTypes")
    for t in accepted_types(f):
        if not t.startswith("image/"):
            board.error(fpath + ["acceptedFileTypes"], f"a media field takes only images, not '{t}'; use a file field for other files")
        elif not t.endswith("/*") and not any(type_covers(p, t) for p in allowed):
            board.warn(fpath + ["acceptedFileTypes"], f"namespace '{namespace}' does not take '{t}' (it takes {', '.join(allowed)}): a photo the browser can decode is stored as {PHOTO_TYPE}, but one it cannot (HEIC outside Safari) is uploaded as it is and refused")
    check_file_size(board, f, fpath, namespace, declared)


def check_media_rows(board: Board, f: dict, fpath: list, fields: list, photos: str | None) -> None:
    """The photo rows' own ID and their link to the record."""
    id_ref = f.get("mediaIdColumn")
    if not isinstance(id_ref, dict) or not id_ref.get("column"):
        board.warn(fpath + ["mediaIdColumn"], "no mediaIdColumn, so a save repeated after a failure adds copies of the photo rows; give the photo table a string ID column, make it its entity key (maintainLatestFlagFor) and set it here")
    elif id_ref.get("tablename") == photos and photos in board.data.tables and not id_ref.get("provider_app"):
        keys = board.data.entity_keys.get(photos) or []
        if id_ref.get("column") not in keys:
            have = f"its maintainLatestFlagFor is [{', '.join(keys)}]" if keys else "it has no maintainLatestFlagFor"
            board.warn(fpath + ["mediaIdColumn", "column"], f"'{id_ref.get('column')}' is not the entity key of '{photos}' ({have}), so a save repeated after a failure adds copies of its photo rows instead of writing them again")

    link_field = constant(f.get("mediaLinkField"))
    link_field = link_field.strip() if isinstance(link_field, str) else ""
    link_ref = f.get("mediaLinkColumn")
    link_column = link_ref if isinstance(link_ref, dict) and link_ref.get("column") else None
    if link_field and not link_column:
        board.error(fpath + ["mediaLinkField"], "mediaLinkField needs mediaLinkColumn: the column of the photo table that gets its value")
    elif link_column and not link_field:
        board.error(fpath + ["mediaLinkColumn"], "mediaLinkColumn needs mediaLinkField: the Label of the form field whose value every photo row gets")
    if link_field:
        named = [g for g in fields if isinstance(g, dict) and g is not f and constant(g.get("label")) == link_field]
        source = next((g for g in named if constant(g.get("type")) != "section"), None)
        if source is None:
            what = "is a section, which has no value" if named else "is not the Label of another field of this form"
            board.error(fpath + ["mediaLinkField"], f"'{link_field}' {what}; name the field whose value ties the photos to their record (in a form that creates the record, its hidden Generate New ID field)")
        elif link_column:
            src = source.get("targetColumn") if isinstance(source.get("targetColumn"), dict) else {}
            skind = (board.columns_of(src.get("tablename"), None) or {}).get(src.get("column")) if src.get("tablename") else None
            lkind = (board.columns_of(link_column.get("tablename"), None) or {}).get(link_column.get("column")) if link_column.get("tablename") else None
            if skind and lkind and skind != lkind:
                board.warn(fpath + ["mediaLinkColumn", "column"], f"column '{link_column.get('column')}' is {lkind}, but it gets the value of '{link_field}', whose column '{src.get('column')}' is {skind}")

    shared = any(
        isinstance(g, dict) and g is not f and constant(g.get("type")) not in ("media", "section")
        and isinstance(g.get("targetColumn"), dict) and g["targetColumn"].get("tablename") == photos
        for g in fields
    )
    if photos and not link_field and not link_column and not shared:
        board.warn(fpath + ["mediaLinkField"], f"nothing ties the photo rows to a record: set mediaLinkField and mediaLinkColumn, or add a hidden field pre-filled with the record's key that targets '{photos}'")


def decoded(segment: str) -> str:
    """A segment of an address as it was typed, as JavaScript's decodeURIComponent
    reads it; one that cannot be decoded stays as it is."""
    if re.search(r"%(?![0-9A-Fa-f]{2})", segment):
        return segment
    try:
        return unquote(segment, errors="strict")
    except UnicodeDecodeError:
        return segment


def child_page(page: dict, segment: str) -> str | None:
    """The subRoutes key the board navigator takes for a segment of the address:
    the segment itself, else decoded (an address holds 'line%2D1' or 'line-1'),
    else '*'. None when there is no page."""
    subs = page.get("subRoutes") if isinstance(page.get("subRoutes"), dict) else {}
    return next((name for name in (segment, decoded(segment), "*") if isinstance(subs.get(name), dict)), None)


def plain_segments(route: str, base: tuple = ()) -> tuple | None:
    """The segments an address leads to from `base`, with '.' and '..' resolved as
    the browser does; None when it leaves the board."""
    out = list(base)
    for segment in route.split("/"):
        if segment == "..":
            if not out:
                return None
            out.pop()
        elif segment not in ("", "."):
            out.append(segment)
    return tuple(out)


def resolve(page: dict, segments: list[str]) -> bool:
    """Walk subRoutes the way the board navigator does (child_page).
    A '*' in the route itself is replaced by the current URL's segment, so it
    may stand for any child page."""
    if not segments:
        return True
    seg, rest = segments[0], segments[1:]
    if seg == "*":
        subs = page.get("subRoutes") if isinstance(page.get("subRoutes"), dict) else {}
        return any(isinstance(child, dict) and resolve(child, rest) for child in subs.values())
    name = child_page(page, seg)
    return name is not None and resolve(page["subRoutes"][name], rest)


def collect_routes(config: Any, path: list, out: list) -> None:
    if isinstance(config, dict) and not is_ref(config):
        for key, value in config.items():
            if key in ("route", "submitNavigationRoute", "deleteNavigationRoute") and isinstance(value, str):
                out.append((path + [key], value))
            elif key == "navItems" and isinstance(value, list):
                for k, item in enumerate(value):
                    collect_routes(item, path + [key, k], out)


def check_routes(board: Board, layout: dict | None, placements: dict) -> None:
    if not isinstance(layout, dict):
        return
    for i, w in enumerate(board.doc.data.get("widgets") or []):
        if not isinstance(w, dict) or w.get("package_name") not in (*NAV_WIDGETS, "widget-form"):
            continue
        is_form = w.get("package_name") == "widget-form"
        if is_form and not opens_after_save(w.get("chartconfig")):
            continue
        routes: list = []
        collect_routes(w.get("chartconfig"), ["widgets", i, "chartconfig"], routes)
        for rpath, raw in routes:
            kind, route = decode(raw)
            if kind not in (None, "str"):
                continue
            check_reserved_in_link(board, rpath, route)
            if OTHER_APP.match(route):
                if "*" in re.split(r"[?#]", route, maxsplit=1)[0].split("/"):
                    board.warn(rpath, "'*' takes the segment at its own position in this board's address, and the '/@<app>' in front "
                               "moves every segment by one, so the link may open the wrong record; use a {{placeholder}} with the key")
                continue
            if "{{" in route or route in ("", "/"):
                continue
            if missing_page(layout, route, placements.get(w.get("layout_id"), [])):
                if is_form:
                    board.error(rpath, f"route '{route}' matches no page; after a save the board opens its home page{reserved_hint(route)}")
                else:
                    board.warn(rpath, f"route '{route}' matches no page; clicking it lands on the board's home page{reserved_hint(route)}")


def opens_after_save(cfg: Any) -> bool:
    """Whether a form uses its submitNavigationRoute: one that saves on change
    stays on the page. Its Save on Change counts only without a Form Open Button
    and without a media field."""
    if not isinstance(cfg, dict):
        return False
    fields = cfg.get("formFields") if isinstance(cfg.get("formFields"), list) else []
    saves_on_change = (
        constant(cfg.get("autoSubmit")) is True
        and constant(cfg.get("formButton")) is not True
        and not any(isinstance(f, dict) and constant(f.get("type")) == "media" for f in fields)
    )
    return not saves_on_change


def missing_page(layout: dict, route: str, pages: list) -> bool:
    """Whether no page of the board fits a route, from none of the pages its
    widget is on. A segment with a value in it may be any page's. A reserved link
    needs no page."""
    if is_action(layout, route):
        return False
    route = re.split(r"[?#]", route, maxsplit=1)[0]
    route = "/".join("*" if VALUE in s or "{{" in s else s for s in route.split("/"))
    bases = [()] if route.startswith("/") else [tuple(p[:-1]) for p in pages or [[]]]
    targets = [plain_segments(route, base) for base in bases]
    return not any(target is not None and resolve(layout, list(target)) for target in targets)


def check_page_links(board: Board, layout: dict | None, placements: dict) -> None:
    """The links in table cells and text cards: whether this version of the
    widget opens a page with them, and whether the page exists. An address that
    comes from a column is checked against the pages the data template names for
    it, if it does."""
    if not isinstance(layout, dict):
        return
    for i, w in enumerate(board.doc.data.get("widgets") or []):
        if not isinstance(w, dict) or w.get("package_name") not in LINK_WIDGETS:
            continue
        package, pages = w["package_name"], placements.get(w.get("layout_id"), [])
        since = CONTENT_LINKS_SINCE.get(package)
        for link in nav_links(i, w):
            if link.kind == "column":
                found, complete = column_addresses(board.data, link)
                own = [a for a in found if opens_page(a)]
                if own and complete and len(own) == len(found) and all(missing_page(layout, a, pages) for a in own):
                    board.warn(link.path, f"{link.table}.{link.column} opens {' or '.join(map(shown, own))}, which this board does "
                               "not have; clicking it lands on the board's home page")
                continue
            if since is not None and link.kind == "route":
                check_reserved_in_link(board, link.path, link.route, f"line {link.line}: " if link.line else "")
            if since is None or link.kind != "route" or is_action(layout, link.route):
                continue  # Studio takes a reserved link from every version
            line = f"line {link.line}: " if link.line else ""
            route = shown(link.route)
            other_app = bool(OTHER_APP.match(link.route))
            if not other_app and not markdown_markup.at_least(board.versions.get(i), since):
                board.warn(link.path, f"{line}the link '{route}' opens no page of the board: {package} opens board pages from "
                           f"{'.'.join(map(str, since))} on, and before that the browser looks for the address at the root of the "
                           "site. Pin a newer version, or use a widget-navbutton")
            elif unfilled(link):
                board.error(link.path, f"{line}the link '{route}' is opened as it is written: {package} does not fill in '*'"
                            + (" or a {{placeholder}}. Bind the link to a column that holds the whole address"
                               if package == "widget-table" else ". Use a placeholder with the key instead"))
            elif not other_app and missing_page(layout, link.route, pages):
                board.error(link.path, f"{line}the link '{route}' matches no page; clicking it lands on the board's home page{reserved_hint(link.route)}")


def reserved_hint(route: str) -> str:
    """What to write instead of a route that is nearly a reserved link."""
    nearly = NEARLY_RESERVED.fullmatch(route.strip())
    return f". {RESERVED_ROUTES['/' + nearly[1].lower()]}" if nearly else ""


# --------------------------------------------------------------------------
# Navigation: highlighting and reachability
# --------------------------------------------------------------------------

MENU_WIDGETS = {"widget-navbar", "widget-sidenav"}

#: A URL segment that holds a value (an id from a data row, or copied from the
#: current URL by a '*'), not a fixed page name: it can only open a '*' page.
VALUE = "\x00"

HOME_ITEM = (
    "this item links to the home page, so it is highlighted on every page: before version "
    "1.0.26 a menu item is highlighted whenever the current route starts with its route, and "
    "every route starts with '/'. Pin 1.0.26 or later, which highlights it on the home page "
    "only, or link home from the menu's title (route: $str:/) instead"
)

#: From this version on, widget-sidenav and widget-navbar compare routes segment
#: by segment and highlight only the most specific matching items: an item for
#: '/' only on the home page, and of '/reports' and '/reports/daily' only the
#: second on /reports/daily.
SEGMENT_HIGHLIGHTING = (1, 0, 26)


def highlights_by_segment(w: dict) -> bool:
    """Whether this menu widget's version highlights by segment and specificity."""
    return markdown_markup.at_least(w.get("version"), SEGMENT_HIGHLIGHTING)


SQL_TOKEN = re.compile(r"'(?:[^']|'')*'|\"(?:[^\"]|\"\")*\"|\|\||::|[(),]|[A-Za-z_][A-Za-z0-9_$.]*|\S")


@dataclass
class NavLink:
    """One way a widget moves the board to another page."""

    path: list  # where the route is written in the board file
    # "route": a route string; "data": a data-driven menu's column; "column": any
    # other address that comes from a column; "up": navbutton to the parent
    kind: str
    route: str = ""
    variables: dict = field(default_factory=dict)  # {{label}} -> value, None when it is bound to data
    table: Any = None
    column: Any = None
    provider: Any = None
    widget: int = -1
    suffix: str = ""  # what a text card writes behind the column's address
    line: int = 0  # in a text card's markdown


#: A web address, which opens outside the board.
WEB_ADDRESS = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|//)", re.I)
#: A page of another app's board: /@<app name>/<path>. This app's templates do
#: not say which pages that board has.
OTHER_APP = re.compile(r"^/@[^/?#]")


def opens_page(address: str) -> bool:
    """Whether a link opens a page of this board. An anchor and a query alone
    stay on the page."""
    return bool(address) and not address.startswith(("#", "?")) and not WEB_ADDRESS.match(address) and not OTHER_APP.match(address)


def leads_to(route: str, reserved: str) -> bool:
    """Whether a link is this reserved one, unless the board has_own_page. Parameters
    do not matter: a form adds the ones it takes out of the address."""
    return route.partition("?")[0] == reserved


def has_own_page(layout: Any, reserved: str) -> bool:
    """Whether the board has a page of its own at its root with the name of a
    reserved link, which the link then opens."""
    subs = layout.get("subRoutes") if isinstance(layout, dict) else None
    return isinstance(subs, dict) and isinstance(subs.get(reserved[1:]), dict)


def is_action(layout: Any, route: str) -> bool:
    """Whether a link is a reserved one that does something and opens no page."""
    return any(leads_to(route, reserved) and not has_own_page(layout, reserved) for reserved in RESERVED_ROUTES)


def shown(route: str) -> str:
    return route.replace(VALUE, "{…}")


def cell_links(cfg: dict, base: list, i: int) -> list[NavLink]:
    """The links of a table's button and image columns. The other column types
    ignore theirs."""
    links: list[NavLink] = []
    for k, column in enumerate(cfg.get("columns") if isinstance(cfg.get("columns"), list) else []):
        if not isinstance(column, dict) or constant(column.get("type")) not in ("button", "image"):
            continue
        values, vpath = column.get("values"), base + ["columns", k, "values"]
        if isinstance(values, list):  # written out in the board
            cells = [(vpath + [n, "link"], cell.get("link"), None) for n, cell in enumerate(values) if isinstance(cell, dict)]
        else:
            ref = values.get("tableRef") if isinstance(values, dict) else None
            fmt = ref.get("format") if isinstance(ref, dict) else None
            cells = [(vpath + ["tableRef", "format", "link"], fmt.get("link"), ref)] if isinstance(fmt, dict) else []
        for path, raw, ref in cells:
            if not isinstance(raw, str) or not raw.strip():
                continue
            kind, value = decode(raw)
            if kind is None and ref:
                links.append(NavLink(path, "column", table=ref.get("tablename"), column=raw, provider=ref.get("provider_app"), widget=i))
            elif opens_page(str(value).strip()) or OTHER_APP.match(str(value).strip()):
                links.append(NavLink(path, "route", route=str(value).strip(), widget=i))
    return links


def card_links(cfg: dict, base: list, i: int) -> list[NavLink]:
    """The links of a text card, with its placeholders filled in as far as the
    board says what they hold."""
    body = constant(cfg.get("markdown"))
    if not isinstance(body, str):
        return []  # unset, or bound to data
    entries = {
        constant(e["label"]): e.get("value")
        for e in (cfg.get("data") if isinstance(cfg.get("data"), list) else [])
        if isinstance(e, dict) and isinstance(e.get("label"), str)
    }

    def fill(m: re.Match) -> str:
        value = entries.get(m.group(1).strip())
        return str(constant(value)) if isinstance(value, str) else VALUE

    links: list[NavLink] = []
    path = base + ["markdown"]
    for link in markdown_markup.links(body):
        address = markdown_markup.PLACEHOLDER.sub(fill, link.address)
        first = markdown_markup.PLACEHOLDER.match(link.address)
        if first and address.startswith(VALUE):
            value = entries.get(first.group(1).strip())
            ref = value.get("valueRef") if isinstance(value, dict) else None
            ref = ref if isinstance(ref, dict) else {}
            links.append(NavLink(path, "column", table=ref.get("tablename"), column=ref.get("column"), provider=ref.get("provider_app"),
                                 widget=i, suffix=address[len(VALUE):], line=link.line))
        elif opens_page(address) or OTHER_APP.match(address):
            links.append(NavLink(path, "route", route=address, widget=i, line=link.line))
    return links


def nav_links(i: int, w: dict) -> list[NavLink]:
    """The links of one widget, as the widget resolves them on a click."""
    cfg = w.get("chartconfig")
    if not isinstance(cfg, dict):
        return []
    base = ["widgets", i, "chartconfig"]
    package = w.get("package_name")
    links: list[NavLink] = []
    if package in MENU_WIDGETS:
        title = cfg.get("title")
        if isinstance(title, dict) or (isinstance(title, str) and decode(title)[1] not in ("", None)):
            # The title navigates on a click; without a route it opens the home page.
            link = route_link(base + ["route"], cfg.get("route"), cfg.get("variables"), i)
            if link:
                links.append(link)
        items = cfg.get("navItems")
        if isinstance(items, list):
            for k, item in enumerate(items):
                if isinstance(item, dict):
                    link = route_link(base + ["navItems", k, "route"], item.get("route"), item.get("variables"), i)
                    if link:
                        links.append(link)
        elif isinstance(items, dict) and isinstance(items.get("tableRef"), dict):
            ref = items["tableRef"]
            fmt = ref.get("format") if isinstance(ref.get("format"), dict) else {}
            raw = fmt.get("route")
            rpath = base + ["navItems", "tableRef", "format", "route"]
            if isinstance(raw, str) and raw:
                kind, value = decode(raw)
                if kind == "str":
                    links.append(NavLink(rpath, "route", route=str(value), widget=i))
                elif kind is None:
                    links.append(NavLink(rpath, "data", table=ref.get("tablename"), column=raw, provider=ref.get("provider_app"), widget=i))
    elif package == "widget-navbutton":
        raw = cfg.get("route")
        if isinstance(raw, str) and decode(raw)[1] == "":
            links.append(NavLink(base + ["route"], "up", widget=i))  # an empty route opens the parent page
        else:
            link = route_link(base + ["route"], raw, cfg.get("variables"), i)
            if link:
                links.append(link)
    elif package == "widget-table":
        links = cell_links(cfg, base, i)
    elif package == "widget-markdown":
        links = card_links(cfg, base, i)
    elif package == "widget-form":
        raw = cfg.get("submitNavigationRoute")
        if opens_after_save(cfg) and raw is not None and constant(raw) != "":  # empty: the form stays on the page
            link = route_link(base + ["submitNavigationRoute"], raw, cfg.get("variables"), i)
            if link:
                links.append(link)
    return links


def route_link(path: list, raw: Any, variables: Any, i: int) -> NavLink | None:
    """A link whose route is a string, or bound to a column."""
    if isinstance(raw, dict):
        ref = raw.get("valueRef")
        if not isinstance(ref, dict):
            return None
        return NavLink(path, "column", table=ref.get("tablename"), column=ref.get("column"), provider=ref.get("provider_app"), widget=i)
    route = decode(raw)[1] if isinstance(raw, str) else ""
    resolved: dict = {}
    for var in variables if isinstance(variables, list) else []:
        if not isinstance(var, dict) or not isinstance(var.get("label"), str):
            continue
        value = var.get("value")
        resolved[decode(var["label"])[1]] = str(decode(value)[1]) if isinstance(value, str) else None
    return NavLink(path, "route", route=str(route), variables=resolved, widget=i)


def column_addresses(data: Any, link: NavLink) -> tuple[list[str], bool]:
    """The addresses a column holds, as far as the data template says: named in
    an `# opens:` comment on the column, or built by the transform's SQL. The
    flag says whether these are all. A value in an address is VALUE."""
    if link.provider or not isinstance(link.table, str) or not isinstance(link.column, str):
        return [], False
    if link.kind == "column" and no_address(data, link.table, link.column):
        # A cell or a button gets no link from it; a card writes the value out.
        return [VALUE + link.suffix] if link.line else [], True
    named = getattr(data, "opens", {}).get((link.table, link.column))
    if named:
        found = [re.sub(r"[^/]*[{*][^/]*", VALUE, re.split(r"[?#]", a, maxsplit=1)[0]) for a in named]
        complete = True
    else:
        found, complete = addresses_from_sql(getattr(data, "transform_sql", {}).get(link.table) or "", link.column)
    return [a + link.suffix for a in found], complete


def no_address(data: Any, table: Any, column: Any) -> bool:
    """Whether a column can never hold an address: only a text can."""
    kind = getattr(data, "tables", {}).get(table, {}).get(column) if isinstance(table, str) and isinstance(column, str) else None
    return column == "device_key" or kind not in (None, "string")


def is_key(data: Any, table: Any, column: Any) -> bool:
    """Whether a column holds an id, not an address, going by its name and type."""
    keys = getattr(data, "entity_keys", {}).values()
    return no_address(data, table, column) or (
        isinstance(column, str) and (column.lower().endswith("_id") or column == "id" or any(column in k for k in keys))
    )


def unfilled(link: NavLink) -> bool:
    """Whether a cell's or card's route has a part only menus and buttons fill in."""
    path = re.split(r"[?#]", link.route, maxsplit=1)[0]
    return "*" in path or any(name not in link.variables for name in re.findall(r"\{\{([^}]*)\}\}", link.route))


def ways(board: Board, i: int, w: dict) -> list[NavLink]:
    """The links of a widget to follow from the pages it is on. A link of kind
    "column" that is left is one whose address the validator does not know."""
    since = CONTENT_LINKS_SINCE.get(w.get("package_name"))
    if since and not markdown_markup.at_least(board.versions.get(i), since):
        return []
    out: list[NavLink] = []
    for link in nav_links(i, w):
        if link.kind == "route" and since and unfilled(link):
            continue  # never filled in: check_page_links reports it
        if link.kind == "data":
            named = not link.provider and (link.table, link.column) in getattr(board.data, "opens", {})
            if not named and (link.provider or is_key(board.data, link.table, link.column) or data_route(board.data, link)):
                out.append(link)
                continue
        elif link.kind != "column":
            out.append(link)
            continue
        found, complete = column_addresses(board.data, link)
        out += [replace(link, kind="route", route=address) for address in found if opens_page(address)]
        if not complete:
            out.append(replace(link, kind="column"))
    return out


def follow(link: NavLink, url: tuple, trailing: bool, data: Any) -> tuple[tuple, bool] | None:
    """Where a click on `link` leads from a page whose URL is `url` (its segments,
    and whether it ends with '/'): (segments, trailing slash), or None.

    Mirrors the widgets' resolveRoute (variables, then '*' copied from the
    current URL, after which the route has lost its trailing slash) and the board
    navigator (an empty route opens home; a relative route replaces the last
    segment of the current URL)."""
    if link.kind == "column" or OTHER_APP.match(link.route):
        return None
    if link.kind == "up":
        return url[:-1], True
    if link.kind == "data":
        absolute = data_route(data, link)
        if absolute is not None:
            return absolute
        base = url if trailing else url[:-1]
        return base + (VALUE,), False
    route = link.route
    for label, value in link.variables.items():
        route = route.replace("{{%s}}" % label, VALUE if value is None else value)
    route = re.sub(r"\{\{[^}]*\}\}", VALUE, route)
    route = re.split(r"[?#]", route, maxsplit=1)[0]
    if not route:
        return (), True
    if "*" in route:
        segs = [s for s in route.split("/") if s]
        segs = [(url[k] if k < len(url) else "") if s == "*" else s for k, s in enumerate(segs)]
        route = ("/" if route.startswith("/") else "") + "/".join(s for s in segs if s)
    absolute = route.startswith("/")
    target = plain_segments(route, () if absolute else url if trailing else url[:-1])
    if target is None:
        return None
    return target, route.rsplit("/", 1)[-1] in ("", ".", "..") or (absolute and not target)


def data_route(data: Any, link: NavLink) -> tuple[tuple, bool] | None:
    """The absolute route a transform computes for a data-driven menu, if its SQL
    builds one from string literals: `'/line/' || line_id || '/andon/' || id`."""
    sql = getattr(data, "transform_sql", {}).get(link.table) if not link.provider else None
    if not sql or not isinstance(link.column, str):
        return None
    return route_from_sql(sql, link.column)


def data_route_known(data: Any, link: NavLink) -> bool:
    """Whether the validator can tell where a data-driven menu's items lead: an
    absolute route a transform computes, or else (assumed) a relative id from one
    of the app's own tables or transforms. Another app's table is not known."""
    return not link.provider


def route_from_sql(sql: str, column: str) -> tuple[tuple, bool] | None:
    tokens = SQL_TOKEN.findall(sql)
    for k, tok in enumerate(tokens):
        if tok.upper() == "AS" and k + 1 < len(tokens) and tokens[k + 1].strip('"').lower() == column.lower():
            pattern = route_pattern(select_item(tokens, k))
            if pattern is not None:
                return pattern
    return None


def addresses_from_sql(sql: str, column: str) -> tuple[list[str], bool]:
    """Every address a transform builds for a column, and whether these are all.
    NULL is no address. A plain column is followed to the subquery or CTE that
    builds it; one that comes from a table, and any expression that is not put
    together from string literals, may hold any address."""
    tokens = SQL_TOKEN.findall(sql)
    places = select_places(tokens)

    def built(name: str, outside: frozenset) -> tuple[list[str], bool]:
        found: list[str] = []
        complete = True
        named: dict[int, set[int]] = {}  # query -> its SELECTs that name the column
        for k, tok in enumerate(tokens):
            query, select = places[k]
            if tok.upper() != "AS" or query in outside or k + 1 >= len(tokens) or tokens[k + 1].strip('"').lower() != name:
                continue
            named.setdefault(query, set()).add(select)
            expr = select_item(tokens, k)
            address = concatenated(expr)
            if address.startswith("/") or WEB_ADDRESS.match(address):
                found.append(address)
            elif expr and expr[0].upper() == "NULL" and all(t == "::" or re.match(r"[A-Za-z_]", t) for t in expr[1:]):
                continue
            elif len(expr) == 1 and re.match(r'[A-Za-z_"]', expr[0]):
                inner, all_known = built(expr[0].split(".")[-1].strip('"').lower(), outside | {query})
                found += inner
                complete = complete and all_known
            else:
                complete = False
        # In a UNION, a SELECT may name the column by its position only.
        selects: dict[int, set[int]] = {}
        for k, tok in enumerate(tokens):
            if tok.upper() == "SELECT":
                selects.setdefault(places[k][0], set()).add(places[k][1])
        complete = complete and all(selects.get(query, set()) <= those for query, those in named.items())
        return found, complete and bool(found)

    found, complete = built(column.lower(), frozenset())
    return list(dict.fromkeys(found)), complete


def select_places(tokens: list[str]) -> list[tuple[int, int]]:
    """For each token the query it stands in (one per pair of brackets) and which
    of that query's SELECTs, as UNION, INTERSECT and EXCEPT separate them."""
    places, stack, queries = [], [[0, 0]], 1
    for tok in tokens:
        if tok == ")" and len(stack) > 1:
            stack.pop()
        elif tok.upper() in ("UNION", "INTERSECT", "EXCEPT"):
            stack[-1][1] += 1
        places.append((stack[-1][0], stack[-1][1]))
        if tok == "(":
            stack.append([queries, 0])
            queries += 1
    return places


def select_item(tokens: list[str], as_index: int) -> list[str]:
    """The tokens of the select-list expression that ends at an `AS` token."""
    depth, k = 0, as_index - 1
    while k >= 0:
        tok = tokens[k]
        if tok == ")":
            depth += 1
        elif tok == "(":
            if depth == 0:
                break
            depth -= 1
        elif depth == 0 and (tok == "," or tok.upper() in ("SELECT", "DISTINCT")):
            break
        k -= 1
    return tokens[k + 1 : as_index]


def split_top(tokens: list[str], separator: str) -> list[list[str]]:
    parts, current, depth = [], [], 0
    for tok in tokens:
        if tok == "(":
            depth += 1
        elif tok == ")":
            depth -= 1
        if depth == 0 and tok == separator:
            parts.append(current)
            current = []
        else:
            current.append(tok)
    parts.append(current)
    return parts


def concatenated(expr: list[str]) -> str:
    """The text an SQL expression puts together, VALUE for what is no literal."""
    if len(expr) >= 3 and expr[0].lower() == "concat" and expr[1] == "(" and expr[-1] == ")":
        parts = split_top(expr[2:-1], ",")
    else:
        parts = split_top(expr, "||")
    text = ""
    for part in parts:
        literal = part and part[0].startswith("'") and all(t == "::" or re.match(r"[A-Za-z_]", t) for t in part[1:])
        text += part[0][1:-1].replace("''", "'") if literal else VALUE
    return text


def route_pattern(expr: list[str]) -> tuple[tuple, bool] | None:
    text = re.split(r"[?#]", concatenated(expr), maxsplit=1)[0]
    if not text.startswith("/"):
        return None
    return tuple(VALUE if VALUE in s else s for s in text.split("/") if s), text.endswith("/")


def page_of(layout: dict, segments: tuple) -> tuple | None:
    """The page the board navigator shows for a URL (child_page)."""
    node, pattern = layout, ()
    for seg in segments:
        name = child_page(node, seg)
        if name is None:
            return None
        node, pattern = node["subRoutes"][name], pattern + (name,)
    return pattern


def page_label(pattern: tuple) -> str:
    return "/" + "/".join(pattern)


def shown_under(route: str, pages: list[tuple] | None) -> bool:
    """Whether the menu sits on a page whose URLs can start with `route`. Two items
    whose routes start one another light up together only on such a page: a tab bar
    placed only where a section opens may hold that page and the pages below it.
    Unknown placements count as yes."""
    if pages is None:
        return True
    segments = [s for s in route.split("/") if s]
    return any(
        len(page) >= len(segments) and all(a == b or "*" in (a, b) for a, b in zip(page, segments))
        for page in pages
    )


def check_menu_highlighting(board: Board, i: int, w: dict, pages: list[tuple] | None = None) -> None:
    """Before version 1.0.26, items are highlighted while the current route
    starts with theirs, so an item for '/' is always on, and an item whose route
    starts another item's is on together with it - on the pages of the menu
    where both can match. From 1.0.26 on only the most specific matching items
    are on, which leaves only items with the same route on together."""
    cfg = w.get("chartconfig")
    if not isinstance(cfg, dict):
        return
    base = ["widgets", i, "chartconfig"]
    items = cfg.get("navItems")
    by_segment = highlights_by_segment(w)
    if by_segment and isinstance(items, list):
        seen: dict[str, str] = {}
        for k, item in enumerate(items):
            if not isinstance(item, dict) or not isinstance(item.get("route"), str) or item.get("variables"):
                continue
            path, _, query = str(decode(item["route"])[1]).strip().partition("?")
            route = ("/" if path.startswith("/") else "") + "/".join(s for s in path.split("/") if s)
            route += f"?{query}" if query else ""
            label = item.get("label")
            name = str(decode(label)[1]) if isinstance(label, str) else f"item {k}"
            if route in seen:
                board.warn(base + ["navItems", k, "route"], f"item '{name}' has the same route as '{seen[route]}' ({route}), so both are always highlighted together")
            else:
                seen[route] = name
        return
    if by_segment:
        return
    if isinstance(items, dict) and isinstance(items.get("tableRef"), dict):
        fmt = items["tableRef"].get("format")
        raw = fmt.get("route") if isinstance(fmt, dict) else None
        if isinstance(raw, str) and decode(raw)[0] == "str" and str(decode(raw)[1]).strip("/ ") == "":
            board.error(base + ["navItems", "tableRef", "format", "route"], HOME_ITEM)
        return
    if not isinstance(items, list):
        return
    absolute = []
    for k, item in enumerate(items):
        if not isinstance(item, dict) or isinstance(item.get("route"), dict):
            continue
        raw = item.get("route")
        route = str(decode(raw)[1]) if isinstance(raw, str) else ""
        route = re.split(r"[?#]", route, maxsplit=1)[0].strip()
        ipath = base + ["navItems", k] + (["route"] if "route" in item else [])
        if route.strip("/") == "":
            board.error(ipath, HOME_ITEM)
        elif route.startswith("/") and "{{" not in route:
            label = item.get("label")
            name = str(decode(label)[1]) if isinstance(label, str) else f"item {k}"
            absolute.append((k, "/" + "/".join(s for s in route.split("/") if s), name, ipath))
    for k, route, name, ipath in absolute:
        deeper = [other for j, r, other, _ in absolute
                  if j != k and r.startswith(route) and r != route and shown_under(r, pages)]
        same = [other for j, r, other, _ in absolute if j < k and r == route]
        if deeper:
            board.warn(
                ipath,
                f"item '{name}' ({route}) is highlighted together with "
                + ", ".join(f"'{d}'" for d in deeper)
                + " on their pages, because before version 1.0.26 an item is highlighted whenever "
                "the current route starts with its route (compared by characters). Pin 1.0.26 or "
                "later, which highlights only the most specific item, or keep a route that starts "
                "another item's route out of the same menu",
            )
        if same:
            board.warn(ipath, f"item '{name}' has the same route as '{same[0]}' ({route}), so both are always highlighted together")


def check_navigation(board: Board, layout: dict | None, placements: dict) -> None:
    """Every page users see must be reachable from the home page by clicking, and
    lead back. A transient page, which only holds the pages below it, need not be.

    Walks the board the way a user does: start on '/', follow every link of every
    widget on the current page (menus, buttons, table cells, text cards, and
    forms after a save), as the widget and the board navigator resolve it. A URL is tracked with its trailing slash, because a relative link
    resolves against it."""
    widgets = board.doc.data.get("widgets") or []
    links_of: dict[int, list[NavLink]] = {}
    for i, w in enumerate(widgets):
        if isinstance(w, dict) and w.get("package_name") in LINK_WIDGETS:
            links_of[i] = [link for link in ways(board, i, w) if not is_action(layout, link.route)]
            if w.get("package_name") in MENU_WIDGETS:
                pages_of = [tuple(route) for route in placements.get(w.get("layout_id"), [])]
                check_menu_highlighting(board, i, w, pages_of)
    if not isinstance(layout, dict):
        return
    pages: dict[tuple, list] = {}
    transient: set[tuple] = set()
    for route, page, path in iter_pages(layout, [], ["layout"]):
        pages[tuple(route)] = path
        if is_transient(route, page):
            transient.add(tuple(route))
    holders = {pattern[:-1] for pattern in pages if pattern}
    on_page: dict[tuple, list[NavLink]] = {}
    for i, links in links_of.items():
        for route in placements.get(widgets[i].get("layout_id"), []):
            on_page.setdefault(tuple(route), []).extend(links)
            for link in links:
                check_star_depth(board, link, tuple(route))
    if len(pages) < 2:
        return

    start = ((), True)
    seen, edges, queue = {start}, {}, [start]
    while queue:
        state = queue.pop()
        url, trailing = state
        out = edges.setdefault(state, set())
        for link in on_page.get(page_of(layout, url), ()):
            target = follow(link, url, trailing, board.data)
            if target is None or page_of(layout, target[0]) is None:
                continue
            out.add(target)
            if target not in seen:
                seen.add(target)
                queue.append(target)

    reached: dict[tuple, list] = {}
    for state in seen:
        reached.setdefault(page_of(layout, state[0]), []).append(state)
    back, incoming = {s for s in seen if not s[0]}, {}
    for state, targets in edges.items():
        for target in targets:
            incoming.setdefault(target, set()).add(state)
    stack = list(back)
    while stack:
        for state in incoming.get(stack.pop(), ()):
            if state not in back:
                back.add(state)
                stack.append(state)

    unknown = sorted({
        str(widgets[link.widget].get("layout_id"))
        for page in reached
        for link in on_page.get(page, ())
        if link.kind == "data" and not data_route_known(board.data, link)
    })
    unnamed = sorted({
        f"{link.provider + '.' if link.provider else ''}{link.table}.{link.column}" if link.table and link.column
        else f"the card '{widgets[link.widget].get('layout_id')}'"
        for page in reached
        for link in on_page.get(page, ())
        if link.kind == "column"
    })
    not_followed = " (unless a link leads there whose address the validator does not know; see the first warning about this board)"
    doubtful = False
    for pattern, path in pages.items():
        label = page_label(pattern)
        if pattern not in reached:
            if pattern in transient:
                continue  # users open the pages below it, which are checked on their own
            message = f"page {label} cannot be reached by clicking from the home page: " + unreachable_hint(
                board, pattern, reached, on_page, widgets
            )
            if pattern in holders:
                message += (
                    ". If it only holds the pages below it, leave its gridLayout empty (gridLayout: []): "
                    "such a page need not be reachable"
                )
            if unknown:
                message += f" (the validator could not follow the data-driven menu {', '.join(repr(u) for u in unknown)}; check by hand)"
            if unnamed:
                message += not_followed
                doubtful = True
            if unknown or unnamed:
                board.warn(path, message)
            else:
                board.error(path, message)
            continue
        if pattern in transient:
            board.warn(
                path + ["gridLayout"],
                f"page {label} has no widgets, but users reach it by clicking and see an empty page. "
                "Give it content, or link only the pages below it",
            )
        if any(state not in back for state in reached[pattern]):
            message = (
                f"page {label} has no way back to the home page: put the board's menu on it, whose "
                "title links home (route: $str:/), or a widget-navbutton to /"
            )
            if any(link.kind == "column" for link in on_page.get(pattern, ())):
                board.warn(path, message + not_followed)
                doubtful = True
            else:
                board.error(path, message)
    if doubtful:
        # At the top of the file, so that it is printed before the warnings it explains.
        board.warn(
            [],
            f"the validator does not know which pages these links open: {', '.join(unnamed)}. Name them behind "
            "each column's id in data-template.yml, such as '# opens: /machines/{machine_id}' (board-navigation.md, "
            "\"Links whose address comes from a column\")",
        )


def offers_close(w: dict) -> bool:
    """Whether a widget shows a way to close the board for as long as it is on
    screen, as Studio decides whether to keep its own button away: a menu entry, a
    navigation button or a link in a text card, for exactly CLOSE_ROUTE. Not the
    title of a menu, entries and links from a table, which are there only while it
    has rows, or the page after a save, only for people who save. An entry with
    visibleWhen counts: where it is hidden, Studio shows its own button."""
    cfg, package = w.get("chartconfig"), w.get("package_name")
    if not isinstance(cfg, dict):
        return False
    if package in MENU_WIDGETS:
        items = cfg.get("navItems")
        return isinstance(items, list) and any(isinstance(item, dict) and constant(item.get("route")) == CLOSE_ROUTE for item in items)
    if package == "widget-navbutton":
        return constant(cfg.get("route")) == CLOSE_ROUTE
    body = constant(cfg.get("markdown")) if package == "widget-markdown" else None
    return isinstance(body, str) and bool(CLOSE_IN_CARD.search(NOT_MARKUP.sub("", body)))


def check_closing(board: Board, layout: dict | None) -> None:
    """Every page with widgets has one that offers_close, in a tile that is not
    hidden while it has no data. In a board with a page of its own named `close`
    the link opens that page, so nothing closes the board."""
    if not isinstance(layout, dict):
        return
    widgets = [w for w in board.doc.data.get("widgets") or [] if isinstance(w, dict)]
    if has_own_page(layout, CLOSE_ROUTE):
        links = [link.path for i, w in enumerate(board.doc.data.get("widgets") or []) if isinstance(w, dict)
                 for link in nav_links(i, w) if link.kind == "route" and leads_to(link.route, CLOSE_ROUTE)]
        board.warn(
            links[0] if links else ["layout", "subRoutes", CLOSE_ROUTE[1:]],
            f"the board has a page {CLOSE_ROUTE} of its own, so a link to {CLOSE_ROUTE} opens that page and does not close the "
            "board: give the page another name, and every page a link that closes the board",
        )
        return
    closers = {w["layout_id"] for w in widgets if isinstance(w.get("layout_id"), str) and offers_close(w)}
    open_pages = [
        (page_label(tuple(route)), path) for route, page, path in iter_pages(layout, [], ["layout"])
        if isinstance(page.get("gridLayout"), list) and page["gridLayout"] and not any(
            isinstance(pos, dict) and isinstance(pos.get("id"), str) and pos["id"] in closers and not pos.get("hideWhenEmpty")
            for pos in page["gridLayout"]
        )
    ]
    if open_pages:
        labels = [label for label, _ in open_pages]
        more = f" and {len(labels) - 6} more" if len(labels) > 6 else ""
        board.warn(
            open_pages[0][1],
            f"no widget on {'page' if len(labels) == 1 else 'pages'} {', '.join(labels[:6])}{more} closes the board: give the main menu a last "
            f"entry with exactly route: $str:{CLOSE_ROUTE}, iconName: $str:close and a label such as $str:Close. Where a page has no menu, or only "
            "one filled from a table, a widget-navbutton with that route does it. A tile with hideWhenEmpty does not count "
            "(board-navigation.md, \"Every page closes the board\")",
        )


def bound_tables(boards: list) -> set[str]:
    """The app's own tables that its boards use, in a binding or as the target of
    a form. The platform goes by the same list, of both boards together, when it
    decides which private tables a board may read and write."""
    found: set[str] = set()

    def walk(value: Any) -> None:
        if isinstance(value, dict):
            provider = value.get("provider_app")
            if isinstance(value.get("tablename"), str) and not (isinstance(provider, str) and provider):
                found.add(value["tablename"])
        for child in value.values() if isinstance(value, dict) else value if isinstance(value, list) else ():
            walk(child)

    for doc in boards:
        walk(doc.data)
    return found


def check_inviting(board: Board, layout: dict | None) -> None:
    """The links that invite a person: no page of that name takes their place,
    and the table a link names can take the row about the person."""
    links = [link for i, w in enumerate(board.doc.data.get("widgets") or []) if isinstance(w, dict)
             for link in nav_links(i, w) if link.kind == "route" and leads_to(link.route, INVITE_ROUTE)]
    tables: dict[str, NavLink] = {}  # table -> the first link that names it
    for link in links:
        for name in parse_qs(link.route.partition("?")[2]).get("table", [])[:1]:
            tables.setdefault(name, link)
    if has_own_page(layout, INVITE_ROUTE):
        # With a table the link is certainly meant to invite; without one it may be meant for the page.
        first = next(iter([*tables.values(), *links]), None)
        (board.error if tables else board.warn)(
            first.path if first else ["layout", "subRoutes", INVITE_ROUTE[1:]],
            f"the board has a page {INVITE_ROUTE} of its own, so a link to {INVITE_ROUTE} opens that page and invites nobody: "
            "give the page another name",
        )
        return
    if not board.data.present:
        return
    for table, link in tables.items():
        if "{{" in table or VALUE in table:
            continue  # filled in on the board
        line = f"line {link.line}: " if link.line else ""
        columns = board.data.tables.get(table)
        if columns is None:
            board.error(link.path, f"{line}the link saves the invited person to '{table}', which is not a table in data-template.yml")
            continue
        if table in board.data.transforms:
            board.error(link.path, f"{line}'{table}' is a transform; the link can only save the invited person to a table")
            continue
        wrong = [f"{name} ({kind}{f', not {columns[name]}' if name in columns else ''})"
                 for name, kind in INVITE_COLUMNS.items() if columns.get(name) != kind]
        if wrong:
            board.error(link.path, f"{line}table '{table}' cannot take the row about an invited person. Give it the "
                        f"column{'s' if len(wrong) > 1 else ''} {', '.join(wrong)} (app-users.md, \"Telling the app who was invited\")")
        if table not in board.data.private:
            board.warn(link.path, f"{line}table '{table}' holds the e-mail addresses of the invited people, but is not private: "
                       "give it private: true in data-template.yml")
        if table not in board.bound:
            board.warn(link.path, f"{line}no widget on the board uses '{table}', and a board writes a private table only when one does: "
                       "show it on the board, for example as a list of the invited people (app-users.md, \"Telling the app who was invited\")")


#: How a data-driven menu's items reach pages below a '*' page from anywhere.
ABSOLUTE_ITEMS = (
    "Build each item's absolute route from the keys in its row: route: $str:/a/{{a}}/b/{{b}} "
    "with variables: [{label: $str:a, value: a_id}, {label: $str:b, value: b_id}] "
    "(board-navigation.md, patterns 2 and 3)"
)


def unreachable_hint(board: Board, pattern: tuple, reached: dict, on_page: dict, widgets: list) -> str:
    parent = pattern[:-1]
    if pattern and pattern[-1] == "*" and parent in reached:
        relative = [
            link for link in on_page.get(parent, ())
            if link.kind == "data" and data_route(board.data, link) is None
        ]
        if relative and not any(trailing for _url, trailing in reached[parent]):
            lid = widgets[relative[0].widget].get("layout_id")
            return (
                f"the data-driven menu '{lid}' on {page_label(parent)} has relative item routes, which "
                f"open pages next to {page_label(parent)}, not below it, because its address never ends "
                f"with '/' (a route with '*' drops it). {ABSOLUTE_ITEMS}"
            )
    if pattern and pattern[-1] == "*" and parent in reached:
        return (
            f"nothing on a reachable page links to it. Give {page_label(parent)} a "
            "data-driven menu whose items lead to these pages, or a widget-table with links to them"
        )
    if pattern and pattern[-1] == "*":
        return (
            "nothing on a reachable page links to it. Give a reachable page a data-driven "
            f"menu whose items lead to these pages. {ABSOLUTE_ITEMS}"
        )
    return "nothing on a reachable page links to it. Add it to a menu, or link it with a widget-navbutton"


def check_list_item_routes(board: Board, layout: dict | None, placements: dict) -> None:
    """The items of a data-driven menu need absolute routes, built from the keys
    in their row with format.variables. A relative item route (the key column
    alone) replaces the last segment of the current address, so it only leads to
    the items' pages from the pages next to them: from an asset's tab page
    /machines/<id>/history a click opens /machines/<id>/<other id>, which has no
    page, and the menu highlights no item there, because a relative item only
    matches the end of the address. A menu on such a page is an error. A menu
    that is only on the type's page and the items' own pages works for now, and
    breaks as soon as it is also placed on a tab page: a warning."""
    if not isinstance(layout, dict):
        return
    nodes = {tuple(route): page for route, page, _ in iter_pages(layout, [], ["layout"])}
    for i, w in enumerate(board.doc.data.get("widgets") or []):
        if not isinstance(w, dict) or w.get("package_name") not in MENU_WIDGETS:
            continue
        cfg = w.get("chartconfig")
        items = cfg.get("navItems") if isinstance(cfg, dict) else None
        ref = items.get("tableRef") if isinstance(items, dict) else None
        fmt = ref.get("format") if isinstance(ref, dict) else None
        raw = fmt.get("route") if isinstance(fmt, dict) else None
        if not isinstance(raw, str) or not raw.strip():
            continue
        kind, value = decode(raw)
        column = None
        if kind is None:
            link = NavLink([], "data", table=ref.get("tablename"), column=raw, provider=ref.get("provider_app"))
            if link.provider or data_route(board.data, link) is not None or column_addresses(board.data, link)[1]:
                continue  # another app's column, or an absolute route a transform computes or a comment names
            if not is_key(board.data, ref.get("tablename"), raw):
                board.warn(
                    ["widgets", i, "chartconfig", "navItems", "tableRef", "format", "route"],
                    f"the validator does not know whether '{raw}' holds an absolute route, which starts with '/' and works on "
                    "every page. If it does, name the pages behind the column's id in data-template.yml, such as "
                    "'# opens: /machines/{machine_id}'; if not, build the route from the keys in the row (board-navigation.md, pattern 2)",
                )
                continue
            column = raw
        elif kind != "str" or str(value).strip().startswith("/"):
            continue
        pages = sorted({tuple(p) for p in placements.get(w.get("layout_id"), [])}, key=lambda p: (len(p), p))
        if not pages:
            continue
        target = item_target(nodes, pages)
        rpath = ["widgets", i, "chartconfig", "navItems", "tableRef", "format", "route"]
        shown = f"the column '{column}' alone" if column else f"'{value}'"
        bound = [v.get("value") for v in fmt.get("variables") or [] if isinstance(v, dict)]
        key = column or next((v for v in bound if isinstance(v, str) and decode(v)[0] is None), None)
        fix = "Build each item's absolute route from the keys in its row: " + suggest_item_route(target, pages, key)
        # From page P a relative item opens P without its last segment, plus the
        # item. From the type's page (the target without its '*') that is right
        # only when the address ends with a trailing slash: the warning's case.
        def works(page: tuple) -> bool:
            landed = page_of(layout, page[:-1] + (VALUE,))
            if target is None:
                return landed is not None
            return page == target[:-1] or landed == target

        broken = [p for p in pages if not works(p)]
        if broken:
            page = broken[0]
            opens = "/" + "/".join([*("<key>" if s == "*" else s for s in page[:-1]), "<item>"])
            landed = page_of(layout, page[:-1] + (VALUE,))
            where = (
                "which has no page (the board opens its home page instead)" if landed is None
                else f"which is page {page_label(landed)}, not the item's page"
            )
            unlit = ", and no item is highlighted there" if target and len(page) > len(target) else ""
            board.error(
                rpath,
                f"the item route is relative ({shown}) and the menu is on page {page_label(page)}: a relative "
                f"route replaces the last segment of the current address, so a click there opens {opens}, "
                f"{where}{unlit}. {fix}",
            )
        else:
            board.warn(
                rpath,
                f"the item route is relative ({shown}): a relative route replaces the last segment of the "
                "current address, so it works only on the type's page (reached with a trailing slash) and "
                "on the items' own pages, and breaks once the menu is also placed on a page below an item, "
                f"such as a tab page. {fix}",
            )


def item_target(nodes: dict, pages: list[tuple]) -> tuple | None:
    """The '*' page a data-driven menu's items lead to: the shallowest '*' page
    the menu is on, or the '*' page below the shallowest page it is on."""
    for page in pages:
        subs = nodes.get(page, {}).get("subRoutes")
        if page and page[-1] == "*":
            return page
        if isinstance(subs, dict) and isinstance(subs.get("*"), dict):
            return page + ("*",)
    return None


def suggest_item_route(target: tuple | None, pages: list[tuple], column: str | None) -> str:
    """An absolute route for the items of a menu whose items lead to `target`.
    A '*' above the key copies the parent's key from the current address, which
    works only where every page of the menu has that segment (pattern 3)."""
    key = column or "<key column>"
    label = re.sub(r"_id$", "", column) if column and column != "_id" else "key"
    copied = max((k + 1 for k, s in enumerate(target[:-1]) if s == "*"), default=0) if target else 0
    if target and all(len(p) >= copied for p in pages):
        route = "/" + "/".join([*target[:-1], "{{%s}}" % label])
    else:
        route = "/<type>/{{%s}}" % label
    return f"route: $str:{route} with variables: [{{label: $str:{label}, value: {key}}}] (board-navigation.md, pattern 2)"


def check_star_depth(board: Board, link: NavLink, page: tuple) -> None:
    """A '*' copies the current URL's segment at its position; on a page with
    fewer segments there is nothing to copy, and the link opens a shorter route."""
    if link.kind != "route" or "*" not in link.route or OTHER_APP.match(link.route):
        return
    segs = [s for s in re.split(r"[?#]", link.route, maxsplit=1)[0].split("/") if s]
    missing = [k + 1 for k, s in enumerate(segs) if s == "*" and k >= len(page)]
    if missing:
        resolved = "/" + "/".join(s for k, s in enumerate(segs) if s != "*" or k < len(page))
        board.warn(
            link.path,
            f"'*' at segment {missing[0]} has nothing to copy on page {page_label(page)}, which has "
            f"{len(page)} segment(s), so the link opens {resolved}",
        )


def check_filter_wiring(board: Board, placements: dict) -> None:
    for i, w in enumerate(board.doc.data.get("widgets") or []):
        if not isinstance(w, dict) or not isinstance(w.get("chartconfig"), dict):
            continue
        config = w["chartconfig"]
        cpath = ["widgets", i, "chartconfig"]
        keys = []  # (setting, its path, filter or time)
        if w.get("package_name") == "widget-filter-dropdown":
            keys = [(config.get("parameterKey"), cpath + ["parameterKey"], "filter")]
        elif w.get("package_name") == "widget-filter-calendar":
            keys = [(config.get(k), cpath + [k], "time") for k in ("startKey", "endKey")]
        elif w.get("package_name") == "widget-switch" and isinstance(config.get("dataseries"), list):
            # A switch with parameterKey is a view control: ON sets the parameter
            # (to parameterValue), OFF removes it.
            keys = [
                (s.get("parameterKey"), cpath + ["dataseries", k, "parameterKey"], "filter")
                for k, s in enumerate(config["dataseries"])
                if isinstance(s, dict)
            ]
        elif w.get("package_name") == "widget-toolbar" and isinstance(config.get("tools"), list):
            # Every tool with parameterKey sets that URL parameter to its value
            # (a switch, choice group, dropdown, slider or button).
            keys = [
                (t.get("parameterKey"), cpath + ["tools", k, "parameterKey"], "filter")
                for k, t in enumerate(config["tools"])
                if isinstance(t, dict)
            ]
        for raw, kpath, kind in keys:
            if not isinstance(raw, str):
                continue
            name = decode(raw)[1]
            if not name:
                continue
            check_reserved_param(board, kpath, name)
            used = board.filter_params_used if kind == "filter" else board.time_params_used
            if name not in used and not (kind == "filter" and name in board.params_opening):
                how = (
                    "a filterAnd entry with useFilter: true and value: '{0}'"
                    if kind == "filter"
                    else "queryParams.timeStartParam/timeEndParam: '{0}'"
                ).format(name)
                board.warn(kpath, f"no widget reads '{name}'; give the widgets to filter {how}")
            board.filter_params_offered.setdefault(name, []).append(["widgets", i])
    for name, paths in board.params_set.items():
        if name not in board.filter_params_used and name not in board.params_opening:
            board.warn(
                paths[0],
                f"no widget reads '{name}'; give a widget-form openParameter: '{name}' with preFilledValue bindings filtered by it "
                f"(a filterAnd entry with useFilter: true and value: '{name}'), or filter the widgets that should show the chosen record with it",
            )
        board.filter_params_offered.setdefault(name, []).extend(paths)
    check_field_parameters(board, placements)
    # A link on the board sets a parameter as well, and so does one that a
    # transform makes for a bound link.
    linked = merged_params([params_in_links(board.doc.data), *map(params_in_sql, board.data.transform_sql.values())])
    for name, paths in board.filter_params_used.items():
        # A parameter a dialog opens on is reported once, at the form's openParameter.
        if name not in board.filter_params_offered and name not in board.params_opening and name not in linked:
            board.warn(
                paths[0],
                f"no widget on this board sets the URL parameter '{name}': no filter widget, widget-switch or widget-toolbar "
                f"(parameterKey) or widget-table 'edit' column (styling.parameterKey)",
            )
    for name, path, by_route in board.opens_blind:
        by_table = name in board.params_set
        if by_table or (linked.get(name) and not by_route):
            setter = "a table's 'edit' column" if by_table else "a link"
            board.warn(
                path,
                f"the dialog opens on '{name}', which {setter} sets to a record's key, but no field's preFilledValue is "
                f"filtered by it: give each binding a filterAnd entry with useFilter: true and value: '{name}' (plus the latest "
                "filter), so the fields show the chosen record",
            )
    for name, paths in board.params_opening.items():
        if name not in board.filter_params_offered and name not in linked:
            board.warn(
                paths[0],
                f"no widget on this board sets the URL parameter '{name}' that opens this form; give a widget-table a column of "
                f"type 'edit' with styling.parameterKey: '{name}', its values bound to the record's key column, or a link with "
                f"?{name}= in it (a link that the app itself writes into its data cannot be seen here)",
            )
    # The filter widgets' keys are checked above; these are the parameters
    # bindings read, the ones table 'edit' columns set and forms open on.
    for found in (board.filter_params_used, board.time_params_used, board.params_set, board.params_opening, board.params_of_fields):
        for name, paths in found.items():
            for path in paths:
                check_reserved_param(board, path, name)


def has_condition(fields: list, k: int) -> bool:
    """Whether a form field shows only by a condition, its own or its section's."""
    section = next((f for f in reversed(fields[:k]) if isinstance(f, dict) and constant(f.get("type")) == "section"), {})
    rules = (f.get("conditionalDisplay") for f in (fields[k], section))
    return any(isinstance(r, dict) and constant(r.get("conditionField")) for r in rules)


def check_field_parameters(board: Board, placements: dict) -> None:
    """A form removes its fields' parameters when it closes or saves, so nothing
    else on a page may use their names."""
    widgets = board.doc.data.get("widgets") or []
    ids = [w.get("layout_id") if isinstance(w, dict) else None for w in widgets]
    pages = [{tuple(p) for p in placements.get(lid, [])} if isinstance(lid, str) else set() for lid in ids]
    for name, paths in board.params_of_fields.items():
        others = board.filter_params_offered.get(name, []) + board.params_opening.get(name, [])
        for k, path in enumerate(paths):
            i = path[1]
            # Fields of one form that take each other's place by a condition share a name.
            same_form = [p for p in paths if p[1] == i]
            fields = reduce(lambda node, key: node[key], path[:-2], board.doc.data)
            replaced = sum(not has_condition(fields, p[-2]) for p in same_form) <= 1
            before = [p for p in paths[:k] if not (replaced and p[1] == i)]
            if any(i == other[1] or pages[i] & pages[other[1]] for other in others + before):
                board.error(path, f"'{name}' is set by something else on the same page as well: the form writes and removes this "
                            "parameter, so give each field a name nothing else on the page uses")
        if name not in board.filter_params_used:
            board.warn(paths[0], f"no list reads '{name}'; give the dropdown that depends on this field a filterAnd entry with "
                       f"useFilter: true and value: '{name}'")
    for name, paths in board.params_of_fields.items():
        board.filter_params_offered.setdefault(name, []).extend(paths)


def check_reserved_in_link(board: Board, path: list, route: str, where: str = "") -> None:
    """The parameters a link sets, by the names Studio reads: decoded, and each
    once. `where` is the link's line in a text."""
    query = route.split("#", 1)[0].partition("?")[2]
    for name in dict.fromkeys(decoded(part.split("=", 1)[0].replace("+", " ")) for part in query.split("&") if part):
        check_reserved_param(board, path, name, where)


def check_reserved_param(board: Board, path: list, name: Any, where: str = "") -> None:
    """A URL parameter a widget reads or sets must not be one Studio keeps for
    itself in the board's address."""
    if isinstance(name, str) and name.strip() in RESERVED_PARAMS:
        name = name.strip()
        board.error(
            path,
            f"{where}'{name}' is a URL parameter Studio keeps for itself on every board ({RESERVED_PARAMS[name]}), and no "
            "widget or link can set it; choose another name, here and wherever the board reads or sets it",
        )
