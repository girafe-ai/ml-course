# Агенты, harness и пайплайны: три базовых примера (MM'26)

*Code examples for the MM'26 talk on AI agents: slide generation, review analysis and a news-digest skill. In Russian.*

Общая мысль доклада: **конкретная задача + строгий пайплайн + явные проверки**.
Модель делает один шаг — то, что умеет хорошо (понять текст, написать вывод). Всё остальное — прочитать,
посчитать, проверить, оформить — делает обычный код.

| # | Пример | Что внутри | Посмотреть результат |
|---|---|---|---|
| 1 | [Черновик слайда](01_slides/) | материал → план → PPTX и превью → проверка | [превью с z4](01_slides/examples/local/z4_goose_qwen3-8b_16k.svg) |
| 2 | [Пайплайн разбора отзывов](02_reviews_pipeline/) | модель разметки + код для обработки | [отчёт](02_reviews_pipeline/examples/report_2026-10_product_manager.md) |
| 3 | [Скилл сводки новостей по теме](03_news_digest_skill/) | инструкция `SKILL.md` + готовый скрипт | [сводка](03_news_digest_skill/examples/digest_local_llm_2026-11-26.md) · [опыт с Goose](03_news_digest_skill/examples/agent_run_goose.md) · [опыт с Codex](03_news_digest_skill/examples/agent_run.md) |

## Как запустить

Скачайте ветку доклада и перейдите в корень репозитория:

```bash
git clone --depth 1 --branch public_talks https://github.com/girafe-ai/ml-course.git
cd ml-course
```

Для запуска скриптов нужен Python 3.13+ (проверено на 3.13 и 3.14). Все зависимости Python входят
в стандартную библиотеку. Для варианта с Goose или Codex дополнительно установите соответствующий CLI.

**Без модели** — из каталога с этим README:

```bash
python3 01_slides/generate.py --fixture 01_slides/examples/plan.json
python3 02_reviews_pipeline/pipeline.py --no-llm       # разметка по ключевым словам, отчёт без выводов
python3 02_reviews_pipeline/check_examples.py          # как проверки ловят ошибки модели
python3 03_news_digest_skill/news-digest/scripts/fetch_news.py --query "ИИ агенты" --days 3   # сбор новостей
```

**С моделью** — сначала подключите модель (см. ниже), затем:

```bash
python3 02_reviews_pipeline/pipeline.py --period 2026-10
python3 03_news_digest_skill/run_digest.py "локальные языковые модели"
```

### Какая модель

Все вызовы модели — в одном файле [`common/llm.py`](common/llm.py), функция `ask(prompt, model, schema)`.
Примеры просят не конкретную модель, а роль: `fast` (разметка) или `smart` (выводы, текст).

| Бэкенд | Как включить | fast / smart по умолчанию |
|---|---|---|
| Codex CLI (по умолчанию) | `npm i -g @openai/codex && codex login` | `gpt-6.1-terra` / `gpt-6.2-sol` |
| Goose CLI + Ollama | `export LLM_BACKEND=goose` | `qwen3:8b` для обеих ролей |
| OpenAI-совместимый API | `export LLM_BACKEND=openai LLM_BASE_URL=http://localhost:11434/v1` | те же модели Ollama |

Для внешнего сервера см. [настройку API и пример с DeepSeek](#внешний-api).

### Goose + Ollama

Goose ведёт диалог с моделью, читает скилл и может запускать его скрипт. Ollama исполняет модель на ноутбуке
или на машине с GPU. Для пайплайна отзывов достаточно прямого HTTP-запроса (`LLM_BACKEND=openai`).
Чтобы показать тот же шаг через Goose, выберите `goose`. Для запуска скилла самим агентом нужен Goose CLI.

На macOS с Homebrew установите `brew install ollama block-goose-cli`. Для Linux см.
[установку Ollama](https://ollama.com/download/linux) и [установку Goose CLI](https://goose-docs.ai/docs/getting-started/installation/).
При ручном запуске сервера откройте отдельный терминал:

```bash
OLLAMA_CONTEXT_LENGTH=16384 ollama serve
```

Если Ollama уже работает как сервис, задайте размер контекста в окружении этого сервиса.
В эксперименте `02_reviews_pipeline/naive.py --all` модель получает все 150 отзывов одним запросом.
Обычный октябрьский пайплайн обрабатывает 105 отзывов за сентябрь и октябрь пачками до 20,
до четырёх пачек параллельно. Фактическую длину контекста показывает
`ollama ps` после загрузки модели. [Контекст Ollama](https://docs.ollama.com/context-length).

Если модель на отдельной машине, запустите там Ollama и оставьте на ноутбуке открытым SSH-туннель
(подставьте SSH-псевдоним своего сервера вместо `GPU_HOST`):

```bash
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:11435:127.0.0.1:11434 GPU_HOST
```

В терминале для демо, из каталога с этим README:

```bash
export OLLAMA_HOST=http://127.0.0.1:11434   # при работе через туннель замените порт на 11435
export LLM_BASE_URL="$OLLAMA_HOST/v1"
export LLM_BACKEND=goose
export LLM_MODEL_FAST=qwen3:8b
export LLM_MODEL_SMART=qwen3:8b
export LLM_REASONING_EFFORT=none
ollama pull "$LLM_MODEL_FAST"
ollama list

python3 01_slides/generate.py
python3 02_reviews_pipeline/pipeline.py --period 2026-10
python3 03_news_digest_skill/run_digest.py --fixture 03_news_digest_skill/examples/local_llm_news.json

# Тот же пайплайн отзывов, запросы идут прямо в Ollama
LLM_BACKEND=openai python3 02_reviews_pipeline/pipeline.py --period 2026-10
```

Код передаёт Goose `--provider ollama --model <имя>`. Этих параметров и `OLLAMA_HOST` достаточно для
команд выше. Для каждого текстового шага Python создаёт временный профиль Goose и удаляет его после ответа. Для интерактивного профиля запустите `goose configure` и выберите Ollama и скачанную модель.
[Настройка провайдера](https://goose-docs.ai/docs/getting-started/providers/) · [Команды Goose CLI](https://goose-docs.ai/docs/guides/goose-cli-commands/).

Для ноутбука с 16 ГБ RAM есть небольшой вариант: `ollama pull qwen3.5:2b` и
`export LLM_MODEL_FAST=qwen3.5:2b`. На разметке по HTTP он прошёл проверки. В опыте с Goose
2B дважды нарушила формат ответа. Более крупная `qwen3:8b` занимает 5,2 ГБ под веса, у 2B это
около 2,7 ГБ. Под контекст и вычисления нужен дополнительный запас. На сервере с двумя RTX 2080 Ti
проверили обе модели; для домашнего запуска 8B ориентир — 16–32 ГБ общей памяти или видеокарта
с 12–24 ГБ VRAM. [Qwen3.5 в Ollama](https://ollama.com/library/qwen3.5/tags) · [Qwen3 8B](https://ollama.com/library/qwen3:8b).

В опыте с сервером обычные теги загружались с контекстом 4096. Для замеров сделали два имени
с фиксированным контекстом. Если ваш сервер уже запускает модели с 16384, достаточно обычных тегов.
Для воспроизведения серверного опыта через туннель:

```bash
export OLLAMA_HOST=http://127.0.0.1:11435 LLM_BACKEND=goose LLM_REASONING_EFFORT=none
export LLM_BASE_URL="$OLLAMA_HOST/v1"
ollama pull qwen3:8b
ollama pull qwen3.5:2b
curl -fsS "$OLLAMA_HOST/api/create" -H 'Content-Type: application/json' \
  -d '{"model":"mm26-qwen3-8b:16k","from":"qwen3:8b","parameters":{"num_ctx":16384},"stream":false}'
curl -fsS "$OLLAMA_HOST/api/create" -H 'Content-Type: application/json' \
  -d '{"model":"mm26-qwen3.5-2b:16k","from":"qwen3.5:2b","parameters":{"num_ctx":16384},"stream":false}'
export LLM_MODEL_FAST=mm26-qwen3-8b:16k LLM_MODEL_SMART=mm26-qwen3-8b:16k
python3 02_reviews_pipeline/pipeline.py --period 2026-10
LLM_BACKEND=openai LLM_MODEL_FAST=mm26-qwen3.5-2b:16k python3 02_reviews_pipeline/pipeline.py --period 2026-10
```

Для демонстрации скилла установите его в `.agents/skills/news-digest/` и запустите Goose из того же проекта.
[Команды и разбор действий агента](03_news_digest_skill/README.md).

Проверенные команды для версий CLI и параметров запуска:

```bash
python3 --version       # 3.14.6
goose --version         # 1.61.1
goose --help
goose run --help
goose configure --help
goose skills list
ollama --version        # клиент 0.35.1
ollama list
```

### Внешний API

> **Бесплатные публичные API здесь только для быстрой проверки подключения и коротких учебных примеров.**
> Провайдеры могут собирать и хранить запросы и ответы, а некоторые используют их для обучения.
> Отправляйте только открытые или синтетические данные. Бесплатные квоты очень малы для пакетных задач
> и могут быть общими для всей аудитории за одним IP. Для регулярной работы перейдите на локальную модель
> через Ollama или на платный API. Локальный запуск позволяет держать данные у себя, а платный API —
> выбрать более сильную модель и подходящие лимиты. Качество проверьте на своих примерах.

Из каталога с этим README можно вызвать OpenAI-совместимый сервер напрямую из Python или через Goose.
Укажите базовый URL до `/v1` включительно. Путь `/chat/completions` клиент добавит сам.
В примерах с ключами круглые скобки ограничивают настройки текущим блоком Bash или Zsh.

#### Бесплатный запрос из России без регистрации

Для первого текстового запроса подходит **Vireonix**. 26 ноября 2026 года сервис вернул
`Белый` с HTTP 200 из российской сети. Аккаунт, ключ и карта для этого запроса не нужны.

```bash
curl -fsS https://vireonix.ai/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"auto","messages":[{"role":"user","content":"Какого цвета снег? Ответь одним словом."}]}' \
  | python3 -c 'import json, sys; print(json.load(sys.stdin)["choices"][0]["message"]["content"])'
```

Через Goose мы проверили слайд и сводку по сохранённым новостям. Для слайда пять запросов заняли
около минуты, а подписи в PPTX и SVG совпали. Для сводки модель отобрала 9 пунктов из 13 записей
за один запрос. Все пункты прошли проверки источников и чисел.

```bash
(
  unset OPENAI_HOST OPENAI_BASE_PATH OPENAI_CUSTOM_HEADERS LLM_REASONING_EFFORT
  export LLM_BACKEND=goose LLM_GOOSE_PROVIDER=openai
  export OPENAI_BASE_URL=https://vireonix.ai/v1 OPENAI_API_KEY=''
  export LLM_MODEL_FAST=auto LLM_MODEL_SMART=auto GOOSE_MAX_TOKENS=4096
  GOOSE_MAX_TOKENS=512 python3 01_slides/generate.py
  python3 03_news_digest_skill/run_digest.py --fixture 03_news_digest_skill/examples/local_llm_news.json
)
```

`auto` выбирает модель на стороне сервиса. Массовую разметку 105 отзывов через Goose сервис отклонил
как пакетную автоматическую задачу и предупредил о блокировке последующих запросов. Участники за одним
внешним IP делят квоту. В отдельной проверке через Python ответ пропустил обязательное поле JSON.
Для примера с отзывами используйте Ollama или платный API с подходящей квотой. Для Vireonix берите публичные данные:
провайдер может сохранять запросы и использовать их для обучения. [Документация](https://vireonix.ai/docs) · [Условия использования](https://vireonix.ai/terms) · [Обработка данных](https://vireonix.ai/privacy).

#### DeepSeek через OrcaRouter или другой API с ключом

На 26 ноября 2026 года OrcaRouter предлагает `deepseek/deepseek-v4.1-flash-free` с лимитом
10 запросов в минуту и 50 в сутки при нулевых расходах. Для доступа без карты зарегистрируйтесь,
привяжите GitHub-аккаунт с историей и создайте API-ключ. Для нового GitHub-аккаунта действует
период ожидания. Команда ниже запросит ключ со скрытым вводом или возьмёт его из `ORCAROUTER_API_KEY`.
В репозитории достаточно имени переменной. Сам ключ храните в менеджере секретов или локальном окружении.
[Условия доступа](https://www.orcarouter.ai/offers) · [Текущие модели и квоты](https://api.orcarouter.ai/api/free-package/public).

```bash
(
  unset LLM_HTTP_HEADERS LLM_REASONING_EFFORT OPENAI_HOST OPENAI_BASE_PATH OPENAI_CUSTOM_HEADERS
  export LLM_BASE_URL=https://api.orcarouter.ai/v1
  export LLM_API_KEY="${ORCAROUTER_API_KEY:-$(python3 -c 'from getpass import getpass; print(getpass("API-ключ OrcaRouter: "))')}"
  export LLM_MODEL_FAST=deepseek/deepseek-v4.1-flash-free LLM_MODEL_SMART=deepseek/deepseek-v4.1-flash-free

  # Один запрос через Python
  LLM_BACKEND=openai python3 common/llm.py 'Сколько будет 3 + 4? Ответь цифрой.'

  # Та же модель через Goose
  export LLM_BACKEND=goose LLM_GOOSE_PROVIDER=openai GOOSE_MAX_TOKENS=8192
  export OPENAI_BASE_URL="$LLM_BASE_URL" OPENAI_API_KEY="$LLM_API_KEY"
  python3 common/llm.py 'Сколько будет 3 + 4? Ответь цифрой.'
)
```

Для другого сервера с Bearer-ключом замените URL, ключ и оба имени модели. Вместо короткого вопроса
внутри блока можно выполнить `python3 01_slides/generate.py` или другую команду демо с выбранным бэкендом.

Из российской сети каталог OrcaRouter вернул HTTP 200, а запрос к модели без ключа — HTTP 401.
Для проверки генерации нужен ключ подходящего аккаунта. У бесплатного тарифа есть ограничение
на размер одного запроса. В частности, запрос со всеми 150 отзывами из `naive.py --all` может превысить этот лимит. В августовском опыте на Хабре
бесплатные модели отвечали, а на следующий день читатель получил отказ из-за нагрузки. У TeamoRouter,
который сработал у того же читателя, теперь даже модели с суффиксом `-free` требуют положительного баланса.
[Лимиты OrcaRouter](https://docs.orcarouter.ai/routing/free-models) · [Опыт на Хабре](https://habr.com/ru/articles/1070906/) · [Комментарий](https://habr.com/ru/articles/1070906/comments/) · [Тариф TeamoRouter](https://teamorouter.com/docs/rate-limits).
