// SPDX-License-Identifier: Apache-2.0
/** Ustawienia → Dodatki: model, który układa argumenty dla poleceń słownych. Tylko administrator serwera. */
import { api, humanMessage, t as host, ui } from "@xbpm/sdk";
import { useEffect, useState } from "react";
import { useTexts } from "./texts";

const RUNTIMES = ["claude-cli", "copilot-cli", "cursor-cli", "openai-compatible"];

export function Settings() {
  const t = useTexts();
  const { Alert, InfoTip, ModelField, ProgressIndicator, Segmented } = ui;
  const [value, setValue] = useState(null);
  const [error, setError] = useState(null);
  useEffect(() => {
    api("/x/pilot/settings").then(setValue, (e) => setError(humanMessage(e)));
  }, []);
  const save = (next) => {
    setError(null);
    api("/x/pilot/settings", { method: "PUT", body: next }).then(setValue, (e) => setError(humanMessage(e)));
  };
  // trasy ustawień widzi tylko administrator serwera, inni dostają komunikat o braku uprawnień
  if (!value) return error ? <Alert>{error}</Alert> : <ProgressIndicator active />;
  return (
    <div className="space-y-3">
      <h3 className="flex items-center gap-1 text-sm font-semibold">
        {t("model")}
        <InfoTip text={t("model_hint")} />
      </h3>
      {error && <Alert>{error}</Alert>}
      <Segmented
        label={t("model_runtime")}
        value={value.runtime || "system"}
        onChange={(runtime) => save({ runtime: runtime === "system" ? "" : runtime, model: "" })}
        options={[{ value: "system", label: t("model_system") }, ...RUNTIMES.map((r) => ({ value: r, label: host(`agent.runtime.${r}`) }))]}
      />
      {value.runtime && <ModelField label={t("model_name")} runtime={value.runtime} value={value.model || null} onChange={(model) => save({ runtime: value.runtime, model: model ?? "" })} />}
    </div>
  );
}
