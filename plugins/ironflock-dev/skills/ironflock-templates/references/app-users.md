# Users and sign-in

How an app knows who its users are. An app has two ways, and takes one of them:
IronFlock accounts, or a sign-in of its own. Settle it in the interview
(app-architecture.md, "Understanding the app first"), because the board, the ports
and the tables follow from it.

## Contents

- [Two ways to identify users](#two-ways-to-identify-users)
- [IronFlock accounts](#ironflock-accounts): who saved a row, roles, the app's own pages
  - [A link that invites a person](#a-link-that-invites-a-person): `/invite`
  - [Telling the app who was invited](#telling-the-app-who-was-invited): its table
  - [Who is signed in on the app's own page](#who-is-signed-in-on-the-apps-own-page): the SDK function, an example, the rules
  - [Names of the app's users](#names-of-the-apps-users): from account ids to names
- [The app's own sign-in](#the-apps-own-sign-in): the port is Public, the app checks everything
- [What to write down](#what-to-write-down): the design and the README

## Two ways to identify users

| | A: IronFlock accounts | B: the app's own sign-in |
|---|---|---|
| Who the user is | the signed-in IronFlock account | whatever the app decides: its own users, passwords, a company login |
| The app's board | every save carries the account id | open only to people with an IronFlock account, so it is not the surface for the app's own users |
| The app's own pages | behind the private tunnel; the SDK tells the app who is signed in | on a port that is switched Public; the app checks every request itself |
| New users | the `/invite` link, or an invitation into the project | the app's own business |
| Roles | the app's own, kept in its tables | the app's own |

A fits an app whose users work on its board. B is for users who are to have no
IronFlock account. It means that the app does all of the authentication itself, and
that these users never see the board.

## IronFlock accounts

- **Who saved a row** is in its `authid`: the platform stamps the account id of the
  signed-in person on every row they save on the board. A filter with
  `IS CURRENT USER` shows people their own rows or their own record
  (board-bindings.md, "Filters").
- **`authid` says who the person is, not what they may do.** Roles are the app's own.
  Keep them in a table keyed by the account id, and check them in the app's code
  before it acts on a row. A hidden button stops nobody. When the code refuses
  something, it can tell the person (app-architecture.md, "Answering what the board
  writes").
- **No browser may be able to write the roles.** A table that a widget of the board is
  bound to can be written from the browser of every person who can use the app, with
  or without a form. So make the table with the roles `private: true`, let only the
  app's code write it, and show it on the board through a private transform over it,
  never bound directly (app-templates.md, "data-template.yml"). This is the exception to
  the rule that a list reads the entity table itself: the code calls `refresh_transform`
  after each change, so the board still follows at once. What an admin changes on the
  board, such as a person's role, is a request in a table of its own ("Answering what the
  board writes"): the code checks the row's `authid` against the roles, and only then
  changes them.

  The `{latest: true}` filter does not work on a transform, so its SQL picks each person's
  newest row with `DISTINCT ON`. Everybody who can open the board can read the transform's
  rows, so it holds the account id and the role, and nothing else:

  ```yaml
  tables:
    - tablename: member_roles            # only the app's code writes it
      description: The role of each person in the app.
      private: true
      maintainLatestFlagFor: [account_id]
      columns:
        - {id: tsp, name: Timestamp, description: Time of the change (UTC), dataType: timestamp}
        - {id: account_id, name: Account, description: Account id of the person, dataType: string}
        - {id: role, name: Role, description: Role of the person in the app, dataType: string}
  transforms:
    - tablename: current_roles           # the board binds this one
      description: The current role of each person.
      private: true
      materialize: true
      schedule: "*/5 * * * *"
      sql: >
        SELECT DISTINCT ON (account_id) account_id, role
        FROM member_roles
        ORDER BY account_id, tsp DESC
      columns:
        - {id: account_id, name: Account, description: Account id of the person, dataType: string}
        - {id: role, name: Role, description: Current role of the person, dataType: string}
  ```

  With it, a menu shows an entry to some roles only (board-navigation.md, "Entries for some
  people only").
- **The app may still ask for more**, for example a PIN on a shared terminal. The way
  in stays the IronFlock sign-in.
- **No account without an e-mail address.** People who have none work with a shared
  account on the terminal, and with a name and a PIN inside the app.
- **The app's own pages** sit behind the private tunnel, which opens only for people
  who are signed in to IronFlock and have access to the device. Somebody who may
  only open the app's board cannot open them: invite people who need these pages into
  the project. The app can read who is signed in on them
  ([below](#who-is-signed-in-on-the-apps-own-page)). On the device's own network the tunnel
  does not protect them, and nobody is signed in there (app-architecture.md, "Web UIs on
  the device").

### A link that invites a person

`/invite` is a reserved board link, like `/close`: an action, not a page. Any link of a
widget can lead there, such as a menu entry or a navigation button:

```yaml
- {label: $str:Invite, iconName: $str:person_add, route: '$str:/invite?table=invited_people'}
```

It opens a dialog in which a person types an e-mail address:

- **The address gets access to the app**, the "Use App" right. Where it has an account
  already, that is all, and the person can open the app at once.
- **For an address without an account it creates a normal IronFlock account.** The
  person gets an e-mail, signs up with that address, and can then open the app.
  The account is theirs, usable everywhere in IronFlock. The inviter cannot set its
  password or delete it, but can take the access to the app away at any time.
- **Who can invite:** the project's owner and people with the "Share" right on the app.
  Anybody else is told that they cannot.
- **Only on the board of an installed app.** On the development board the dialog says
  so, which is no mistake of the app. A board made in Board Studio belongs to no app
  and cannot invite.
- **What an invited person can open:** without being a member of the project, this board
  and nothing else. Where the app serves pages of its own, tell its admins, on the
  board or in the README, to invite the person into the project instead.
- **They can chat with the app's own agents** on this board, but only so many messages and
  conversations an hour and a day (board-template.md, "AI chat tiles").
- **Never name a page or route of the board `/invite`.** With a page of that name at its
  root, the board opens the page, and the link invites nobody.
- Write exactly `/invite` or `/invite?table=<table>`; `/invite/` is no such link.
- **It needs an IronFlock release that knows the link.** An older one opens the board's
  home page instead.

### Telling the app who was invited

With `?table=<table>`, Studio saves one row into that table of the board's own app after
the invitation, the way a form of the board saves a row:

| Column | Type | Value |
|---|---|---|
| `account_id` | string | the account id of the invited person: what `authid` will be on the rows they save |
| `email` | string | the address that was typed |
| `invited` | boolean | true when the account is new and waits for the sign-up, false when the person had one |

```yaml
- tablename: invited_people
  description: One row per invitation, written by the board's Invite entry. The app makes its user record from it.
  private: true
  maintainLatestFlagFor: [account_id]
  columns:
    - {id: tsp, name: Timestamp, description: Time of the invitation (UTC), dataType: timestamp}
    - {id: account_id, name: Account, description: Account id of the invited person, dataType: string}
    - {id: email, name: E-mail, description: Address the person was invited with, dataType: string}
    - {id: invited, name: Invited, description: Whether the account is new and waits for the sign-up, dataType: boolean}
```

- **The table is private** (`private: true`), because it holds e-mail addresses. Its name
  has at most 63 characters: lower-case letters, digits and `_`, no digit in front.
- **A widget on the board has to use the table**, for example a widget-table that lists the
  invited people. A board writes a private table only when a widget on it uses it; without
  one the person is invited, but the app never hears of it. A transform over the table
  does not count, so bind the widget to the table itself.
- **Such a board gets no public share link.** Whoever can open the board can read all of
  the table's rows (app-templates.md, "data-template.yml"), and with a share link that
  is everybody who has the link. Say so in the README.
- **The app checks who invited.** The row comes from the inviter's browser, like every row
  of a form. Only its `authid`, the account of the person who invited, is vouched for by the
  platform. Before the app's code makes a user record or gives a role, it checks
  that this account may manage the app's users.
- **The person's name is not in the row:** before the sign-up they have none. Afterwards the
  app can ask for it ([Names of the app's users](#names-of-the-apps-users)).
- The app follows the table like any other the board writes (app-architecture.md,
  "Following what the board writes") and keeps its users and their roles in a table of its
  own, so that each table has one writer.

Without `table` the dialog invites and saves nothing. The app then meets the person at
their first save.

The validator checks the link: that the table exists, has the three columns and is
private, that a widget uses it, and that no page of the board has the link's name.

### Who is signed in on the app's own page

A page the app serves itself on an http or https port can read who opened it. The private
tunnel adds a signed proof of the account to each request, and an SDK function checks it:
`await flock.get_signed_in_account(request.headers, 8080)` in Python,
`await flock.getSignedInAccount(req.headers, 8080)` in JavaScript. It returns the account id
as a string, the same value as `authid` on the rows this person saves on the board, or
`None` / `null` when nobody is signed in.

**Needs `ironflock` 1.13.0 and IronFlock 1.7.56, both or later.** Raise the version in
`requirements.txt` or `package.json` when an older app names an older one. Go and .NET do not have
this function: let a Python or JavaScript service of the app serve such a page.

**Nobody is signed in** for a visitor from the plant network, on a port that is switched
Public, before the app is connected, and on a platform that signs no proofs. That is a
normal state, not an error. Such a visitor sees only what everybody who can reach
the page may see, and the app refuses them what only a signed-in person may do.

The proof holds the account id and nothing else. For the name, ask the function in
[Names of the app's users](#names-of-the-apps-users). This page greets the person by name.
In Python, in the starter's `main.py`, where `flock` is the app's `IronFlock` and this `page`
takes the place of the starter's:

```python
import html
import os
import time

from aiohttp import web

UI_PORT = 8080  # the port in .ironflock/port-template.yml
# Only the boards may show the page in a frame: in the Studio the device belongs to, and in
# the cloud's Studio, through which the boards of an appliance can be opened too.
FRAMES = " ".join(filter(None, ["frame-ancestors 'self'", os.environ.get("STUDIO_URL"),
                                "https://studio.ironflock.com"]))
names: dict[str, tuple[str, float]] = {}  # account id -> (name, when to ask again)


async def name_of(account: str) -> str:
    """The person's name, only to show it. Empty when there is none."""
    name, ask_again = names.get(account, ("", 0.0))
    if time.monotonic() >= ask_again:
        wait = 3600
        try:
            people = await flock.get_user_names([account])
            name = (people[0]["firstname"] or people[0]["username"]) if people else ""
        except Exception as error:  # the page works without the name
            print(f"No name now: {error}")
            wait = 60
        names[account] = (name, time.monotonic() + wait)
    return name


async def page(request: web.Request) -> web.Response:
    account = await flock.get_signed_in_account(request.headers, UI_PORT)
    if account is None:
        text = "Nobody is signed in."
    else:
        text = f"Hello {html.escape(await name_of(account)) or 'there'}!"
    return web.Response(text=f"<!doctype html><p>{text}</p>", content_type="text/html",
                        headers={"Content-Security-Policy": FRAMES})
```

In JavaScript, on Node.js 22.3 or later, as a whole program (an ES module: `server.mjs`, or
`"type": "module"` in `package.json`):

```js
import { createServer } from "node:http";
import { IronFlock } from "ironflock";

const UI_PORT = 8080; // the port in .ironflock/port-template.yml
const FRAMES = `frame-ancestors 'self' ${process.env.STUDIO_URL ?? ""} https://studio.ironflock.com`;
const flock = new IronFlock();
const names = new Map(); // account id -> { name, askAgain }

const escapeHtml = (text) => text.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

// The person's name, only to show it. Empty when there is none.
async function nameOf(account) {
  const known = names.get(account);
  if (known && Date.now() < known.askAgain) return known.name;
  let name = known?.name ?? "";
  let wait = 3_600_000;
  try {
    const [person] = await flock.getUserNames([account]);
    name = person ? person.firstname || person.username : "";
  } catch (error) { // the page works without the name
    console.warn("No name now:", error);
    wait = 60_000;
  }
  names.set(account, { name, askAgain: Date.now() + wait });
  return name;
}

createServer(async (req, res) => {
  const account = await flock.getSignedInAccount(req.headers, UI_PORT);
  const text = account ? `Hello ${escapeHtml(await nameOf(account)) || "there"}!` : "Nobody is signed in.";
  res.setHeader("Content-Security-Policy", FRAMES);
  res.setHeader("Content-Type", "text/html; charset=utf-8");
  res.end(`<!doctype html><p>${text}</p>`);
}).listen(UI_PORT, "0.0.0.0");

process.on("SIGTERM", () => process.exit(0)); // so that stopping the app is quick
await flock.start();
```

Rules for such a page:

- **Check every request**, also those of the page's API. Never keep the account for the next
  request, and make no login cookie of your own from it: the person at a shared terminal
  changes.
- **A websocket is checked once**, with the headers of its upgrade request. Close it after
  about an hour and let the page connect again, because a sign-out does not end it.
- **Read the account only from the function**, never from the header itself. On the plant
  network anybody can send any header.
- **Give the function the port as port-template.yml declares it**, never one taken from the
  request, and the headers as they are, not a copy as a `dict`.
- **Never change anything on a `GET`.** A link on another website can cause one in the
  person's name.
- **Forbid other sites to frame the page**, with the `Content-Security-Policy` header of the
  examples. Without it, another site can make people click on something they do not see.
- **Serve the page and its API on one port.** Requests from the page to another port of the
  app carry no proof.
- **Never log, store or pass on the header**, and never send it back to the page. It is no
  unique number either. A web server of your own in front of the app's code hands it on
  as it is.
- **The account says who it is, not what they may do.** Check the app's own roles, as for a
  row the board saves.
- **Rows the app's code writes for this person** have the device's `authid`, not theirs. Write
  the account id into a column of its own, of the type `string`.
- In Python, call the function on the event loop the `IronFlock` runs on. From another
  thread, such as a Flask view, use
  `asyncio.run_coroutine_threadsafe(flock.get_signed_in_account(request.headers, 8080), loop).result()`.

When nobody is signed in although the page was opened through the tunnel, look at the app's
log: the SDK writes the reason there now and then. One reason is a device whose clock is
more than one minute behind or three minutes ahead.

### Names of the app's users

The app knows people by their account ids: the `authid` of the rows they saved, or the person
signed in on its page. The SDK gives the names for them, from `ironflock` 1.13.0 with
IronFlock 1.7.56 on:

| Language | Call | A person's entry |
|---|---|---|
| Python | `await flock.get_user_names(["17", "18"])` | a dict with `account_id`, `username`, `firstname`, `lastname`, `pending` |
| JavaScript | `await flock.getUserNames(["17", "18"])` | an object with the same fields |
| Go | `ifl.GetUserNames(ctx, []string{"17", "18"})` | `AccountID`, `Username`, `Firstname`, `Lastname`, `Pending` |
| .NET | `await ironflock.GetUserNamesAsync(["17", "18"])` | `AccountId`, `Username`, `Firstname`, `Lastname`, `Pending` |

- **It answers only for people who can open the app**, and with names only, never with an
  e-mail address. An id without an entry is no error: the account cannot open the app, was
  deleted or never existed. So hand over the `authid` values of the rows as they are,
  those of devices too. The entries come in no particular order: match them by the id.
- **Every name can be empty.** `pending` is true while an invited person has not signed up, and
  all their names are empty until then. Have a text for a person without a name.
- **A name is for showing.** It never decides who somebody is or what they may do: that is the
  account id. People can change their names.
- **Keep the names in a table of the app** when it needs them often, for example in a column
  beside the role, written by the app's code only. A board shows names from there. The SDK
  keeps none. Ask when the app meets an id it does not know, and again now and then, because
  names change and people lose access.
- **Not on every page view.** The platform takes 120 calls a minute from one app in a project,
  all its devices together. One call can ask for many ids.
- **The call can fail**, for example at that limit, or on a platform or with a device agent that
  is too old for it. Go on without the name and ask again later.
- In the Playground project of the IronFlock cloud, which every new user can open, the answer is
  always empty. An app that is shown there has to work without names.

## The app's own sign-in

The app brings its own users and its own sign-in page, and does all of the
authentication. Tell the user what that means before you build it:

- **The port has to be switched Public.** The private tunnel lets only people through who are
  signed in to IronFlock and have access to the device. A person who has only the app's
  own login never reaches the app's sign-in page.
- **Then nothing stands in front of the app.** Anybody can reach the port. The app
  authenticates at its own surface: every request and every websocket, not only
  the sign-in page. A route without a check, such as an API call the page makes or a file
  it loads, is open to everybody.
- **It cannot use the tunnel with the IronFlock sign-in**, and the two ways do not mix on one
  port. On a Public port the SDK's function for the signed-in person finds nobody.
- **The board is not the surface for these users**, because it opens only for people with an
  IronFlock account. Build what they need into the app's own pages. The people who run the
  app can still use the board, with their IronFlock accounts.
- **A template cannot declare a port public.** A person with the "Manage network" right on
  the device switches it, per device, in Studio. So the README tells the installer to
  switch the port Public, and names the port.
- **In a development run** the developer switches the port Public too, to try the sign-in out
  before a release. That takes the "Develop" and the "Manage network" right on the
  device, both. The switch keeps its setting from run to run until somebody
  switches it back.

Passwords go into a `secret: true` column and are compared with `verify_secret`
(app-architecture.md, "Where each kind of data goes"), never into a plain one.

## What to write down

- **`design/architecture.md`**, "Users and sign-in": which of the two ways the app takes and why,
  its roles, who the first admin is, where the roles are kept and which code checks
  them, and how a new user gets in. Where a page of the app's own reads who is signed in:
  what it does with that, and what a visitor from the plant network gets.
- **`README.md`**, for the people who install the app. With IronFlock accounts: who invites
  people and where, and that somebody who needs the app's own pages is invited into the
  project. With the app's own sign-in: which port to switch Public, on each device, and
  that a person with the "Manage network" right does it.
