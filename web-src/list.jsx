// SPDX-License-Identifier: Apache-2.0
/** Lista pilotów jak inne listy XBPM: kafelki albo tabela, szukanie, litery, strony i własne widoki. */
import { api, ApiError, assistant, humanMessage, t as host, ui, useCurrentUser } from "@xbpm/sdk";
import { Gamepad2, Plus, SearchX } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { useTexts } from "./texts";

export const HOME = "/addons/pilot";
// czat na ekranie (nowszy XBPM): bez niego agent zna tylko adres i tytuł
const useList = assistant?.useAssistantList ?? (() => {});
const useForm = assistant?.useAssistantForm ?? (() => {});
const DEFAULT = { query: "", letter: "", scope: "all" };
const SORTS = ["name", "updated"];

export function PilotList() {
  const t = useTexts();
  const { Alert, AlphaBar, EmptyState, FilterBar, LinkButton, Page, Pagination, ProgressIndicator, SavedViewsMenu, Segmented, TileGrid } = ui;
  const [items, setItems] = useState(null);
  const [error, setError] = useState(null);
  const [filter, setFilter] = useState(DEFAULT);
  const [page, setPage] = useState(1);
  const [viewId, setViewId] = useState("");
  const [size, setSize] = ui.usePageSize();
  const [sort, setSort] = ui.useListSort(HOME, SORTS, { key: "name", dir: "asc" });
  const saved = ui.useSavedViews(HOME);
  const { user, can } = useCurrentUser();
  const me = user?.id;

  const load = useCallback(async () => {
    try {
      setItems((await api("/x/pilot/pilots")).items);
      setError(null);
    } catch (e) {
      setError(humanMessage(e));
    }
  }, []);
  useEffect(() => {
    void load();
  }, [load]);

  const change = (patch) => {
    setFilter((f) => ({ ...f, ...patch }));
    setPage(1);
  };
  const needle = filter.query.trim().toLocaleLowerCase("pl");
  const scoped = (items ?? []).filter(
    (p) => p.name.toLocaleLowerCase("pl").includes(needle) && (filter.scope === "all" || (filter.scope === "mine" ? p.owner_id === me : p.visibility === "public")),
  );
  const letters = ui.letterCounts(scoped.map((p) => p.name));
  const sign = sort.dir === "asc" ? 1 : -1;
  const sorted = scoped
    .filter((p) => ui.matchesLetter(p.name, filter.letter))
    .sort((a, b) => sign * (sort.key === "name" ? a.name.localeCompare(b.name, "pl") : a.updated_at.localeCompare(b.updated_at)) || a.name.localeCompare(b.name, "pl"));
  const here = Math.min(page, ui.pageCount(sorted.length, size));
  const shown = ui.pageSlice(sorted, here, size);

  const active = saved.views.find((v) => v.id === viewId);
  const base = active ? active.state : DEFAULT;
  const dirty = Object.keys(DEFAULT).some((k) => filter[k] !== (base[k] ?? DEFAULT[k]));
  const apply = (view) => {
    setFilter({ ...DEFAULT, ...view?.state });
    setViewId(view?.id ?? "");
    setPage(1);
  };
  const pickSort = (key) => setSort({ key, dir: key === sort.key ? (sort.dir === "asc" ? "desc" : "asc") : key === "name" ? "asc" : "desc" });
  const columns = [
    { id: "buttons", label: t("col_buttons") },
    { id: "rows", label: t("col_rows") },
  ];
  const activeFilters = [
    ...(filter.scope !== "all" ? [host(`visibility.scope.${filter.scope}`)] : []),
    ...(sort.key !== "name" || sort.dir !== "asc" ? [host(sort.key === "updated" ? "sort.updated" : "sort.name")] : []),
  ];

  useList({
    params: [
      assistant?.searchParam(host, filter.query, (query) => change({ query })),
      assistant?.letterParam(host, filter.letter, letters, (letter) => change({ letter })),
      { key: "scope", label: host("visibility.scope"), value: filter.scope, set: (scope) => change({ scope }), options: ["all", "mine", "public"].map((v) => ({ value: v, label: host(`visibility.scope.${v}`) })) },
      { key: "sort", label: host("sort.label"), value: sort.key, set: (k) => k !== sort.key && pickSort(k), options: SORTS.map((v) => ({ value: v, label: host(`sort.${v}`) })) },
      ...(assistant?.pageParams(host, here, setPage, size, (s) => (setSize(s), setPage(1)), ui.PAGE_SIZES ?? [size]) ?? []),
    ],
    total: sorted.length,
    items: shown.map((p) => ({ id: p.id, name: p.name })),
    open: `${HOME}/{id}`,
    ready: !!items,
    refresh: () => void load(),
  });

  return (
    <Page
      title="Pilot"
      actions={
        can("remote.manage") && (
          <LinkButton to={`${HOME}/new/pilot`} variant="primary">
            <Plus size={14} aria-hidden />
            {t("new")}
          </LinkButton>
        )
      }
    >
      {error && <Alert>{error}</Alert>}
      <ProgressIndicator active={!items && !error} />
      {items && items.length > 0 && (
        <>
          <FilterBar
            viewToggle
            columns={columns}
            extra={
              <SavedViewsMenu
                views={saved.views}
                activeId={viewId}
                dirty={dirty}
                onApply={apply}
                onSave={(name, id) => setViewId(saved.save(name, filter, id).id)}
                onRemove={(id) => {
                  saved.remove(id);
                  apply(null);
                }}
              />
            }
            search={filter.query}
            onSearch={(query) => change({ query })}
            searchLabel={t("search")}
            label={t("filters")}
            active={activeFilters}
          >
            <Segmented label={host("visibility.scope")} value={filter.scope} onChange={(scope) => change({ scope })} options={["all", "mine", "public"].map((v) => ({ value: v, label: host(`visibility.scope.${v}`) }))} />
            <Segmented label={host("sort.label")} value={sort.key} onChange={pickSort} options={SORTS.map((v) => ({ value: v, label: host(`sort.${v}`) }))} />
          </FilterBar>
          <AlphaBar letters={letters} value={filter.letter} onChange={(letter) => change({ letter })} />
        </>
      )}
      {items && !items.length && <EmptyState icon={Gamepad2} text={t("empty")} />}
      {items && items.length > 0 && !sorted.length && <EmptyState icon={SearchX} text={t("none_found")} />}
      {shown.length > 0 && (
        <TileGrid label="Pilot" columns={columns} sort={{ keys: SORTS, key: sort.key, dir: sort.dir, onSort: pickSort }}>
          {shown.map((p) => (
            <PilotTile key={p.id} pilot={p} reload={load} fail={setError} />
          ))}
        </TileGrid>
      )}
      <Pagination page={here} size={size} total={sorted.length} onPage={setPage} onSize={(s) => (setSize(s), setPage(1))} />
    </Page>
  );
}

function PilotTile({ pilot: p, reload, fail }) {
  const t = useTexts();
  const { ShareButton, Tile, TileActions, TileIcon } = ui;
  return (
    <Tile
      to={`${HOME}/${p.id}`}
      mark={<TileIcon icon={Gamepad2} />}
      title={p.name}
      audit={p}
      meta={[t("buttons", { count: p.buttons }), t("rows", { count: p.rows }), ...(p.visibility === "public" ? [t("public")] : [])]}
      cells={{ buttons: p.buttons, rows: p.rows }}
      action={
        <TileActions
          editTo={`${HOME}/${p.id}/edit`}
          readOnly={!p.editable}
          name={p.name}
          deletePath={`/x/pilot/pilots/${p.id}`}
          deleteTitle={t("delete_title")}
          deleteMessage={t("delete_message", { name: p.name })}
          onDeleted={reload}
          onError={fail}
          extra={p.editable ? <ShareButton kind="x.pilot.pilot" id={p.id} name={p.name} visibility={p.visibility} onChanged={reload} /> : null}
        />
      }
    />
  );
}

/** Nowy pilot: sama nazwa, układ buduje się w edytorze. */
export function CreatePage() {
  const t = useTexts();
  const navigate = useNavigate();
  const { FormPage, InputField, ProgressIndicator } = ui;
  const { can } = useCurrentUser();
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [errors, setErrors] = useState([]);
  const create = async () => {
    setBusy(true);
    setErrors([]);
    try {
      const pilot = await api("/x/pilot/pilots", { method: "POST", body: { name } });
      navigate(`${HOME}/${pilot.id}/edit`, { replace: true });
    } catch (e) {
      setErrors([e instanceof ApiError ? e.message : humanMessage(e)]);
      setBusy(false);
    }
  };
  useForm({ fields: [assistant?.textField("name", t("name"), name, setName, { required: true })] });
  if (!can("remote.manage")) return <Navigate to={HOME} replace />;
  return (
    <FormPage title={t("new")} crumbs={[{ label: "Pilot", to: HOME }]} cancelTo={HOME} submitLabel={t("create")} busy={busy} errors={errors} onSubmit={create}>
      <InputField label={t("name")} value={name} onChange={setName} required maxLength={80} />
      <ProgressIndicator active={busy} />
    </FormPage>
  );
}
