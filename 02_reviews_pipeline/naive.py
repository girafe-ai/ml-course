"""Для сравнения: «просто попросить модель». Все отзывы за месяц — одним промптом, модель сама считает.

    python3 naive.py --period 2026-10 --runs 3

Запускаем несколько раз и сравниваем подсчёты с эталоном (data/gold.csv) и с пайплайном.
"""
from __future__ import annotations

import argparse
import csv
import json
import re

from pipeline import HERE, TOPICS, label, llm, read_reviews

SCHEMA = {"type": "object", "additionalProperties": False, "required": ["counts", "summary"],
          "properties": {"counts": {"type": "object", "additionalProperties": False, "required": list(TOPICS),
                                    "properties": {t: {"type": "integer"} for t in TOPICS}},
                         "summary": {"type": "string"}}}


def safe(name: str) -> str:
    return re.sub(r"\W+", "_", name)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--period", default="2026-10")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--model", default="smart", help="fast | smart | имя модели")
    ap.add_argument("--all", action="store_true", help="все отзывы файла, а не один месяц")
    args = ap.parse_args()

    if args.all:
        with open(HERE / "data" / "reviews.csv", encoding="utf-8-sig") as f:
            reviews = [r | {"rating": int(r["rating"]), "month": r["date"][:7]} for r in csv.DictReader(f)]
        args.period = "all"
    else:
        reviews = [r for r in read_reviews(HERE / "data" / "reviews.csv", args.period) if r["month"] == args.period]
    rules = (HERE / "taxonomy.md").read_text(encoding="utf-8")
    prompt = (f"Разбери отзывы{'' if args.all else ' за ' + args.period}. Темы — по правилам ниже. Посчитай, в скольких отзывах встречается "
              f"каждая тема (у отзыва может быть несколько тем), и коротко напиши главные выводы.\n\n{rules}\n\n"
              "## Отзывы\n" + "\n".join(f"- [{r['rating']}★] {r['text']}" for r in reviews))

    with open(HERE / "data" / "gold.csv", encoding="utf-8") as f:
        gold_topics = {g["id"]: g["topics"].split(";") for g in csv.DictReader(f)}
    ids = [r["id"] for r in reviews]
    gold = {t: sum(t in gold_topics[i] for i in ids) for t in TOPICS}
    labels = label(reviews, rules, cache_file=HERE / "out" / "labels_cache.jsonl")
    pipe = {t: sum(t in labels[i]["topics"] for i in ids) for t in TOPICS}

    runs = [llm.ask(prompt, model=args.model, schema=SCHEMA)["counts"] for _ in range(args.runs)]

    head = f"{'тема':<26}{'эталон':>8}{'пайплайн':>10}" + "".join(f"{'один промпт #' + str(k + 1):>16}"
                                                                   for k in range(args.runs))
    print(f"\nОтзывов за {args.period}: {len(reviews)}\n\n{head}")
    for t, title in TOPICS.items():
        print(f"{title:<26}{gold[t]:>8}{pipe[t]:>10}" + "".join(f"{r[t]:>16}" for r in runs))
    err = lambda c: sum(abs(c[t] - gold[t]) for t in TOPICS)
    print(f"{'сумма ошибок':<26}{0:>8}{err(pipe):>10}" + "".join(f"{err(r):>16}" for r in runs))
    out = HERE / "out" / f"naive_{args.period}_{safe(args.model)}.json"
    out.write_text(json.dumps({"gold": gold, "pipeline": pipe, "naive_runs": runs}, ensure_ascii=False, indent=1))
    print(f"\nсохранено: {out}")


if __name__ == "__main__":
    main()
