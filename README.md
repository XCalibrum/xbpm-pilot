# XBPM Pilot

An add-on for [XBPM](https://github.com/XCalibrum/abpm). Build your own remote controls from buttons, arrange them by
dragging and share them with other people.

Polski opis: [README.pl.md](README.pl.md).

**Requires XBPM 0.5.7 or newer. Sharing with agents needs an XBPM with MCP servers of add-ons.**

## Install

In XBPM open **Settings → Add-ons** and click **Install Pilot**. A server without access to GitHub: download
`xbpm-pilot.zip` from [Releases](https://github.com/XCalibrum/xbpm-pilot/releases) and use **Install from a ZIP file**. Only a server
administrator can install an add-on. **Pilot** appears in the System group of the menu, for users with the remotes permission.

## Use

1. Open **Pilot** and click **New remote**. Give it a name.
2. Drag elements from the palette onto the remote, or click them. A remote has rows, a row has 1 to 6 columns and a
   column holds elements.
3. Elements: arrows, letters A to Z, digits 0 to 9, F1 to F12, space, Tab, Enter, Esc and your own button with a label
   and an icon. An arrow direction and a letter can be used once on a remote.
4. Drag rows and columns by their grips, and elements directly. With the keyboard, arrows move the focused element,
   column or row and Delete removes an element. The cross on an element removes it.
5. Click **Save**.

The list has tiles and a table, search, the letter bar, pages and your own list views.

## Actions

In the editor click an element on the remote. Its settings open on their own page, where you choose its action:

- **Process**: the published process starts with the values and the input text you saved. No AI is used.
- **MCP tool**: one tool is called with fixed arguments, filled in a form built from the tool schema. No AI is used.
- **Instruction for AI**: you choose an agent and write the instruction. A press starts a run of that agent with its
  skills and tools, as the person who pressed, and the run view shows what the agent does.

Do not type passwords, keys or tokens into arguments or instructions. They are saved in the remote.

## Share with agents

Every element can have a **description** (element settings). It is shown as a hint and agents read it.

On the remote's page, in the **AI agents** section, the owner or an administrator with the right to manage MCP servers
clicks **Share with agents**. A server **Pilot: name** appears on the MCP tab. Add it to a skill and the skill to an
agent. Tools of the server: one per button with an action (no arguments, everything it runs is saved in the remote),
`buttons` (what is on the remote) and `status` (state and result of a process or agent started by a button).

An agent presses **with the rights of the person who started it** (an unattended process acts as the owner of the
run). It sees only the buttons that person can press. A button changed during a run does not work until the next run.
XBPM limits the chain length and the number of presses, and in blocking mode a run that has read data from outside
the company cannot press. **Stop sharing** removes the server and detaches it from skills. Button descriptions reach
the agents of the people you share the remote and the server with.

## Run a remote

Click a remote on the list. Only buttons with an action are active. Below the remote you see
what each button runs and what happened after each press: the steps of a process run live, or the MCP call with its
arguments and result. A remote takes the colours of the theme selected in XBPM, and animations respect the reduced motion setting of the system.

## Apps

XBPM Desktop and its browser version show **Pilot** when the server has this add-on enabled and the person has the
remotes permission. There you pick a remote and press its buttons; editing stays in the browser. From an app a button
follows the same rules as the rest of the app: a process has to be available in that app ("Available in"), an agent
needs "Available in the app" and the administrator's switches apply.

The API for apps (OAuth token with the scope `pilots.use`):

```
GET  /api/ext/v1/me                                      features.pilot
GET  /api/ext/v1/addons/pilot/pilots?q=&offset=&limit=   {items: [{id, name, owner_name, buttons, updated_at}], total}
GET  /api/ext/v1/addons/pilot/pilots/{id}                {id, name, ..., rows: [{id, columns: [{id, elements: [
                                                          {id, type, value?, label?, icon?, action}]}]}]}
POST /api/ext/v1/addons/pilot/pilots/{id}/press          {element_id, seen}
GET  /api/ext/v1/addons/pilot/activity/process/{run_id}  {id, name, status, finished, waiting_for_human, error,
                                                          result, steps: [{id, title, kind, status, output, ...}]}
GET  /api/ext/v1/addons/pilot/activity/agent/{run_id}    {id, status, finished, answer, error, tools: [name]}
```

`action` is `null` for a button without one, otherwise `{kind: "process" | "mcp" | "agent", available, reason,
target?, details?, key?}`. `reason` (when not available): `no_access`, `no_permission`, `no_tool`, `not_ready`,
`not_in_app`. Send `key` back as `seen`. The answer of a press is `{kind, target, ok, error?}` with `run_id` (process),
`agent_run_id` (agent), or `arguments` and `result` (MCP tool). Status 409 `pilot.changed` means somebody changed the
button: read the remote again.

## Agents

XBPM agents whose skills give the Builder scope **pages** or **processes** (the XBPM architect among them) can manage
remotes: list, read, create, change and delete them, with tools named `builder_pilot_*`. They act as the person who
runs the agent:

- an agent sees and changes only what that person can, and can set an action only when the person can run it,
- these tools do not press buttons (pressing is done by the shared MCP server of the remote),
- a run that has read data from outside the company (e-mail, web, outside services) cannot set or change buttons that
  have an action, because a person would press them later,
- in a guide conversation the agent changes and deletes only remotes created in that conversation,
- every change is written to the audit log.

This needs an XBPM with agent tools of add-ons. In older versions the add-on works without them.

## Permissions

Roles in XBPM decide who sees **Pilot** in the menu and presses buttons (*Remotes: view and press*) and who creates and
changes remotes (*Remotes: create and change*). By default every role that runs things can view, while process authors,
agent authors, configurators and administrators can also create. A remote is private until its owner shares it with users or groups, or makes it
public. Only the owner and administrators can change or delete it.

A button always runs **with the rights of the person who presses it**. Sharing a remote gives no access to its
processes, agents or MCP servers: without that access the button is inactive. Because someone else can set up a button that you
press with your rights, the run view shows the real process, agent with its instruction, or server and tool of every button, whatever its label
says. Saving a new or changed action requires that the author can run it. If a button changes while you look at the
remote, the press is refused until you see the new target.

## Data

Remotes are kept in SQLite in the add-on data folder of the XBPM server. They survive an update and a removal of the
add-on.

## Development

```
npm install
npm run pack        # web/index.js and dist/xbpm-pilot.zip
npm test            # layout operations of the editor
python -m pytest tests/test_layout.py
```

`tests/test_in_xbpm.py` runs the whole flow inside XBPM (see the file header).

License: [Apache 2.0](LICENSE).
