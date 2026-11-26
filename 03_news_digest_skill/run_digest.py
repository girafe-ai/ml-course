"""Скилл news-digest без агента: скрипт собирает → модель пишет по SKILL.md → код проверяет и оформляет.

    python3 run_digest.py "локальные языковые модели"
    python3 run_digest.py "AI agents" --lang en --days 3
    python3 run_digest.py --fixture examples/local_llm_news.json   # сохранённые новости вместо RSS (модель нужна)
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE / "news-digest"
sys.path.insert(0, str(HERE.parent / "common"))
import llm  # noqa: E402

MAX_ITEMS = 10
SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["headline", "sections"],
    "properties": {
        "headline": {"type": "string"},
        "sections": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["title", "items"],
            "properties": {"title": {"type": "string"}, "items": {"type": "array", "items": {
                "type": "object", "additionalProperties": False, "required": ["ids", "title", "summary"],
                "properties": {"ids": {"type": "array", "minItems": 1, "items": {"type": "string"}},
                               "title": {"type": "string"}, "summary": {"type": "string"}}}}}}},
    },
}


# ------------------------------------------------------------ шаг 2: скрипт скилла (тот же, что вызывает агент)
def collect(args) -> dict:
    cmd = [sys.executable, str(SKILL / "scripts" / "fetch_news.py"), "--days", str(args.days), "--lang", args.lang]
    if args.fixture:
        cmd += ["--fixture", args.fixture]
    else:
        cmd += ["--query", args.topic, "--feeds", str(SKILL / "feeds.txt")]
    if args.now:
        cmd += ["--now", args.now]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    print(proc.stderr.strip())
    if proc.returncode != 0:
        sys.exit("скрипт сбора новостей завершился с ошибкой (см. выше)")
    return json.loads(proc.stdout)


# ------------------------------------------------------------ шаги 3–6: модель по инструкции SKILL.md
def write_digest(news: dict, topic: str) -> dict:
    instruction = (SKILL / "SKILL.md").read_text(encoding="utf-8").split("---", 2)[2]
    prompt = (f"{instruction}\n\n# Задание\nТема: {topic}. Новости уже собраны скриптом (шаг 2 сделан), "
              f"вот JSON:\n\n{json.dumps(news['items'], ensure_ascii=False, indent=1)}\n\n"
              "Сделай шаги 3–6 и верни результат как JSON (в этом режиме Markdown-шаблон и шаг 7 не нужны — "
              "оформит и сохранит код): headline — главное за период (1–2 предложения); "
              "sections — разделы с пунктами; в каждом пункте ids — id новостей из JSON, на которых он основан. "
              "Ссылки, источники и даты не пиши — их подставит код по ids.")
    for attempt in (1, 2):
        digest = llm.ask(prompt, model="smart", schema=SCHEMA)
        errors = check(digest, news)
        if not errors:
            return digest
        print(f"  ✗ попытка {attempt}: {errors}")
        prompt += "\n\nПредыдущий ответ отклонён проверкой:\n- " + "\n- ".join(errors) + "\nИсправь."
    sys.exit("модель дважды не прошла проверки — сводка не сохранена")


# ------------------------------------------------------------ шаг 8: проверки кодом
def check(digest: dict, news: dict) -> list[str]:
    """Проверяем всё, что попадёт в текст сводки: headline, заголовки разделов, пункты."""
    by_id = {it["id"]: it for it in news["items"]}
    source = lambda ids: " ".join(by_id[i]["title"] + " " + by_id[i]["snippet"] + " " + day_month(by_id[i]["date"])
                                  for i in ids if i in by_id)
    errors, used = [], []
    points = [p for s in digest["sections"] for p in s["items"]]
    if not points:
        errors.append("в сводке нет ни одного пункта")
    if len(points) > MAX_ITEMS:
        errors.append(f"пунктов {len(points)}, а можно не больше {MAX_ITEMS}")
    for p in points:
        if not p["ids"]:
            errors.append(f"«{p['title']}»: нет ни одного источника")
            continue
        if unknown := [i for i in p["ids"] if i not in by_id]:
            errors.append(f"«{p['title']}»: нет таких новостей {unknown}")
            continue
        used += p["ids"]
        errors += check_text(f"«{p['title']}»", p["title"] + " " + p["summary"], source(p["ids"]))
    cited = source(set(used))  # headline и разделы — только по тем новостям, что вошли в сводку
    errors += check_text("headline", digest["headline"], cited)
    for s in digest["sections"]:
        errors += check_text(f"раздел «{s['title']}»", s["title"], cited)
    if dup := {i for i in used if used.count(i) > 1}:
        errors.append(f"новости {sorted(dup)} использованы в нескольких пунктах")
    return errors


def check_text(where: str, text: str, source_text: str) -> list[str]:
    errors = []
    if re.search(r"https?://|www\.|\]\(", text):
        errors.append(f"{where}: ссылка в тексте (ссылки ставит код)")
    if invented := sorted(numbers(text) - numbers(source_text)):
        errors.append(f"{where}: чисел {invented} нет в исходных новостях")
    return errors


def day_month(iso: str) -> str:
    """Дата новости в тех видах, в каких её может написать модель: «20 ноября», «20.11», «20.11.2026»."""
    d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return f"{d.day} {d.day:02d} {d.day:02d}.{d.month:02d} {d.day:02d}.{d.month:02d}.{d.year} {d.year}"


def numbers(s: str) -> set[str]:
    return {n.replace(",", ".") for n in re.findall(r"\d+(?:[.,]\d+)?", s)}


# ------------------------------------------------------------ шаг 7: оформление и сохранение
def render(digest: dict, news: dict, topic: str) -> str:
    by_id = {it["id"]: it for it in news["items"]}
    dates = sorted(it["date"][:10] for it in news["items"])
    period = f"{fmt(dates[0])}–{fmt(dates[-1])}.{dates[-1][:4]}" if dates else "—"
    n_points = sum(len(s["items"]) for s in digest["sections"])
    lines = [f"# Сводка: {topic}", f"{period} · новостей найдено: {len(news['items'])}, в сводке: {n_points}", "",
             digest["headline"], ""]
    for s in digest["sections"]:
        lines += [f"## {s['title']}", ""]
        for p in s["items"]:
            refs = ", ".join(f"[{by_id[i]['source']}]({by_id[i]['url']}), {fmt(by_id[i]['date'][:10])}" for i in p["ids"])
            lines.append(f"- **{p['title'].rstrip('.')}.** {p['summary']} — {refs}")
        lines.append("")
    return "\n".join(lines)


def fmt(iso_date: str) -> str:
    return datetime.fromisoformat(iso_date[:10]).strftime("%d.%m")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("topic", nargs="?", help="тема сводки")
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--lang", default="ru", choices=["ru", "en"])
    ap.add_argument("--fixture", help="сохранённый JSON новостей вместо интернета")
    ap.add_argument("--now", help="опорная дата YYYY-MM-DD для --fixture")
    ap.add_argument("--out", default=HERE / "digests", type=Path)
    args = ap.parse_args()
    if not args.topic and not args.fixture:
        ap.error("укажите тему или --fixture")

    print("шаг 2: собираем новости скриптом")
    news = collect(args)
    topic = args.topic or news["query"]
    if not news["items"]:
        sys.exit("новостей не нашлось — попробуйте синонимы или больше --days")

    print("шаги 3–6: модель отбирает и пишет")
    digest = write_digest(news, topic)

    print("шаги 7–8: проверки и сохранение")
    args.out.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"\W+", "_", topic.lower()).strip("_")
    day = news["fetched_at"][:10]
    (args.out / f"{slug}_{day}_news.json").write_text(json.dumps(news, ensure_ascii=False, indent=1), "utf-8")
    path = args.out / f"{slug}_{day}.md"
    path.write_text(render(digest, news, topic), encoding="utf-8")
    n = sum(len(s["items"]) for s in digest["sections"])
    print(f"✓ пунктов: {n} (≤ {MAX_ITEMS}); у каждого есть источник из собранных новостей\n"
          f"✓ ссылки, источники и даты подставлены кодом, а не моделью\n"
          f"✓ каждое число в тексте встречается в цитируемых новостях (смысл числа код не проверяет)\nготово: {path}")


if __name__ == "__main__":
    try:
        main()
    except llm.LLMError as e:
        sys.exit(f"ошибка вызова модели: {e}\nнастройка модели — в README в корне; сам скрипт сбора работает без модели: news-digest/scripts/fetch_news.py")
