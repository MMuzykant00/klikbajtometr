# Sedno — Decyzje architektoniczne v1

> Ten dokument rozstrzyga otwarte pytania z systemu wizualnego v0.2
> i stanowi podstawę do implementacji.
> 
> Status: **do review z kolegą** → po akceptacji przenieść kluczowe punkty do CLAUDE.md

---

## 1. Skąd bierze się spoiler (sedno artykułu)?

### Decyzja: Content script pobiera artykuł w tle (fetch), NIE wymaga wejścia na stronę

**Jak to działa:**
- Content script działa na stronie portalu (np. onet.pl)
- Wykrywa linki do artykułów w DOM (nagłówki, listy "Najnowsze", sidebar)
- Dla każdego wykrytego linku wysyła URL do background service worker
- Service worker robi `fetch(url)` i parsuje HTML artykułu (wyciąga `<article>`, `<p>` itp.)
- Tekst artykułu + tytuł idą do backendu (nasz FastAPI) → LLM ocenia

**Dlaczego nie scraping serwera:**
- Fetch leci z przeglądarki użytkownika, z jego cookies — to jak gdyby sam otworzył stronę
- Nie łamiemy robots.txt (to przeglądarka, nie bot)
- Paywall? Jeśli artykuł wymaga logowania → skip, pokazujemy stan "Niepewne"

**Optymalizacja:**
- NIE fetchujemy od razu wszystkich artykułów na stronie
- Lazy: fetch dopiero gdy user najedzie na tytuł (hover 300ms) LUB user kliknie ikonę oceny
- Eager (ustawienie): prefetch top 5 artykułów na stronie w tle
- Cache w `chrome.storage.local` (klucz = URL, TTL = 24h)

**Konsekwencje dla architektury:**
- Backend musi obsłużyć surowy tekst artykułu (nie URL — to wtyczka go pobiera)
- Endpoint: `POST /evaluate` z body `{title, content, url}`
- Backend NIE scrapuje — dostaje gotowy tekst od wtyczki

---

## 2. Jedno wywołanie LLM — co zwraca?

### Decyzja: Jeden prompt → jeden JSON ze wszystkim

**Jedno wywołanie per artykuł zwraca:**

```json
{
  "verdict": "clickbait" | "suspicious" | "concrete" | "uncertain",
  "confidence": 92,
  "spoiler": "Znalazł w piwnicy duże gniazdo szerszeni. Usunęła je straż pożarna, nikt nie ucierpiał.",
  "spoiler_word_count": 13,
  "honest_title": "Mężczyzna znalazł w piwnicy gniazdo szerszeni. Usunęła je straż pożarna",
  "title_promise": {
    "paragraph_index": 6,
    "total_paragraphs": 9,
    "fulfillment": "partial"
  },
  "tags": ["ukrywa sedno", "gra na emocjach"],
  "reasoning": "Tytuł buduje napięcie przez niedopowiedzenie i emocje. Treść jest prozaiczna."
}
```

**Dlaczego jedno wywołanie:**
- Groq free tier: 14 400 req/dzień — każdy request jest cenny
- Jeden artykuł = jeden request = pełna analiza
- Mniej latencji (jeden roundtrip zamiast 2-3)

**Prompt musi wymusić:**
- Spoiler ≤ 25 słów (constraint z designu)
- Uczciwy tytuł w stylu nagłówka informacyjnego
- `paragraph_index` = numer akapitu, w którym jest odpowiedź na obietnicę tytułu
- Tagi z zamkniętej listy (patrz punkt 5)

---

## 3. Tryb "Uczciwe tytuły" — skąd tytuł?

### Decyzja: `honest_title` generowany razem z oceną (punkt 2), cachowany, wyświetlany tylko w trybie Premium

- Uczciwy tytuł jest ZAWSZE generowany (jest w odpowiedzi LLM)
- Wyświetlany tylko gdy user ma tryb "Uczciwe tytuły" włączony
- Na free tier: wartość jest w cache, ale UI jej nie pokazuje (upsell: "Przełącz na Premium żeby zobaczyć uczciwy tytuł")
- Zero dodatkowych wywołań LLM

---

## 4. Metryka "Zaoszczędzony czas"

### Decyzja: Estymacja na podstawie czasu czytania artykułów, których user NIE kliknął dzięki spoilerowi

**Formuła:**
```
saved_time = Σ (estimated_reading_time × clicked_spoiler_and_didnt_visit)
```

**Gdzie:**
- `estimated_reading_time` = `word_count / 200` (średnia prędkość czytania po polsku: ~200 słów/min)
- `word_count` = liczba słów w artykule (mamy ją, bo fetchowaliśmy treść)
- `clicked_spoiler_and_didnt_visit` = user zobaczył spoiler (hover/klik) I NIE kliknął w link artykułu w ciągu 5 minut

**Przechowywanie:**
- `chrome.storage.local`: dzienne sumy + tygodniowe agregaty
- Max 30 dni historii, potem rolling window
- Dane lokalne, nigdzie nie wysyłamy

**Edge cases:**
- Artykuł za paywallem (nie mamy word_count) → nie liczymy
- User otworzył artykuł w incognito → nie wiemy, nie liczymy
- Estymacja jest z natury optymistyczna (user mógłby nie przeczytać całego artykułu) — ale to OK, to metryka motywacyjna, nie naukowa

---

## 5. Tagi manipulacji — zamknięta lista

### Decyzja: Zamknięta lista 8 tagów, LLM wybiera 1-3 pasujące

| Tag | Kiedy |
|---|---|
| `ukrywa sedno` | Tytuł celowo ukrywa kluczową informację |
| `gra na emocjach` | Szok, strach, oburzenie, wzruszenie |
| `obiecuje za dużo` | Tytuł sugeruje więcej niż artykuł dostarcza |
| `lista do przeklikania` | Listicle / slideshow bait |
| `fałszywa pilność` | "Musisz to zobaczyć", "Zanim będzie za późno" |
| `ukryty podmiot` | "Oni", "Eksperci", "Wszyscy" bez konkretów |
| `pytanie retoryczne` | "Czy to koniec...?" gdy odpowiedź jest w artykule |
| `pewność poniżej progu` | Model nie jest pewny oceny (< 60% confidence) |

**Dlaczego zamknięta lista:**
- Spójny UI (tagi w kapsułkach, znane kolory)
- Łatwiejsze do testowania (ground truth dla ewaluacji)
- LLM ma wybrać z listy, nie wymyślać — mniejsze ryzyko halucynacji

**W prompcie:**
```
Wybierz 1-3 tagi z poniższej listy, które najlepiej opisują techniki użyte w tytule:
[ukrywa sedno, gra na emocjach, obiecuje za dużo, lista do przeklikania, 
 fałszywa pilność, ukryty podmiot, pytanie retoryczne]
Jeśli confidence < 60%, dodaj tag "pewność poniżej progu".
```

---

## 6. Ciemna strona portalu = auto-detect dark mode

### Decyzja: Dymek automatycznie przełącza się na dark variant gdy portal jest w dark mode

- Wykrywanie: `prefers-color-scheme: dark` LUB heurystyka (background-color body < threshold luminance)
- Dwa warianty dymka: light (na jasnych portalach) i dark (na ciemnych)
- NIE jest to osobny tryb w ustawieniach — dzieje się automatycznie
- Ikona (Kropka) zawsze w tym samym kolorze stanu, niezależnie od trybu portalu

---

## 7. Dwa poziomy oceny: szybka (tytuły) + pełna (artykuł)

### Propozycja (do akceptacji z kolegą) — doprecyzowuje punkty 1 i 2

**Problem:** system wizualny v0.2 pokazuje wynik przy KAŻDYM nagłówku od razu
(oraz rozkład "38 nagłówków: 21 konkret / 9 podejrzane…"). Punkty 1–2 zakładają
ocenę dopiero po hoverze. Ocena pełna (fetch + LLM) wszystkich nagłówków na
wejściu = ~38 fetchy i 38 wywołań LLM na odsłonę strony — limit Groq
(14 400/dzień) starczyłby na kilkaset odsłon dziennie w całym systemie.

**Rozwiązanie:**
1. **Poziom 1 — szybka ocena samych tytułów** (przy wejściu na stronę):
   jedno zbiorcze wywołanie na stronę (wszystkie tytuły w jednym prompcie)
   albo mały klasyfikator (kandydat: Basal). Zwraca `verdict` + wynik per tytuł.
   Bez fetchowania artykułów.
2. **Poziom 2 — pełna analiza** (hover 300 ms / klik): fetch artykułu +
   wywołanie z punktu 2 (spoiler, honest_title, title_promise, tagi).

**Skutki:**
- Kolor/ikona przy tytule pochodzi z poziomu 1, spoiler z poziomu 2.
- Poziom 2 może skorygować werdykt z poziomu 1 (wtedy ikona zmienia stan).
- Koszt zależy od liczby wywołań na odsłonę — do policzenia w analizie kosztów.
- Cache współdzielony po stronie backendu (URL → ocena) jest kluczowy;
  cache w `chrome.storage` to tylko optymalizacja.

**Do ujednolicenia w designie:**
- Znaczenie liczby przy tytule (pewność werdyktu vs poziom clickbaitu) — jedna skala.
- Pola brakujące w JSON z punktu 2: liczba konkretów, uzasadnienie "Niepewne",
  tekst "werdyktu po lekturze". Czas czytania liczy kod, nie LLM.
- Kotwica "Skocz do odpowiedzi": fragment tekstu zamiast numeru akapitu
  (DOM na żywo ≠ pobrany HTML).
- Firefox: zdjąć z okładki do czasu decyzji (panel boczny działa tam inaczej).

---

## 8. Zakres v1: jedna rzecz robiona dobrze

### Propozycja (do akceptacji) — upraszcza fazy 2–4 poniżej

**Powód:** funkcji jest dużo, a użytkownicy wtyczek wolą proste narzędzia
(zasada nr 1 z designu: "Zero pracy"). Mniej funkcji = mniej pracy i czytelniejsze
portfolio (rdzeń + ewaluacja promptów zamiast wielu niedokończonych rzeczy).

**Rdzeń v1:** kropka przy nagłówku (poziom 1) + dymek ze spoilerem po hoverze (poziom 2).

**W v1 zostaje:**
- kolor/ikona przy tytule, dymek ze spoilerem,
- przycisk "Nie zgadzam się" (tanio, daje ludzkie etykiety do ewaluacji),
- włącz/wyłącz na bieżącej stronie (popup),
- maks. 1–2 tagi w dymku (zamiast 8 kapsułek).

**Poza v1 (później albo wcale):**
- panel boczny z dashboardem i metryka "Zaoszczędzony czas",
- tryb Wyciszenie, tryb Uczciwe tytuły i cały Premium (limity, upsell, płatności),
- pasek "Obietnica tytułu" w artykule i "Werdykt po lekturze",
- menu kontekstowe, onboarding 3-krokowy (najwyżej jeden ekran),
- suwak czułości (stała wartość domyślna).

**Skutek dla otwartych pytań:** znikają monetyzacja Premium i część pytań o hosting;
Faza 3 i 4 kurczą się do poprawek i stanów błędów.

---

## 9. Plan weekendowy: repo gotowe do opowiadania na rozmowie

### Cel
Skończyć rdzeń v1 w kilka najbliższych weekendów, żeby mieć działające,
opisane repo na GitHubie na rozmowę o pracę (AI engineer). Funkcje z listy
"poza v1" (punkt 8) dodajemy później, stopniowo.

### Stan repo (grudzień 2026)
- **Jest (w otwartych PR-ach, nic jeszcze niezescalone):** sędzia LLM
  (Groq, ustrukturyzowane wyjście), loader datasetu, ewaluacja
  (exact / ±1 / MAE), kappa między adnotatorami, CLI do adnotacji, pytest, CI.
- **Master to nadal pierwszy commit**, więc na GitHubie tego nie widać.
- **Nie ma jeszcze:** FastAPI (`POST /evaluate`), cache, schematu Sedno
  (werdykt + spoiler), szybkiej oceny tytułów, wtyczki.
- Obecny sędzia zwraca label + score (skala porządkowa). Schemat Sedno
  (werdykt, spoiler) to nowa rzecz, osobna od obecnej ewaluacji.

### Plan
| Weekend | Zakres | Gotowe, gdy |
|---|---|---|
| 1. Fundament | Review i merge 13 PR-ów od dołu stosu; ręczna adnotacja ok. 50 artykułów (część wspólna do kappa); pierwszy wynik ewaluacji do README | master ma fundament, README ma pierwszą liczbę |
| 2. Backend Sedno | Schemat odpowiedzi (werdykt, spoiler ≤ 25 słów, walidowany w kodzie); `POST /evaluate` (FastAPI); cache SQLite; szybka ocena tytułów w jednym zapytaniu (punkt 7); testy | zapytanie do API zwraca werdykt i spoiler |
| 3. Wtyczka i szlif | Wtyczka na jednym portalu (kropka + dymek); README z diagramem, GIF, roadmapa "po v1" | obca osoba uruchomi projekt z README |

### Plan awaryjny
Po weekendzie 2 repo już opowiada pełną historię (sędzia LLM, ewaluacja na
ręcznych etykietach, działające API). Jeśli czas ucieknie, **wtyczkę tniemy
pierwszą** (zostaje prosta strona demo). Podział na weekendy to szacunek,
do zweryfikowania po weekendzie 1.

### Historia na rozmowę
1. **Problem:** clickbaity, spoiler zamyka lukę ciekawości.
2. **Decyzja:** dwa poziomy oceny, bo limit darmowego modelu wymusza ekonomię zapytań.
3. **Ewaluacja:** ręczne etykiety, metryki jakości, zgodność adnotatorów, co działało i co nie.
4. **Dalej:** roadmapa funkcji, które świadomie odłożyliśmy.

### Wymaga od kolegi
Review i merge PR-ów, wspólna adnotacja, dostarczenie designu v1
(ikona i dymek w 4 stanach, jasny i ciemny wariant, popup z włącznikiem)
do końca weekendu 1, zamrożenie designu, odpowiedzi na pytania:
Basal (tak/nie), hosting na MVP, pierwszy portal.

---

## Podsumowanie flow użytkownika

```
1. User otwiera portal (np. onet.pl)
2. Content script skanuje DOM → znajduje nagłówki artykułów
3. Przy każdym nagłówku pojawia się mała ikona (Kropka) — szara, bo jeszcze nie oceniony
4. User najeżdża na tytuł (hover 300ms):
   a. Wtyczka fetchuje artykuł (jeśli nie w cache)
   b. Wysyła {title, content} do backendu
   c. Backend odpytuje LLM (Groq) → dostaje JSON z oceną
   d. Cache'uje wynik (URL → ocena, 24h TTL)
   e. Ikona zmienia kolor na stan (czerwony/żółty/zielony/szary)
   f. Pojawia się dymek ze spoilerem (tooltip)
5. User klika "Skocz do odpowiedzi" → otwiera artykuł, przewija do akapitu X
6. W artykule: pasek "Obietnica tytułu" u góry, werdykt po przeczytaniu na dole
7. Panel boczny (Alt+S): dashboard z metrykami
```

---

## Następne kroki (do implementacji w Claude Code)

### Faza 0: Aktualizacja CLAUDE.md + struktura repo
- [ ] Zaktualizować CLAUDE.md o nową nazwę (Sedno), 4 stany, architekturę
- [x] Dodać ten plik do `docs/architecture-decisions.md`
- [ ] Ustalić strukturę folderów:
  ```
  sedno/
  ├── extension/          # Chrome Extension (Manifest V3)
  │   ├── manifest.json
  │   ├── content/        # Content scripts (per-portal parsery)
  │   ├── background/     # Service worker (fetch, cache, API calls)
  │   ├── popup/          # Popup UI (dashboard mini)
  │   ├── sidepanel/      # Side panel (pełny dashboard)
  │   └── assets/         # Ikony, fonty
  ├── backend/            # FastAPI + Groq
  │   ├── app/
  │   │   ├── main.py
  │   │   ├── prompts/    # Prompt templates
  │   │   ├── models/     # Pydantic schemas
  │   │   └── cache/      # SQLite cache layer
  │   └── tests/
  ├── eval/               # Ewaluacja promptów (istniejący kod)
  ├── docs/               # Dokumentacja (ten plik, design system PDF)
  └── data/               # Datasety do ewaluacji
  ```

### Faza 1: Backend API
- [ ] Endpoint `POST /evaluate` przyjmuje `{title, content, url}`
- [ ] Prompt LLM-as-judge zwracający pełny JSON (verdict, spoiler, honest_title, tags, etc.)
- [ ] Cache SQLite (klucz = hash URL, TTL = 24h)
- [ ] Groq client z retry + fallback
- [ ] Testy na 20+ artykułach z polskich portali

### Faza 2: Chrome Extension (szkielet)
- [ ] Manifest V3, permissions: `activeTab`, `storage`, `sidePanel`
- [ ] Content script: skanowanie DOM, wykrywanie nagłówków
- [ ] Background service worker: fetch artykułów, komunikacja z backendem
- [ ] Popup: mini-dashboard (ikona w toolbarze)
- [ ] Dymek (tooltip) ze spoilerem przy hover

### Faza 3: Tryby wyświetlania + panel boczny
- [ ] Kropka / Wyciszenie / Uczciwe tytuły
- [ ] Side panel z dashboardem
- [ ] Metryka zaoszczędzonego czasu
- [ ] Ustawienia (czułość, tryb, portale, wyłączenia)

### Faza 4: Onboarding + polish
- [ ] 3-krokowy onboarding na nowej karcie
- [ ] Menu kontekstowe (prawy klik → "Sprawdź ten link")
- [ ] Stany błędów (brak połączenia, nieobsługiwany portal, limit)
- [ ] Dark mode auto-detect

---

## Otwarte pytania do decyzji z kolegą

- [ ] Hosting backendu: serverless (Railway / Fly.io) vs VPS?
- [ ] Czy chcemy analytics (ile ocen, popularne portale) — i jeśli tak, gdzie je trzymać?
- [ ] Model monetyzacji Premium: ile kosztuje? Stripe? Czy na start wystarczy feature-gate bez płatności?
- [ ] Czy robimy Firefox od razu (Faza 2) czy po MVP?
- [ ] Basal (pomysł kolegi) — czy wciąż rozważamy go do klasyfikacji, czy idziemy full LLM?
