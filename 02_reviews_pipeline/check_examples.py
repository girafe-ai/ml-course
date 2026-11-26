"""Как проверки ловят ошибки модели — без вызова модели. Подставляем типичные ошибки и смотрим, что скажет код.

    python3 check_examples.py
"""
from pipeline import check_bullet, validate_labels

# статистика как в примере за октябрь: доля отзывов про приложение выросла с 15.6% до 40%
m = {"app.share": "40%", "app.share_prev": "15.6%", "app.share_change": "+24.4 п.п.", "app.negative_share": "87.5%",
     "payment.share": "20%", "total.count": "60"}
changes = {"app": 24.4, "payment": 0.0, "total": None}

bullets = [
    ("верный вывод", {"text": "Доля отзывов о приложении выросла с {app.share_prev} до {app.share}.", "topics": ["app"]}),
    ("цифру написала модель", {"text": "Доля жалоб на оплату выросла до 34%.", "topics": ["payment"]}),
    ("чужая метрика", {"text": "Про оплату пишут в {app.share} отзывов.", "topics": ["payment"]}),
    ("несуществующая метрика", {"text": "Повторных жалоб {app.repeat_share}.", "topics": ["app"]}),
    ("направление наоборот", {"text": "Доля отзывов о приложении снизилась с {app.share_prev} до {app.share}.",
                              "topics": ["app"]}),
]
print("Проверка выводов (conclusions):")
for name, b in bullets:
    err = check_bullet(b, m, changes)
    print(f"  {'✓ принят ' if not err else '✗ отклонён'}  [{name}] {b['text']}" + (f"\n               → {err}" if err else ""))

batch = [{"id": "r001"}, {"id": "r002"}]
answers = [
    ("верная разметка", {"labels": [{"id": "r001", "topics": ["app"], "sentiment": "negative"},
                                    {"id": "r002", "topics": ["courier"], "sentiment": "positive"}]}),
    ("пропущен отзыв", {"labels": [{"id": "r001", "topics": ["app"], "sentiment": "negative"}]}),
    ("один id дважды", {"labels": [{"id": "r001", "topics": ["app"], "sentiment": "negative"},
                                   {"id": "r001", "topics": ["courier"], "sentiment": "positive"},
                                   {"id": "r002", "topics": ["courier"], "sentiment": "positive"}]}),
    ("тема не из списка", {"labels": [{"id": "r001", "topics": ["weather"], "sentiment": "negative"},
                                      {"id": "r002", "topics": ["courier"], "sentiment": "positive"}]}),
]
print("\nПроверка разметки (label):")
for name, a in answers:
    errors, _ = validate_labels(a, batch)
    print(f"  {'✓ принята ' if not errors else '✗ отклонена'}  [{name}]" + (f" → {'; '.join(errors)}" if errors else ""))
