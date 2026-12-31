// SPDX-License-Identifier: Apache-2.0
/** Udostępnienie pilota agentom jako serwer MCP (tylko właściciel i administrator): stan, użycie i cofnięcie. */
import { api, humanMessage, ui, useCurrentUser } from "@xbpm/sdk";
import { Bot, Undo2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { useTexts } from "./texts";

export function AgentsCard({ pilotId }) {
  const t = useTexts();
  const { Alert, Button, Card, ConfirmDialog, LinkButton, ProgressIndicator, RelatedList } = ui;
  const [state, setState] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [stopping, setStopping] = useState(false);
  const { can } = useCurrentUser();
  const url = `/x/pilot/pilots/${pilotId}/agents`;
  const load = useCallback(() => api(url).then(setState, (e) => setError(humanMessage(e))), [url]);
  useEffect(() => {
    void load();
  }, [load]);

  const change = async (action) => {
    setBusy(true);
    setError(null);
    try {
      await action();
      await load();
    } catch (e) {
      setError(humanMessage(e));
    }
    setStopping(false);
    setBusy(false);
  };
  const used = state
    ? [
        ...state.skills.map((s) => ({ ...s, type: "skills", kind: "skill", to: `/config/skills/${s.id}` })),
        ...state.agents.map((a) => ({ ...a, type: "agents", kind: "agent", to: `/agents/${a.id}` })),
      ]
    : [];

  return (
    <>
      <Card title={t("agents")} collapseKey="pilot-agents" info={t("agents_info")}>
        {error && <Alert>{error}</Alert>}
        {(!state && !error) || busy ? <ProgressIndicator active /> : null}
        {state && !state.supported && <Alert>{t("agents_old")}</Alert>}
        {state?.supported && (
          <div className="flex flex-col items-start gap-2 text-sm">
            <p>{state.shared ? t("agents_on", { name: state.name }) : t("agents_off")}</p>
            {!state.shared && !state.allowed && <p className="text-muted">{t("agents_no_right")}</p>}
            <div className="flex flex-wrap gap-2">
              {state.shared ? (
                <>
                  {can("mcp.view") && (
                    <LinkButton to={`/config/mcp/${state.server_id}`}>
                      <Bot size={14} aria-hidden />
                      {t("agents_server")}
                    </LinkButton>
                  )}
                  {state.allowed && (
                    <Button variant="ghost" onClick={() => setStopping(true)}>
                      <Undo2 size={14} aria-hidden />
                      {t("agents_stop")}
                    </Button>
                  )}
                </>
              ) : (
                state.allowed && (
                <Button variant="primary" busy={busy} onClick={() => change(() => api(url, { method: "POST" }))}>
                  <Bot size={14} aria-hidden />
                  {t("agents_share")}
                </Button>
                )
              )}
            </div>
          </div>
        )}
      </Card>
      {state?.shared && (
        <RelatedList
          label={t("agents_used")}
          collapseKey="pilot.used_by"
          empty={t("agents_unused")}
          items={used.map((item) => ({
            id: `${item.type}-${item.id}`,
            name: item.name,
            kind: t(`used.${item.kind}`),
            to: item.to,
            // agent ma serwer przez skill, więc odpina się go od skilla
            ...(item.type === "skills" && can("skill.manage")
              ? {
                  onRemove: () => void change(() => api(`/skills/${item.id}/links/mcp_servers/${state.server_id}`, { method: "DELETE" })),
                  removeLabel: t("detach", { name: item.name }),
                }
              : {}),
          }))}
        />
      )}
      <ConfirmDialog
        open={stopping}
        onOpenChange={setStopping}
        title={t("agents_stop_title")}
        message={t("agents_stop_message")}
        confirmLabel={t("agents_stop")}
        onConfirm={() => change(() => api(url, { method: "DELETE" }))}
      />
    </>
  );
}
