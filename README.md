# XBPM Pilot

An add-on for [XBPM](https://github.com/XCalibrum/abpm). Build your own remote controls from buttons, arrange them by
dragging and share them with other people.

Polski opis: [README.pl.md](README.pl.md).

**Requires XBPM with shareable add-on items** (newer than 0.5.5).

## Install

In XBPM open **Settings → Add-ons** and use **Install from a ZIP file** with `xbpm-pilot.zip`. Only a server
administrator can install an add-on. **Pilot** appears in the System group of the menu, for every signed-in user.

## Use

1. Open **Pilot** and click **New remote**. Give it a name.
2. Drag elements from the palette onto the remote, or click them. A remote has rows, a row has 1 to 6 columns and a
   column holds elements.
3. Elements: arrows, letters A to Z, digits 0 to 9, F1 to F12, space, Tab, Enter, Esc and your own button with a label
   and an icon. An arrow direction and a letter can be used once on a remote.
4. Drag rows and columns by their grips, and elements directly. With the keyboard, arrows move the focused element,
   column or row and Delete removes an element.
5. Click **Save**.

The list has tiles and a table, search, the letter bar, pages and your own list views.

## Permissions

Every signed-in user can create remotes. A remote is private until its owner shares it with users or groups, or makes it
public. Only the owner and administrators can change or delete it.

## Not yet

Buttons do nothing yet. Attaching processes and MCP operations and running a remote come in a later version.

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
