// SPDX-License-Identifier: Apache-2.0
import assert from "node:assert/strict";
import { test } from "node:test";
import * as L from "../web-src/layout.js";

const empty = { rows: [] };
const add = (layout, type) => {
  const element = L.makeElement(layout, type);
  return [L.placeInNewRow(layout, element), element];
};

test("strzałki i litery są unikalne, reszta nie", () => {
  let layout = empty;
  for (let i = 0; i < 4; i++) [layout] = add(layout, "arrow");
  assert.equal(L.available(layout, "arrow"), false);
  assert.equal(L.makeElement(layout, "arrow"), null);
  const [a, first] = add(layout, "letter");
  const [b, second] = add(a, "letter");
  assert.deepEqual([first.value, second.value], ["A", "B"]);
  assert.deepEqual([...L.taken(b, "letter", second.id)], ["A"]);
  assert.equal(L.available(b, "space"), true);
});

test("przenoszenie elementu, kolumny i wiersza", () => {
  let [layout, first] = add(empty, "digit");
  let second;
  [layout, second] = add(layout, "esc");
  const [top, bottom] = layout.rows;
  layout = L.addColumn(layout, top.id);
  const right = layout.rows[0].columns[1];
  layout = L.placeElement(layout, second, right.id, 0);
  assert.equal(L.findElement(layout, second.id).c, 1);
  layout = L.nudgeElement(layout, second.id, "ArrowLeft");
  assert.deepEqual(layout.rows[0].columns[0].elements.map((e) => e.id), [second.id, first.id]); // ta sama wysokość w sąsiedniej kolumnie
  layout = L.nudgeElement(layout, second.id, "ArrowDown");
  assert.equal(L.findElement(layout, second.id).e, 1);
  layout = L.nudgeElement(layout, second.id, "ArrowDown"); // z krawędzi do następnego wiersza
  assert.equal(L.findElement(layout, second.id).r, 1);
  layout = L.moveColumn(layout, bottom.columns[0].id, top.id, 0);
  assert.equal(layout.rows.length, 1); // wiersz bez kolumn znika
  assert.equal(layout.rows[0].columns.length, 3);
  layout = L.addRow(layout);
  layout = L.nudgeRow(layout, layout.rows[1].id, -1);
  assert.equal(layout.rows[1].id, top.id);
});

test("limit sześciu kolumn i usuwanie ostatniej kolumny", () => {
  let layout = L.addRow(empty);
  const row = layout.rows[0].id;
  for (let i = 0; i < 9; i++) layout = L.addColumn(layout, row);
  assert.equal(layout.rows[0].columns.length, 6);
  layout = L.addRow(layout);
  assert.equal(L.moveColumn(layout, layout.rows[1].columns[0].id, row, 0), layout);
  layout = L.removeColumn(layout, layout.rows[1].columns[0].id);
  assert.equal(layout.rows.length, 1);
});
