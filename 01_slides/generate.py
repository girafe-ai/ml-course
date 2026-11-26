"""Черновик слайда про процесс. Модель пишет подписи, код собирает PPTX и SVG."""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
import textwrap
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "common"))
import llm

LIMITS = {"title": 34, "input": 28, "output": 28, "caption": 55}
COLORS = {"модель": ("142825", "6DE1D1"), "код": ("211D2D", "B7A1EF")}


def short_text(value, name, limit):
    if not isinstance(value, str) or not value.strip() or not value.isprintable() or len(value) > limit:
        raise ValueError(f"{name} должен содержать 1–{limit} печатных символов")
    return value.strip()


def step_lines(step):
    if not isinstance(step, dict) or set(step) != {"role", "action"}:
        raise ValueError("шаг должен содержать action и role")
    if step["role"] not in ("код", "модель"):
        raise ValueError("укажите исполнителя «модель» или «код»")
    action = short_text(step["action"], "action", 25)
    lines = textwrap.wrap(action, width=12, break_long_words=False, break_on_hyphens=False)
    if len(lines) == 1 and len(action.split()) == 2:
        lines = action.split()
    if len(lines) > 2 or any(len(line) > 12 for line in lines):
        raise ValueError(f"«{action}» не помещается в две строки по 12 символов")
    return lines


def fields(plan):
    """Проверить план и разложить подписи по ячейкам шаблона."""
    if not isinstance(plan, dict) or set(plan) != set(LIMITS) | {"steps"}:
        raise ValueError("нужны поля title, input, steps, output, caption")
    values = {name: short_text(plan[name], name, n) for name, n in LIMITS.items()}
    if not isinstance(plan["steps"], list) or len(plan["steps"]) != 5:
        raise ValueError("в шаблоне пять шагов")
    for i, step in enumerate(plan["steps"], 1):
        lines = step_lines(step)
        values[f"step{i}a"] = lines[0]
        values[f"step{i}b"] = lines[1] if len(lines) > 1 else ""
        values[f"role{i}"] = step["role"]
        # В шаблонах это два цвета-заглушки для фона и контура ячейки.
        values[f"B00F0{i}"], values[f"ACC00{i}"] = COLORS[step["role"]]
    return values


def action_label(description, role):
    prompt = ("Сократи описание до подписи на слайде. Например, «убедиться, что даты "
              "совпадают» → «Сверить даты». Верни только два коротких русских слова, "
              "глагол и дополнение, без кавычек и точки.\nОписание: " + description)
    for attempt in range(2):
        answer = llm.ask(prompt, model="smart").strip()
        step = {"role": role, "action": answer}
        try:
            step_lines(step)
            return step
        except ValueError as error:
            print(f"Отклонённая подпись: {answer}\nПричина: {error}", file=sys.stderr)
            if attempt:
                raise
            prompt += f"\nПодпись «{answer}» слишком длинная. Выбери более короткие слова."


def draft(material):
    if not isinstance(material, dict):
        raise ValueError("материал должен быть объектом JSON")
    plan = {key: short_text(material.get(key), key, n) for key, n in LIMITS.items()}
    steps = material.get("steps")
    if not isinstance(steps, list) or len(steps) != 5:
        raise ValueError("в материалах нужны пять шагов")
    for step in steps:
        if not isinstance(step, dict) or step.get("role") not in ("модель", "код"):
            raise ValueError("укажите role для каждого шага")
        if not isinstance(step.get("description"), str) or not step["description"].strip():
            raise ValueError("укажите описание каждого шага в description")
    plan["steps"] = [action_label(step["description"], step["role"]) for step in steps]
    return plan


def fill(xml, values):
    # Подставляем только значения в готовые XML-ячейки. Текст модели экранируется.
    slots = re.compile(r"\{\{(\w+)\}\}|B00F0[1-5]|ACC00[1-5]")
    result = slots.sub(lambda m: escape(values[m[1] or m[0]]), xml.decode()).encode()
    ET.fromstring(result)
    return result


def render(plan, out):
    values = fields(plan)
    templates = HERE / "templates"
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as temp:
        stage = Path(temp)
        preview = fill((templates / "slide.svg").read_bytes(), values)
        (stage / "preview.svg").write_bytes(preview)
        (stage / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
        with ZipFile(templates / "slide.pptx") as src, ZipFile(stage / "draft.pptx", "w", ZIP_DEFLATED) as dest:
            for name in src.namelist():
                data = src.read(name)
                if name == "ppt/slides/slide1.xml":
                    data = fill(data, values)
                dest.writestr(name, data)
        with ZipFile(stage / "draft.pptx") as deck:
            if corrupt := deck.testzip():
                raise ValueError(f"ошибка чтения элемента PPTX: {corrupt}")
            slide = ET.fromstring(deck.read("ppt/slides/slide1.xml"))
        # Обе формы результата должны показывать одинаковые подписи в том же порядке.
        labels = [t.text for t in slide.iter("{http://schemas.openxmlformats.org/drawingml/2006/main}t")]
        if labels != [t.text for t in ET.fromstring(preview).iter("{http://www.w3.org/2000/svg}text")]:
            raise ValueError("подписи в PPTX и SVG различаются")
        for file in stage.iterdir():
            file.replace(out / file.name)
    print(f"Пять шагов проверены. Слайд: {out / 'draft.pptx'}\nПревью: {out / 'preview.svg'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--material", type=Path, default=HERE / "material.json", help="материалы для модели")
    source.add_argument("--fixture", type=Path, help="собрать слайд из сохранённого плана, без модели")
    parser.add_argument("--out", type=Path, default=HERE / "out")
    args = parser.parse_args()
    plan = json.loads(args.fixture.read_text("utf-8")) if args.fixture else draft(json.loads(args.material.read_text("utf-8")))
    render(plan, args.out)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, llm.LLMError) as exc:
        sys.exit(f"Не удалось собрать слайд: {exc}")
