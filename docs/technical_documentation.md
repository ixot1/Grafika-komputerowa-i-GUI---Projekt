# MapForge 2D — dokumentacja techniczna

## 1. Cel i technologie

MapForge 2D to desktopowy edytor map 2D złożonych z kafelków (tile map).
Projekt na przedmiot „Grafika komputerowa i GUI” (PWr).

| Element | Technologia |
|---|---|
| Język | Python 3.11+ |
| GUI | PySide6 (Qt 6) — `QMainWindow`, `QGraphicsView`/`QGraphicsScene`, `QDockWidget` |
| Cofanie/ponawianie | `QUndoStack` + własne klasy `QUndoCommand` |
| Zapis projektów | JSON |
| Testy | pytest |

Uruchomienie: `python main.py`. Testy: `pytest tests/`.

## 2. Struktura projektu

```
main.py                  punkt startowy (tworzy QApplication i główne okno)
app/
  map_model.py           model danych: MapModel, Layer, MapObject (bez zależności od GUI)
  commands.py            komendy undo/redo (QUndoCommand)
  canvas.py              CanvasView — płótno: rysowanie mapy, narzędzia, obsługa myszy i klawiatury
  main_window.py         główne okno: menu, panele, łączenie sygnałów, zapis/odczyt
  minimap.py             MinimapView — pomniejszony podgląd mapy
  tile_palette.py        paleta kafelków (wczytywanie i cięcie tilesetu)
  layers_panel.py        panel warstw
  properties_panel.py    panel właściwości mapy/obiektu
  toolbar.py             pasek narzędzi i skróty narzędzi
  status_bar.py          pasek stanu
  tools.py               ToolType (lista narzędzi) i ToolManager (aktywne narzędzie, wzór stempla)
  project_io.py          zapis/odczyt projektu JSON
  image_export.py        eksport mapy do PNG
  tiled_import.py        import map z programu Tiled (format TMJ)
  localization.py        teksty PL/EN (LocalizationManager)
  themes.py              motywy (arkusze stylów Qt)
  settings.py            ustawienia użytkownika (mapforge_settings.json)
tests/                   testy pytest (model, komendy, import Tiled)
docs/                    dokumentacja
```

## 3. Architektura

Aplikacja jest podzielona na trzy warstwy:

1. **Model** (`map_model.py`). Czyste klasy Pythona bez importów z Qt, dzięki czemu łatwo je testować.
2. **Widoki** (`canvas.py`, panele, `minimap.py`). Wyświetlają model i zgłaszają działania użytkownika **sygnałami Qt**.
3. **Okno główne** (`main_window.py`). Łączy sygnały widoków, tworzy komendy undo i decyduje, co odświeżyć.

Typowy przepływ (malowanie ołówkiem):

```
mysz -> CanvasView.paint_tile()          zmienia model i od razu odświeża jeden kafelek na scenie
puszczenie myszy -> sygnał map_modified(changes)
MapForgeMainWindow.on_map_modified()     tworzy CommandPaintTiles i wrzuca na QUndoStack
QUndoStack.indexChanged -> on_undo_index_changed()
                                         ustawia flagę "niezapisane zmiany" (* w tytule)
```

### 3.1 Model danych

- `MapModel`: rozmiar mapy w kafelkach (`width`, `height`), rozmiar kafelka w px (`tile_size`), ścieżka tilesetu (`tileset_path`), lista warstw, aktywna warstwa, siatki kafelków i lista obiektów.
- `grid_data`: słownik `id warstwy -> lista wierszy`. `grid_data[layer_id][gy][gx]` to numer kafelka w tilesecie, a `-1` oznacza puste pole.
- `Layer`: `id`, `name`, `visible`, `locked`. Kolejność w `MapModel.layers` to kolejność rysowania (pierwsza warstwa jest na dole).
- `MapObject`: prostokątny obiekt na mapie z pozycją w pikselach (`x`, `y`), rozmiarem, obrotem, skalą, kolorem, widocznością i warstwą (`layer_id`).

Ważniejsze metody `MapModel`:

| Metoda | Opis |
|---|---|
| `set_tile` / `get_tile` | zmiana i odczyt kafelka (ze sprawdzeniem zakresu) |
| `flood_fill` | wypełnianie obszaru (BFS), zwraca listę zmian do undo |
| `copy_region` | kopiuje prostokąt kafelków jako wzór stempla |
| `add_layer` / `remove_layer` / `move_layer` | operacje na warstwach |
| `add_object` / `remove_object` / `get_object_by_id` | operacje na obiektach |
| `MapObject.duplicate` | kopia obiektu z nowym id (kopiuj/wklej) |
| `to_dict` / `from_dict` | konwersja do/z JSON |

### 3.2 Cofanie i ponawianie (`commands.py`)

Każda zmiana, którą da się cofnąć, jest komendą `QUndoCommand` z metodami `redo()` i `undo()`:

| Komenda | Zastosowanie |
|---|---|
| `CommandPaintTiles` | ołówek, gumka, prostokąt, wypełnianie, stempel; trzyma listę `(gx, gy, stary, nowy)` |
| `CommandAddObject` | dodanie obiektu, wklejenie |
| `CommandRemoveObject` | usunięcie obiektu |
| `CommandModifyObjectProps` | przesunięcie (mysz, strzałki), obrót (`R`) |

- `CommandPaintTiles.undo()` przechodzi zmiany **od końca**. Jeśli ten sam kafelek zmienił się w jednym pociągnięciu kilka razy (np. stemplem), wraca jego pierwotna wartość.
- Działania na wielu obiektach naraz (usuwanie, wklejanie, przesuwanie strzałkami) są łączone w **makro** (`beginMacro`/`endMacro`), więc cofa się je jednym Ctrl+Z.
- `QUndoStack.push()` od razu wywołuje `redo()`. Narzędzia malujące zmieniają model wcześniej, więc ponowne `redo()` niczego nie psuje.
- Po każdej zmianie stosu (`indexChanged`) scena jest przebudowywana. Wyjątek to wrzucenie komendy malowania: płótno już samo zaktualizowało kafelki, więc okno główne pomija wtedy przebudowę (flaga `skip_redraw_on_push`).
- Zmiany z panelu właściwości i panelu warstw **nie** są cofane, tylko oznaczają projekt jako zmieniony.

### 3.3 Rysowanie mapy (`canvas.py`)

Plik jest podzielony na sekcje: rysowanie sceny, mysz, narzędzia malowania kafelków (`paint_tile`, `fill_rect`, `fill_area`, `paint_stamp`), zaznaczanie obiektów, klawiatura i przybliżanie.

`CanvasView` dziedziczy po `QGraphicsView` i rysuje scenę `QGraphicsScene`:

- każdy niepusty kafelek to `QGraphicsPixmapItem`, każdy obiekt to `QGraphicsRectItem`, a siatka to linie;
- kolejność rysowania ustala `zValue`: kafelki mają numer warstwy (0, 1, 2…), obiekty `OBJECTS_Z = 100`, siatka `GRID_Z = 200`, podgląd zaznaczenia `PREVIEW_Z = 999`, ramka kursora 1000;
- `redraw_scene()` buduje całą scenę od nowa (przy otwarciu mapy, cofaniu, zmianie warstw itp.). Przed czyszczeniem zapamiętuje zaznaczone obiekty i potem je przywraca. Na czas przebudowy blokuje sygnały sceny, żeby wyczyszczenie sceny nie wyglądało jak odznaczenie przez użytkownika.

**Optymalizacja malowania.** Przebudowa całej sceny dla mapy 200×200 to 40 000 elementów i ok. 1–2 s. Dlatego przy malowaniu płótno zmienia tylko konkretne elementy:

- słownik `tile_items[(id warstwy, gx, gy)]` przechowuje element sceny każdego kafelka;
- `update_tile()` usuwa stary element i dodaje nowy tylko dla jednego pola.

Pomiar na mapie 200×200: 10 kafelków jednym pociągnięciem trwało ok. 76 s przed zmianą, a po zmianie ok. 0,06 s.

**Obsługa myszy** zależy od aktywnego narzędzia (`ToolManager.active_tool`):

| Narzędzie | Wciśnięcie | Ruch | Puszczenie |
|---|---|---|---|
| Ołówek / Gumka | maluje kafelek | maluje kolejne kafelki | wysyła `map_modified` |
| Prostokąt | zapamiętuje róg | podgląd prostokąta | wypełnia prostokąt (`fill_rect`) i wysyła `map_modified` |
| Wypełnianie | `fill_area` (`flood_fill` w modelu) | — | wysyła `map_modified` |
| Stempel | lewy: maluje wzór; prawy: zaczyna zaznaczać wzór | maluje / podgląd | zapisuje wzór (`copy_region`) |
| Zaznaczanie | zaznaczanie i przeciąganie obiektów robi Qt | — | `object_moved` dla przesuniętych obiektów |
| Dodawanie obiektu | `add_object_requested(x, y)`, obiekt tworzy okno główne | — | — |
| Przesuwanie widoku | przewija widok (także środkowy przycisk myszy) | | |

Obiekty można zaznaczać i przeciągać tylko narzędziem Zaznaczanie. Przy włączonym „Przyciągaj obiekty do siatki” pozycja po puszczeniu jest zaokrąglana do najbliższego rogu kratki.

Klawisze `R` (obrót o 90°) i strzałki (przesunięcie o kratkę) obsługuje `keyPressEvent` płótna. Gdy nic nie jest zaznaczone, strzałki przewijają widok.

### 3.4 Panele

- **Paleta** (`tile_palette.py`) dzieli obrazek tilesetu na kafelki o rozmiarze z listy (16/32/64 px). Jeśli żaden plik nie jest wczytany, generuje domyślny tileset z 16 kolorowymi kafelkami. Tileset jest pokazany jako jeden obrazek (`TilesetView`, każdy kafelek powiększony do 32 px). Zaznaczony prostokąt zamienia na wzór funkcja `pattern_from_tileset_rect()` z `tools.py`; paleta wysyła go sygnałem `pattern_selected`, a okno główne przy kilku kafelkach włącza Stempel. Inne sygnały: `tileset_imported` i `tile_size_changed`.
- **Warstwy** (`layers_panel.py`): checkbox przy warstwie to widoczność, przyciski służą do blokady, zmiany kolejności i nazwy. Lista jest odwrócona względem `MapModel.layers`, więc warstwa rysowana na wierzchu jest na górze listy.
- **Właściwości** (`properties_panel.py`) pokazują właściwości mapy (edytowalna nazwa) albo zaznaczonego obiektu (nazwa, pozycja, rozmiar, obrót, skala, warstwa, widoczność).
- **Minimapa** (`minimap.py`) to drugi `QGraphicsView` pokazujący **tę samą scenę** co płótno, dopasowaną `fitInView`. Nie trzeba więc niczego rysować dwa razy. Czerwona ramka (`drawForeground`) to obszar widoczny na płótnie, a kliknięcie centruje płótno w tym miejscu.

### 3.5 Okno główne (`main_window.py`)

Metody są pogrupowane w sekcje oznaczone komentarzem `# ====`, w tej samej kolejności co menu:
budowa okna (`create_panels`, `connect_signals`, `create_menus`), Plik, niezapisane zmiany, Edycja,
zmiany mapy i obiektów, Widok, Ustawienia i pomoc.

- Nowa pozycja menu to jedna linia: `self.add_menu_action(menu, "klucz_tłumaczenia", self.metoda, "Ctrl+K")`.
- Nowy panel boczny: `self.add_dock(widget, "klucz_tłumaczenia", Qt.DockWidgetArea.RightDockWidgetArea)`.
- Lista opcji „jedna z wielu” (motyw, język): `add_choice_actions()`; wybraną wartość metoda odczytuje przez `action.data()`.

- `set_map_model()` podmienia model we wszystkich panelach przy nowym projekcie, otwarciu pliku i imporcie z Tiled. Czyści stos undo, bo stare komendy dotyczą poprzedniego modelu, i wczytuje tileset zapisany w modelu.
- `current_file_path` to plik, do którego zapisuje „Zapisz”. `None` oznacza, że „Zapisz” działa jak „Zapisz jako…”.
- `is_modified` steruje gwiazdką `*` w tytule. `maybe_save()` pyta o zapis przed zamknięciem okna, nowym projektem, otwarciem pliku i importem.
- Lista autorów do okna „O programie” jest w stałej `AUTHORS`.

## 4. Format pliku projektu (JSON)

```json
{
    "version": "1.0",
    "name": "Moja mapa",
    "width": 40,
    "height": 30,
    "tile_size": 32,
    "tileset_path": "C:/tilesety/las.png",
    "active_layer_id": "layer_terrain",
    "layers": [
        {"id": "layer_terrain", "name": "Teren", "visible": true, "locked": false}
    ],
    "grid_data": {
        "layer_terrain": [[-1, 3, 3], [0, 0, 1]]
    },
    "objects": [
        {"id": "…uuid…", "name": "Skrzynia", "type": "rect", "x": 64.0, "y": 96.0,
         "width": 32.0, "height": 32.0, "rotation": 90.0, "scale": 1.0, "visible": true,
         "layer_id": "layer_terrain", "color": "#3498db", "image_path": ""}
    ]
}
```

`tileset_path` jest ścieżką bezwzględną. Jeśli przy otwarciu pliku tilesetu nie ma, program pokazuje ostrzeżenie i używa domyślnego tilesetu.

## 5. Import z Tiled (`tiled_import.py`)

`import_tiled_tmj(path)` zwraca `(model, warnings)`. Importowane są zwykłe warstwy kafelków zapisane jako lista liczb. W Tiled 0 oznacza puste pole, a numeracja zaczyna się od 1, więc wartości są przesuwane o −1.

Pomijane elementy (każdy dodaje klucz tłumaczenia do `warnings`, a okno pokazuje listę ostrzeżeń):

| Element | Klucz |
|---|---|
| mapa nieortogonalna (izometryczna, heksagonalna) | `tiled_warn_orientation` (mapa jest wczytana, ale wyświetlona jako ortogonalna) |
| warstwy obiektów | `tiled_warn_object_layers` |
| warstwy obrazów, grupy warstw | `tiled_warn_other_layers` |
| dane zakodowane/skompresowane (base64, zlib), mapy nieskończone | `tiled_warn_encoded` |

Tileset z Tiled nie jest importowany, więc trzeba go wczytać osobno przez „Importuj tileset…”.

## 6. Lokalizacja, motywy, ustawienia

- Wszystkie teksty widoczne dla użytkownika są w `localization.py` (`TRANSLATIONS["PL"]` i `["EN"]`) i pobierane przez `LocalizationManager.get(klucz, **parametry)`. Nowy tekst wymaga wpisu w obu językach.
- Zmiana języka zapisuje się w ustawieniach i działa po ponownym uruchomieniu, bo teksty są ustawiane przy tworzeniu okna.
- Motywy (`themes.py`) to arkusze stylów Qt: `dark`, `light`, `contrast`. Przełączają się od razu.
- Ustawienia (motyw, język, widoczność minimapy) są w `mapforge_settings.json` w katalogu uruchomienia. Plik jest w `.gitignore`.

## 7. Testy

`pytest tests/` uruchamia testy logiki (bez GUI):

| Plik | Co sprawdza |
|---|---|
| `test_map_model.py` | tworzenie mapy, kafelki, wypełnianie, zapis/odczyt JSON (z tilesetem), `copy_region`, `move_layer`, `duplicate` |
| `test_commands.py` | `undo`/`redo` wszystkich komend, podwójną zmianę kafelka, makra na `QUndoStack` |
| `test_tiled_import.py` | import prostej mapy, ostrzeżenia o nieobsługiwanych elementach, mapę bez warstw kafelków |

## 8. Znane ograniczenia

- Eksport PNG rysuje obiekty jako prostokąty bez obrotu i skali i nie pomija obiektów z ukrytych warstw.
- Zmiany z panelu właściwości i operacje na warstwach nie są cofane przez Ctrl+Z.
- Gwiazdka `*` w tytule znika dopiero po zapisie, a nie po cofnięciu wszystkich zmian.
- Ścieżka tilesetu jest bezwzględna, więc projekt przeniesiony na inny komputer wymaga ponownego wskazania tilesetu.
