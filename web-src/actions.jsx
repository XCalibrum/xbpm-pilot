// SPDX-License-Identifier: Apache-2.0
/** Akcja przycisku: proces z wartościami startu, narzędzie MCP ze stałymi argumentami albo agent z poleceniem. */
import { api, humanMessage, panels, ui } from "@xbpm/sdk";
import { useEffect, useState } from "react";
import { SchemaForm } from "./schema";
import { useTexts } from "./texts";

const PROCESSES = { path: "/x/pilot/processes", toItem: (r) => ({ id: r.id, label: r.name }) };
const AGENTS = { path: "/x/pilot/agents", toItem: (r) => ({ id: r.id, label: r.name }) };
const SERVERS = { path: "/x/pilot/servers", toItem: (r) => ({ id: r.id, label: r.name }) };

/** `patch(fn)` zmienia akcję elementu (funkcją, bo formularz procesu dosyła wartości po wczytaniu). */
export function ActionCard({ element, info, patch, onInvalid }) {
  const t = useTexts();
  const { Alert, Card, Segmented } = ui;
  const action = element.action;
  const kind = action?.type ?? "none";
  const pick = (next) => {
    onInvalid(null, false);
    if (next === "none") return patch(() => null);
    if (next === "process") return patch(() => ({ type: "process", process_id: "", values: {}, input: "" }));
    if (next === "agent") return patch(() => ({ type: "agent", agent_id: "", prompt: "" }));
    patch(() => ({ type: "mcp", server_id: "", tool: "", arguments: {} }));
  };
  return (
    <Card title={t("action")} collapseKey="pilot-action" info={t("action_hint")}>
      {info && !info.available && <Alert>{t(`reason.${info.reason}`)}</Alert>}
      <Segmented
        label={t("action")}
        value={kind}
        onChange={pick}
        options={["none", "process", "mcp", "agent"].map((v) => ({ value: v, label: t(`action.${v}`) }))}
      />
      {kind === "process" && <ProcessAction key={element.id} action={action} info={info} patch={patch} />}
      {kind === "mcp" && <ToolAction key={element.id} action={action} info={info} patch={patch} onInvalid={onInvalid} />}
      {kind === "agent" && <AgentAction key={element.id} action={action} info={info} patch={patch} />}
    </Card>
  );
}

function ProcessAction({ action, info, patch }) {
  const t = useTexts();
  const { Alert, PickerChoiceField, TextArea } = ui;
  const Inputs = panels.ProcessInputs;
  const id = action.process_id;
  return (
    <>
      <PickerChoiceField
        modalOnly
        label={t("process")}
        noneLabel={t("pick_process")}
        source={PROCESSES}
        value={id || null}
        currentLabel={info?.target}
        onChange={(next) => patch((a) => (a.process_id === next ? a : { type: "process", process_id: next, values: {}, input: "" }))}
        empty={<Alert>{t("no_process")}</Alert>}
      />
      {id &&
        (Inputs ? (
          <Inputs key={id} processId={id} values={action.values} onChange={(values) => patch((a) => (a?.process_id === id ? { ...a, values } : a))} />
        ) : (
          <Alert>{t("old_platform")}</Alert>
        ))}
      {id && <TextArea mono label={t("input_text")} rows={3} value={action.input} onChange={(input) => patch((a) => ({ ...a, input }))} />}
    </>
  );
}

function AgentAction({ action, info, patch }) {
  const t = useTexts();
  const { Alert, PickerChoiceField, TextArea } = ui;
  return (
    <>
      <PickerChoiceField
        modalOnly
        label={t("agent")}
        noneLabel={t("pick_agent")}
        source={AGENTS}
        value={action.agent_id || null}
        currentLabel={info?.target}
        onChange={(agent_id) => patch((a) => (a.agent_id === agent_id ? a : { ...a, agent_id }))}
        empty={<Alert>{t("no_agent")}</Alert>}
      />
      <TextArea label={t("prompt")} rows={6} value={action.prompt} onChange={(prompt) => patch((a) => (a?.type === "agent" && a.prompt !== prompt ? { ...a, prompt } : a))} />
    </>
  );
}

function ToolAction({ action, info, patch, onInvalid }) {
  const t = useTexts();
  const { Alert, InfoTip, PickerChoiceField, TextArea } = ui;
  const { server_id: server, tool } = action;
  // nazwa zapisanego serwera zostaje także po zmianie narzędzia (inny serwer pokazuje nazwę z okna wyboru)
  const [saved] = useState(() => ({ id: server, name: info?.target?.slice(0, -(tool.length + 3)) }));
  const tools = { path: `/x/pilot/servers/${server}/tools`, toItem: (r) => ({ id: r.id, label: r.name, title: r.description }) };
  return (
    <>
      <PickerChoiceField
        modalOnly
        label={t("server")}
        noneLabel={t("pick_server")}
        source={SERVERS}
        value={server || null}
        currentLabel={server === saved.id ? saved.name : undefined}
        onChange={(next) => {
          if (next === server) return;
          onInvalid(null, false);
          patch((a) => ({ ...a, server_id: next, tool: "", arguments: {} }));
        }}
        empty={<Alert>{t("no_server")}</Alert>}
      />
      {server && (
        <PickerChoiceField
          key={server}
          modalOnly
          label={t("tool")}
          noneLabel={t("pick_tool")}
          source={tools}
          value={tool || null}
          currentLabel={tool}
          onChange={(next) => {
            if (next === tool) return;
            onInvalid(null, false);
            patch((a) => ({ ...a, tool: next, arguments: {} }));
          }}
          empty={<Alert>{t("no_tools")}</Alert>}
        />
      )}
      {server && tool && (
        <>
          <div className="flex items-center gap-1 text-sm font-medium">
            {t("arguments")}
            <InfoTip text={t("secrets_hint")} />
          </div>
          <Arguments key={`${server}/${tool}`} server={server} tool={tool} values={action.arguments} onChange={(args) => patch((a) => ({ ...a, arguments: args }))} onInvalid={onInvalid} />
        </>
      )}
    </>
  );
}

function Arguments({ server, tool, values, onChange, onInvalid }) {
  const t = useTexts();
  const { Alert, ProgressIndicator } = ui;
  const [schema, setSchema] = useState(null);
  const [error, setError] = useState(null);
  useEffect(() => {
    let live = true;
    api(`/x/pilot/servers/${server}/tools?name=${encodeURIComponent(tool)}`).then(
      (r) => live && (r.items[0] ? setSchema(r.items[0].input_schema) : setError(t("reason.no_tool"))),
      (e) => live && setError(humanMessage(e)),
    );
    return () => void (live = false);
  }, [server, tool]);
  if (error) return <Alert>{error}</Alert>;
  if (!schema) return <ProgressIndicator active />;
  return (
    <div className="space-y-3">
      <SchemaForm schema={schema} values={values} onChange={onChange} onInvalid={onInvalid} />
    </div>
  );
}
