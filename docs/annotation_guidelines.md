# Wytyczne do anotacji — Klikbajtometr

Cel: zebrać **ludzkie** oceny clickbaitu, z którymi porównamy sędziego LLM.
Twoja ocena jest punktem odniesienia (ground truth), więc liczy się
konsekwencja, nie szybkość.

## Zasady ogólne

1. **Oceniaj samodzielnie.** Nie patrz na oceny innych osób ani na wynik
   Klikbajtometru i nie pytaj o zdanie żadnego chatbota.
2. **Oceniaj tytuł względem treści**, nie jakość artykułu ani temat.
   Rzetelny tytuł nad nudnym tekstem to nadal 1.
3. **Nie znasz kontekstu spoza tekstu** — oceniaj tylko to, co jest w tytule
   i treści, bez sprawdzania faktów w internecie.
4. **Wątpliwość zapisz, nie omijaj.** Wybierz ocenę i dodaj notatkę
   (pole `note`). Przypadki sporne są dla nas najcenniejsze.

## Procedura (dla każdego artykułu)

1. **Przeczytaj sam tytuł** i zanotuj w jednym zdaniu, czego się po nim
   spodziewasz (*obietnica*). Zrób to **przed** przeczytaniem treści —
   potem trudno „odzobaczyć” artykuł.
2. **Przeczytaj treść** i sprawdź, czy dostarcza tego, co obiecał tytuł
   (*dostarczenie*).
3. **Sprawdź techniki manipulacji** w tytule (*manipulacja*):
   - superlatywy i przesada („szokujące”, „nie uwierzysz”),
   - fałszywa pilność („musisz to zobaczyć”, „zanim będzie za późno”),
   - ukryty podmiot („ten człowiek”, „to, co robisz”),
   - emocjonalne wyzwalacze (strach, oburzenie, ciekawość),
   - niedopowiedzenia i cliffhangery,
   - fałszywe obietnice („jeden prosty trik”).
4. **Przypisz ocenę 1–5** według skali i reguł rozstrzygania poniżej.

## Skala

| Ocena | Etykieta     | Kiedy |
|-------|--------------|-------|
| 1     | Rzetelny     | Tytuł wiernie i neutralnie oddaje treść. Czytelnik wie, o czym jest artykuł. |
| 2     | Nieścisłości | Treść pokrywa obietnicę, ale tytuł jest lekko ubarwiony (pojedyncze emocjonalne słowo, drobne uogólnienie). |
| 3     | Naciągany    | Tytuł obiecuje więcej, niż artykuł dostarcza (przesada, uogólnienie z jednego przypadku), ale nie ukrywa tematu. |
| 4     | Clickbait    | Tytuł celowo buduje fałszywe oczekiwania technikami manipulacji (ukryty podmiot, cliffhanger, straszenie). Temat jest związany z treścią, ale z tytułu nie da się go odgadnąć. |
| 5     | Manipulacja  | Tytuł jest nieprawdziwy albo nie ma związku z treścią — treść przeczy obietnicy lub jej w ogóle nie dotyczy. |

### Reguły rozstrzygania między sąsiednimi ocenami

- **1 vs 2:** czy jest *jakiekolwiek* ubarwienie (emocjonalne słowo,
  wykrzyknik)? Tak → 2.
- **2 vs 3:** czy po przeczytaniu treści czujesz, że dostałeś *mniej*, niż
  obiecano? Tak → 3.
- **3 vs 4:** czy tytuł *ukrywa*, o czym jest artykuł (żeby wymusić
  kliknięcie)? Tak → 4. Sama przesada bez ukrywania tematu → 3.
- **4 vs 5:** czy główne twierdzenie tytułu jest *zgodne* z treścią, choć
  podane manipulacyjnie? Tak → 4. Fałszywe lub niezwiązane → 5.

## Przypadki szczególne

- **Pytanie w tytule** („Czy masło zdrożeje?”) — oceniaj, czy treść
  odpowiada na pytanie. Brak odpowiedzi to zwykle 3–4.
- **Cytat w tytule** — oceniaj, czy cytat jest wiernie oddany i w kontekście.
- **Satyra / artykuł humorystyczny** — oceń normalnie i dodaj notatkę.
- **Treść ucięta / paywall** — nie oceniaj, zaznacz w notatce `skip`.

## Format zapisu

Każda ocena trafia do listy `annotations` danego artykułu w
`data/*.jsonl`:

```json
{"annotator": "human:A", "score": 4, "note": "opcjonalna notatka"}
```

`annotator` to `human:` + Twój stały identyfikator (np. inicjał), taki sam
we wszystkich sesjach. Oceny z prefiksem `llm:` nie są traktowane jako
punkt odniesienia.

## Przykład

> **Tytuł:** „Szokujące odkrycie lekarzy! To co robisz codziennie może cię zabić”
> **Treść:** badanie: siedzenie ponad 8 h dziennie zwiększa ryzyko chorób serca o 15%.

- Obietnica: groźna, powszechna czynność, której nie znam.
- Dostarczenie: tak — chodzi o siedzenie, a ryzyko jest realne.
- Manipulacja: superlatyw („szokujące”), ukryty podmiot („to co robisz”),
  straszenie („może cię zabić”).
- Reguła 4 vs 5: twierdzenie jest zgodne z treścią, tylko podane
  manipulacyjnie → **4 (Clickbait)**.
