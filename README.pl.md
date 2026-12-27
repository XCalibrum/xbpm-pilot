# XBPM Pilot

Dodatek do [XBPM](https://github.com/XCalibrum/abpm). Układasz własne piloty z przycisków przeciąganiem i udostępniasz
je innym.

English: [README.md](README.md).

**Wymaga XBPM 0.5.7 albo nowszego.**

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

## Uruchamianie

Kliknij pilota na liście. Działają tylko przyciski z akcją. Pod pilotem widać, co uruchamia każdy
przycisk i co stało się po naciśnięciu: kroki procesu na żywo, przebieg agenta albo wywołanie MCP z argumentami i wynikiem.
Pilot ma kolory motywu wybranego w XBPM, a animacje szanują systemowe ograniczenie
ruchu.

## Agenci

Agenci XBPM, których skille dają zakres Budowniczego **strony** albo **procesy** (w tym architekt XBPM), mogą zarządzać
pilotami: listują, czytają, tworzą, zmieniają i usuwają je narzędziami `builder_pilot_*`. Działają jako osoba, która
uruchomiła agenta:

- agent widzi i zmienia tylko to, co ta osoba, a akcję ustawi tylko wtedy, gdy ona sama może ją uruchomić,
- agent nie naciska przycisków,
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
