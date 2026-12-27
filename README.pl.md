# XBPM Pilot

Dodatek do [XBPM](https://github.com/XCalibrum/abpm). Układasz własne piloty z przycisków przeciąganiem i udostępniasz
je innym.

English: [README.md](README.md).

**Wymaga XBPM 0.5.7 albo nowszego. Udostępnianie agentom wymaga XBPM z serwerami MCP dodatków.**

## Instalacja

W XBPM otwórz **Ustawienia → Dodatki** i kliknij **Zainstaluj Pilot**. Serwer bez dostępu do GitHuba: pobierz
`xbpm-pilot.zip` z [wydań](https://github.com/XCalibrum/xbpm-pilot/releases) i wybierz **Zainstaluj z pliku ZIP**. Dodatek
instaluje tylko administrator serwera. **Pilot** pojawia się w grupie System w menu, dla każdego zalogowanego.

## Użycie

1. Otwórz **Pilot** i kliknij **Nowy pilot**. Nadaj mu nazwę.
2. Przeciągnij elementy z palety na pilota albo je kliknij. Pilot ma wiersze, wiersz od 1 do 6 kolumn, a w kolumnie są
   elementy.
3. Elementy: strzałki, litery od A do Z, cyfry od 0 do 9, F1 do F12, spacja, Tab, Enter, Esc i własny przycisk z
   napisem i ikoną. Kierunek strzałki i literę można użyć w pilocie raz.
4. Wiersze i kolumny przeciągasz za uchwyty, elementy bezpośrednio. Z klawiatury strzałki przesuwają element,
   kolumnę albo wiersz, a Delete usuwa element. Krzyżyk na elemencie go usuwa.
5. Kliknij **Zapisz**.

Lista ma kafelki i tabelę, szukanie, pasek liter, strony i własne widoki.

## Akcje

W edytorze kliknij element na pilocie. Jego ustawienia otwierają się na osobnej stronie i tam wybierasz akcję:

- **Proces**: opublikowany proces startuje z zapisanymi wartościami i tekstem wejściowym. Bez AI.
- **Narzędzie MCP**: jedno narzędzie ze stałymi argumentami, wpisanymi w formularz zbudowany ze schematu narzędzia.
  Bez AI.
- **Polecenie dla AI**: wybierasz agenta i piszesz polecenie. Naciśnięcie uruchamia przebieg tego agenta z jego skillami
  i narzędziami jako osoba, która nacisnęła, a widok pilota pokazuje, co agent robi.

Nie wpisuj w argumentach ani poleceniu haseł, kluczy i tokenów. Zapisują się w pilocie.

## Udostępnienie agentom

Każdy element może mieć **opis** (w ustawieniach elementu). Widać go jako podpowiedź, czyta go też agent.

Na stronie pilota, w sekcji **Agenci AI**, właściciel albo administrator z prawem do serwerów MCP klika **Udostępnij
agentom**. W zakładce MCP pojawia się serwer **Pilot: nazwa**. Dodajesz go do skilla, a skill do agenta. Narzędzia serwera:

- po jednym na każdy przycisk z akcją, bez argumentów (wszystko, co uruchamia, jest zapisane w pilocie),
- `buttons`: co jest na pilocie i co robi każdy przycisk,
- `status`: stan i wynik procesu albo agenta uruchomionego przyciskiem.

Agent naciska **z prawami osoby, która go uruchomiła** (proces bez człowieka działa w imieniu właściciela przebiegu).
Widzi tylko przyciski, które ta osoba może nacisnąć. Przycisk zmieniony w trakcie przebiegu nie zadziała do następnego
przebiegu. XBPM ogranicza długość łańcucha i liczbę naciśnięć, a w trybie blokady nie pozwala naciskać przebiegowi,
który czytał dane spoza firmy. **Cofnij udostępnienie** usuwa serwer i odpina go od skilli. Opisy przycisków trafiają
do agentów innych osób, którym udostępniasz pilota i serwer.

## Uruchamianie

Kliknij pilota na liście. Działają tylko przyciski z akcją. Pod pilotem widać, co uruchamia każdy
przycisk i co stało się po naciśnięciu: kroki procesu na żywo, przebieg agenta albo wywołanie MCP z argumentami i wynikiem.
Pilot ma kolory motywu wybranego w XBPM, a animacje szanują systemowe ograniczenie
ruchu.

## Aplikacje

XBPM Desktop i jego wersja w przeglądarce pokazują **Pilota**, gdy na serwerze jest włączony ten dodatek, a osoba ma
uprawnienie do pilotów. Wybierasz pilota i naciskasz przyciski. Układanie zostaje w przeglądarce XBPM. Z aplikacji
przycisk podlega tym samym regułom co reszta aplikacji: proces musi być dostępny w tej aplikacji („Dostępny w”), agent
musi mieć „Dostępny w aplikacji”, a przełączniki administratora obowiązują.

API dla aplikacji (token OAuth z zakresem `pilots.use`):

```
GET  /api/ext/v1/me                                      features.pilot
GET  /api/ext/v1/addons/pilot/pilots?q=&offset=&limit=   {items: [{id, name, owner_name, buttons, updated_at}], total}
GET  /api/ext/v1/addons/pilot/pilots/{id}                {id, name, ..., rows: [{id, columns: [{id, elements: [
                                                          {id, type, value?, label?, icon?, action}]}]}]}
POST /api/ext/v1/addons/pilot/pilots/{id}/press          {element_id, seen}
GET  /api/ext/v1/addons/pilot/activity/process/{run_id}  {id, name, status, finished, waiting_for_human, error,
                                                          result, steps: [{id, title, kind, status, output, ...}]}
GET  /api/ext/v1/addons/pilot/activity/agent/{run_id}    {id, status, finished, answer, error, tools: [name]}
```

`action` is `null` for a button without one, otherwise `{kind: "process" | "mcp" | "agent", available, reason,
target?, details?, key?}`. `reason` (when not available): `no_access`, `no_permission`, `no_tool`, `not_ready`,
`not_in_app`. Send `key` back as `seen`. The answer of a press is `{kind, target, ok, error?}` with `run_id` (process),
`agent_run_id` (agent), or `arguments` and `result` (MCP tool). Status 409 `pilot.changed` means somebody changed the
button: read the remote again.

## Agenci

Agenci XBPM, których skille dają zakres Budowniczego **strony** albo **procesy** (w tym architekt XBPM), mogą zarządzać
pilotami: listują, czytają, tworzą, zmieniają i usuwają je narzędziami `builder_pilot_*`. Działają jako osoba, która
uruchomiła agenta:

- agent widzi i zmienia tylko to, co ta osoba, a akcję ustawi tylko wtedy, gdy ona sama może ją uruchomić,
- tymi narzędziami nie naciska przycisków (do naciskania służy udostępniony serwer MCP pilota),
- przebieg, który czytał dane spoza firmy (e-mail, sieć, usługi zewnętrzne), nie ustawia i nie zmienia przycisków z
  akcją, bo potem nacisnąłby je człowiek,
- w rozmowie przewodnika agent zmienia i usuwa tylko piloty utworzone w tej rozmowie,
- każda zmiana trafia do audytu.

Potrzebny jest XBPM z narzędziami agentów dla dodatków. W starszym dodatek działa bez nich.

## Uprawnienia

Role w XBPM decydują, kto widzi **Pilot** w menu i naciska przyciski (*Piloty: podgląd i naciskanie*), a kto tworzy
i zmienia piloty (*Piloty: tworzenie i zmiany*). Domyślnie podgląd mają wszystkie role, które coś uruchamiają, a tworzą
autorzy procesów i agentów, konfigurator i administrator. Pilot jest prywatny, dopóki właściciel nie udostępni go osobom lub grupom albo nie
uczyni publicznym. Zmienia i usuwa go tylko właściciel albo administrator.

Przycisk zawsze działa **z prawami osoby, która go naciska**. Udostępnienie pilota nie daje dostępu do jego procesów ani
serwerów MCP: bez tego dostępu przycisk jest nieaktywny. Ktoś inny może ustawić przycisk, który naciskasz ze swoimi
prawami, dlatego widok pilota pokazuje prawdziwy proces albo serwer i narzędzie każdego przycisku, niezależnie od napisu
na nim. Zapisanie nowej albo zmienionej akcji wymaga, żeby autor sam mógł ją uruchomić. Gdy przycisk zmieni się, kiedy
patrzysz na pilota, naciśnięcie jest odrzucane, dopóki nie zobaczysz nowego celu.

## Dane

Piloty są w SQLite w katalogu danych dodatku na serwerze XBPM. Przetrwają aktualizację i usunięcie dodatku.

## Rozwój

```
npm install
npm run pack        # web/index.js i dist/xbpm-pilot.zip
npm test            # operacje na układzie w edytorze
python -m pytest tests/test_layout.py
```

`tests/test_in_xbpm.py` przechodzi całość wewnątrz XBPM (patrz nagłówek pliku).

Licencja: [Apache 2.0](LICENSE).
