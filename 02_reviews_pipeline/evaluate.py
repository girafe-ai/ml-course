"""Насколько хорошо размечено? Сравниваем с эталоном data/gold.csv на всех 150 отзывах.

    python3 evaluate.py            # модель (разметка берётся из кэша, если уже была)
    python3 evaluate.py --no-llm   # разметка по ключевым словам — для сравнения
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

from pipeline import HERE, TOPICS, label
from baseline import keyword_labels


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-llm", action="store_true")
    args = ap.parse_args()

    with open(HERE / "data" / "reviews.csv", encoding="utf-8-sig") as f:
        reviews = list(csv.DictReader(f))
    for r in reviews:
        r["rating"] = int(r["rating"])
    with open(HERE / "data" / "gold.csv", encoding="utf-8") as f:
        gold = {g["id"]: {"topics": g["topics"].split(";"), "sentiment": g["sentiment"]} for g in csv.DictReader(f)}

    if args.no_llm:
        pred, name = keyword_labels(reviews), "ключевые слова"
    else:
        pred = label(reviews, (HERE / "taxonomy.md").read_text(encoding="utf-8"),
                     cache_file=HERE / "out" / "labels_cache.jsonl")
        name = "модель"

    print(f"\nРазметка: {name}, отзывов: {len(reviews)}\n")
    print(f"{'тема':<26}{'в эталоне':>10}{'precision':>11}{'recall':>8}{'F1':>6}")
    f1s = []
    for code, title in TOPICS.items():
        tp = sum(code in pred[i]["topics"] and code in gold[i]["topics"] for i in gold)
        fp = sum(code in pred[i]["topics"] and code not in gold[i]["topics"] for i in gold)
        fn = sum(code not in pred[i]["topics"] and code in gold[i]["topics"] for i in gold)
        p, r = tp / (tp + fp) if tp + fp else 0, tp / (tp + fn) if tp + fn else 0
        f1 = 2 * p * r / (p + r) if p + r else 0
        f1s.append(f1)
        print(f"{title:<26}{tp + fn:>10}{p:>11.2f}{r:>8.2f}{f1:>6.2f}")
    exact = sum(set(pred[i]["topics"]) == set(gold[i]["topics"]) for i in gold)
    sent = sum(pred[i]["sentiment"] == gold[i]["sentiment"] for i in gold)
    print(f"\nсредний F1 по темам: {sum(f1s) / len(f1s):.2f}")
    print(f"набор тем совпал полностью: {exact}/{len(gold)} ({100 * exact / len(gold):.0f}%)")
    print(f"тональность совпала: {sent}/{len(gold)} ({100 * sent / len(gold):.0f}%)")

    print("\nПримеры расхождений:")
    text = {r["id"]: r["text"] for r in reviews}
    for i in [i for i in gold if set(pred[i]["topics"]) != set(gold[i]["topics"])][:3]:
        print(f"- {i}: эталон {gold[i]['topics']}, разметка {pred[i]['topics']}\n  «{text[i][:160]}»")


if __name__ == "__main__":
    main()
