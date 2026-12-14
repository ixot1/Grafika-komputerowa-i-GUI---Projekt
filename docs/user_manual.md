# MapForge 2D — instrukcja użytkownika

MapForge 2D służy do tworzenia map 2D do gier z kafelków (tile map): podłoża, ścian, dekoracji i obiektów, takich jak skrzynie czy punkty startowe.

## 1. Instalacja i uruchomienie

1. Zainstaluj Pythona 3.11 lub nowszego.
2. W folderze projektu zainstaluj zależności:
   ```
   pip install -r requirements.txt
   ```
3. Uruchom program:
   ```
   python main.py
   ```

## 2. Okno programu

| Część okna | Do czego służy |
|---|---|
| **Pasek menu** (u góry) | Plik, Edycja, Widok, Ustawienia, Pomoc |
| **Pasek narzędzi** | wybór narzędzia do malowania lub edycji |
| **Paleta kafelków** (lewa strona) | cały tileset jako obrazek: klik wybiera kafelek, przeciągnięcie zaznacza kilka kafelków (np. całe drzewo) i włącza Stempel; import tilesetu, rozmiar kafelka |
| **Minimapa** (lewa strona) | podgląd całej mapy; kliknięcie przenosi widok w to miejsce |
| **Płótno** (środek) | edytowana mapa |
| **Właściwości** (prawa strona) | właściwości mapy lub zaznaczonego obiektu |
| **Warstwy** (prawa strona) | lista warstw mapy |
| **Pasek stanu** (na dole) | pozycja kursora, powiększenie, aktywne narzędzie |

## 3. Pierwsza mapa krok po kroku

1. **Plik → Nowy projekt** (Ctrl+N): podaj szerokość i wysokość mapy w kafelkach.
2. **Plik → Importuj tileset…**: wybierz obrazek PNG z kafelkami. Bez tego dostępny jest domyślny zestaw 16 kolorowych kafelków.
3. W palecie ustaw rozmiar kafelka (16, 32 lub 64 px), zgodny z twoim tilesetem.
4. W panelu **Warstwy** kliknij warstwę, na której chcesz malować (np. „Teren”).
5. Kliknij kafelek w palecie i maluj **Ołówkiem** (`B`) po płótnie.
6. **Plik → Zapisz** (Ctrl+S): przy pierwszym zapisie wybierz nazwę pliku `.json`.

## 4. Narzędzia

| Narzędzie | Skrót | Jak używać |
|---|---|---|
| Zaznaczanie | `V` | kliknij obiekt, żeby go zaznaczyć; przeciągnij, żeby przesunąć |
| Ołówek | `B` | maluje wybranym kafelkiem (klik lub przeciąganie) |
| Gumka | `E` | usuwa kafelki |
| Prostokąt | `U` | przeciągnij, żeby wypełnić prostokąt wybranym kafelkiem |
| Wypełnianie | `G` | wypełnia spójny obszar tego samego kafelka |
| Stempel | `S` | **prawym** przyciskiem przeciągnij po mapie, żeby skopiować wzór; **lewym** maluj tym wzorem. Wzór bierze się z aktywnej warstwy; podpowiedzi pojawiają się na pasku stanu |
| Przesuwanie widoku | `H` | przeciągnij, żeby przesunąć mapę (działa też środkowy przycisk myszy) |
| Dodawanie obiektu | — | kliknij na mapie, żeby postawić nowy obiekt |

Puste pola we wzorze stempla nie zamazują mapy, więc można stemplować nieregularne kształty.

Na zablokowanej (🔒) lub ukrytej warstwie nie da się malować.

## 5. Warstwy

Warstwy leżą jedna na drugiej. Warstwa wyżej na liście jest rysowana na wierzchu.

| Działanie | Jak |
|---|---|
| wybór warstwy do malowania | kliknij jej nazwę |
| pokaż / ukryj | checkbox przy nazwie |
| zablokuj / odblokuj | przycisk 🔒 |
| przesuń wyżej / niżej | przyciski ▲ / ▼ |
| zmień nazwę | przycisk ✏ albo dwuklik na nazwie |
| dodaj / usuń | przyciski „+ Dodaj” / „- Usuń” (ostatniej warstwy nie da się usunąć) |

Ukrycie warstwy ukrywa też obiekty przypisane do tej warstwy.

## 6. Obiekty

Obiekty to kolorowe prostokąty, które oznaczają np. skrzynie, przeciwników albo punkty startowe.

| Działanie | Jak |
|---|---|
| dodaj | narzędzie Dodawanie obiektu, klik na mapie |
| zaznacz | narzędzie Zaznaczanie (`V`), klik na obiekcie |
| zaznacz wszystkie | Ctrl+A |
| przesuń | przeciągnij myszą lub użyj strzałek (o jedną kratkę) |
| obróć o 90° | `R` |
| kopiuj / wklej | Ctrl+C / Ctrl+V (kopia pojawia się przesunięta o jedną kratkę) |
| usuń | Del |
| edytuj szczegóły | panel **Właściwości**: nazwa, pozycja, rozmiar, obrót, skala, warstwa, widoczność |

**Widok → Przyciągaj obiekty do siatki**: po puszczeniu przeciąganego obiektu ustawia go dokładnie w rogu kratki.

## 7. Menu

### Plik
| Pozycja | Skrót | Opis |
|---|---|---|
| Nowy projekt | Ctrl+N | nowa, pusta mapa |
| Otwórz projekt | Ctrl+O | otwiera plik `.json` |
| Zapisz | Ctrl+S | zapisuje do bieżącego pliku |
| Zapisz jako… | Ctrl+Shift+S | zapisuje do nowego pliku |
| Importuj tileset… | | wczytuje obrazek z kafelkami |
| Importuj mapę Tiled (TMJ)… | | wczytuje mapę z programu Tiled |
| Eksportuj do PNG… | | zapisuje mapę jako obrazek |
| Zamknij | | zamyka program |

### Edycja
| Pozycja | Skrót |
|---|---|
| Cofnij / Ponów | Ctrl+Z / Ctrl+Y |
| Kopiuj / Wklej | Ctrl+C / Ctrl+V |
| Usuń | Del |
| Zaznacz wszystko | Ctrl+A |

### Widok
| Pozycja | Skrót |
|---|---|
| Przybliż / Oddal | Ctrl++ (lub Ctrl+=) / Ctrl+- (albo kółko myszy) |
| Dopasuj mapę do okna | Ctrl+0 |
| Pokaż/ukryj siatkę | |
| Pokaż/ukryj minimapę | |
| Przyciągaj obiekty do siatki | |

### Ustawienia
- **Motyw**: Ciemny, Jasny, Wysoki kontrast. Zmienia się od razu.
- **Język**: Polski, English. Zmienia się po ponownym uruchomieniu programu.

### Pomoc
- **O programie**: nazwa programu i autorzy.

## 8. Zapisywanie i niezapisane zmiany

- Gwiazdka `*` przed nazwą pliku w tytule okna oznacza niezapisane zmiany.
- Przy zamykaniu programu, tworzeniu nowego projektu lub otwieraniu innego pliku program pyta, czy zapisać zmiany: **Zapisz**, **Nie zapisuj** albo **Anuluj**.
- Projekt pamięta ścieżkę do tilesetu. Jeśli plik tilesetu zostanie przeniesiony lub usunięty, przy otwarciu pojawi się ostrzeżenie, a mapa użyje domyślnego tilesetu. Wtedy wskaż tileset ponownie przez **Plik → Importuj tileset…**.

## 9. Ostrzeżenia przy imporcie

- **Tileset**: jeśli wymiary obrazka nie dzielą się przez rozmiar kafelka (np. obrazek 70×40 px przy kafelku 32 px), program ostrzeże, że niepełne kafelki z prawej i dolnej krawędzi zostaną pominięte.
- **Mapa z Tiled**: program wczytuje zwykłe warstwy kafelków. O pominięciu warstw obiektów, warstw obrazów, grup warstw, danych zakodowanych lub skompresowanych oraz o mapie nieortogonalnej informuje komunikat po imporcie. Tileset z Tiled trzeba wczytać osobno.

## 10. Rozwiązywanie problemów

| Problem | Rozwiązanie |
|---|---|
| Nie mogę malować | sprawdź, czy aktywna warstwa nie jest zablokowana (🔒) ani ukryta |
| Kafelki są poprzesuwane lub ucięte | ustaw w palecie rozmiar kafelka zgodny z tilesetem |
| Nie mogę przesunąć obiektu | wybierz narzędzie Zaznaczanie (`V`) |
| Strzałki przewijają mapę zamiast przesuwać obiekt | zaznacz obiekt i kliknij płótno, żeby miało fokus |
| Język się nie zmienił | uruchom program ponownie |
