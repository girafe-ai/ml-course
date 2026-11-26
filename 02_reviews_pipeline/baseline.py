"""Разметка по ключевым словам — без модели. Нужна, чтобы запустить пайплайн совсем без LLM
и чтобы сравнить: насколько модель размечает лучше простых правил (см. evaluate.py)."""
from __future__ import annotations

import re

KEYWORDS = {
    "delivery_time": r"опозд|вовремя|быстро привез|слот|ждал|ждала|задерж|через час|раньше|минут|долго вез",
    "courier": r"курьер",
    "order_quality": r"свеж|помят|просроч|не положили|не доложили|перепута|замен|гнил|разби|качеств",
    "payment": r"списал|списани|оплат|возврат|верну|карт[аыу]|чек|деньг",
    "app": r"приложени|вылета|глюч|баг|обновлени|не грузит|интерфейс|корзин[аеу] (не|пропал|сброс)",
    "prices": r"дорог|дешев|дёшев|цен[аы]|промокод|скидк|акци|стоимост",
    "support": r"поддержк|оператор|бот|чат",
}
NEG = r"не |ужас|плохо|отвратит|разочар|больше не|кошмар|верните|обман"
POS = r"спасибо|отлично|супер|молодц|всё хорошо|все хорошо|понравил|рекомендую|довол"


def keyword_labels(reviews: list[dict]) -> dict[str, dict]:
    out = {}
    for r in reviews:
        text = r["text"].lower()
        topics = [t for t, rx in KEYWORDS.items() if re.search(rx, text)][:3] or ["order_quality"]
        neg, pos = bool(re.search(NEG, text)), bool(re.search(POS, text))
        sentiment = "mixed" if neg and pos else "negative" if neg or r["rating"] <= 2 else "positive"
        out[r["id"]] = {"topics": topics, "sentiment": sentiment}
    return out
