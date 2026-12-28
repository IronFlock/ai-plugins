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
- [The app's own sign-in](#the-apps-own-sign-in): the port is Public, the app checks everything
- [What to write down](#what-to-write-down): the design and the README

## Two ways to identify users

| | A: IronFlock accounts | B: the app's own sign-in |
|---|---|---|
| Who the user is | the signed-in IronFlock account | whatever the app decides: its own users, passwords, a company login |
| The app's board | every save carries the account id | open only to people with an IronFlock account, so it is not the surface for the app's own users |
| The app's own pages | behind the private tunnel | on a port that is switched Public; the app checks every request itself |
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
- **The app may still ask for more**, for example a PIN on a shared terminal. The way
  in stays the IronFlock sign-in.
- **No account without an e-mail address.** People who have none work with a shared
  account on the terminal, and with a name and a PIN inside the app.
- **The app's own pages** sit behind the private tunnel, which opens only for people
  who are signed in to IronFlock and have access to the device. Somebody who may
  only open the app's board cannot open them: invite people who need these pages into
  the project. On the device's own network the tunnel does not protect them
  (app-architecture.md, "Web UIs on the device").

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
- **The person's name is not in the row:** before the sign-up they have none.
- The app follows the table like any other the board writes (app-architecture.md,
  "Following what the board writes") and keeps its users and their roles in a table of its
  own, so that each table has one writer.

Without `table` the dialog invites and saves nothing. The app then meets the person at
their first save.

The validator checks the link: that the table exists, has the three columns and is
private, that a widget uses it, and that no page of the board has the link's name.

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
  port.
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
  them, and how a new user gets in.
- **`README.md`**, for the people who install the app. With IronFlock accounts: who invites
  people and where, and that somebody who needs the app's own pages is invited into the
  project. With the app's own sign-in: which port to switch Public, on each device, and
  that a person with the "Manage network" right does it.
