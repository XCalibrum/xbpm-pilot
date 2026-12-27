// SPDX-License-Identifier: Apache-2.0
/**
 * Edytor pilota (podwidok z breadcrumbem): paleta i pilot, a ustawienia i akcja elementu to osobny podwidok,
 * jak krok w procesie. Zmiany zapisuje przycisk „Zapisz”. Kto nie jest właścicielem, trafia do widoku pilota.
 */
import { api, dom, humanMessage, ui } from "@xbpm/sdk";
import { Columns3, GripHorizontal, GripVertical, Plus, Trash2, X } from "lucide-react";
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
  const { elementId } = useParams();
  const { Card, FormPage, InputField, ProgressIndicator } = ui;
  /** pilot zapisany na serwerze: po zapisie z podwidoku elementu się zmienia */
  const [saved, setSaved] = useState(pilot);
  const [name, setName] = useState(pilot.name);
  const [layout, setLayout] = useState(pilot.layout);
  const [activeColumn, setActiveColumn] = useState(null);
  const [busy, setBusy] = useState(false);
  const [errors, setErrors] = useState([]);
  const canvas = useRef(null);
  /** po ruchu klawiaturą element bywa rysowany od nowa: fokus wraca na niego */
  const focus = useRef(null);
  const editUrl = `${HOME}/${pilot.id}/edit`;

  useEffect(() => {
    if (!focus.current) return;
    canvas.current?.querySelector(`[data-focus="${focus.current}"]`)?.focus();
    focus.current = null;
  }, [layout]);
  useEffect(() => {
    setErrors([]);
    setBusy(false);
  }, [elementId]);

  const columnOf = (next, id) => L.findElement(next, id).column.id;

  /** Kliknięcie w palecie: do zaznaczonej kolumny, inaczej na koniec pilota. */
  const add = (type) => {
    const element = L.makeElement(layout, type);
    if (!element) return;
    const columns = layout.rows.flatMap((r) => r.columns);
    const column = columns.find((c) => c.id === activeColumn) ?? columns.at(-1);
    const next = column && column.elements.length < L.MAX_COLUMN_ELEMENTS ? L.placeElement(layout, element, column.id) : L.placeInNewRow(layout, element);
    if (next === layout) return;
    setLayout(next);
    setActiveColumn(columnOf(next, element.id));
  };

  const onDrop = (drag, target) => {
    if (drag.kind === "row") return setLayout((l) => L.moveRow(l, drag.id, target.index));
    if (drag.kind === "column") return setLayout((l) => L.moveColumn(l, drag.id, target.rowId, target.index));
    const element = drag.kind === "new" ? L.makeElement(layout, drag.type) : L.findElement(layout, drag.id)?.element;
    if (!element) return;
    const next = target.type === "newrow" ? L.placeInNewRow(layout, element) : L.placeElement(layout, element, target.columnId, target.index);
    if (next === layout) return;
    setLayout(next);
    setActiveColumn(columnOf(next, element.id));
  };
  const drag = useDrag(canvas, onDrop);

  const save = async (next, to) => {
    setBusy(true);
    setErrors([]);
    try {
      const result = await api(`/x/pilot/pilots/${pilot.id}`, { method: "PUT", body: { name, layout: next } });
      setSaved(result);
      setLayout(result.layout);
      navigate(to, { replace: true });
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

  if (elementId) {
    const found = L.findElement(layout, elementId);
    if (!found) return <Navigate to={editUrl} replace />;
    return (
      <ElementPage
        key={elementId}
        saved={saved}
        name={name}
        element={found.element}
        layout={layout}
        busy={busy}
        errors={errors}
        onError={(message) => setErrors([message])}
        onSave={(element) => save(L.updateElement(layout, elementId, element), editUrl)}
        onDelete={() => {
          setLayout(L.removeElement(layout, elementId));
          navigate(editUrl, { replace: true });
        }}
      />
    );
  }

  return (
    <FormPage
      title={saved.name}
      crumbs={[{ label: "Pilot", to: HOME }]}
      cancelTo={`${HOME}/${pilot.id}`}
      busy={busy}
      errors={errors}
      onSubmit={() => save(layout, `${HOME}/${pilot.id}`)}
      cardTitle={t("general")}
      collapseKey="pilot-general"
      audit={saved}
      below={
        <>
          <Card title={t("elements")} collapseKey="pilot-palette">
            <Palette layout={layout} drag={drag} onAdd={add} />
          </Card>
          <Card title={t("layout")} collapseKey="pilot-layout" info={t("layout_hint")}>
            <Canvas
              canvas={canvas}
              layout={layout}
              activeColumn={activeColumn}
              drag={drag}
              onOpen={(id) => navigate(`${editUrl}/${id}`)}
              onColumn={setActiveColumn}
              onChange={setLayout}
              onMove={move}
            />
          </Card>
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
      <ProgressIndicator active={busy} />
    </FormPage>
  );
}

/** Ustawienia i akcja jednego elementu. „Zapisz” zapisuje pilota z tym elementem, „Anuluj” porzuca jego zmiany. */
function ElementPage({ saved, name, element, layout, busy, errors, onError, onSave, onDelete }) {
  const t = useTexts();
  const { Button, FormPage, ProgressIndicator } = ui;
  const [draft, setDraft] = useState(element);
  /** pola argumentów z niepoprawnym JSON-em: blokują zapis */
  const invalid = useRef(new Set());
  const editUrl = `${HOME}/${saved.id}/edit`;
  const onInvalid = (field, bad) => {
    if (field === null) invalid.current.clear();
    else if (bad) invalid.current.add(field);
    else invalid.current.delete(field);
  };
  const patchAction = (change) =>
    setDraft((d) => {
      const action = change(d.action);
      return action === d.action ? d : { ...d, action };
    });
  return (
    <FormPage
      title={keyName(draft, t)}
      crumbs={[
        { label: "Pilot", to: HOME },
        { label: name || saved.name, to: editUrl },
      ]}
      cancelTo={editUrl}
      busy={busy}
      errors={errors}
      onSubmit={() => (invalid.current.size ? onError(t("bad_json")) : onSave(draft))}
      extraActions={
        <Button variant="ghost" onClick={onDelete}>
          <Trash2 size={14} aria-hidden />
          {t("delete_element")}
        </Button>
      }
      cardTitle={t("element")}
      collapseKey="pilot-element"
      below={<ActionCard element={draft} info={sameAction(saved, draft) ? saved.actions[draft.id] : undefined} patch={patchAction} onInvalid={onInvalid} />}
    >
      <ElementSettings element={draft} layout={layout} onChange={(patch) => setDraft((d) => ({ ...d, ...patch }))} />
      <ProgressIndicator active={busy} />
    </FormPage>
  );
}

/** Opis zapisanej akcji pasuje tylko, dopóki wybór się nie zmienił. */
function sameAction(pilot, element) {
  const saved = L.findElement(pilot.layout, element.id)?.element.action;
  const now = element.action;
  return !!saved && !!now && ["type", "process_id", "server_id", "tool", "agent_id"].every((k) => saved[k] === now[k]);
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

function Canvas({ canvas, layout, activeColumn, drag, onOpen, onColumn, onChange, onMove }) {
  const t = useTexts();
  const { Button } = ui;
  const mark = drag.state?.mark;
  const carrying = drag.state && (drag.state.drag.kind === "new" || drag.state.drag.kind === "element");
  return (
    <>
      <div ref={canvas} className="xp-remote xp-editing" role="group" aria-label={t("remote")}>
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
                        <div key={element.id} className="xp-slot">
                          <button
                            type="button"
                            className={`xp-key xp-drag${element.action ? " xp-bound" : ""}`}
                            data-element
                            data-id={element.id}
                            data-focus={element.id}
                            data-kind={element.type}
                            aria-label={keyName(element, t)}
                            title={keyName(element, t)}
                            onPointerDown={(e) => drag.start(e, { kind: "element", id: element.id, label: keyName(element, t) })}
                            onClick={() => !drag.dragged() && onOpen(element.id)}
                            onKeyDown={(e) => {
                              if (e.key === "Delete") {
                                e.preventDefault();
                                onChange(L.removeElement(layout, element.id));
                              } else if (arrowKey(e, [...VERTICAL, ...HORIZONTAL])) {
                                onMove(L.nudgeElement(layout, element.id, e.key), element.id);
                              }
                            }}
                          >
                            <KeyFace element={element} />
                          </button>
                          <button type="button" className="xp-remove" aria-label={`${t("delete_element")}: ${keyName(element, t)}`} title={t("delete_element")} onClick={() => onChange(L.removeElement(layout, element.id))}>
                            <X size={12} aria-hidden />
                          </button>
                        </div>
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

function ElementSettings({ element, layout, onChange }) {
  const t = useTexts();
  const { InputField } = ui;
  const { type, value } = element;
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
  const description = (
    <InputField label={t("description")} placeholder={t("description_hint")} maxLength={300} value={element.description ?? ""} onChange={(next) => onChange({ description: next })} />
  );
  if (!options && type !== "button")
    return (
      <>
        <p className="text-sm font-medium">{keyName(element, t)}</p>
        {description}
      </>
    );
  return (
    <>
      {options && <Values label={t("value")} options={options} value={value} disabled={L.taken(layout, type, element.id)} onPick={(v) => onChange({ value: v })} />}
      {type === "button" && (
        <>
          <InputField label={t("label")} value={element.label} onChange={(label) => onChange({ label })} maxLength={24} />
          <Values label={t("icon")} options={icons} value={element.icon} onPick={(icon) => onChange({ icon })} />
        </>
      )}
      {description}
    </>
  );
}
