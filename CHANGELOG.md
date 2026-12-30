# Changelog

What changed for the people who use the plugins. Write each change under
`## Unreleased` as you make it; the release turns that heading into the
version and its date. Versions follow semantic versioning: a major version
when people have to change their setup, a minor one for new skills or
abilities, a patch for fixes.

## 1.1.55 - 2026-12-30

- `ironflock-templates` knows that a bound list can hold more rows than its limit, and that a binding sets how exact a viewer's search of it is (`search.minScore`, beside `queryParams`): 1 for serial numbers and IDs, the default for names. The validator checks the setting. An IronFlock release and widget versions that search lists are needed.
- `ironflock-widgets` describes how a widget asks Studio for further rows of a bound list: the property `dataMore` and the event `data-query`, for searching, sorting and reading past the limit.
- The widget checker no longer warns about the events `data-query` and `form-data-submit`: Studio handles both.
- The widget checker warns when a widget's `description` and `aiSelection` are together over 3,000 characters, not 2,500. `ironflock-widgets` states the size of the list of all widgets as the AI service has it now: 70,000 characters.

## 1.1.54 - 2026-12-30

- `ironflock-templates` knows when to give a record one conversation per user in a chat tile, such as an interview or a guided check that the user leaves and comes back to, also on another device (`singleConversation`, with an `extraColumns` entry bound to the record's id). It also knows when to hide the agent's tool steps, such as on a phone (`showTools`). widget-aichat 1.3.0 and an IronFlock release that has these settings are needed.
- It knows that items of a navigation bar that look like buttons can have their own colour (`style.buttonColor`) and can fill the width of a phone (`style.fillWidth`). widget-navbar 1.5.0 or later is needed.
- It knows that a navigation button can show only while the data says so (`visibleWhen`), such as "Finish" only while a job runs, and picks widget-navbutton for such a button. widget-navbutton 1.2.0 or later is needed.
- The tool catalogue the skills are checked against is the one of IronFlock API 2.2.24, which lets a look at a dashboard open a form's dialog first (`open_dialog`).

## 1.1.53 - 2026-12-29

- `ironflock-templates` describes the calls of the app's own file storage, in the new section "Storing files" of `app-architecture.md`: every call in Python, the names in JavaScript, Go and .NET, the errors, the sizes and which keys are allowed. `FileStoreError` is not a `RuntimeError`, so code that has to keep running catches both.
- It says that the file namespace `default` is gone once the app declares a namespace of its own, and which errors a call without a `namespace` then gives.
- It corrects `create_conversation`: `agent` has no default, and `user` is a number, while account ids arrive as text. It also says how a development run gets a `user` that comes from a parameter.
- It says what `transcribe_file` answers to a path that leaves the app's storage.
- It says how a JSON column shows on a board, that a binding cannot pick an entry of a list, and how a transform shows such a list.
- It describes how a card shows a URL parameter as text, and what a card says when a queue is empty (`missingRecord`).
- It names the versions from which menus know `visibleWhen`: widget-navbar 1.4.0 and widget-sidenav 1.3.0.
- It no longer asks for exactly one agent with `main: true`: an agent that is reached only from the board or the app's code needs none. The validator gives a warning where it gave an error.
- What the agent says first in a chat tile (`openingPrompt`) is shown and no longer read aloud: in talk mode the first tap starts listening. An IronFlock release that has this change is needed; an older one reads it aloud at the first tap.
- It says that a toolbar button counts fast repeated presses as one, from widget-toolbar 1.3.1 on, so an app needs no guard of its own. Another button of the same toolbar is not held back.
- The starter app uses version 1.14.0 of the Python SDK, which has conversations from code, the call context and `transcribe_file`.

## 1.1.52 - 2026-12-29

- `ironflock-templates` describes how an agent in a chat tile leads people through a task, in `board-template.md` ("A chat that leads people through a task"), with an example of the agent, the function, the tile and the page. The agent can speak first (`openingPrompt`), people can talk with it and hear its answers (`talkMode`, `talkPause`), a question with a few fixed answers stands in the tile as large buttons, and a tool can open a page of the board (`followRoutes`, and `ironflock_route` in what the tool returns). IronFlock 1.7.58 and widget-aichat 1.2.0, or later versions, are needed.
- It says who can chat: the members of the project, and on the app's own board, with the app's own agents, also people who were only given the app. It also says what the agent's tools cannot do for such a person: without the list of devices, the agent needs a device's key from the address of the page, such as `/machine?device_key=11`, from its instructions or from the conversation. IronFlock 1.7.58 or later is needed.
- It describes the call context, with which a function learns the conversation, the agent and the person an agent's tool call is for, in Python, JavaScript, Go and .NET. IronFlock 1.7.58 and version 1.14.0 of the SDK, or later versions, are needed.
- It describes how people continue a conversation, how the app's code starts a run that nobody attends and what limits it has, a page that shows one record at a time, and that a column left out of a new row keeps its old value, so a value that has to go with a deleted record is written as null.
- It describes how an app gets the text of a stored recording, with `transcribe_file` in Python, `transcribeFile` in JavaScript, `TranscribeFile` in Go and `TranscribeFileAsync` in .NET: the formats, the limits, the price, the errors, and why a call is never sent again without checking. The limits are for each file, for each app and for all apps of one owner, so an app sends its recordings one after the other from a queue. The new section "Text from a recording" in `app-architecture.md` has an example that writes the text into a table. IronFlock 1.7.58, version 1.14.0 of the SDK and a device agent of version 0.20.14, or later versions, are needed. On an appliance it works while the appliance is connected to the IronFlock cloud, with three limits for the whole appliance on top: 3 files at the same time, 20 files a minute and 1,200 minutes of recordings an hour.
- It says that `create_conversation`, `send_prompt` and `cancel_conversation` need the app's own credential, which the device agent gives an app from version 0.20.14 on, and what `wamp.error.not_authorized` and `wamp.error.authorization_failed` mean for them. This holds from IronFlock 1.7.58 on.
- It has one table of the limits for people who can only use an app and chat there: conversations, messages, openings and PDF files in a minute, an hour and 24 hours. Members of the project have only the limit of 20 openings a minute. It also says how to design an app for many such people, and how often an account can start the microphone.
- It names all 13 URL parameters that Studio keeps for itself in a board's address, and says what a link of a widget cannot do with them: open a shared board, hide Studio's frame, open an editor or the install dialog of an app.
- It knows `visibleWhen` on the entries of a menu, which shows an entry to some people only, and the new column `attachments` and the role `opening` of `ai-messages`. `app-users.md` has the transform a menu reads the role from.
- The `ironflock-templates` validator refuses a `talkMode` or `followRoutes` that is not true or false, a `talkPause` that is not a number, an `openingPrompt` that is not a text, and a `visibleWhen` or `enabledWhen` that is not an object with `value` and `oneOf`. It warns about a `talkPause` that has no effect, about `followRoutes` and `openingPrompt` in a tile without an agent of the app, and about `{{variables}}` in an `openingPrompt`. For the latest filter on a transform it now says what to write in the transform's SQL instead.
- The validator refuses all 13 names Studio keeps for itself as a URL parameter, where it knew only `editor`, `chrome`, `share` and `ticket`, and now also in the links of table cells and text cards. It no longer takes long over a Markdown text with many brackets, tags or placeholders that open and never close.

## 1.1.51 - 2026-12-29

- `ironflock-templates` describes how a page the app serves itself reads who is signed in to IronFlock, with `get_signed_in_account` in Python and `getSignedInAccount` in JavaScript, and what the app has to take care of. A visitor from the plant network, and everybody on a port that is switched Public, counts as not signed in. It also describes how an app gets the names of its users from their account ids, in Python, JavaScript, Go and .NET. The reference `app-users.md` has a page in Python and in JavaScript that greets the person by name. Both need the IronFlock SDK 1.13.0 and IronFlock 1.7.56, or later.

## 1.1.50 - 2026-12-29

- `ironflock-templates` teaches the two ways an app can identify its users: by their IronFlock accounts, or with a sign-in of the app's own. For the second it says clearly that the port has to be switched Public, that the app then checks every request and every websocket itself, that the board is not the place for these users, and that the app's README tells the installer to switch the port. The new reference is `app-users.md`. The interview before a new app asks who the users are and how they sign in, and the design names the way that was chosen.
- It describes the new reserved board link `/invite`: a menu entry or a button that opens a dialog, in which a person gives somebody access to the app by e-mail address. Somebody without an account gets an e-mail and makes one. With `/invite?table=<table>` the app learns who was invited, from a row in a private table of its own. An IronFlock release that has the link is needed; an older one opens the board's home page instead.
- The `ironflock-templates` validator knows `/invite` and checks the table it names. A table that does not exist, that is a transform, or that lacks one of the columns `account_id`, `email` and `invited` in the right type is an error. A table that is not `private: true`, although it holds e-mail addresses, and one that no widget on the board uses are warnings. It also says so when a link is nearly right, such as `/invite/`, and when the board has a page of its own named `invite`, which the link would open instead: an error where a link names a table, a warning otherwise.
- `ironflock-templates` and `ironflock-dev-run` say which ports start switched on. The http and https ports of an app do. A tcp or udp port always starts switched off, after an install and in a development run, until a person with the "Manage network" right on the device switches it on, and the app's README tells the installer so. In a development run, switching a port off, on or Public takes the "Develop" and the "Manage network" right, both. An IronFlock release that has these changes is needed; an older one also switches tcp and udp ports on at the install.
- The starter app has a section on users and sign-in in its design, and its README has a place for the ports a person has to switch.

## 1.1.49 - 2026-12-25

- The `ironflock-templates` validator reports a widget version that YAML reads as a number, such as `version: 1.10`, which would become 1.1, as an error. Three numbers without quotes, such as `1.10.0`, are text and stay fine.
- It no longer warns about a dialog whose `openParameter` no field is filtered by when a link only opens it, such as `?new=1`. The warning stays where a table's edit column or a link sets the parameter to a record's key and the form does not read it.
- It knows that a link with `?name=` in it sets that parameter, on the board or in a transform's SQL, and no longer says that no widget sets it. A link to another site or to another app's board does not count.
- A tile colour without opacity, such as `#00000000`, counts as transparent for the tile of a dialog form.
- `ironflock-templates` describes messages for one line or one person: `report_error` takes `scope`, `recipient` and `time_zone`, and the toast's filters choose what each screen shows. The validator knows the three columns of `error-logs`.
- It describes `DEVICE_TIME_ZONE`, the time zone of the device an app runs on, and that a device nobody set up says UTC. The validator refuses a parameter of that name.
- It knows new settings of the next widget releases: the colour of the open page's entry in menus (`activeColor`, `markColor`), entries of a bar that look like buttons (`look`), headings in the side menu (`group`), an own text for an empty line chart (`emptyText`), words for codes in table columns (`valueMap`), tables that end after a whole row (`wholeRows`), a text for a record that does not exist (`missingRecord`), and in forms a check for codes that are taken (`existingValues`), one option per value (`uniqueValues`) and hints that follow a choice.

## 1.1.48 - 2026-12-24

- Boards built with `ironflock-templates` can be closed from every page: the last entry of the main menu, on a phone of the bottom bar, is Close. Its route `/close` is a reserved link that closes the board, in every widget that opens pages, so no tile is left empty for a close button. The skill says clearly that whoever builds the board chooses the widget that closes it, and that Studio's own close button is only an emergency exit. On a kiosk screen, in a shared or an embedded board and in a picture of a board, the entry is left out. An IronFlock release that knows the link is needed; an older one opens the board's home page instead. `board-navigation.md` describes it ("Every page closes the board"), and the example boards and the starter app have the entry.
- The `ironflock-templates` validator knows `/close` and no longer reports it as a link to no page. It warns about pages with widgets that show no way to close the board: a menu entry, a navigation button and a link in a card count, a link in a table's rows, the page after a save and a tile that is hidden while it is empty do not. It also warns about a board with a page of its own named `close`, which the link would open instead, and says so when a link is nearly right, such as `/close/`.
- The validator warns about a subtitle that repeats the title or only explains a click, such as "Click a row to open it", since it takes height from the tile's content. A subtitle that says anything else, or comes from data, gets no warning.
- `ironflock-templates` knows the new settings of the next widget releases, each with the version it needs. For times: when the zone's name stands beside a time (`showTimeZone`) and dates without the current year (`showYear`), in tables, cards, value tiles, charts and forms. For lists of choices in forms, filters and toolbars: an order by a column, such as the newest first (`sortValue` with `sortValues`), and search by typing in lists of more than ten. Also table columns that are hidden while they are empty (`hideWhenEmpty`), a field for a date without a time in forms, and the "More" menu of a navigation bar whose entries do not fit.
- The validator warns about `showTimeZone: always` without a time zone, `showYear: auto` with a format that writes no year, and a `sortValue` without `sortValues`.
- `ironflock-dev-run` describes how to test in a browser with Playwright: a headless browser signs in to IronFlock Studio through the sign-in form, with an account made for tests, and keeps its session in a file outside the repository. It opens the development board with `testerview=on` in the address, which shows the owner's board to an account that is a member of the project and has the Develop privilege on the app. Both need an IronFlock release that has them.
- `board-look.md` has the new limits for pictures of a board: six waiting at a time and 60 in ten minutes, and a refusal says after how many seconds to ask again.

## 1.1.47 - 2026-12-23

- `ironflock-templates`: the example and the details for buttons in table rows and for buttons that show or work only in some states are now in `board-bindings.md`, with where each widget takes a plant's time zone and how a table shows long texts and large numbers. `board-interaction.md` and `board-design.md` keep the rules in short form, so an agent that only designs a board reads less.
- The widget catalog describes the widgets as released on 2026-12-23, among them tables with buttons that write a row, menus filled and ordered from a table, and embedded pages that follow the current record.

## 1.1.46 - 2026-12-23

- A new widget from `new_widget.py` no longer starts with IronFlock's internal working agreements in its `AGENTS.md`, such as whom to ask before a commit. The file now holds only what concerns the widget: its commands, architecture and schema rules.
- Boards built with `ironflock-templates` get fewer subtitles that only repeat what a tile already shows, such as the unit, "latest reading" or "newest first", so more of the tile is left for its content. The chart rules, the example board and the starter app no longer put the unit and the period in the subtitle, and the settings of a new widget from `new_widget.py` say when a subtitle is worth its space. The widgets themselves say so from their next releases on.
- The `ironflock-templates` validator now follows every kind of link on a board, not only menus and navigation buttons: links in table cells and rows (widget-table 1.4.0 and later), links in text cards (widget-markdown 1.1.5 and later) and the page a form opens after a save. Boards whose lists are tables with clickable rows no longer get an error for each record's page. A fixed link in a cell, a card or a form that leads to no page is an error.
- Where a link's address comes from a column, a comment on the column in `data-template.yml` names the pages it opens (`# opens: /machines/{machine_id}`), so the validator can follow it. Without the comment, and where a transform's SQL does not show the address, it warns about pages it finds no way to instead of reporting an error. `board-navigation.md` describes this, and no longer says that only navigation widgets move between pages.
- `ironflock-templates` knows the new settings of the next widget releases, each with the version it needs. In tables (widget-table 1.6.0): buttons that write a row, long texts that wrap or end in an ellipsis, thousands separators, and texts for an empty table and empty cells. In forms (widget-form 2.6.0): dropdowns whose list follows another field, the record's name in the title of a dialog, forms that wait until the app has accepted or refused an entry (`answer`), the page of the record just saved, and Enter, which goes to the next empty field and saves after the last, so a barcode scanner can fill a form. Also buttons that show or work only in some states, times in a plant's own time zone, also in the date fields of a form, menus sorted by a column, text cards without an inset, and embedded addresses that follow the page.
- Boards can link to a page of another app's board in the same project (`/@line_monitor/line/4`), and a tile can be hidden while it has no data (`hideWhenEmpty`). Both need an IronFlock release that knows them.
- The validator reports a list of states without `$str:` in a table row (without it the table does not load), a rule without a value or a list, a row button without a target or key, a form field's `parameterKey` that something else on the page uses, an `answer` that cannot work and a name in a form's next page that nothing fills in, a time zone that is not an IANA name, a `{{name}}` in a form's title or an embedded address that nothing fills in, `hideWhenEmpty` on a widget that reads no table, and `*` in a link to another app's board.
- `board-look.md` says that an account can have three pictures of a board made at once and that `open_dialog` shows a form's dialog. An IronFlock release with both is needed.
- `ironflock-widgets` describes how a widget learns whether its data was read (`dataReady`, `dataFailed`), the event that saves a form with an answer (`form-data-submit`), and how a widget waits for an app to accept or refuse a saved row.

## 1.1.45 - 2026-12-20

- `ironflock-templates` asks about an AI agent when it plans a new app, where one would help the app's users: whether they want it, where they would talk to it, what it must never do, and which procedures, fault codes or manuals it should follow. It builds no agent you did not agree to, and asks for your procedures instead of making them up.
- `ironflock-templates` says when an app's AI agent should get a skill, and when a part of an existing agent's prompt should move into one. It also names the skills of an app's agent among its tasks, so a request such as "write a skill with our fault codes for the app's agent" leads to it.

## 1.1.44 - 2026-12-20

- `ironflock-templates` no longer builds boards with two rows of tabs on top of each other. Where a page needs a main menu and the tabs of the open machine or line, the main menu is a `widget-sidenav` down the side and only the tabs are a `widget-navbar`. The layout the skill suggests for boards that manage assets had two such rows and is corrected, and the check of a finished board looks for them.
- `ironflock-templates` gives each app a look of its own. The look comes from the board as it is, from the product the app wraps or from the user's brand; the eight presets are checked starting points for an app that has none of these, no longer the look of every board. The rules on contrast and on the meaning of the state colours hold for every look.
- `ironflock-templates` says how a web page an app serves itself fits the screen it is shown in, brings its fonts and icons along for plants without internet, and suits work with gloves.
- `ironflock-templates` tells the agent that an account can look at a board 10 times a minute instead of four, so it can check its changes more often while it builds a board. An IronFlock release with the higher limit is needed; an older one refuses the fifth look in a minute and says so.

## 1.1.43 - 2026-12-18

- The validator of `ironflock-templates` reports an unquoted date, such as `title: 2026-01-01`, and a `!!binary` value where a text is needed. The platform reads the first as a date and refuses the release; until now such a template passed the validator. Write the date in quotes.
- When the validator installs its two libraries through `uv`, everyone gets the same versions: PyYAML 6.0.3 and jsonschema 4.25.1, with what they need, from a lock file with checksums. Where PyPI cannot be reached directly, install the two with the `pip` command the validator names.

## 1.1.42 - 2026-12-18

- In the hosted IronFlock IDE, `ironflock-dev-run` applies a changed `data-template.yml` to the app's development data and a changed `ai-template.yml` or skill to the app's development AI agents, as "Update Data Structure" and "Update AI agents" in DevStudio do, and asks the development agent a question to check it. With these Claude tests a change to an app on its own: change, apply, build, run, read the logs and correct, and it asks before a table or column the task did not call for is removed. An IronFlock release with the two update tools is needed; with an older one the user applies both in DevStudio as before.
- The widget catalog of `ironflock-templates`, from which the agent chooses widgets for a board, is rebuilt from the widgets published on npm at every release. A widget's changed description or new guidance on when to use it now reaches the agent with the next plugin release, without waiting for someone to update the catalog by hand.

## 1.1.41 - 2026-12-16

- `ironflock-templates` describes `web_search: true` in `ai-template.yml` as giving an app's agent two tools: `web_search`, and `read_web_page`, which reads a public web page or PDF at a URL and answers a question about it, such as a datasheet a user links to. Its schema says that the query and the question about a page go to an external service. An IronFlock release with `read_web_page` is needed for the agent to get it; with an older one it gets `web_search` only.

## 1.1.40 - 2026-12-15

- `ironflock-templates` describes `widget-linechart` and `widget-doughnut` in its widget catalog more briefly and clearly, so the agent picks between them more reliably. A doughnut's slices are a fixed list set in the configuration, so shares whose categories are the rows of a result (a GROUP BY) go to the bars of `widget-linechart`; the catalog says so up front.

## 1.1.39 - 2026-12-15

- The app starter pins `idna` to a current release and its Dockerfile has a `HEALTHCHECK` on the live view's port, so a stuck starter shows as unhealthy.
- `ironflock-widgets` states the right size limit for the texts the AI chooses widgets by: 60,000 characters for all widgets together, not 50,000, and what happens above it.
- `ironflock-templates` says how HTML in a widget-markdown fills its tile, so a drawing or a centred figure fits a tile of any proportions instead of being clipped: one root element with `height:100%` from widget-markdown 1.1.4 on, and what to write on older versions and on tiles that scroll.

## 1.1.38 - 2026-12-11

- Claude's connection to IronFlock no longer acts on a device. Installing, updating, starting, stopping, configuring or removing an app, calling a function an app offers on a device, asking an app's own AI agent, and adding or deleting a device are done by a person in IronFlock Studio. `ironflock-fleet` reads the state, names the devices, shows what an app costs with the link to its page in Studio, says where the step is done, and checks the result afterwards. It still creates, changes, pauses and deletes alarms with your agreement.
- `ironflock-connect` no longer recommends the permissions for device actions, as they add no tool to the connection.
- `ironflock-dev-run` works as before in the hosted IronFlock IDE, whose own connection keeps the tools that build and run an app's development stage.
- This needs an IronFlock API service from the release that removes these tools from the connection; with an older one the tools are still listed, and the skills do not use them.

## 1.1.37 - 2026-12-11

- `ironflock-fleet` can hand a question to an app's own AI agent in IronFlock, for what needs the app's know-how, such as why a machine behaves as it does. The agent only reads; a change it recommends still needs your approval in Studio. It uses your IronFlock AI credits.
- `ironflock-data` has a board built or changed by IronFlock's AI, after you agreed what it is to show (this needs the permission to change data and uses your IronFlock AI credits), and reads how a board and its widgets are set up.
- `ironflock-data` reads the SQL behind a transform in full before it changes it.
- `ironflock-fleet` answers questions about IronFlock itself from the documentation, and can estimate hardware and engineering costs with typical rates when you have no prices of your own.
- These need an IronFlock API service that offers the new tools; with an older one the skills work as before.

## 1.1.36 - 2026-12-11

- `ironflock-data` shows a board or a chart inside the chat, in the IronFlock cloud, where the client shows views (Claude, ChatGPT). The agent shows a board when you ask to see one, and composes a chart when figures over time or across categories read better as a chart: live from the tables and transforms of the project's apps, or as a snapshot of rows it already has, such as a query result. It reads the chart types and their rules from IronFlock first, saves a computed figure as a transform before it charts it live (with your yes), and always gives the link into IronFlock in its answer, as not every client shows views. Views only show; they change nothing. The new reference is `references/views.md`.
- `ironflock` and `ironflock-appliance` name IronFlock's privacy notice in their manifest (`privacyPolicyUrl`), so a plugin directory shows the link. Before, it was only in the README.

## 1.1.35 - 2026-12-10

- `ironflock-fleet`: the agent installs free apps only. For a paid app it states the price and gives the link to the app's page in IronFlock Studio, where you install it and confirm the purchase yourself. This also holds for more devices of a paid app the project already has.
- `ironflock-fleet`: the agent may show the log lines that explain a fault. The IronFlock API now removes what looks like a credential, and email addresses, from the logs of apps and devices before an agent gets them; `[redacted]` and `[email]` stand for them.
- `ironflock-fleet` and `ironflock-dev-run`: a function of an app that is not marked read-only runs only after you approved that one call in IronFlock Studio. The agent gives you the link to the approval page, which shows the function, the device and the values, and repeats the call once you have decided. Nothing said in the conversation counts as an approval. Functions marked read-only run as before.
- The tool catalogue the skills are checked against is the one of IronFlock API 2.2.12.

## 1.1.34 - 2026-12-10

- `ironflock-templates` and `ironflock-widgets`: the user's flow comes first, never the code's convenience (SKILL.md, "Principles"; app-architecture.md, rule 8). When a widget, a form, the data model, the SDK or an earlier design decision would make users do something illogical, the agent changes that limit, even if old settings break, and records the change in `decisions.md`. It no longer offers a workaround flow as an option or a decision for the user, and simpler code or keeping an earlier rule is no reason for one. Typical workaround flows are named: a value typed twice, two saves or two steps for one intent, a field for a concept users do not have, a rule users must know, leftovers to delete by hand. The board check (board-critique.md, "Usability") and the app checklist look for them, and a widget limit that forces one is fixed in the widget.

## 1.1.33 - 2026-12-05

- `ironflock-templates`: widget-label stays the light choice for a simple short text: a heading, a caption, or a label on a widget-scada drawing (a part's name, or one short reading beside its symbol), fixed or bound to data. The validator no longer warns about a widget-label bound to data. board-design.md is shorter, so the AI service's board-design skill stays within its size limit.

## 1.1.32 - 2026-12-05

- `ironflock-templates`: a widget-toast that shows the app's reports binds `tsp` to the rows' `tsp` too, next to `message` and `type` (board-bindings.md, `error-logs`). From widget-toast 1.2.0 a toast pops up only when message, type or timestamp change, so a board no longer shows the last report again on every page the user opens, and the same report sent twice in a row still shows twice. The starter app's board uses widget-toast 1.2.0 with this binding. The widget catalog is regenerated from the widgets now on npm.
- `ironflock-templates`: boards show data in widget-markdown cards laid out in HTML, not in widget-label or widget-value tiles (board-design.md, "Markdown before widget-label and widget-value"). An agent can give a value its label, unit, period, target and state colour and group values that belong together, which the fixed layout of those two widgets cannot. widget-label is left for a fixed heading, widget-value for averaging the latest readings and for one readout per value of a column. The validator warns about a widget-label whose text is bound to data and about a widget-value used for anything else.

## 1.1.31 - 2026-12-03

- `ironflock-app-store` writes the README for the new app page in the store. It starts with the hero image, with no heading above it, and the image carries the app name, the claim and an optional sub-claim. Further screenshots are spread through the text, the headings are written for the page's list of topics, and what the page shows beside the README (name, publisher, version, price) is left out. The collage template has a place for the app name.

## 1.1.30 - 2026-12-01

- In the hosted IDE, `ironflock-dev-run` can discover the current app’s DEV tools and use them on the selected development device when the workspace MCP connection offers them.

## 1.1.29 - 2026-11-30

- The new `ironflock-app-store` skill writes a buyer-facing app README and creates a themed hero from populated DEV board screenshots. It includes a collage template and the upload workflow for public store images.

## 1.1.28 - 2026-11-30

- `ironflock-templates`: times and dates on a board are always formatted (board-design.md, "Times and dates are always formatted"): a widget-table timestamp column has `type` `timestamp`, a `styling.timestampFormat` (`yyyy-MM-dd HH:mm` as a rule) and a width that fits it, never `type` `string`; widget-markdown uses `valueType` `timestamp` and widget-value `subTitleType` `timestamp`; transforms keep times as timestamps and leave the formatting to the widget. The board validator warns about a timestamp column without a format and about a table column that shows a timestamp column as text or a number.
- `ironflock-templates`: a widget-form that opens in a dialog (`formButton` true) gets a transparent tile background and border in `custom_style`, so its button stands on the board without an empty frame (board-interaction.md, "A form in a dialog has no frame"); the frame stays only where the user asks for one. The board validator warns about a dialog form whose tile is still framed. The example boards and the starter app follow both rules.

## 1.1.27 - 2026-11-30

- Boards can have an AI chat: the new widget `widget-aichat` lets project members talk to one of the app's agents from `ai-template.yml`, or to the IronFlock assistant, in a tile. Boards show no assistant in view mode, so this tile is how board users talk to an agent. `ironflock-templates` lists it in the widget catalog and describes it in board-template.md ("AI chat tiles"): `agent` names the agent, `agentApp` stays empty on the app's own board, and `handle` names the columns of the conversation row that the platform writes into one of the app's tables when a conversation starts (`conversationIdColumn` required; `userColumn`, `agentColumn`, `promptColumn` and `extraColumns` optional, the extra columns' values also narrowing the tile's list of conversations). Anyone who may read the project can chat; the platform writes the row only when whoever last saved the tile may write the app's data. The row's table is a plain log without an entity key, so a chat cannot overwrite an entity's state. board-design.md and board-interaction.md say where the tile goes and what its texts say.
- Apps can follow their AI conversations: the platform records every conversation of the app's chat tiles and of its own code in the app's private tables `ai-conversations` (one row per version, latest filter, `deleted`) and `ai-messages` (one row per finished message or tool call). They hold the users' prompts, state changes, questions and confirmations, calls of the app's own tools and the answers of the app's own agents, never the IronFlock assistant's answers or another app's agent. Only the app's code, its transforms and its own board read them: not users' dashboards, other apps, share links or the `data_access` tools of AI agents. app-architecture.md ("AI conversations") gives their columns, the conversation row's table in data-template.yml, following conversations with `subscribe_to_table` and `getHistory`, starting them with the SDK's `create_conversation`, `send_prompt` and `cancel_conversation` (only with the app's own agents; a tool that needs a person's confirmation is refused there; at most 30 prompts a minute and 5 running conversations per app and stage, beyond that the error `ironflock.ai.rate_limited`), and `call_context()`, which tells a tool's device function which conversation called it. It warns that a board widget bound to these tables shows every user's conversations to everyone who can open the board.
- The board validator knows the columns of `ai-conversations` and `ai-messages`, reports a form, toolbar or chat tile that writes to them, and checks widget-aichat: its agent must be in `ai-template.yml`, `handle.conversationIdColumn` must be set and be a string column, and every handle column must be a declared column of that one table of the app; it warns when that table has an entity key. It refuses a binding to another app's `error-logs`, `ai-conversations` or `ai-messages`, which are private to their app. An agent that a chat tile on the board talks to no longer needs `main: true`.
- `ironflock-widgets`: the host contract describes the `ai-connect` event, with which a widget asks Studio for its chat element and mounts it; a widget never talks to the AI itself. `check_widget.py` accepts the setting type `aiAgent` and the `ai-connect` event.

## 1.1.26 - 2026-11-29

- `ironflock-templates`: `board-route-tree.md` no longer asks a board for phones to have the same entity pages as the desktop board: the two boards are designed independently, and only where both have a page for the same entity does that page get the same route on both.

## 1.1.25 - 2026-11-29

- `ironflock-templates`: the interview settles which boards an app gets (desktop, mobile or both), proposed as a conclusion and confirmed by the user, one board by default; the two boards are designed and changed independently, each for the people who use it (`board-mobile.md`, "Two boards, two kinds of use"). "Designing for a phone" names the phone patterns and the widget settings that make them: big job buttons (navbutton `fillTile`), a bottom bar (navbar `labels`, `indicator`), a drawer for rare pages (sidenav `presentation: drawer`), a list in place of a wide table (table `rendition`, `listRole`, `rowAction`), photos as a strip (image `multiImageLayout`, `enlargeOnTap`), and dialogs and menus that open as sheets on a phone.
- `ironflock-widgets`: the host contract describes the screen a board is shown on, which is not always the window (`--re-screen-left`, `-top`, `-width`, `-height`): a drawer, a bottom sheet or a full-screen view places itself inside it and takes its width from it.
- Apps can ship a board for phones: `.ironflock/mobile-board-template.yml`, next to `board-template.yml`, with the same schema and its own pages, widgets, layout and style. It is a board like the desktop board with other defaults: 48 columns × 96 rows, a `cell_size` of 8 px (desktop: 96 × 64 and 12 px), and pages that scroll. `ironflock-templates` has a new reference, `board-mobile.md`: when to ship one, its grid, bars and buttons that stay on the screen, which board a user gets and how links behave on both boards, designing for a phone, and looking at it with the image tools' `mobile` page. `example-mobile-board.yml` is a complete one. The board schema's descriptions give the mobile defaults.
- Pages can scroll one by one: a page of a board's layout may set `overflow: true` (it scrolls) or `false` (it is fitted onto the screen). Without it the style's `overflow` applies, which is now the default for the board's pages, and without that a desktop board's pages are fitted and a mobile board's scroll.
- Tiles can be pinned: a position with `pin: top` or `pin: bottom` stays at that edge of the screen while the page scrolls, `h × cell_size − grid_gap` pixels high. Across the full width it reserves a band (a bottom navigation bar, a filter bar), narrower it floats over the page (a floating action button). `board-layout-style.md` describes both features for every board.
- The board validator checks the mobile board with the same checks as the desktop board, on its defaults, and decides per page whether it scrolls: a page that scrolls has no row bound, need not be filled and needs no `fixedHeight`, only enough rows; a fitted page is bounded and must be filled by its unpinned tiles. Pinned tiles are not bounded by the rows, and the validator warns about `fixedHeight` or `fixedWidth` on them. Routes, navigation, bindings, forms and filters are checked on each board by itself, and every finding names the board's file. `widget.py` prints a fixed-size widget's cell count for both boards. A fixed-size widget whose tile spans the whole width (or height) of the grid is no longer asked for `fixedWidth` (or `fixedHeight`).
- The board validator refuses a URL parameter named `editor`, `chrome`, `share` or `ticket` in a filter, switch, toolbar, table edit column, form, binding or route: Studio keeps these names for itself in a board's address. `edit`, the usual name for an edit dialog's parameter, stays free.

## 1.1.24 - 2026-11-28

- The `alarms` table has a `deleted` column: a deleted alarm keeps a last row with `deleted` true, as in any entity table. The board validator knows the column, and the skills say to filter on it. The causes of an alarm event are `data`, `reset`, `stopped` and `deleted`.

## 1.1.23 - 2026-11-28

- Apps and boards can read the project's alarms: every project has the built-in app `alarms`, with the tables `alarms` (the current state of each alarm with the latest filter) and `alarm_events` (one row per status change, with its cause, the device and the row that caused it). `ironflock-templates` shows how an app consumes it (`consumes`, `provider_app: alarms` on a board, the SDK's cross-app connection) and its columns; the board validator checks bindings to both tables like the app's own, and reports a write to them, since only the platform writes alarms. The template schemas describe `alarms` and say that `*` includes it. `ironflock-data` and `ironflock-fleet` answer questions about past alarms from `alarm_events` with SQL.

## 1.1.22 - 2026-11-27

- Boards can take photos with a form: widget-form's media field (widget-form 2.3.0 and later) stores several photos per save, each resized to a JPEG, as rows of a photo table linked to the record, optionally with where and when each was taken. `board-forms.md` shows the photo table, the files namespace and the two forms (a report with photos, more photos for an existing record), and the board validator checks the namespace (it must take `image/jpeg`), the accepted image types, the photo table's columns and their types, the link to the record and the photo ID's entity key. The widget skill documents the `media-data-submit` event Studio handles for it.
- Widgets can load a large part that only some configs need on demand: a module loaded with `import()` becomes a chunk next to the bundle, and Studio now imports the bundle by its path in the package, so the chunk is found. The widget skill says when a chunk pays and what it must not do (widget-markdown's code highlighter is the example), and `check_widget.py` follows the chunks in `dist/`: it reports an entry that cannot load alone, a chunk that is missing or imports the entry, and a chunk import that Studio's import map does not provide.
- Every widget takes `lit` from Studio's import map, and `check_widget.py` warns about one that bundles it.
- `check_widget.py` measures a widget's schema and default config as compact JSON, as the IronFlock AI now loads them. widget-form with its media field is about 40,000 of the 60,000 characters and no longer reported as too large.

## 1.1.21 - 2026-11-27

- The plugin directory's check no longer reports the IronFlock plugin as reading the environment and sending it off the machine. Lines in the skills that began with words such as "set" or "export" read to it like shell commands; they are wrapped differently and say the same.

## 1.1.20 - 2026-11-27

- The plugin directory's check no longer reports the IronFlock plugin as sending a credential off the machine. The first pass yield formula in `ironflock-production-figures` read to it like a password-manager command; the formula is worded differently and means the same.

## 1.1.19 - 2026-11-27

- Installing the IronFlock and IronFlock Appliance plugins no longer shows a warning about an unrecognized `privacyPolicyUrl` key. The plugin manifests no longer carry it; the IronFlock README still links the privacy notice.

## 1.1.18 - 2026-11-27

- The widget catalog lists the Toolbar widget, so agents can choose it for a bar of commands, modes, set points or view filters. 1.1.17 added its support before the widget was on npm, when the catalog could not be built for it yet.

## 1.1.17 - 2026-11-26

- Boards can use the new Toolbar widget (`widget-toolbar`): buttons, switches, sliders, choice groups and dropdowns in one bar, each writing its value into a table column and/or setting a URL parameter. The board validator checks the tables and columns its tools write, and a widget that filters on a toolbar's URL parameter is no longer reported as having no source.
- Widget repositories keep their agent guide in `AGENTS.md`, which Claude Code and Codex both read. `check_widget.py` checks `AGENTS.md` instead of warning that `CLAUDE.md` is missing, and asks a repository still on `CLAUDE.md` to rename it. `new_widget.py` creates `AGENTS.md` with the working agreements, plus the settings that enable the IronFlock plugins in Claude Code and Codex.

## 1.1.16 - 2026-11-26

- Building the working copy and looking at the development board need the cloud IDE running. When it is not, Claude passes on the platform's message: open the app in DevStudio, or build a pushed branch. A checkout on a laptop is never built as a working copy.

## 1.1.15 - 2026-11-25

- The plugins moved to `IronFlock/ai-plugins` on GitHub. Add the marketplace with `/plugin marketplace add IronFlock/ai-plugins` (Claude Code) or `codex plugin marketplace add IronFlock/ai-plugins` (Codex). The old address `IronFlock/agent-skills` keeps working, so installed plugins need no change.

## 1.1.14 - 2026-11-25

- The board validator checks edit and delete dialogs opened from a list. It warns when a table's edit column has no URL parameter for its buttons, when no form or widget reads that parameter, when a form opens on a parameter no column sets, and when the form's fields do not show the chosen record.
- The board validator no longer warns about widgets filtered by a switch's URL parameter, and it warns about a switch that sets a URL parameter no widget reads.

## 1.1.13 - 2026-11-25

- The connection skill explains how to select appliance projects for cloud MCP and check a write after an interrupted connection.

## 1.1.12 - 2026-11-24

- In the hosted IDE, “build the app” builds the open working copy on a development device. App logs and status use its DEV run, and build logs follow the device build.

## 1.1.11 - 2026-11-24

- Board templates now guide authors to pad short status pills, wrap explanations, and fit figures to the tile. Related readings share space, and dropdown and calendar filters use compact widths and can blend into the board background.

## 1.1.10 - 2026-11-23

- The CLI skill explains how to sign in to an appliance from a headless terminal using a code and a second device on the LAN.

- **2.0 migration.** The IronFlock connection signs in to the cloud through the browser. Update the plugin and select IronFlock in Claude Code’s `/mcp` or Connect in the plugin’s Connectors tab in Claude chat or Cowork. Review the permissions in Studio.
- If your previous plugin address pointed to an appliance, install the optional `ironflock-appliance@ironflock` plugin in Claude Code, enter its full HTTPS MCP address, and sign in to the appliance. Cloud and appliance sign-ins are independent. The old `api_url` and `api_key` plugin settings are no longer read. You can delete the old key in Studio once you have checked that no script or separate client still uses it.
- For a paired online appliance reached through the cloud, Claude identifies the instance before using its projects or changing a device. This requires an instance that supports and allows cloud access.

## 1.1.9 - 2026-11-23

- Fleet operations use API 2.2.0's `read_app_tool` for developer-marked reads
  and explain changing or unmarked tools before asking for confirmation.
  A refused read is never retried automatically through the changing endpoint.
  Connection guidance explains the separate `apptools:read` and `apptools:write`
  scopes and the read-only preset. The bundled tool catalogue now follows the
  published API 2.2.0 release.

## 1.1.8 - 2026-11-23

- The template validator warns when tools in different agents or in the same
  agent call the same topic with different markings. Equivalent default hints
  do not cause a warning. Template instructions now require titles and markings
  on every topic tool, with eval cases for read, additive and destructive tools.

- A tool in an app's `ai-template.yml` can carry a `title` and `annotations`:
  the four hints of the Model Context Protocol (`readOnlyHint`,
  `destructiveHint`, `idempotentHint`, `openWorldHint`) with its meaning and
  defaults, so that a client can tell a tool that only reads from one that
  changes something. The bundled ai-template schema has them, and
  `references/app-templates.md` explains each hint and when to set it. The
  validator reports annotations on a `delegate:` tool (error), and warns
  about `destructiveHint` or `idempotentHint` next to `readOnlyHint: true`,
  a `topic:` tool without `readOnlyHint` (it then counts as changing
  something and possibly destructive) and `readOnlyHint: false` without
  `destructiveHint` (it then counts as destructive). The starter app's
  `current_reading` tool has a title and is marked read-only.

## 1.1.7 - 2026-11-22

- The app skill has an agent look at the board it built or restyled
  (`references/board-look.md`), with
  `get_dev_dashboard_image` (the app in development, cloud only) or
  `get_dashboard_image` (an installed board; both need API 2.1.2): after a
  new board or a change to a whole page, not after a change to one widget. It
  fixes each widget the report lists as not drawn, runs the five checks on
  the picture and corrects in one round, and tells the user when no picture
  could be had.

## 1.1.6 - 2026-11-22

- Five more looks for boards beside `control-room`, `office` and
  `daylight`: `night-shift` (dim rooms at night, only the alarm bright),
  `showroom` (boards shown on a meeting-room screen or projector),
  `scada-grey` (panels beside grey plant operator screens), `portal` (boards
  embedded in a customer's web portal, in its brand colour) and `lobby`
  (glass tiles over a dark picture the user supplies, with its limit
  stated). Each has its style values, state colours, series colours and
  Delete red, all computed for contrast. The question about the look offers
  at most four viewing situations; `portal` and `lobby` are not among them:
  the user names the brand colour or the picture's address instead. A brand
  colour's label is chosen for contrast, and a brand colour in the hue of a
  state (red, amber, green, or teal where the look's ok is teal) never
  frames the tiles.
  `just test` checks every preset's contrast and style against the board
  schema (`tests/preset_checks.py`).

## 1.1.5 - 2026-11-22

- The app skill points a coding agent to Anthropic's `frontend-design` plugin
  for the design of web pages an app serves itself.
- A board's look: when nothing in the request, the conversation, the app or a
  brand shows who looks at the board and where, light or dark and the brand
  colours, the agent asks the user once, with the presets as choices, and
  takes `office` when the user leaves it open. It says which preset it took
  and why.
- `ironflock-templates` has five checks to run once on a finished or restyled
  board before reporting it (first impression, usability, hierarchy,
  consistency, accessibility), with one round of corrections
  (`references/board-critique.md`, adapted from Anthropic's design plugin
  under the Apache License 2.0; its notice is in the skill's folder).
- Charts on boards: `references/board-charts.md` has the chart rules (chart
  or card, the order of a ranking, scales, how many series, titles and axis
  labels, series colours per preset that hold for colour-blind readers),
  each mapped to the widget setting that applies it; adapted from the data
  plugin's data-visualization skill (Apache 2.0). Series colours are set per
  preset instead of taken from the theme, whose dark theme draws the first
  series red, and a restyle recolours them.
- Boards people act on: `references/board-interaction.md` has the words of
  buttons, forms, delete confirmations, switches, messages and empty tiles,
  touch sizes on tablets and the contrast of controls; adapted from the
  design plugin's ux-copy and accessibility-review skills and the writing
  part of the frontend-design plugin (Apache 2.0). A state shows its word
  beside its colour, text is sized for the viewing distance, the Delete
  button takes the preset's alarm red, and its dialog says what the delete
  does in a section entry (a dialog does not show `subTitle`); the starter
  app follows this.
- `ironflock-production-figures` knows the figures of ISO 22400 and VDMA
  66412 beyond OEE (`references/iso-22400-figures.md` with its SQL): ask
  for the setup ratio (Rüstgrad), technical, allocation or utilisation
  efficiency, first pass yield or the scrap and rework ratio of a machine,
  or which of the standards' figures your data supports.
- Machine builders can ask for the technical availability of their machines
  at customers by VDI 3423, counting only the machine's own faults, and
  compare it with an agreed value (`references/technical-availability.md`
  with its SQL).
- Packaging, filling and bottling lines whose machines report PackML states:
  ask for OEE and stops from those states, line stops by the machine that
  caused them, starved and blocked time, and how a state counts
  (`references/packaging-lines.md` with its SQL; DIN EN 415-11, which
  replaced DIN 8743, and the Weihenstephan Standards named).
- Semiconductor tools with SEMI E10 states: ask for uptime, utilization,
  tool availability, MTBF in productive time and E79 equipment efficiency,
  each with its denominator (`references/semiconductor-equipment.md` with
  its SQL).
- Failures and repairs: ask for the failure count and rate, MTBF, MTTR,
  restoration times, reliability, or planned against unplanned
  maintenance, in the terms of EN 13306, EN 15341 and IEC 60050-192, and
  what machine data cannot show about them
  (`references/maintenance-reliability.md` with its SQL).
- Energy from meters: ask for energy in kWh from counters or power
  readings, energy per part, energy by machine state, base load, load
  profile and peaks, a baseline against output and whether a measure saved
  energy, as ISO 50001 and ISO 50006 describe indicators and baselines
  (`references/energy-performance.md` with its SQL).
- Process quality: ask for a control chart with limits from a baseline, its
  signals and where a process changed, and the capability indices Cp, Cpk,
  Pp and Ppk, as ISO 7870 and ISO 22514 describe them
  (`references/process-quality.md` with its SQL); the drift check of
  `references/root-cause-checks.md` points there.
- `references/oee.md` and `references/downtime-losses.md` name the ISO 22400
  figures they correspond to, as publicly described, and where they differ
  on purpose; they never say a figure conforms to a standard. The rough MTTR
  of the downtime ranking points to the exact one in
  `references/maintenance-reliability.md`.
- Fixed: amounts per period (COUNT, SUM) need a fixed time bucket; the rows
  of a transform reach a widget in reverse order; the "New" button needs
  about 7 × 7 cells; the example board puts the states first and passes its
  own references.

## 1.1.4 - 2026-11-21

- Both plugins have an icon, and `ironflock` names IronFlock's privacy
  notice, in its README and as `privacyPolicyUrl`.

## 1.1.3 - 2026-11-21

- Each plugin has a README of its own, in its folder: what the plugin does,
  what to ask, how to set it up, what it needs, and what it sends, runs and
  fetches.

## 1.1.2 - 2026-11-21

- `ironflock-production-figures` computes its figures correctly in cases
  where it reported wrong ones with confidence: OEE pooled over machines or
  products with different ideal cycle times (quality is now weighted by
  ideal cycle time, so the three parts multiply to the OEE); a machine
  without data or without an input no longer stays in a pooled sum; run
  time, stops and parts count only inside the planned production time, so
  a machine that runs through a break no longer looks better; micro-stops
  are counted as run time as the text says; stops of different stop states
  in a row are one stop, a gap in the data ends a stop, and a stop across
  the start of a period keeps its true start and is counted once; a part
  counter no longer counts an operator's correction, a small jitter, a NULL
  reading or two readings at one time as parts, and a jump to a preset value
  is flagged instead of counted; ratios of whole seconds are no longer 0;
  two states at one time stamp are found and the stop keeps the time; a
  machine stopped for longer than a month still shows as stopped. The German
  term for run time is Hauptnutzungszeit (not Betriebszeit), the ideal cycle
  time is the ideale or theoretische Zykluszeit (a "Soll" value is asked
  about, since it is often the planned one).
- More of the same: a shift in which a machine stood still all the time
  counts as zero parts instead of making the day's OEE not computable; all
  parts and OEE are computed over the planned time that has state data, and
  the time left out is reported beside them; a stop that begins just before
  the end of a period is judged by its whole length, not taken for a
  micro-stop; a shift plan with overlapping shifts or a break outside its
  shift is reported before any figure, and running outside the plan is
  reported apart; quality is still given (by count, said so) when the ideal
  cycle time is missing; a part counter's doubtful steps (a reset, a
  correction, a burst) are counted both ways and reported as a range to ask
  about; a transform refreshed every few minutes no longer reads the whole
  history.
- And: the state at the start of a period is looked for a week back, longer
  than a weekend, so a machine stopped since Friday no longer shows a
  Monday availability of 100%, and a check says when the look-back was too
  short; pooled figures, TEEP and the loss ladder all use the planned time
  that has state data, as the single figures do; parts counted while the
  state was unknown are kept out of performance and reported apart; pooled
  quality falls back to good / total for one product, flagged; a shift whose
  state values are all unmapped is named as such, not as missing data.

## 1.1.1 - 2026-11-20

- New skill `ironflock-production-figures` in the `ironflock` plugin: OEE
  with availability, performance and quality always shown apart, TEEP,
  stops and downtime ranked by minutes and by count, MTTR, MTBF and losses,
  computed in SQL from the rows machines write, and the checks that find
  out why a machine or line stopped, slowed down or made scrap (safety
  first, drift, clustering against a base rate, what changed before, ranked
  causes). Claude asks for what the data does not hold, such as the planned
  time or the ideal cycle time, instead of assuming it, and reports each
  figure with its inputs and period. It works for questions to an instance
  and for an app's transforms and board; `ironflock-data` and
  `ironflock-templates` point to it. Its domain knowledge incorporates
  material adapted from Anthropic's claude-for-manufacturing plugin
  (Apache License 2.0; the three adapted references carry the notice, and
  the licence text travels with the skill).

## 1.1.0 - 2026-11-20

- `ironflock-templates` keeps its board design rules in three references of
  their own: `board-design.md` (the brief, what goes where, one colour for one
  meaning, the look and its three presets), `board-route-tree.md` (the pages
  and routes) and `board-assets.md` (boards that manage assets). The file
  format is split by task as well: `board-bindings.md`, `board-navigation.md`,
  `board-forms.md`, `board-layout-style.md` and `board-markdown.md`, while
  `board-template.md` keeps the basics and the checklist and says which
  references a task needs. Claude reads only those, so a small board change
  is faster and costs fewer tokens. The rules are
  unchanged, with a few additions: a menu placeholder must not share its name
  with a URL parameter a filter sets, a sub-asset route may come from a
  transform only when the table cannot get the parent's key, and a back button
  with an empty route goes one level up, not back in the browser.
- `ironflock-connect` knows that appliances offer the connection from
  IronFlock 1.6.66 on, with keys from the appliance's own Studio, that the
  computer must trust the appliance's certificate, and how to switch the
  plugin between the cloud and an appliance.

## 1.0.0 - 2026-11-20

- Two plugins in the `ironflock` marketplace instead of one. `ironflock` is
  for operating IronFlock: the connection to your instance and the skills
  `ironflock-connect`, `ironflock-fleet`, `ironflock-data` and `ironflock-cli`,
  plus `ironflock-dev-moved`, a short skill that tells people who build apps
  to install `ironflock-dev`. `ironflock-dev` holds the skills
  `ironflock-templates` and `ironflock-widgets` and needs `ironflock`, which
  Claude Code installs with it.
- If you had `ironflock@ironflock` enabled, install `ironflock-dev@ironflock`
  to keep the two skills. They are now invoked as
  `/ironflock-dev:ironflock-templates` and `/ironflock-dev:ironflock-widgets`.
- The plugins have versions now. An installed plugin updates when a new
  version is released. A new install gets the content of the main branch,
  which may hold changes that are not released yet.
- `ironflock-templates` checks an installed release of the app on its devices
  through the `ironflock` plugin's connection: its state, whether its data
  arrives, the app's log and the device's log.
- The `ironflock` plugin connects Claude Code to IronFlock: it declares
  IronFlock's MCP server and asks, when you install it, for the API address
  (`https://api.ironflock.com` by default, `https://api.<domain>` for an
  appliance) and your API key, which Claude Code keeps in the system's secure
  credential store. Change them with `/plugin configure ironflock@ironflock`.
- New skill `ironflock-connect`: how to connect Claude to IronFlock in Claude
  Code, in the Claude app (chat on the web, on the desktop and on a phone) and
  in Cowork, where you add IronFlock as a custom connector with your key as a
  request header; how to create the key in Studio, check the connection, and
  what to do when it fails; and what a key lets Claude do.
- The README has a section "Connect to IronFlock" with the same steps in
  short.
- New skill `ironflock-fleet`: look after a fleet through IronFlock's MCP
  tools. It shows which devices are online and which apps run where, finds out
  why a device or an app does not work in a fixed order and reports the cause in
  plain words, and covers alarms, the apps' own tools and installing, updating,
  stopping and removing apps. Claude reads before it changes anything and asks
  before every change.
- New skill `ironflock-data`: answer questions from a project's data. Claude
  reads the project's tables first, queries with a time range and aggregates in
  SQL, reads the files apps store, and saves a custom transform for a board
  only after you agreed.
- `ironflock-fleet` and `ironflock-data` need version 2.0.0 or later of the
  IronFlock API service.
- New skill `ironflock-cli`: machine work with the `ironflock` command, in a
  client that has a shell (Claude Code). It connects a machine as a new device,
  logs in with an API key from a file or a pipe (never on a command line or in
  the chat), and checks a machine with `status` and `doctor`. Claude asks
  before it installs the agent, deletes a device or works on another machine
  with `--host`, and never prints a `.flock` file, which holds a device's
  credentials. No other skill depends on it.
