// SPDX-License-Identifier: Apache-2.0
/**
 * Widok pilota: działają tylko przyciski z akcją dostępną dla tej osoby. Obok (na wąskim ekranie pod spodem) to, co
 * przyciski uruchamiają, i naciśnięcia z tej wizyty, tylko do odczytu.
 */
import { api, ApiError, humanMessage, panels, ui, useLocale } from "@xbpm/sdk";
import { Pencil } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { useParams } from "react-router-dom";
import { AgentsCard } from "./agents";
import { KeyFace, keyName } from "./keys";
import { elementsOf } from "./layout";
import { HOME } from "./list";
import { useTexts } from "./texts";

const KEEP = 20;
const FLASH_MS = 1400;

export function RunPage() {
  const { pilotId } = useParams();
  const t = useTexts();
  const { Alert, LinkButton, Page, ProgressIndicator } = ui;
  const [pilot, setPilot] = useState(null);
  const [error, setError] = useState(null);
  const load = useCallback(
    () =>
      api(`/x/pilot/pilots/${pilotId}`).then(
        (p) => {
          setPilot(p);
          setError(null);
        },
        (e) => setError(humanMessage(e)),
      ),
    [pilotId],
  );
  useEffect(() => {
    setPilot(null);
    void load();
  }, [load]);
  return (
    <Page
      title={pilot?.name ?? "Pilot"}
      crumbs={[{ label: "Pilot", to: HOME }]}
      actions={
        pilot?.editable ? (
          <LinkButton to={`${HOME}/${pilot.id}/edit`}>
            <Pencil size={14} aria-hidden />
            {t("edit")}
          </LinkButton>
        ) : null
      }
    >
      {error && <Alert>{error}</Alert>}
      {!pilot && !error && <ProgressIndicator active />}
      {pilot && <Stage key={pilot.id} pilot={pilot} reload={load} />}
      {pilot?.editable && <AgentsCard key={`agents-${pilot.id}`} pilotId={pilot.id} />}
    </Page>
  );
}

function Stage({ pilot, reload }) {
  const t = useTexts();
  const [log, setLog] = useState([]);
  /** stan przycisku: working, ok, error */
  const [states, setStates] = useState({});
  const busy = useRef(new Set());
  const timers = useRef([]);
  const serial = useRef(0);
  const alive = useRef(true);
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
      timers.current.forEach(clearTimeout);
    };
  }, []);

  const state = (id, value) => setStates((s) => ({ ...s, [id]: value }));

  const press = async (element) => {
    const info = pilot.actions[element.id];
    if (!info?.available || busy.current.has(element.id)) return;
    busy.current.add(element.id);
    const n = ++serial.current;
    setLog((all) => [{ n, element, info, at: new Date(), result: null }, ...all].slice(0, KEEP));
    state(element.id, "working");
    let result;
    try {
      result = await api(`/x/pilot/pilots/${pilot.id}/press`, { method: "POST", body: { element_id: element.id, seen: info.key } });
    } catch (e) {
      result = { ok: false, error: e instanceof ApiError ? e.message : humanMessage(e) };
      if (e instanceof ApiError && (e.status === 409 || e.status === 403 || e.status === 404)) void reload();
    }
    busy.current.delete(element.id);
    if (!alive.current) return;
    setLog((all) => all.map((entry) => (entry.n === n ? { ...entry, result } : entry)));
    state(element.id, result.ok ? "ok" : "error");
    timers.current.push(setTimeout(() => !busy.current.has(element.id) && state(element.id, undefined), FLASH_MS));
  };

  const working = Object.values(states).includes("working");
  return (
    <div className="xp-stage">
      <div className="xp-remote" data-working={working || undefined} role="group" aria-label={t("remote")}>
        <span className="xp-led" aria-hidden />
        {pilot.layout.rows.map((row) => (
          <div key={row.id} className="xp-columns">
            {row.columns.map((column) => (
              <div key={column.id} className="xp-col">
                {column.elements.map((element) => {
                  const info = pilot.actions[element.id];
                  const active = !!info?.available;
                  const name = keyName(element, t);
                  const what = active ? `${name}: ${info.target}` : info ? `${name}: ${t(`reason.${info.reason}`)}` : name;
                  const label = element.description ? `${what}. ${element.description}` : what;
                  return (
                    <button
                      key={element.id}
                      type="button"
                      className="xp-key xp-run"
                      data-kind={element.type}
                      data-state={states[element.id]}
                      disabled={!active}
                      aria-disabled={states[element.id] === "working" || undefined}
                      aria-busy={states[element.id] === "working" || undefined}
                      aria-label={label}
                      title={label}
                      onClick={() => press(element)}
                    >
                      <KeyFace element={element} />
                    </button>
                  );
                })}
              </div>
            ))}
          </div>
        ))}
      </div>
      {/* przed pierwszym naciśnięciem pod pilotem jest to, co uruchamiają przyciski, potem to, co się dzieje */}
      <div className="flex min-w-0 flex-col gap-3">
        <div className={log.length ? "order-2" : undefined}>
          <Legend pilot={pilot} />
        </div>
        <div className={log.length ? "order-1" : undefined}>
          <Log log={log} />
        </div>
      </div>
    </div>
  );
}

function Face({ element }) {
  return (
    <span className="xp-face" aria-hidden>
      <KeyFace element={element} />
    </span>
  );
}

const shown = (value) => (typeof value === "object" && value !== null ? JSON.stringify(value) : String(value));

/** Co dokładnie zrobi przycisk: stałe wartości, polecenie albo argumenty. */
function Details({ kind, details }) {
  const t = useTexts();
  if (!details) return null;
  if (kind === "agent") return <p className="xp-pre">{details.prompt}</p>;
  if (kind === "mcp") return <Pairs pairs={Object.entries(details.arguments)} />;
  const pairs = details.values.map((v) => [v.label, v.value]);
  if (details.input) pairs.push([t("input_text"), details.input]);
  return <Pairs pairs={pairs} />;
}

/** Nazwa i wartość w wierszu. */
function Pairs({ pairs }) {
  if (!pairs.length) return null;
  return (
    <dl className="xp-args">
      {pairs.map(([name, value]) => (
        <div key={name}>
          <dt className="inline font-medium">{name}: </dt>
          <dd className="inline">{shown(value)}</dd>
        </div>
      ))}
    </dl>
  );
}

function Legend({ pilot }) {
  const t = useTexts();
  const { Card } = ui;
  const list = elementsOf(pilot.layout).filter((e) => pilot.actions[e.id]);
  return (
    <Card title={t("legend")} collapseKey="pilot-legend">
      {!list.length ? (
        <p className="text-sm text-muted">{t("no_actions")}</p>
      ) : (
        <ul className="divide-y divide-border">
          {list.map((element) => {
            const info = pilot.actions[element.id];
            return (
              <li key={element.id} className="flex items-start gap-2 py-2">
                <Face element={element} />
                <div className="min-w-0 flex-1 text-sm">
                  <span className="sr-only">{keyName(element, t)}: </span>
                  {info.target && <p className="break-words font-medium">{info.target}</p>}
                  {element.description && <p className="break-words">{element.description}</p>}
                  <p className="text-xs text-muted">{t(`action.${info.kind}`)}</p>
                  {!info.available && <p className="text-xs text-danger">{t(`reason.${info.reason}`)}</p>}
                  <Details kind={info.kind} details={info.details} />
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </Card>
  );
}

function Log({ log }) {
  const t = useTexts();
  const { Card } = ui;
  return (
    <Card title={t("log")} collapseKey="pilot-log">
      {!log.length ? (
        <p className="text-sm text-muted">{t("log_empty")}</p>
      ) : (
        <ol className="space-y-3" aria-live="polite">
          {log.map((entry) => (
            <Entry key={entry.n} entry={entry} />
          ))}
        </ol>
      )}
    </Card>
  );
}

function Entry({ entry }) {
  const t = useTexts();
  const locale = useLocale();
  const { Alert, ProgressIndicator } = ui;
  const { element, info, result, at } = entry;
  const status = !result ? "working" : result.ok ? "ok" : "error";
  const args = result?.arguments ?? (info.kind === "mcp" ? info.details.arguments : null);
  const { RunActivity, AgentActivity } = panels;
  return (
    <li className="xp-entry" data-state={status}>
      <div className="flex items-center gap-2">
        <Face element={element} />
        <p className="min-w-0 flex-1 break-words text-sm font-medium">{result?.target || info.target}</p>
        <span className="shrink-0 text-right text-xs text-muted">
          {t(status === "ok" && (info.kind === "process" || info.kind === "agent") ? "status.started" : `status.${status}`)}
          <br />
          {at.toLocaleTimeString(locale)}
        </span>
      </div>
      {info.kind === "process" && <Details kind="process" details={info.details} />}
      {info.kind === "agent" && <Details kind="agent" details={info.details} />}
      {info.kind !== "process" && args && Object.keys(args).length > 0 && (
        <>
          <p className="text-xs font-medium text-muted">{t("arguments")}</p>
          <Pairs pairs={Object.entries(args)} />
        </>
      )}
      {!result && <ProgressIndicator active />}
      {result?.run_id && <RunActivity runId={result.run_id} />}
      {result?.agent_run_id && (AgentActivity ? <AgentActivity runId={result.agent_run_id} /> : <Alert>{t("old_platform")}</Alert>)}
      {result?.result !== undefined && (
        <>
          <p className="text-xs font-medium text-muted">{t("result")}</p>
          <pre className="xp-pre">{result.result || t("empty_result")}</pre>
        </>
      )}
      {result?.error && <Alert>{result.error}</Alert>}
    </li>
  );
}
