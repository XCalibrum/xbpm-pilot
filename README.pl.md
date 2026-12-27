# XBPM Pilot

Dodatek do [XBPM](https://github.com/XCalibrum/abpm). Układasz własne piloty z przycisków przeciąganiem i udostępniasz
je innym.

English: [README.md](README.md).

**Wymaga XBPM z udostępnianiem elementów dodatków** (nowszy niż 0.5.5).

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

## Uprawnienia

Piloty może tworzyć każdy zalogowany. Pilot jest prywatny, dopóki właściciel nie udostępni go osobom lub grupom albo nie
uczyni publicznym. Zmienia i usuwa go tylko właściciel albo administrator.

## Czego jeszcze nie ma

Przyciski nic jeszcze nie robią. Podpinanie procesów i operacji MCP oraz uruchamianie pilota pojawi się w kolejnej
wersji.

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
