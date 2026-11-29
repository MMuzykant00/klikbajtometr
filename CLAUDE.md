# Klikbajtometr

Wtyczka przeglądarkowa oceniająca clickbait w polskich artykułach. LLM-as-judge porównuje tytuł z treścią i daje ocenę 1–5.

## Architektura

- **LLM-as-judge**: Groq API (`openai/gpt-oss-120b`) ocenia artykuł na 3 osiach (obietnica / dostarczenie / manipulacja), zwraca JSON
- **Pydantic**: walidacja wejścia (`ArticleInput`) i wyjścia (`ClickbaitScore`)
- **Prompt systemowy**: `backend/prompts/system_prompt.txt` — edytuj prompt tam, nie w kodzie
- **temperature=0**: deterministyczne odpowiedzi

## Skala oceny

| Score | Label        |
|-------|-------------|
| 1     | Rzetelny     |
| 2     | Nieścisłości |
| 3     | Naciągany    |
| 4     | Clickbait    |
| 5     | Manipulacja  |

Wyższy numer = więcej clickbaitu.

## Stos technologiczny

- Python 3.11+
- Groq SDK (provider inferencji, nie model)
- Pydantic v2
- FastAPI (planowane)
- SQLite (planowany cache)

## Struktura projektu

```
klikbajtometr/
├── backend/
│   ├── __init__.py
│   ├── client.py            # Klient Groq API
│   ├── models.py            # Schematy Pydantic
│   └── prompts/
│       └── system_prompt.txt
├── data/
│   └── sample_headlines.jsonl
├── evaluate.py              # Skrypt testowy
├── .env.example
├── requirements.txt
└── README.md
```

## Komendy

```bash
# Instalacja zależności
pip install -r requirements.txt

# Uruchomienie ewaluacji
python evaluate.py

# Testy (gdy będą)
pytest tests/
```

## Konwencje

- **Język kodu**: angielski (nazwy zmiennych, funkcje, klasy, docstringi)
- **Język treści/promptów**: polski (prompt systemowy, etykiety skali, dane testowe)
- **Commity**: conventional commits po angielsku (`feat:`, `fix:`, `refactor:`, `docs:`)
- **Branching**: `master` (stabilna), `develop` (integracja), `feature/*` (pojedyncze zmiany), `prototype/*` (eksperymenty)
- **Workflow**: każda zmiana na osobnej gałęzi `feature/*` utworzonej z `develop` → push → PR do `develop`. Merge dopiero po review.
- **Nowe pliki**: dodawaj do odpowiedniego katalogu w istniejącej strukturze

## Ważne

- Klucz API Groq w `.env` (nigdy nie commituj `.env`)
- Prompt systemowy jest po polsku — model ocenia polskie artykuły
- Chain-of-thought w odpowiedzi LLM: analiza 3 osi → ocena końcowa
- Repo jest publiczne — nie commituj wrażliwych danych
