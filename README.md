# Klikbajtometr

Wtyczka do przeglądarki, która porównuje tytuł artykułu z jego treścią i ocenia, na ile tytuł to clickbait. Projekt portfoliowy — LLM-as-judge + planowana destylacja do mniejszego modelu.

## Jak to działa

```
Artykuł (tytuł + treść)
  → walidacja wejścia (Pydantic)
  → prompt systemowy + artykuł → Groq API
  → odpowiedź JSON
  → walidacja wyjścia (Pydantic)
  → wynik: ocena 1-5, uzasadnienie, uczciwy tytuł
```

Model ocenia artykuł na 3 osiach:
1. **Obietnica** — co tytuł sugeruje czytelnikowi?
2. **Dostarczenie** — czy treść spełnia obietnicę tytułu?
3. **Manipulacja** — jakie sztuczki clickbaitowe zastosowano?

## Skala oceny (1–5)

| Ocena | Label | Opis |
|---|---|---|
| 1 | Rzetelny | Tytuł wiernie oddaje treść |
| 2 | Nieścisłości | Lekkie ubarwienie |
| 3 | Naciągany | Tytuł obiecuje więcej niż dostarcza |
| 4 | Clickbait | Wyraźna manipulacja |
| 5 | Manipulacja | Tytuł nie ma związku z treścią |

## Quick start

```bash
# 1. Klonuj repo
git clone https://github.com/MMuzykant00/klikbajtometr.git
cd klikbajtometr

# 2. Utwórz venv i zainstaluj zależności
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux/Mac
pip install -r requirements.txt

# 3. Skonfiguruj API key
copy .env.example .env
# Edytuj .env — wklej klucz z https://console.groq.com/keys

# 4. Uruchom test
python evaluate.py
```

## Struktura projektu

```
klikbajtometr/
├── backend/
│   ├── models.py              # Pydantic schemas (ArticleInput, ClickbaitScore)
│   ├── client.py              # Groq API client + response parsing
│   └── prompts/
│       └── system_prompt.txt  # Prompt LLM-as-judge (po polsku)
├── docs/
│   └── annotation_guidelines.md # Jak oceniać artykuły (anotacja ludzka)
├── extension/                 # Chrome Extension (Manifest V3) — TODO
├── data/
│   └── sample_headlines.jsonl # Artykuły testowe + anotacje (z pochodzeniem)
├── evaluate.py                # Skrypt testowy — 3 przykładowe artykuły
├── requirements.txt
└── .env.example               # Szablon — NIE COMMITUJ .env!
```

## Stos technologiczny

- **LLM**: openai/gpt-oss-120b via Groq (darmowy tier, 1000 req/dzień)
- **Walidacja**: Pydantic v2 — structured output z LLM
- **Backend**: Python 3.11+ (FastAPI — planned)
- **Wtyczka**: Chrome Extension Manifest V3 (planned)
- **Ewaluacja**: planned — dataset 100+ artykułów, porównanie modeli

## Branche

- `main` — stabilna wersja, zawsze działa
- `develop` — codzienna praca
- `prototype/basal` — eksperymenty z modelem decyzyjnym Basal

## Dla współautorów

1. Pracuj na branchu `develop` (nie commituj do `main`)
2. Klucz API trzymaj w `.env` — NIGDY nie commituj
3. Nowe pomysły/eksperymenty — oddzielny branch `prototype/nazwa`
4. Pull requesty do `main` z opisem co i dlaczego