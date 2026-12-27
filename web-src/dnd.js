// SPDX-License-Identifier: Apache-2.0
/**
 * Przeciąganie na zdarzeniach wskaźnika (mysz, palec, pióro). Układ nie zmienia się w trakcie: pokazujemy
 * cień pod wskaźnikiem i kreskę w miejscu upuszczenia, a zmiana następuje po puszczeniu.
 */
import { useCallback, useEffect, useRef, useState } from "react";
import { MAX_COLUMN_ELEMENTS, MAX_COLUMNS } from "./layout";

const THRESHOLD = 5;
const EDGE = 60;

const all = (root, selector, skip) => [...root.querySelectorAll(selector)].filter((el) => el.dataset.id !== skip);
const before = (elements, point, axis) =>
  elements.filter((el) => {
    const r = el.getBoundingClientRect();
    return (axis === "x" ? r.left + r.width / 2 : r.top + r.height / 2) < point;
  }).length;

/** Kreska między elementami listy: przed `index`-tym albo za ostatnim, w pustym kontenerze przy jego początku. */
function line(canvas, box, items, index, axis) {
  const base = canvas.getBoundingClientRect();
  const holder = box.getBoundingClientRect();
  const next = items[index]?.getBoundingClientRect();
  const prev = items[index - 1]?.getBoundingClientRect();
  if (axis === "y") {
    const y = next ? next.top - 4 : prev ? prev.bottom + 2 : holder.top + holder.height / 2;
    return { left: holder.left - base.left + 4, top: y - base.top, width: holder.width - 8, height: 3 };
  }
  const x = next ? next.left - 4 : prev ? prev.right + 2 : holder.left + 2;
  return { left: x - base.left, top: holder.top - base.top, width: 3, height: holder.height };
}

/** Gdzie spadnie przeciągany element, kolumna albo wiersz. `null`: nie tutaj. */
export function dropAt(canvas, drag, x, y) {
  const bounds = canvas.getBoundingClientRect();
  if (x < bounds.left - 16 || x > bounds.right + 16 || y < bounds.top - 16 || y > bounds.bottom + 16) return null;
  if (drag.kind === "row") {
    const rows = all(canvas, "[data-row]", drag.id);
    const index = before(rows, y, "y");
    return { type: "row", index, mark: rows.length ? line(canvas, canvas, rows, index, "y") : null };
  }
  const under = document.elementFromPoint(x, y);
  if (!under || !canvas.contains(under)) return null;
  if (drag.kind === "column") {
    const row = under.closest("[data-row]");
    if (!row) return null;
    const columns = all(row, "[data-column]", drag.id);
    if (columns.length >= MAX_COLUMNS) return null;
    const index = before(columns, x, "x");
    return { type: "column", rowId: row.dataset.id, index, mark: line(canvas, row.querySelector("[data-columns]"), columns, index, "x") };
  }
  if (under.closest("[data-newrow]")) return { type: "newrow", mark: null };
  let target = under.closest("[data-column]");
  if (!target) {
    const columns = [...(under.closest("[data-row]")?.querySelectorAll("[data-column]") ?? [])];
    target = columns[Math.min(before(columns, x, "x"), columns.length - 1)];
  }
  if (!target) return null;
  const items = all(target, "[data-element]", drag.id);
  if (items.length >= MAX_COLUMN_ELEMENTS) return null;
  const index = before(items, y, "y");
  return { type: "element", columnId: target.dataset.id, index, mark: line(canvas, target, items, index, "y") };
}

/**
 * `start(event, drag)` na uchwycie. `drag`: `{kind: "new"|"element"|"column"|"row", id, label, ...}`.
 * `dragged()` mówi obsłudze kliknięcia, że było to przeciąganie, a nie kliknięcie.
 */
export function useDrag(canvasRef, onDrop) {
  const [state, setState] = useState(null);
  const session = useRef(null);
  const moved = useRef(false);
  const drop = useRef(onDrop);
  drop.current = onDrop;

  const finish = useCallback((commit) => {
    const s = session.current;
    if (!s) return;
    session.current = null;
    s.stop();
    setState(null);
    if (commit && s.active && s.target) drop.current(s.drag, s.target);
    if (s.active) setTimeout(() => (moved.current = false), 0);
  }, []);
  useEffect(() => () => finish(false), [finish]);

  const start = useCallback(
    (event, drag) => {
      if (event.button !== 0 || session.current) return;
      const s = { drag, x0: event.clientX, y0: event.clientY, x: event.clientX, y: event.clientY, active: false, target: null, frame: 0 };
      const show = () => {
        s.target = canvasRef.current ? dropAt(canvasRef.current, drag, s.x, s.y) : null;
        setState({ drag, x: s.x, y: s.y, mark: s.target?.mark ?? null, target: s.target });
      };
      // przy krawędzi ekran przewija się sam, żeby dało się sięgnąć dalej
      const scroll = () => {
        const main = canvasRef.current?.closest("main");
        if (main) {
          const r = main.getBoundingClientRect();
          const step = s.y < r.top + EDGE ? -10 : s.y > r.bottom - EDGE ? 10 : 0;
          const was = main.scrollTop;
          if (step) main.scrollTop += step;
          if (main.scrollTop !== was) show();
        }
        s.frame = requestAnimationFrame(scroll);
      };
      const move = (e) => {
        if (e.pointerId !== event.pointerId) return;
        s.x = e.clientX;
        s.y = e.clientY;
        if (!s.active) {
          if (Math.hypot(s.x - s.x0, s.y - s.y0) < THRESHOLD) return;
          s.active = true;
          moved.current = true;
          s.frame = requestAnimationFrame(scroll);
        }
        e.preventDefault();
        show();
      };
      const up = (e) => e.pointerId === event.pointerId && finish(true);
      const cancel = (e) => e.pointerId === event.pointerId && finish(false);
      const key = (e) => e.key === "Escape" && finish(false);
      s.stop = () => {
        cancelAnimationFrame(s.frame);
        window.removeEventListener("pointermove", move);
        window.removeEventListener("pointerup", up);
        window.removeEventListener("pointercancel", cancel);
        window.removeEventListener("keydown", key);
      };
      window.addEventListener("pointermove", move, { passive: false });
      window.addEventListener("pointerup", up);
      window.addEventListener("pointercancel", cancel);
      window.addEventListener("keydown", key);
      session.current = s;
    },
    [canvasRef, finish],
  );

  return { state, start, dragged: () => moved.current };
}
