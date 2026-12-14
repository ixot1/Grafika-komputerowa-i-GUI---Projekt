# MapForge 2D — Edytor Map dla Gier 2D

Natywna aplikacja desktopowa do tworzenia map 2D z kafelków, napisana w Pythonie 3.11+ z użyciem PySide6 (Qt 6).
Projekt przygotowany na przedmiot Grafika Komputerowa i GUI (PWr).

## Funkcje

* Malowanie mapy kafelkami: ołówek, gumka, prostokąt, wypełnianie, stempel
* Własny tileset z pliku PNG (kafelki 16, 32 lub 64 px) albo wbudowany zestaw domyślny
* Paleta pokazuje cały tileset: kliknięcie wybiera kafelek, przeciągnięcie zaznacza kilka kafelków naraz (np. całe drzewo) i maluje nimi stemplem
* Warstwy: widoczność, blokada, kolejność, zmiana nazwy
* Obiekty na mapie: dodawanie, przeciąganie, obrót, kopiowanie i wklejanie, przyciąganie do siatki
* Cofanie i ponawianie zmian (Ctrl+Z / Ctrl+Y)
* Zapis i odczyt projektów w formacie JSON, eksport mapy do PNG, import map z programu Tiled (TMJ)
* Minimapa, przybliżanie i dopasowanie mapy do okna
* Motywy (ciemny, jasny, wysoki kontrast) i dwa języki interfejsu (polski, angielski)

## Wymagania
* Python 3.11+
* PySide6
* pytest

## Instalacja i uruchomienie
1. (Zalecane) Utwórz i włącz środowisko wirtualne:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   ```
   Na Linuksie i macOS: `source .venv/bin/activate`
2. Zainstaluj zależności:
   ```
   pip install -r requirements.txt
   ```
3. Uruchom aplikację:
   ```
   python main.py
   ```
4. Uruchom testy jednostkowe:
   ```
   pytest tests/
   ```

## Najważniejsze skróty

| Skrót | Działanie |
|---|---|
| `V` / `B` / `E` / `U` / `G` / `S` / `H` | Zaznaczanie / Ołówek / Gumka / Prostokąt / Wypełnianie / Stempel / Przesuwanie widoku |
| `R` | obrót zaznaczonego obiektu o 90° |
| strzałki | przesunięcie zaznaczonego obiektu o jedną kratkę |
| Del | usunięcie zaznaczonego obiektu |
| Ctrl+C / Ctrl+V / Ctrl+A | kopiuj / wklej / zaznacz wszystko |
| Ctrl+Z / Ctrl+Y | cofnij / ponów |
| Ctrl+S / Ctrl+Shift+S | zapisz / zapisz jako |
| Ctrl++ / Ctrl+- / Ctrl+0 | przybliż / oddal / dopasuj mapę do okna |

## Struktura projektu

```
main.py        punkt startowy aplikacji
app/           kod aplikacji (model mapy, płótno, panele, menu, zapis/odczyt)
tests/         testy pytest
docs/          dokumentacja
```

## Dokumentacja
* [Instrukcja użytkownika](docs/user_manual.md): jak korzystać z programu
* [Dokumentacja techniczna](docs/technical_documentation.md): architektura, moduły, format pliku projektu

## Autorzy
* Filip Frąszczak
* Michał Gębka
* Rafał Majchrowski
* Jakub Włodarski
* Mateusz Wróbel
