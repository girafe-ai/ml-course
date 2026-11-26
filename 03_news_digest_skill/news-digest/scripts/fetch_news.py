#!/usr/bin/env python3
"""Собирает свежие новости по теме: Google News RSS + (необязательно) свои RSS/Atom-ленты.

    python3 fetch_news.py --query "локальные LLM" --days 7 --out news.json
    python3 fetch_news.py --query "AI agents" --lang en --days 3
    python3 fetch_news.py --query "LLM" --feeds feeds.txt          # + свои ленты, фильтр по словам запроса
    python3 fetch_news.py --fixture saved.json --now 2026-11-26    # офлайн: уже сохранённый результат

Результат — JSON: {"query", "days", "fetched_at", "items": [{"id", "title", "source", "date", "url", "snippet"}]}
Только стандартная библиотека Python 3.13+. Скрипт ничего не решает за модель: он только собирает,
чистит, убирает дубли и фильтрует по дате. Что важно — решает модель по инструкции SKILL.md.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

UA = "Mozilla/5.0 (news-digest demo script)"
GOOGLE = {"ru": ("ru", "RU", "RU:ru"), "en": ("en-US", "US", "US:en")}


def google_news_url(query: str, days: int, lang: str) -> str:
    hl, gl, ceid = GOOGLE[lang]
    q = urllib.parse.quote(f"{query} when:{days}d")
    return f"https://news.google.com/rss/search?q={q}&hl={hl}&gl={gl}&ceid={ceid}"


def fetch(url: str, timeout: int = 20) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def parse_feed(xml: bytes, fallback_source: str) -> list[dict]:
    """RSS 2.0 и Atom. Возвращает элементы с title/url/date/source/snippet."""
    root = ET.fromstring(xml)
    items = []
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        if tag not in ("item", "entry"):
            continue
        get = lambda name: next((c for c in el if c.tag.split("}")[-1] == name), None)
        title = text(get("title"))
        link_el = get("link")
        url = (link_el.get("href") if link_el is not None and link_el.get("href") else text(link_el))
        date = parse_date(text(get("pubDate")) or text(get("published")) or text(get("updated")))
        source_el = get("source")
        source = text(source_el) or fallback_source
        snippet = clean_html(text(get("description")) or text(get("summary")) or text(get("content")))
        if source_el is not None and title.endswith(" - " + source):  # Google News: «Заголовок - Источник»
            title = title[: -len(source) - 3]
        if snippet.startswith(title):  # Google News дублирует заголовок в описании
            snippet = ""
        if title and url:
            items.append({"title": title.strip(), "source": source.strip(), "date": date, "url": strip_utm(url),
                          "snippet": snippet[:400]})
    return items


def text(el) -> str:
    return (el.text or "").strip() if el is not None else ""


def strip_utm(url: str) -> str:
    parts = urllib.parse.urlsplit(url.strip())
    query = [(k, v) for k, v in urllib.parse.parse_qsl(parts.query) if not k.startswith("utm_")]
    return urllib.parse.urlunsplit(parts._replace(query=urllib.parse.urlencode(query)))


def clean_html(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", html.unescape(s))
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def parse_date(s: str) -> str | None:
    if not s:
        return None
    try:
        d = parsedate_to_datetime(s)
    except (TypeError, ValueError):
        try:
            d = to_dt(s)
        except ValueError:
            return None
    return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).astimezone(timezone.utc).isoformat(timespec="minutes")


def to_dt(s: str) -> datetime:
    """ISO-дата → datetime с часовым поясом (даты без пояса считаем UTC)."""
    d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def matches(item: dict, query: str) -> bool:
    """Для своих лент: в заголовке или описании есть хотя бы одно слово запроса.
    Слово ищем с начала слова и по основе (первые 5 букв): «модели» найдёт «модель», но «агент» не найдёт «контрагент»."""
    hay = (item["title"] + " " + item["snippet"]).lower()
    patterns = []
    for w in re.findall(r"\w+", query):
        if len(w) >= 3:
            patterns.append(r"(?<!\w)" + re.escape(w.lower()[:5]))
        elif w.isupper():  # короткие аббревиатуры (ИИ, AI) — только целым словом; «на», «по» пропускаем
            patterns.append(r"(?<!\w)" + re.escape(w.lower()) + r"(?!\w)")
    return any(re.search(p, hay) for p in patterns)


def dedupe(items: list[dict]) -> list[dict]:
    """Убираем повторы: одинаковый URL или почти одинаковый заголовок (одна новость из разных лент)."""
    seen_urls, kept = set(), []
    for it in items:
        url = it["url"].split("#")[0]  # utm_* уже убраны в strip_utm, остальные параметры могут быть id статьи
        words = set(re.findall(r"\w{3,}", it["title"].lower()))
        dup = url in seen_urls or any(
            len(words & k["_w"]) / max(1, len(words | k["_w"])) > 0.6 for k in kept)
        if not dup:
            seen_urls.add(url)
            kept.append(it | {"_w": words})
    return [{k: v for k, v in it.items() if k != "_w"} for it in kept]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--query", help="тема поиска")
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--lang", choices=list(GOOGLE), default="ru")
    ap.add_argument("--feeds", help="файл со списком своих RSS/Atom-лент, по одной ссылке в строке")
    ap.add_argument("--limit", type=int, default=40, help="максимум новостей в результате")
    ap.add_argument("--fixture", help="взять items из сохранённого JSON вместо интернета")
    ap.add_argument("--now", help="опорная дата YYYY-MM-DD (по умолчанию — сегодня, а для --fixture — дата сохранения)")
    ap.add_argument("--out", help="куда сохранить JSON (по умолчанию — в stdout)")
    args = ap.parse_args()

    saved = None
    if args.fixture:
        with open(args.fixture, encoding="utf-8") as f:
            saved = json.load(f)
    if args.now:
        now = datetime.fromisoformat(args.now[:10]).replace(hour=23, minute=59, tzinfo=timezone.utc)
    elif saved is not None and saved.get("fetched_at"):
        now = to_dt(saved["fetched_at"])  # повторяем ровно то окно, в котором новости собирали
    else:
        now = datetime.now(timezone.utc)
    since = now - timedelta(days=args.days)

    items, errors = [], []
    if saved is not None:
        items, query = saved["items"], args.query or saved.get("query", "")
    else:
        if not args.query:
            ap.error("нужен --query (или --fixture)")
        query = args.query
        sources = [("Google News", google_news_url(query, args.days, args.lang), False)]
        if args.feeds:
            with open(args.feeds, encoding="utf-8") as f:
                sources += [(urllib.parse.urlparse(u).netloc, u, True)
                            for u in (line.strip() for line in f) if u and not u.startswith("#")]
        for name, url, need_filter in sources:
            try:
                got = parse_feed(fetch(url), name)
            except Exception as e:  # одна сломанная лента не должна ронять всё
                errors.append(f"{name}: {e}")
                continue
            items += [it for it in got if not need_filter or matches(it, query)]

    items = [it for it in items if it.get("date") and since <= to_dt(it["date"]) <= now]
    items = dedupe(sorted(items, key=lambda it: it["date"], reverse=True))[: args.limit]
    for n, it in enumerate(items, 1):
        it["id"] = f"n{n:02d}"
    result = {"query": query, "days": args.days, "fetched_at": now.isoformat(timespec="minutes"),
              "errors": errors, "items": [{"id": it["id"], **{k: it[k] for k in it if k != "id"}} for it in items]}

    for e in errors:
        print(f"warning: {e}", file=sys.stderr)
    print(f"news: {len(items)} items for {query!r} over {args.days} days", file=sys.stderr)
    out = json.dumps(result, ensure_ascii=False, indent=1)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(out + "\n")
    else:
        print(out)


if __name__ == "__main__":
    main()
