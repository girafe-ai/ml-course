"""How data/reviews.csv was made (you don't need to run this: the CSV is already in the repo).

1. Code draws a "spec" for each review: date, topics, tone, star rating (seed is fixed).
   October gets a spike of app bugs (a bad release), November more payment problems.
   About a quarter of reviews are "hard": sarcasm or the topic described indirectly, without keywords.
2. A model writes review texts following the spec, in batches.
3. The spec is saved as data/gold.csv: the reference labels evaluate.py checks against.

    python3 data/make_dataset.py
"""
from __future__ import annotations

import csv
import json
import random
import sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "common"))
import llm  # noqa: E402

TOPICS = ["delivery_time", "courier", "order_quality", "payment", "app", "prices", "support"]
BASE_W = {"delivery_time": 5, "courier": 3, "order_quality": 4, "payment": 2, "app": 2, "prices": 3, "support": 2}
MONTH_BOOST = {9: {}, 10: {"app": 6}, 11: {"payment": 5}}  # the "story" hidden in the data
COUNTS = {9: 45, 10: 60, 11: 45}


def make_specs(seed: int = 26) -> list[dict]:
    rnd = random.Random(seed)
    specs = []
    for month, n in COUNTS.items():
        w = {t: BASE_W[t] + MONTH_BOOST[month].get(t, 0) for t in TOPICS}
        for _ in range(n):
            k = rnd.choices([1, 2, 3], weights=[6, 3, 1])[0]
            topics: list[str] = []
            while len(topics) < k:
                t = rnd.choices(TOPICS, weights=[w[x] for x in TOPICS])[0]
                if t not in topics:
                    topics.append(t)
            boosted = any(t in MONTH_BOOST[month] for t in topics)
            sentiment = rnd.choices(["negative", "mixed", "positive"],
                                    weights=[7, 2, 1] if boosted else [4, 2, 4])[0]
            rating = {"negative": rnd.choice([1, 1, 2, 2, 3]), "mixed": rnd.choice([2, 3, 3, 4]),
                      "positive": rnd.choice([4, 5, 5])}[sentiment]
            day = date(2026, month, 1) + timedelta(days=rnd.randrange(28))
            specs.append({"date": day.isoformat(), "topics": topics, "sentiment": sentiment, "rating": rating,
                          "length": rnd.choice(["короткий (1 фраза)", "средний (2-3 фразы)", "длинный (4-5 фраз)"]),
                          "style": rnd.choices(["обычный", "сарказм", "косвенно"], weights=[15, 2, 3])[0]})
    specs.sort(key=lambda s: s["date"])
    for i, s in enumerate(specs, 1):
        s["id"] = f"r{i:03d}"
    return specs


TOPIC_HINT = {
    "delivery_time": "сроки доставки (опоздание, привезли быстро, сдвинули слот)",
    "courier": "поведение курьера (вежливость, не поднялся, не позвонил)",
    "order_quality": "состав и качество заказа (не доложили, помятые, просрочка, свежие)",
    "payment": "оплата и возвраты (двойное списание, деньги не вернули, карта не проходит)",
    "app": "работа приложения (вылетает, не грузится, баг корзины, удобный интерфейс)",
    "prices": "цены, промокоды, стоимость доставки",
    "support": "служба поддержки (долго отвечает, бот, помогли решить)",
}

PROMPT = """Ты пишешь реалистичные отзывы покупателей о вымышленном сервисе доставки продуктов «Корзинка».
Для каждого элемента спецификации напиши один отзыв на русском: живой разговорный язык, иногда опечатки,
без упоминания слов «тема», «тональность». Отзыв должен затрагивать РОВНО перечисленные темы (не добавляй других),
соответствовать тону (negative / mixed = есть и плюсы, и минусы / positive), длине и стилю:
- «обычный» — как пишут обычно;
- «сарказм» — ироничная похвала, за которой недовольство («ну просто супер, третий раз…»);
- «косвенно» — опиши ситуацию, не называя тему прямо и избегая очевидных слов
  (не «курьер», «приложение», «поддержка», «оплата», «опоздал», а то, что произошло).

Спецификация (JSON):
{specs}

Верни JSON: {{"reviews": [{{"id": "...", "text": "..."}}]}} — по одному на каждый id, в том же порядке."""

SCHEMA = {"type": "object", "additionalProperties": False, "required": ["reviews"],
          "properties": {"reviews": {"type": "array", "items": {
              "type": "object", "additionalProperties": False, "required": ["id", "text"],
              "properties": {"id": {"type": "string"}, "text": {"type": "string"}}}}}}


def main() -> None:
    specs = make_specs()
    texts: dict[str, str] = {}
    for i in range(0, len(specs), 25):
        batch = [{"id": s["id"], "topics": [TOPIC_HINT[t] for t in s["topics"]],
                  "tone": s["sentiment"], "length": s["length"], "style": s["style"]} for s in specs[i:i + 25]]
        ans = llm.ask(PROMPT.format(specs=json.dumps(batch, ensure_ascii=False, indent=1)), model="smart",
                      schema=SCHEMA)
        texts.update({r["id"]: r["text"].strip() for r in ans["reviews"]})
    missing = [s["id"] for s in specs if s["id"] not in texts]
    if missing:
        sys.exit(f"model skipped ids: {missing}")
    with open(HERE / "reviews.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "date", "rating", "text"])
        for s in specs:
            w.writerow([s["id"], s["date"], s["rating"], texts[s["id"]]])
    with open(HERE / "gold.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "topics", "sentiment"])
        for s in specs:
            w.writerow([s["id"], ";".join(s["topics"]), s["sentiment"]])
    print(f"wrote {len(specs)} reviews")


if __name__ == "__main__":
    main()
