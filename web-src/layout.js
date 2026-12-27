// SPDX-License-Identifier: Apache-2.0
/** Operacje na układzie pilota. Czyste funkcje: zwracają nowy układ albo ten sam, gdy ruch jest niemożliwy. */

export const MAX_ROWS = 30;
export const MAX_COLUMNS = 6;
export const MAX_COLUMN_ELEMENTS = 12;
/** motywy pilota, kolory z tokenów aplikacji (pusty: klasyczny) */
export const THEMES = ["", "graphite", "ocean", "forest", "sunset"];

export const VALUES = {
  arrow: ["up", "down", "left", "right"],
  letter: "ABCDEFGHIJKLMNOPQRSTUVWXYZ".split(""),
  fn: Array.from({ length: 12 }, (_, i) => String(i + 1)),
  digit: Array.from({ length: 10 }, (_, i) => String(i)),
};
/** kolejność na palecie */
export const KINDS = ["arrow", "letter", "digit", "fn", "space", "tab", "enter", "esc", "button"];
export const UNIQUE = ["arrow", "letter"];

export const newId = () => Math.random().toString(36).slice(2, 10);

export const elementsOf = (layout) => layout.rows.flatMap((r) => r.columns.flatMap((c) => c.elements));
const columnsOf = (layout) => layout.rows.flatMap((r) => r.columns);
const clone = (layout) => ({ rows: layout.rows.map((r) => ({ ...r, columns: r.columns.map((c) => ({ ...c, elements: [...c.elements] })) })) });
const column = (elements = []) => ({ id: newId(), elements });

/** Wartości zajęte przez inne elementy tego rodzaju (tylko rodzaje unikalne). */
export function taken(layout, type, exceptId) {
  if (!UNIQUE.includes(type)) return new Set();
  return new Set(elementsOf(layout).filter((e) => e.type === type && e.id !== exceptId).map((e) => e.value));
}

export const available = (layout, type) => !VALUES[type] || VALUES[type].some((v) => !taken(layout, type).has(v));

/** Nowy element z pierwszą wolną wartością albo `null`, gdy rodzaj jest wyczerpany. */
export function makeElement(layout, type) {
  if (!available(layout, type)) return null;
  const element = { id: newId(), type, action: null };
  if (VALUES[type]) element.value = VALUES[type].find((v) => !taken(layout, type).has(v));
  if (type === "button") Object.assign(element, { label: "", icon: "play" });
  return element;
}

export function findElement(layout, id) {
  for (const [r, row] of layout.rows.entries())
    for (const [c, col] of row.columns.entries()) {
      const e = col.elements.findIndex((x) => x.id === id);
      if (e >= 0) return { r, c, e, element: col.elements[e], column: col };
    }
  return null;
}

export function updateElement(layout, id, patch) {
  const next = clone(layout);
  const at = findElement(next, id);
  if (!at) return layout;
  at.column.elements[at.e] = { ...at.element, ...patch };
  return next;
}

export function removeElement(layout, id) {
  const next = clone(layout);
  const at = findElement(next, id);
  if (!at) return layout;
  at.column.elements.splice(at.e, 1);
  return next;
}

export function addRow(layout, index = layout.rows.length, elements = []) {
  if (layout.rows.length >= MAX_ROWS) return layout;
  const next = clone(layout);
  next.rows.splice(index, 0, { id: newId(), columns: [column(elements)] });
  return next;
}

export function addColumn(layout, rowId) {
  const next = clone(layout);
  const row = next.rows.find((r) => r.id === rowId);
  if (!row || row.columns.length >= MAX_COLUMNS) return layout;
  row.columns.push(column());
  return next;
}

export const removeRow = (layout, rowId) => ({ rows: layout.rows.filter((r) => r.id !== rowId) });

/** Usunięcie ostatniej kolumny usuwa też wiersz (wiersz ma co najmniej jedną). */
export function removeColumn(layout, columnId) {
  return { rows: layout.rows.map((r) => ({ ...r, columns: r.columns.filter((c) => c.id !== columnId) })).filter((r) => r.columns.length) };
}

/** Wstawia nowy albo przenoszony element. `index` liczy się bez przenoszonego. */
export function placeElement(layout, element, columnId, index) {
  const source = findElement(layout, element.id);
  const next = source ? removeElement(layout, element.id) : clone(layout);
  const target = columnsOf(next).find((c) => c.id === columnId);
  if (!target || target.elements.length >= MAX_COLUMN_ELEMENTS) return layout;
  target.elements.splice(index ?? target.elements.length, 0, element);
  return next;
}

/** Element upuszczony pod ostatnim wierszem albo dodany do pustego pilota trafia do nowego wiersza. */
export function placeInNewRow(layout, element) {
  if (layout.rows.length >= MAX_ROWS) return layout;
  const next = findElement(layout, element.id) ? removeElement(layout, element.id) : layout;
  return addRow(next, next.rows.length, [element]);
}

export function moveColumn(layout, columnId, rowId, index) {
  const moved = columnsOf(layout).find((c) => c.id === columnId);
  const target = layout.rows.find((r) => r.id === rowId);
  if (!moved || !target) return layout;
  const rows = layout.rows.map((r) => ({ ...r, columns: r.columns.filter((c) => c.id !== columnId) }));
  const row = rows.find((r) => r.id === rowId);
  if (row.columns.length >= MAX_COLUMNS) return layout;
  row.columns.splice(index, 0, moved);
  return { rows: rows.filter((r) => r.columns.length) };
}

/** `index` liczy się bez przenoszonego wiersza. */
export function moveRow(layout, rowId, index) {
  const moved = layout.rows.find((r) => r.id === rowId);
  if (!moved) return layout;
  const rows = layout.rows.filter((r) => r.id !== rowId);
  rows.splice(Math.max(0, Math.min(index, rows.length)), 0, moved);
  return { rows };
}

/**
 * Klawiatura: góra i dół w kolumnie (na krawędzi do sąsiedniego wiersza), lewo i prawo do sąsiedniej kolumny.
 */
export function nudgeElement(layout, id, key) {
  const at = findElement(layout, id);
  if (!at) return layout;
  const row = layout.rows[at.r];
  if (key === "ArrowLeft" || key === "ArrowRight") {
    const target = row.columns[at.c + (key === "ArrowLeft" ? -1 : 1)];
    return target ? placeElement(layout, at.element, target.id, Math.min(at.e, target.elements.length)) : layout;
  }
  const step = key === "ArrowUp" ? -1 : 1;
  const index = at.e + step;
  if (index >= 0 && index < at.column.elements.length) return placeElement(layout, at.element, at.column.id, index);
  const other = layout.rows[at.r + step];
  if (!other) return layout;
  const target = other.columns[Math.min(at.c, other.columns.length - 1)];
  return placeElement(layout, at.element, target.id, step < 0 ? target.elements.length : 0);
}

export function nudgeColumn(layout, columnId, step) {
  for (const row of layout.rows) {
    const i = row.columns.findIndex((c) => c.id === columnId);
    if (i < 0) continue;
    const to = i + step;
    return to >= 0 && to < row.columns.length ? moveColumn(layout, columnId, row.id, to) : layout;
  }
  return layout;
}

export function nudgeRow(layout, rowId, step) {
  const i = layout.rows.findIndex((r) => r.id === rowId);
  const to = i + step;
  return i >= 0 && to >= 0 && to < layout.rows.length ? moveRow(layout, rowId, to) : layout;
}
