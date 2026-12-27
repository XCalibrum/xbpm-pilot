// SPDX-License-Identifier: Apache-2.0
/** Interfejs dodatku XBPM Pilot: `Page` (menu System → Pilot) i `Settings` (Ustawienia → Dodatki). */
import { Route, Routes } from "react-router-dom";
import { PilotPage } from "./editor";
import { CreatePage, PilotList } from "./list";
import { RunPage } from "./run";
import { Settings as ModelSettings } from "./settings";
import { ensureStyles } from "./styles";

export function Settings() {
  ensureStyles();
  return <ModelSettings />;
}

export function Page() {
  ensureStyles();
  return (
    <Routes>
      <Route index element={<PilotList />} />
      <Route path="new/pilot" element={<CreatePage />} />
      <Route path=":pilotId" element={<RunPage />} />
      <Route path=":pilotId/edit" element={<PilotPage />} />
    </Routes>
  );
}
