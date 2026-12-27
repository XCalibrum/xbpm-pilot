# XBPM Pilot

Dodatek do [XBPM](https://github.com/XCalibrum/abpm). Układasz własne piloty z przycisków przeciąganiem i udostępniasz
je innym.

English: [README.md](README.md).

**Wymaga XBPM 0.5.6 albo nowszego.**

## Instalacja

W XBPM otwórz **Ustawienia → Dodatki** i wybierz **Zainstaluj z pliku ZIP** z plikiem `xbpm-pilot.zip`. Dodatek
instaluje tylko administrator serwera. **Pilot** pojawia się w grupie System w menu, dla każdego zalogowanego.

## Użycie

1. Otwórz **Pilot** i kliknij **Nowy pilot**. Nadaj mu nazwę.
2. Przeciągnij elementy z palety na pilota albo je kliknij. Pilot ma wiersze, wiersz od 1 do 6 kolumn, a w kolumnie są
   elementy.
3. Elementy: strzałki, litery od A do Z, cyfry od 0 do 9, F1 do F12, spacja, Tab, Enter, Esc i własny przycisk z
   napisem i ikoną. Kierunek strzałki i literę można użyć w pilocie raz.
4. Wiersze i kolumny przeciągasz za uchwyty, elementy bezpośrednio. Z klawiatury strzałki przesuwają zaznaczony element,
   kolumnę albo wiersz, a Delete usuwa element.
5. Kliknij **Zapisz**.

Lista ma kafelki i tabelę, szukanie, pasek liter, strony i własne widoki.

## Akcje

W edytorze zaznacz przycisk i wybierz jego akcję:

- **Proces**: opublikowany proces startuje z zapisanymi wartościami i tekstem wejściowym. Bez AI.
- **Narzędzie MCP**: jedno narzędzie ze stałymi argumentami, wpisanymi w formularz zbudowany ze schematu narzędzia.
  Bez AI.
- **Polecenie dla AI**: piszesz, co ma zrobić narzędzie. Model układa tylko obiekt argumentów (dostaje Twoje polecenie
  oraz nazwę, opis i schemat narzędzia, żadnych narzędzi), XBPM sprawdza, że odpowiedź jest obiektem JSON z polami ze
  schematu, i sam woła narzędzie.

Model ustawia administrator serwera w **Ustawienia → Dodatki → Pilot**. Domyślnie to AI poola systemowego.

Nie wpisuj w argumentach ani poleceniu haseł, kluczy i tokenów. Zapisują się w pilocie.

## Uruchamianie

Kliknij pilota na liście. Działają tylko przyciski z akcją. Obok pilota (na telefonie pod nim) widać, co uruchamia każdy
przycisk i co stało się po naciśnięciu: kroki procesu na żywo albo wywołanie MCP z argumentami i wynikiem. Pilot ma motyw
(Klasyczny, Grafit, Ocean, Las, Zachód) zgodny z jasnym i ciemnym wyglądem, a animacje szanują systemowe ograniczenie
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

Piloty może tworzyć każdy zalogowany. Pilot jest prywatny, dopóki właściciel nie udostępni go osobom lub grupom albo nie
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
