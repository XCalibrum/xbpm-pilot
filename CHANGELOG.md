# Changelog

## 0.1.0
- Element usuwa się krzyżykiem na nim, a jego ustawienia i akcja są na osobnej stronie.
- „Polecenie dla AI” wykonuje wybrany agent. Ustawienie modelu w Dodatkach nie jest już potrzebne.
- Bez wyboru motywu: pilot ma kolory motywu wybranego w XBPM.
- Poprawka: w nowym Chrome przeciągnięcie elementu kończyło się błędem widoku.
- Paleta elementów ma osobną ikonę dla każdego rodzaju.
- Adresy pilotów jako zdania (XBPM od 0.5.6). Identyfikatory w formacie reszty XBPM, stare przenoszą się same.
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
- Requires XBPM 0.5.6 or newer.
