// SPDX-License-Identifier: Apache-2.0
/**
 * Edytor pilota (podwidok z breadcrumbem): paleta, pilot i ustawienia zaznaczonego elementu. Zmiany zapisuje
 * przycisk „Zapisz”, jak w innych formularzach. Kto nie jest właścicielem, trafia do widoku pilota.
 */
import { api, dom, humanMessage, ui } from "@xbpm/sdk";
import { Columns3, GripHorizontal, GripVertical, Plus, Trash2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Navigate, useNavigate, useParams } from "react-router-dom";
import { ActionCard } from "./actions";
import { useDrag } from "./dnd";
import { ARROWS, ICONS, KIND_ICONS, KeyFace, keyName } from "./keys";
import * as L from "./layout";
import { HOME } from "./list";
import { useTexts } from "./texts";

export function PilotPage() {
  const { pilotId } = useParams();
  const { Alert, Page, ProgressIndicator } = ui;
  const [pilot, setPilot] = useState(null);
  const [error, setError] = useState(null);
  useEffect(() => {
    let current = true;
    setPilot(null);
    setError(null);
    api(`/x/pilot/pilots/${pilotId}`).then(
      (p) => current && setPilot(p),
      (e) => current && setError(humanMessage(e)),
    );
    return () => void (current = false);
  }, [pilotId]);
  if (!pilot)
    return (
      <Page title="Pilot" crumbs={[{ label: "Pilot", to: HOME }]}>
        {error ? <Alert>{error}</Alert> : <ProgressIndicator active />}
      </Page>
    );
  return pilot.editable ? <Editor key={pilot.id} pilot={pilot} /> : <Navigate to={`${HOME}/${pilot.id}`} replace />;
}

function Editor({ pilot }) {
  const t = useTexts();
  const navigate = useNavigate();
  const { Card, FormPage, InputField, ProgressIndicator } = ui;
  const [name, setName] = useState(pilot.name);
  const [layout, setLayout] = useState(pilot.layout);
  const [theme, setTheme] = useState(pilot.theme);
  /** pola argumentów z niepoprawnym JSON-em: blokują zapis */
  const invalid = useRef(new Set());
  const [selected, setSelected] = useState(null);
  const [activeColumn, setActiveColumn] = useState(null);
  const [busy, setBusy] = useState(false);
  const [errors, setErrors] = useState([]);
  const canvas = useRef(null);
  /** po ruchu klawiaturą element bywa rysowany od nowa: fokus wraca na niego */
  const focus = useRef(null);

  useEffect(() => {
    if (!focus.current) return;
    canvas.current?.querySelector(`[data-focus="${focus.current}"]`)?.focus();
    focus.current = null;
  }, [layout]);

  const chosen = selected ? L.findElement(layout, selected) : null;
  const select = (id) => {
    setSelected(id);
    setActiveColumn(L.findElement(layout, id)?.column.id ?? null);
  };

  /** Kliknięcie w palecie: do zaznaczonej kolumny, inaczej na koniec pilota. */
  const add = (type) => {
    const element = L.makeElement(layout, type);
    if (!element) return;
    const columns = layout.rows.flatMap((r) => r.columns);
    const column = columns.find((c) => c.id === activeColumn) ?? columns.at(-1);
    const next = column && column.elements.length < L.MAX_COLUMN_ELEMENTS ? L.placeElement(layout, element, column.id) : L.placeInNewRow(layout, element);
    if (next === layout) return;
    setLayout(next);
    setSelected(element.id);
    setActiveColumn(L.findElement(next, element.id).column.id);
  };

  const onDrop = (drag, target) => {
    if (drag.kind === "row") return setLayout((l) => L.moveRow(l, drag.id, target.index));
    if (drag.kind === "column") return setLayout((l) => L.moveColumn(l, drag.id, target.rowId, target.index));
    const element = drag.kind === "new" ? L.makeElement(layout, drag.type) : L.findElement(layout, drag.id)?.element;
    if (!element) return;
    const next = target.type === "newrow" ? L.placeInNewRow(layout, element) : L.placeElement(layout, element, target.columnId, target.index);
    if (next === layout) return;
    setLayout(next);
    setSelected(element.id);
    setActiveColumn(L.findElement(next, element.id).column.id);
  };
  const drag = useDrag(canvas, onDrop);

  const patchAction = (id, change) =>
    setLayout((l) => {
      const found = L.findElement(l, id);
      if (!found) return l;
      const action = change(found.element.action);
      return action === found.element.action ? l : L.updateElement(l, id, { action });
    });
  const onInvalid = (field, bad) => {
    if (field === null) invalid.current.clear();
    else if (bad) invalid.current.add(field);
    else invalid.current.delete(field);
  };

  const save = async () => {
    if (invalid.current.size) return setErrors([t("bad_json")]);
    setBusy(true);
    setErrors([]);
    try {
      await api(`/x/pilot/pilots/${pilot.id}`, { method: "PUT", body: { name, theme, layout } });
      navigate(`${HOME}/${pilot.id}`, { replace: true });
    } catch (e) {
      setErrors([humanMessage(e)]);
      setBusy(false);
    }
  };

  const move = (next, key) => {
    if (next === layout) return;
    focus.current = key;
    setLayout(next);
  };

  return (
    <FormPage
      title={pilot.name}
      crumbs={[{ label: "Pilot", to: HOME }]}
      cancelTo={`${HOME}/${pilot.id}`}
      busy={busy}
      errors={errors}
      onSubmit={save}
      cardTitle={t("general")}
      collapseKey="pilot-general"
      audit={pilot}
      below={
        <>
          <Card title={t("elements")} collapseKey="pilot-palette">
            <Palette layout={layout} drag={drag} onAdd={add} />
          </Card>
          <Card title={t("layout")} collapseKey="pilot-layout" info={t("layout_hint")}>
            <Canvas
              theme={theme}
              canvas={canvas}
              layout={layout}
              selected={selected}
              activeColumn={activeColumn}
              drag={drag}
              onSelect={select}
              onColumn={(id) => {
                setActiveColumn(id);
                setSelected(null);
              }}
              onChange={setLayout}
              onMove={move}
            />
          </Card>
          {chosen && (
            <ElementSettings
              element={chosen.element}
              layout={layout}
              onChange={(patch) => setLayout(L.updateElement(layout, selected, patch))}
              onDelete={() => {
                setLayout(L.removeElement(layout, selected));
                setSelected(null);
              }}
            />
          )}
          {chosen && (
            <ActionCard
              element={chosen.element}
              info={sameAction(pilot, chosen.element) ? pilot.actions[chosen.element.id] : undefined}
              patch={(change) => patchAction(selected, change)}
              onInvalid={onInvalid}
            />
          )}
          {drag.state &&
            dom.createPortal(
              <div className="xp-ghost" style={{ left: drag.state.x, top: drag.state.y }} aria-hidden>
                {drag.state.drag.label}
              </div>,
              document.body,
            )}
        </>
      }
    >
      <InputField label={t("name")} value={name} onChange={setName} required maxLength={80} />
      <Themes value={theme} onPick={setTheme} />
      <ProgressIndicator active={busy} />
    </FormPage>
  );
}

/** Opis zapisanej akcji pasuje tylko, dopóki wybór się nie zmienił. */
function sameAction(pilot, element) {
  const saved = L.findElement(pilot.layout, element.id)?.element.action;
  const now = element.action;
  return !!saved && !!now && ["type", "process_id", "server_id", "tool"].every((k) => saved[k] === now[k]);
}

function Themes({ value, onPick }) {
  const t = useTexts();
  return (
    <div className="space-y-1">
      <span className="text-sm text-muted">{t("theme")}</span>
      <div role="radiogroup" aria-label={t("theme")} className="xp-wrap">
        {L.THEMES.map((theme) => (
          <button key={theme} type="button" role="radio" className="xp-value xp-theme" aria-checked={theme === value} onClick={() => onPick(theme)}>
            <span className="xp-swatch" data-theme={theme} aria-hidden />
            {t(`theme.${theme || "classic"}`)}
          </button>
        ))}
      </div>
    </div>
  );
}

function Palette({ layout, drag, onAdd }) {
  const t = useTexts();
  return (
    <div className="xp-wrap">
      {L.KINDS.map((type) => {
        const free = L.available(layout, type);
        const name = t(`kind.${type}`);
        const Icon = KIND_ICONS[type];
        return (
          <button
            key={type}
            type="button"
            className="xp-chip xp-drag"
            data-palette={type}
            disabled={!free}
            aria-label={t("add", { name })}
            title={free ? undefined : t("used_up")}
            onPointerDown={(e) => drag.start(e, { kind: "new", type, label: name })}
            onClick={() => !drag.dragged() && onAdd(type)}
          >
            <Icon size={16} aria-hidden />
            {name}
          </button>
        );
      })}
    </div>
  );
}

const arrowKey = (e, keys) => {
  if (!keys.includes(e.key)) return false;
  e.preventDefault();
  return true;
};
const VERTICAL = ["ArrowUp", "ArrowDown"];
const HORIZONTAL = ["ArrowLeft", "ArrowRight"];

function Canvas({ theme, canvas, layout, selected, activeColumn, drag, onSelect, onColumn, onChange, onMove }) {
  const t = useTexts();
  const { Button } = ui;
  const mark = drag.state?.mark;
  const carrying = drag.state && (drag.state.drag.kind === "new" || drag.state.drag.kind === "element");
  return (
    <>
      <div ref={canvas} className="xp-remote xp-editing" data-theme={theme} role="group" aria-label={t("remote")}>
        <span className="xp-led" aria-hidden />
        {layout.rows.map((row, r) => {
          const n = r + 1;
          return (
            <div key={row.id} className="xp-row" data-row data-id={row.id} role="group" aria-label={t("row", { n })}>
              <div className="xp-bar">
                <button
                  type="button"
                  className="xp-tool xp-drag"
                  data-focus={row.id}
                  aria-label={t("move_row", { n })}
                  title={t("move_row", { n })}
                  onPointerDown={(e) => drag.start(e, { kind: "row", id: row.id, label: t("row", { n }) })}
                  onKeyDown={(e) => arrowKey(e, VERTICAL) && onMove(L.nudgeRow(layout, row.id, e.key === "ArrowUp" ? -1 : 1), row.id)}
                >
                  <GripHorizontal size={16} aria-hidden />
                </button>
                <button type="button" className="xp-tool" aria-label={`${t("add_column")}: ${t("row", { n })}`} title={t("add_column")} disabled={row.columns.length >= L.MAX_COLUMNS} onClick={() => onChange(L.addColumn(layout, row.id))}>
                  <Columns3 size={14} aria-hidden />
                </button>
                <button type="button" className="xp-tool" aria-label={t("delete_row", { n })} title={t("delete_row", { n })} onClick={() => onChange(L.removeRow(layout, row.id))}>
                  <Trash2 size={14} aria-hidden />
                </button>
              </div>
              <div className="xp-columns" data-columns>
                {row.columns.map((column, c) => {
                  const where = { n: c + 1, row: n };
                  return (
                    <div
                      key={column.id}
                      className={`xp-col${column.id === activeColumn ? " xp-active" : ""}`}
                      data-column
                      data-id={column.id}
                      role="group"
                      aria-label={t("column", where)}
                      onClick={(e) => e.target === e.currentTarget && onColumn(column.id)}
                    >
                      <div className="xp-bar">
                        <button
                          type="button"
                          className="xp-tool xp-drag"
                          data-focus={column.id}
                          aria-label={t("move_column", where)}
                          title={t("move_column", where)}
                          aria-pressed={column.id === activeColumn}
                          onPointerDown={(e) => drag.start(e, { kind: "column", id: column.id, label: t("column", where) })}
                          onClick={() => !drag.dragged() && onColumn(column.id)}
                          onKeyDown={(e) => arrowKey(e, HORIZONTAL) && onMove(L.nudgeColumn(layout, column.id, e.key === "ArrowLeft" ? -1 : 1), column.id)}
                        >
                          <GripVertical size={14} aria-hidden />
                        </button>
                        <button type="button" className="xp-tool" aria-label={t("delete_column", where)} title={t("delete_column", where)} onClick={() => onChange(L.removeColumn(layout, column.id))}>
                          <Trash2 size={12} aria-hidden />
                        </button>
                      </div>
                      {column.elements.map((element) => (
                        <button
                          key={element.id}
                          type="button"
                          className={`xp-key xp-drag${element.id === selected ? " xp-selected" : ""}${element.action ? " xp-bound" : ""}`}
                          data-element
                          data-id={element.id}
                          data-focus={element.id}
                          data-kind={element.type}
                          aria-label={keyName(element, t)}
                          title={keyName(element, t)}
                          aria-pressed={element.id === selected}
                          onPointerDown={(e) => drag.start(e, { kind: "element", id: element.id, label: keyName(element, t) })}
                          onClick={() => !drag.dragged() && onSelect(element.id)}
                          onKeyDown={(e) => {
                            if (e.key === "Delete") {
                              e.preventDefault();
                              onChange(L.removeElement(layout, element.id));
                            } else if (arrowKey(e, [...VERTICAL, ...HORIZONTAL])) {
                              onSelect(element.id);
                              onMove(L.nudgeElement(layout, element.id, e.key), element.id);
                            }
                          }}
                        >
                          <KeyFace element={element} />
                        </button>
                      ))}
                    </div>
                  );
                })}
              </div>
            </div>
          );
        })}
        {(!layout.rows.length || carrying) && layout.rows.length < L.MAX_ROWS && (
          <div data-newrow className={`xp-newrow${drag.state?.target?.type === "newrow" ? " xp-over" : ""}`}>
            {t(layout.rows.length ? "new_row" : "empty_pilot")}
          </div>
        )}
        {mark && <div className="xp-mark" data-testid="drop-mark" style={mark} aria-hidden />}
      </div>
      <div className="flex justify-center">
        <Button disabled={layout.rows.length >= L.MAX_ROWS} onClick={() => onChange(L.addRow(layout))}>
          <Plus size={14} aria-hidden />
          {t("add_row")}
        </Button>
      </div>
    </>
  );
}

/** Wybór jednej wartości z krótkiej, stałej listy. Zajęte wartości są niedostępne. */
function Values({ label, options, value, disabled, onPick }) {
  return (
    <div className="space-y-1">
      <span className="text-sm text-muted">{label}</span>
      <div role="radiogroup" aria-label={label} className="xp-wrap">
        {options.map((o) => (
          <button
            key={o.value}
            type="button"
            role="radio"
            className="xp-value"
            aria-checked={o.value === value}
            aria-label={o.name}
            title={o.name}
            disabled={disabled?.has(o.value)}
            onClick={() => onPick(o.value)}
          >
            {o.face}
          </button>
        ))}
      </div>
    </div>
  );
}

function ElementSettings({ element, layout, onChange, onDelete }) {
  const t = useTexts();
  const { Button, Card, InputField } = ui;
  const { type, value } = element;
  const card = useRef(null);
  // karta leży pod pilotem: po zaznaczeniu pokazujemy, że się pojawiła
  // w klamrach: nowe przeglądarki zwracają stąd obietnicę, a React wziąłby ją za funkcję sprzątającą
  useEffect(() => {
    card.current?.scrollIntoView?.({ block: "nearest", behavior: "smooth" });
  }, [element.id]);
  const options = L.VALUES[type]?.map((v) => {
    if (type === "arrow") {
      const Icon = ARROWS[v];
      return { value: v, name: t(`arrow.${v}`), face: <Icon size={18} aria-hidden /> };
    }
    const face = type === "fn" ? `F${v}` : v;
    return { value: v, name: face, face };
  });
  const icons = [{ value: "", name: t("no_icon"), face: "Aa" }].concat(
    Object.entries(ICONS).map(([key, Icon]) => ({ value: key, name: t(`icon.${key}`), face: <Icon size={18} aria-hidden /> })),
  );
  return (
    <div ref={card}>
      <Card title={t("element")} summary={keyName(element, t)} collapseKey="pilot-element">
        <p className="text-sm font-medium">{keyName(element, t)}</p>
        {options && <Values label={t("value")} options={options} value={value} disabled={L.taken(layout, type, element.id)} onPick={(v) => onChange({ value: v })} />}
        {type === "button" && (
          <>
            <InputField label={t("label")} value={element.label} onChange={(label) => onChange({ label })} maxLength={24} />
            <Values label={t("icon")} options={icons} value={element.icon} onPick={(icon) => onChange({ icon })} />
          </>
        )}
        <Button onClick={onDelete}>
          <Trash2 size={14} aria-hidden />
          {t("delete_element")}
        </Button>
      </Card>
    </div>
  );
}
