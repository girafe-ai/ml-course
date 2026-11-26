"""Пайплайн разбора отзывов: модель размечает, код считает и проверяет.

    python3 pipeline.py --period 2026-10 --audience "продакт-менеджер"

Четыре шага, как на слайде:
    read_reviews(файл, период)       код
    label(отзывы, правила)           модель  (правила: taxonomy.md)
    count(метки)                     код
    conclusions(статистика, аудитория) модель (правила: conclusions.md)
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "common"))
import llm  # noqa: E402

TOPICS = {
    "delivery_time": "Сроки доставки",
    "courier": "Курьер",
    "order_quality": "Состав и качество заказа",
    "payment": "Оплата и возвраты",
    "app": "Приложение",
    "prices": "Цены и промо",
    "support": "Поддержка",
}
SENTIMENTS = ["negative", "mixed", "positive"]
BATCH = 20


# ============================================================ 1. read_reviews — код
def read_reviews(path: Path, period: str) -> list[dict]:
    """Отзывы за месяц `period` (YYYY-MM) и за предыдущий месяц — для сравнения."""
    prev = previous_month(period)
    with open(path, encoding="utf-8-sig") as f:  # utf-8-sig: CSV из Excel начинается с BOM
        all_rows = list(csv.DictReader(f))
    if dup := sorted(i for i, n in Counter(r["id"] for r in all_rows).items() if n > 1):
        sys.exit(f"в {path.name} повторяются id: {dup} — без уникальных id нельзя сопоставить метки")
    rows = [r for r in all_rows if r["date"][:7] in (period, prev)]
    for r in rows:
        r["month"] = r["date"][:7]
        r["rating"] = int(r["rating"])
    if not any(r["month"] == period for r in rows):
        sys.exit(f"нет отзывов за {period}")
    return rows


def previous_month(period: str) -> str:
    y, m = map(int, period.split("-"))
    return f"{y - 1}-12" if m == 1 else f"{y}-{m - 1:02d}"


# ============================================================ 2. label — модель + проверки кода
LABEL_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["labels"],
    "properties": {"labels": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["id", "topics", "sentiment"],
        "properties": {
            "id": {"type": "string"},
            "topics": {"type": "array", "minItems": 1, "maxItems": 3,
                       "items": {"type": "string", "enum": list(TOPICS)}},
            "sentiment": {"type": "string", "enum": SENTIMENTS},
        }}}},
}


def label(reviews: list[dict], rules: str, model: str = "fast", cache_file: Path | None = None) -> dict[str, dict]:
    """Размечает отзывы пачками. Возвращает {id: {"topics": [...], "sentiment": ...}}.

    Кэш: ключ = модель + текст правил + оценка + текст отзыва. Поменяли taxonomy.md — разметка пересчитается.
    """
    cache = load_cache(cache_file)
    model_key = llm.resolve_model(model)
    if llm.backend() != "codex":  # старый кэш Codex остаётся пригоден
        model_key = f"{llm.backend()}:{model_key}"
    key = lambda r: hashlib.sha256(f"{model_key}\n{rules}\n{r['rating']}\n{r['text']}".encode()).hexdigest()[:16]
    result = {r["id"]: cache[key(r)] for r in reviews if key(r) in cache}
    todo = [r for r in reviews if r["id"] not in result]
    print(f"  разметка: {len(result)} из кэша, {len(todo)} отправляем модели")

    batches = [todo[i:i + BATCH] for i in range(0, len(todo), BATCH)]
    with ThreadPoolExecutor(max_workers=4) as pool:  # пачки независимы — отправляем параллельно
        for batch, labels in zip(batches, pool.map(lambda b: label_batch(b, rules, model), batches)):
            for r in batch:
                result[r["id"]] = cache[key(r)] = labels[r["id"]]
            save_cache(cache_file, cache)  # после каждой пачки: упадёт следующая — готовое не пропадёт
    return result


def label_batch(batch: list[dict], rules: str, model: str) -> dict[str, dict]:
    prompt = (rules + "\n\n## Отзывы\n\n"
              + json.dumps([{"id": r["id"], "rating": r["rating"], "text": r["text"]} for r in batch],
                           ensure_ascii=False, indent=1)
              + '\n\nВерни JSON {"labels": [...]} — ровно по одной метке на каждый id.')
    for attempt in (1, 2):
        errors, labels = validate_labels(llm.ask(prompt, model=model, schema=LABEL_SCHEMA), batch)
        if not errors:
            return labels
        print(f"  ✗ пачка {batch[0]['id']}…, попытка {attempt}: {errors}")
        prompt += f"\n\nПредыдущий ответ отклонён: {errors}. Исправь."
    sys.exit("модель дважды вернула некорректную разметку — останавливаемся, ничего не теряя молча")


def validate_labels(answer: dict, batch: list[dict]) -> tuple[list[str], dict]:
    """Проверки кода: все id на месте, нет лишних, темы и тональность из списка, темы не повторяются."""
    raw = answer.get("labels") if isinstance(answer, dict) else None
    if not isinstance(raw, list) or not all(
            isinstance(x, dict) and {"id", "topics", "sentiment"} <= x.keys() and isinstance(x["id"], str)
            and isinstance(x["sentiment"], str) and isinstance(x["topics"], list)
            and all(isinstance(t, str) for t in x["topics"]) for x in raw):
        return ["ответ не по схеме: нужен список {id, topics, sentiment}"], {}
    errors = []
    ids = [x["id"] for x in raw]
    if dup := sorted({i for i in ids if ids.count(i) > 1}):
        errors.append(f"повторяются id {dup}")
    labels = {x["id"]: {"topics": x["topics"], "sentiment": x["sentiment"]} for x in raw}
    want = {r["id"] for r in batch}
    if missing := want - labels.keys():
        errors.append(f"нет меток для {sorted(missing)}")
    if extra := labels.keys() - want:
        errors.append(f"лишние id {sorted(extra)}")
    for rid, lab in labels.items():
        if not lab["topics"] or len(lab["topics"]) > 3 or len(set(lab["topics"])) != len(lab["topics"]):
            errors.append(f"{rid}: темы {lab['topics']}")
        if bad := [t for t in lab["topics"] if t not in TOPICS]:
            errors.append(f"{rid}: неизвестные темы {bad}")
        if lab["sentiment"] not in SENTIMENTS:
            errors.append(f"{rid}: тональность {lab['sentiment']}")
    return errors, labels


def load_cache(path: Path | None) -> dict:
    if not path or not path.exists():
        return {}
    return {d["key"]: d["label"] for d in map(json.loads, path.read_text(encoding="utf-8").splitlines())}


def save_cache(path: Path | None, cache: dict) -> None:
    if path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps({"key": k, "label": v}, ensure_ascii=False) + "\n"
                                for k, v in cache.items()), encoding="utf-8")


# ============================================================ 3. count — код
def count(reviews: list[dict], labels: dict[str, dict], period: str) -> dict:
    """Статистика за месяц и сравнение с предыдущим. Все числа считает код."""
    prev = previous_month(period)
    cur = [r for r in reviews if r["month"] == period]
    old = [r for r in reviews if r["month"] == prev]

    def summary(rows: list[dict]) -> dict:
        n = len(rows)
        neg = sum(labels[r["id"]]["sentiment"] == "negative" for r in rows)
        return {"count": n, "negative_share": pct(neg, n),
                "avg_rating": round(sum(r["rating"] for r in rows) / n, 1) if n else None}

    total = summary(cur) | {"count_prev": len(old), "negative_share_prev": summary(old)["negative_share"] if old else None}
    topics = {}
    for code in TOPICS:
        rows = [r for r in cur if code in labels[r["id"]]["topics"]]
        rows_prev = [r for r in old if code in labels[r["id"]]["topics"]]
        s = summary(rows)
        topics[code] = {
            "name": TOPICS[code],
            "count": s["count"],
            "share": pct(len(rows), len(cur)),                   # доля отзывов месяца с этой темой
            "share_prev": pct(len(rows_prev), len(old)) if old else None,  # нет прошлого месяца — нет и базы
            "share_change": round(100 * (len(rows) / len(cur) - len(rows_prev) / len(old)), 1) if old else None,
            "negative_share": s["negative_share"],               # доля негатива внутри темы
            "avg_rating": s["avg_rating"],
        }
    sentiment = Counter(labels[r["id"]]["sentiment"] for r in cur)
    return {"period": period, "previous_period": prev, "total": total, "topics": topics,
            "sentiment": {s: sentiment.get(s, 0) for s in SENTIMENTS}}


def pct(a: int, b: int) -> float:
    return round(100 * a / b, 1) if b else 0.0


def metrics(stats: dict) -> dict[str, str]:
    """Плоский словарь «плейсхолдер → готовое к показу значение»: {app.share} → '23.3%'."""
    out = {}
    units = {"share": "%", "share_prev": "%", "negative_share": "%", "negative_share_prev": "%",
             "share_change": " п.п.", "avg_rating": "★"}
    for scope, values in [("total", stats["total"])] + list(stats["topics"].items()):
        for k, v in values.items():
            if k == "name" or v is None:
                continue
            if k == "share_change":
                out[f"{scope}.{k}"] = f"{v:+.1f} п.п."
            else:
                out[f"{scope}.{k}"] = f"{v:g}{units.get(k, '')}"
    return out


# ============================================================ 4. conclusions — модель + проверки кода
CONCLUSIONS_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["bullets"],
    "properties": {"bullets": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["text", "topics"],
        "properties": {"text": {"type": "string"},
                       "topics": {"type": "array", "items": {"type": "string", "enum": list(TOPICS) + ["total"]}}},
    }}},
}
PLACEHOLDER = re.compile(r"\{([a-z_]+)\.([a-z_]+)\}")


def conclusions(stats: dict, audience: str, rules: str, model: str = "smart") -> tuple[list[str], list[str]]:
    """Модель пишет выводы с плейсхолдерами вместо чисел, код проверяет и подставляет числа."""
    m = metrics(stats)
    changes = {"total": None} | {c: s["share_change"] for c, s in stats["topics"].items()}
    prompt = (rules + f"\n\n## Аудитория\n{audience}\n\n## Статистика\n"
              + json.dumps(stats, ensure_ascii=False, indent=1)
              + "\n\n## metrics (доступные плейсхолдеры)\n" + ", ".join("{" + k + "}" for k in m))
    for attempt in (1, 2):
        answer = llm.ask(prompt, model=model, schema=CONCLUSIONS_SCHEMA)
        bullets = answer.get("bullets") if isinstance(answer, dict) else None
        if not isinstance(bullets, list) or not all(isinstance(b, dict) and isinstance(b.get("text"), str)
                                                    and isinstance(b.get("topics"), list) for b in bullets):
            bullets = [{"text": str(answer)[:200], "topics": []}]  # ответ не по схеме — пусть отклонится проверкой
        checked = [(b, check_bullet(b, m, changes) or ("пустой вывод" if not b["text"].strip() else None))
                   for b in bullets]
        rejected = [(b["text"], err) for b, err in checked if err]
        if not rejected:
            break
        print(f"  ✗ попытка {attempt}: отклонено выводов {len(rejected)}: {rejected}")
        prompt += "\n\nЭти выводы отклонены проверкой:\n" + "\n".join(f"- {t} → {e}" for t, e in rejected)
    good = [PLACEHOLDER.sub(lambda x: m[f"{x[1]}.{x[2]}"], b["text"]) for b, err in checked if not err]
    return good, [f"{t} → {e}" for t, e in rejected]


def check_bullet(bullet: dict, m: dict[str, str], changes: dict[str, float | None]) -> str | None:
    """Проверки кода: в тексте нет «своих» цифр; плейсхолдеры существуют и относятся к заявленным темам;
    слова «выросла/снизилась» не противоречат знаку изменения."""
    text = bullet["text"]
    for scope, name in PLACEHOLDER.findall(text):
        if f"{scope}.{name}" not in m:
            return f"нет такой метрики {{{scope}.{name}}}"
        if scope not in bullet["topics"]:
            return f"метрика темы {scope}, а вывод заявлен про {bullet['topics']}"
    if re.search(r"\d", PLACEHOLDER.sub("", text)):
        return "цифра написана моделью, а не взята из статистики"
    # направление: «выросла/снизилась» должно совпадать со знаком изменения в статистике
    scopes = {sc for sc, name in PLACEHOLDER.findall(text) if name.endswith("_prev") or name == "share_change"}
    if len(scopes) == 1 and (change := changes.get(scopes.pop())) is not None:
        # только глаголы прошедшего времени: «выросла», «снизилась». «Нужно снизить» — это совет, а не факт
        up = re.search(r"вырос|увеличил|поднял|прибавил", text, re.I)
        down = re.search(r"снизил|уменьшил|упал|сократил", text, re.I)
        if up and not down and change < 0 or down and not up and change > 0:
            return f"написано «{'рост' if up else 'снижение'}», а по статистике изменение {change:+.1f} п.п."
    return None


# ============================================================ отчёт
def render(stats: dict, bullets: list[str], rejected: list[str], audience: str, examples: dict, checks: list[str]) -> str:
    t, p = stats["total"], stats["previous_period"]
    lines = [f"# Отзывы за {stats['period']}: отчёт для «{audience}»", "",
             f"Отзывов: **{t['count']}** (в {p}: {t['count_prev']}). Негативных: **{t['negative_share']}%** "
             f"(в {p}: {'—' if t['negative_share_prev'] is None else str(t['negative_share_prev']) + '%'}). Средняя оценка: **{t['avg_rating']}★**.", ""]
    if bullets:
        lines += ["## Выводы", ""] + [f"{i}. {b}" for i, b in enumerate(bullets, 1)] + [""]
    lines += ["## Темы", "", f"| Тема | Отзывов | Доля | Изм. к {p} | Негатив в теме | Оценка |",
              "|---|---:|---:|---:|---:|---:|"]
    for code, s in sorted(stats["topics"].items(), key=lambda kv: -kv[1]["count"]):
        ch = "—" if s["share_change"] is None else f"{s['share_change']:+.1f} п.п."
        lines.append(f"| {s['name']} | {s['count']} | {s['share']}% | {ch} | {s['negative_share']}% | "
                     f"{s['avg_rating'] or '—'} |")
    lines += ["", "## Примеры отзывов (выбраны кодом: самые низкие оценки по темам-лидерам)", ""]
    for code, quotes in examples.items():
        lines.append(f"**{TOPICS[code]}**")
        lines += [f"> {q['text']} ({q['rating']}★, {q['date']}, `{q['id']}`)" for q in quotes] + [""]
    lines += ["## Проверки", ""] + [f"- {c}" for c in checks]
    if rejected:
        lines += ["", "Отклонённые выводы модели:"] + [f"- ~~{r}~~" for r in rejected]
    return "\n".join(lines) + "\n"


def pick_examples(reviews: list[dict], labels: dict, stats: dict, top: int = 3, per_topic: int = 2) -> dict:
    cur = [r for r in reviews if r["month"] == stats["period"]]
    leaders = sorted(stats["topics"], key=lambda c: -stats["topics"][c]["count"] * stats["topics"][c]["negative_share"])
    out, shown = {}, set()
    for code in leaders[:top]:
        rows = [r for r in cur if code in labels[r["id"]]["topics"] and labels[r["id"]]["sentiment"] == "negative"
                and r["id"] not in shown]  # один отзыв — в одном разделе
        out[code] = sorted(rows, key=lambda r: (r["rating"], len(r["text"])))[:per_topic]
        shown |= {r["id"] for r in out[code]}
    return {k: v for k, v in out.items() if v}


# ============================================================ запуск
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--file", default=HERE / "data" / "reviews.csv", type=Path)
    ap.add_argument("--period", default="2026-10", help="месяц YYYY-MM")
    ap.add_argument("--audience", default="продакт-менеджер")
    ap.add_argument("--out", default=HERE / "out", type=Path)
    ap.add_argument("--no-llm", action="store_true", help="разметка по ключевым словам, без выводов — без модели")
    args = ap.parse_args()

    print("1/4 read_reviews")
    reviews = read_reviews(args.file, args.period)

    print("2/4 label")
    if args.no_llm:
        from baseline import keyword_labels
        labels = keyword_labels(reviews)
    else:
        labels = label(reviews, (HERE / "taxonomy.md").read_text(encoding="utf-8"),
                       cache_file=args.out / "labels_cache.jsonl")

    print("3/4 count")
    stats = count(reviews, labels, args.period)
    checks = [f"✓ метки есть у всех {len(reviews)} отзывов ({args.period} и {stats['previous_period']}), "
              f"темы только из taxonomy.md",
              "✓ все числа в таблице и выводах посчитаны кодом из меток"]

    print("4/4 conclusions")
    bullets, rejected = [], []
    if not args.no_llm:
        bullets, rejected = conclusions(stats, args.audience, (HERE / "conclusions.md").read_text(encoding="utf-8"))
        checks.append(f"{'✓' if not rejected else '✗'} выводов принято: {len(bullets)}, отклонено: {len(rejected)} "
                      f"(нельзя писать цифры самому; метрики — только своих тем)")
    else:
        checks.append("— выводы пропущены (--no-llm), разметка по ключевым словам")

    args.out.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"\W+", "_", args.audience).strip("_")
    mode = "_nollm" if args.no_llm else ""
    with open(args.out / f"labels_{args.period}{mode}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)  # след: какая метка у какого отзыва — можно открыть и проверить любой
        w.writerow(["id", "date", "rating", "topics", "sentiment", "text"])
        for r in reviews:
            w.writerow([r["id"], r["date"], r["rating"], ";".join(labels[r["id"]]["topics"]),
                        labels[r["id"]]["sentiment"], r["text"]])
    (args.out / f"stats_{args.period}{mode}.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), "utf-8")
    report = render(stats, bullets, rejected, args.audience, pick_examples(reviews, labels, stats), checks)
    path = args.out / f"report_{args.period}_{slug}{mode}.md"
    path.write_text(report, encoding="utf-8")
    print("\n".join(checks))
    print(f"готово: {path}")


if __name__ == "__main__":
    try:
        main()
    except llm.LLMError as e:
        sys.exit(f"ошибка вызова модели: {e}\nбез модели: python3 pipeline.py --no-llm")
