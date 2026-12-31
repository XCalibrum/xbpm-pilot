# Changelog

## 0.3.3 (2026-12-31)

- Przycisków udostępniania pilota agentom i odpinania od skilli nie widzi ktoś, kto nie ma do nich uprawnienia.

## 0.3.2
- The chat on the screen (XBPM with screen assistant hooks) can use the list of remotes (search, filters, sorting, pages) and the new remote form. Older XBPM works as before.

## 0.3.1
- Fixed: the list of remotes and the new remote page failed with "La is not a function".

## 0.3.0
- Every element can have a description (element settings). Shown as a hint and in the list of what the buttons do.
- A remote can be shared with AI agents ("Share with agents" on the remote, needs the right to manage MCP servers). It
  becomes an MCP server for skills. Each button with an action is a tool without arguments, plus `buttons` (what is on
  the remote) and `status` (the state and result of a started process or agent). Needs an XBPM with MCP servers of
  add-ons. Changes of the remote show up in the next agent run.
- An agent presses with the rights of the person who started it. It can press nothing that person could not press.

## 0.2.0
- Remotes in XBPM Desktop and in the browser app: pick a remote, press buttons and follow what happens. Needs an XBPM
  with client routes for add-ons. With an older XBPM the add-on works as before, only in the browser.
- From an app a button follows the same rules as the rest of the app: a process has to be available in that app
  ("Available in"), an agent needs "Available in the app", and the administrator's switches apply.

## 0.1.1
- Uprawnienia w rolach XBPM: osobno podgląd i naciskanie, osobno tworzenie i zmiany pilotów. Wymaga XBPM 0.5.7.
- Widok pilota w jednej kolumnie: pilot na górze, pod nim naciśnięcia i opis przycisków.

## 0.1.0
- List of remotes as tiles or a table, with search, the letter bar, pages and own views.
- Editor: rows with 1 to 6 columns, a palette of elements, drag and drop with a mouse or a finger, moving with the keyboard.
- Elements: arrows, letters, digits, F1 to F12, space, Tab, Enter, Esc and custom buttons with a label and an icon.
- Sharing with users and groups. Only the owner and administrators change a remote.
- Button actions: a process with saved values and input text, an MCP tool with fixed arguments filled in a form built
  from the tool schema, or an instruction for a chosen agent.
- Run view: only buttons with an action you have access to are active, with what each button runs and a read-only log of
  presses (live process steps, the agent run, or the MCP call with arguments and result).
- A button runs with the rights of the person who presses it. The action is always taken from the saved remote.
- Effects of pressing, working, result and error.
- Tools for XBPM agents (list, read, schema, targets, create, save, delete) that work with the rights of the user of
  the run. An agent cannot press buttons, and a run that has read data from outside the company cannot set or change
  buttons with actions.
- Addresses of remotes read as sentences.
- A remote takes the colours of the theme selected in XBPM.
- Requires XBPM 0.5.6 or newer.
