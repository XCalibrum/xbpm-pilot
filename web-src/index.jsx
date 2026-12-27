// SPDX-License-Identifier: Apache-2.0
/** Interfejs dodatku XBPM Pilot: `Page` (menu System → Pilot). */
import { Route, Routes } from "react-router-dom";
import { PilotPage } from "./editor";
import { CreatePage, PilotList } from "./list";
import { ensureStyles } from "./styles";

export function Page() {
  ensureStyles();
  return (
    <Routes>
      <Route index element={<PilotList />} />
      <Route path="new/pilot" element={<CreatePage />} />
      <Route path=":pilotId" element={<PilotPage />} />
    </Routes>
  );
}
