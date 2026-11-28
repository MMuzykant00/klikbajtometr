#!/usr/bin/env python3
"""Quick test script — evaluate a single headline via Groq.

Usage:
    1. Copy .env.example to .env and paste your Groq API key
    2. pip install -r requirements.txt
    3. python evaluate.py
"""

import os
from dotenv import load_dotenv
from groq import Groq
from pydantic import ValidationError

from backend.models import ArticleInput, ClickbaitScore, LABEL_MAP
from backend.client import evaluate_article

load_dotenv()  # loads GROQ_API_KEY from .env


def main() -> None:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        print("❌ Brak GROQ_API_KEY — skopiuj .env.example do .env i wklej swój klucz")
        print("   Klucz dostaniesz na: https://console.groq.com/keys")
        return

    client = Groq(api_key=api_key)

    # --- Test cases ---
    test_articles = [
        ArticleInput(
            title="Szokujące odkrycie lekarzy! To co robisz codziennie może cię zabić",
            content=(
                "Badanie opublikowane w European Heart Journal potwierdza, "
                "że siedzenie powyżej 8 godzin dziennie zwiększa ryzyko chorób "
                "serca o 15%. Autorzy zalecają przerwy co godzinę na krótki spacer "
                "lub rozciąganie. Badanie objęło 100 tysięcy osób z 21 krajów."
            ),
        ),
        ArticleInput(
            title="Ceny masła w grudniu 2026 — ile kosztuje kostka w popularnych sieciach",
            content=(
                "Sprawdziliśmy ceny masła extra 200g w pięciu sieciach handlowych. "
                "W Biedronce kostka kosztuje 8,49 zł, w Lidlu 7,99 zł, "
                "w Kauflandzie 8,29 zł, w Żabce 9,99 zł, a w Carrefourze 8,19 zł. "
                "Ceny wzrosły średnio o 12% rok do roku."
            ),
        ),
        ArticleInput(
            title="Nie uwierzysz co zrobiła ta pielęgniarka! Internauci są w szoku",
            content=(
                "Pielęgniarka z Krakowa zamieściła na TikToku filmik, "
                "w którym tańczy na dyżurze nocnym. Film zdobył 2 miliony wyświetleń. "
                "Dyrekcja szpitala nie komentuje sprawy. "
                "Związki zawodowe bronią pracownicy."
            ),
        ),
    ]

    print("=" * 60)
    print("🔍 KLIKBAJTOMETR — test proof of concept")
    print("=" * 60)

    for i, article in enumerate(test_articles, 1):
        print(f"\n--- Artykuł {i} ---")
        print(f"📰 Tytuł: {article.title}")
        print()

        try:
            result = evaluate_article(article, client)

            color = {1: "🟢", 2: "🟡", 3: "🟠", 4: "🔴", 5: "⛔"}
            print(f"  {color.get(result.score, '❓')} Ocena: {result.score}/5 — {result.label}")
            print(f"  📝 Obietnica: {result.promise}")
            print(f"  📦 Dostarczenie: {result.delivery}")
            print(f"  🎣 Manipulacja: {result.manipulation}")
            print(f"  ✏️  Uczciwy tytuł: {result.honest_title}")
            print(f"  💡 Podsumowanie: {result.reasoning}")

            # Validate label consistency
            expected = LABEL_MAP.get(result.score)
            if result.label != expected:
                print(f"  ⚠️  Label mismatch: model said '{result.label}', expected '{expected}'")

        except ValidationError as e:
            print(f"  ❌ Pydantic validation error: {e}")
        except Exception as e:
            print(f"  ❌ Error: {e}")

    print("\n" + "=" * 60)
    print("✅ Done!")


if __name__ == "__main__":
    main()
