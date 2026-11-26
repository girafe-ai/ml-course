"""One small function for calling a language model: ask(prompt, model, schema=None).

Backends (choose with the LLM_BACKEND environment variable):

  codex   (default) - Codex CLI: `codex exec`. Needs `codex login`.
  goose             - Goose CLI with Ollama. OLLAMA_HOST (e.g. http://localhost:11434).
                      LLM_GOOSE_PROVIDER=openai selects a configured OpenAI-compatible endpoint.
  openai            - any OpenAI-compatible HTTP API: Ollama, vLLM, LM Studio, DeepSeek, OpenRouter...
                      LLM_BASE_URL (e.g. http://localhost:11434/v1), LLM_API_KEY (if needed).

Models are chosen by role so the demos don't have to know backend-specific names:
  ask(..., model="fast")  -> labeling, extraction (codex: gpt-6.1-terra)
  ask(..., model="smart") -> writing conclusions or a digest (codex: gpt-6.2-sol)
Override with LLM_MODEL_FAST / LLM_MODEL_SMART, or pass the exact model name.

Standard library only: nothing needs to be installed.
"""
from __future__ import annotations

import http.client
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from ipaddress import ip_address
from pathlib import Path

OLLAMA_MODELS = {"fast": "qwen3:8b", "smart": "qwen3:8b"}
DEFAULT_MODELS = {
    "codex": {"fast": "gpt-6.1-terra", "smart": "gpt-6.2-sol"},
    "openai": OLLAMA_MODELS,
    "goose": OLLAMA_MODELS,
}


class LLMError(RuntimeError):
    pass


def backend() -> str:
    return os.environ.get("LLM_BACKEND", "codex").lower()


def resolve_model(model: str) -> str:
    if model in ("fast", "smart"):
        env = os.environ.get(f"LLM_MODEL_{model.upper()}")
        return env or DEFAULT_MODELS.get(backend(), DEFAULT_MODELS["codex"])[model]
    return model


def ask(prompt: str, model: str = "fast", schema: dict | None = None,
        timeout: int = 600, retries: int = 1) -> str | dict:
    """Send a prompt and return the answer text, or a dict if a JSON schema was given."""
    name = resolve_model(model)
    fn = {"codex": _ask_codex, "openai": _ask_openai, "goose": _ask_goose}.get(backend())
    if fn is None:
        raise LLMError(f"unknown LLM_BACKEND={backend()!r} (expected codex, goose or openai)")
    last_err: Exception | None = None
    for attempt in range(retries + 1):
        t0 = time.time()
        try:
            text = fn(prompt, name, schema, timeout)
            _log(f"{backend()}:{name} {time.time() - t0:.1f}s")
            if not schema:
                text = re.sub(r"^\s*<think>.*?</think>", "", text or "", flags=re.S).strip()
                if not text:
                    raise LLMError("empty answer")
                return text
            answer = _parse_json(text)
            if backend() != "codex":
                _check_shape(answer, schema)
            return answer
        except (LLMError, json.JSONDecodeError, subprocess.TimeoutExpired) as e:
            last_err = e
            _log(f"{backend()}:{name} attempt {attempt + 1} failed: {e}")
    raise LLMError(f"model call failed: {last_err}")


# ---------------------------------------------------------------- codex
def _ask_codex(prompt: str, model: str, schema: dict | None, timeout: int) -> str:
    if not shutil.which("codex"):
        raise LLMError("codex CLI not found: install it (npm i -g @openai/codex) or set LLM_BACKEND=openai")
    with tempfile.TemporaryDirectory(prefix="llm_") as tmp:
        out = Path(tmp, "answer.txt")
        cmd = ["codex", "exec", "-m", model, "--skip-git-repo-check", "--ephemeral",
               "-s", "read-only", "-C", tmp, "-o", str(out)]
        effort = os.environ.get("LLM_REASONING_EFFORT")
        if effort:
            cmd += ["-c", f'model_reasoning_effort="{effort}"']
        if schema:
            schema_file = Path(tmp, "schema.json")
            schema_file.write_text(json.dumps(schema), encoding="utf-8")
            cmd += ["--output-schema", str(schema_file)]
        cmd.append("-")  # read the prompt from stdin
        # The prompt goes through stdin and stdin is then closed: otherwise codex waits for more input.
        proc = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=timeout)
        if proc.returncode != 0 or not out.exists():
            raise LLMError(f"codex exit {proc.returncode}: {proc.stderr.strip()[-500:]}")
        return out.read_text(encoding="utf-8")


# ---------------------------------------------------------------- Goose + Ollama
def _ask_goose(prompt: str, model: str, schema: dict | None, timeout: int) -> str:
    if not shutil.which("goose"):
        raise LLMError("goose CLI not found: install Goose CLI or set LLM_BACKEND=openai")
    if schema:
        prompt += ("\n\nВерни только один JSON-объект с результатом задания. Заполни поля данными. "
                   "Схема результата:\n" + json.dumps(schema, ensure_ascii=False))
    provider = os.environ.get("LLM_GOOSE_PROVIDER", "ollama")
    cmd = ["goose", "run", "--provider", provider, "--model", model, "--no-profile",
           "--system", "Выполни текстовое задание по данным запроса. Ответь сразу, без инструментов и скиллов.",
           "--no-session", "--max-turns", "1", "--quiet", "--output-format", "json", "-i", "-"]
    # Пустой каталог: инструкции из проекта не нужны для одного текстового шага.
    with tempfile.TemporaryDirectory(prefix="llm_") as tmp:
        # В 1.61.1 даже --no-session пишет служебную SQLite. Удаляем её вместе с каталогом.
        env = {**os.environ, "GOOSE_PATH_ROOT": tmp, "GOOSE_DISABLE_SESSION_NAMING": "true"}
        if effort := os.environ.get("LLM_REASONING_EFFORT"):
            env["GOOSE_THINKING_EFFORT"] = "off" if effort == "none" else effort
        proc = subprocess.run(cmd, cwd=tmp, env=env, input=prompt, capture_output=True,
                              text=True, timeout=timeout)
    if proc.returncode:
        if provider == "ollama":
            detail = " ".join((proc.stderr or proc.stdout).split())[-400:]
            raise LLMError(f"goose exit {proc.returncode}: {detail}. check OLLAMA_HOST and ollama list")
        raise LLMError(f"goose exit {proc.returncode}: check Goose provider settings, credentials and token limit")
    # Goose оборачивает диалог в JSON. В парсер ответа передаём только финальный текст модели.
    reply = json.loads(proc.stdout)
    messages = reply.get("messages") or []
    if not messages or messages[-1].get("role") != "assistant":
        raise LLMError("goose returned no final assistant message")
    return "\n".join(part["text"] for part in messages[-1]["content"] if part["type"] == "text")


# ---------------------------------------------------------------- OpenAI-compatible HTTP
def _ask_openai(prompt: str, model: str, schema: dict | None, timeout: int) -> str:
    base = os.environ.get("LLM_BASE_URL", "http://localhost:11434/v1").rstrip("/")
    body: dict = {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0}
    if effort := os.environ.get("LLM_REASONING_EFFORT"):
        body["reasoning_effort"] = effort
    if schema:
        body["response_format"] = {"type": "json_schema",
                                   "json_schema": {"name": "answer", "schema": schema, "strict": True}}
    try:
        return _post(base, body, timeout) or ""
    except urllib.error.HTTPError as e:
        e.close()
        if not schema or e.code not in (400, 422):
            raise LLMError(f"HTTP {e.code} from model endpoint; check URL, access and limits") from None
    # Not every server supports json_schema: fall back to plain JSON mode plus the schema in the prompt.
    _log("json_schema rejected; retrying with json_object")
    body["response_format"] = {"type": "json_object"}
    body["messages"][0]["content"] += "\n\nОтвет — только JSON по схеме:\n" + json.dumps(schema, ensure_ascii=False)
    try:
        return _post(base, body, timeout)
    except urllib.error.HTTPError as e:
        e.close()
        raise LLMError(f"HTTP {e.code} from model endpoint; check URL, access and limits") from None


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Запрос и его заголовки адресованы только настроенному серверу.
        return None


def _post(base: str, body: dict, timeout: int) -> str:
    try:
        endpoint = urllib.parse.urlsplit(base)
        host = endpoint.hostname
        _ = endpoint.port  # Проверяем порт до добавления заголовков.
    except ValueError:
        raise LLMError("invalid LLM_BASE_URL") from None
    if (endpoint.scheme not in {"http", "https"} or not host or endpoint.username is not None
            or endpoint.query or endpoint.fragment):
        raise LLMError("LLM_BASE_URL must be an HTTP(S) endpoint without credentials, query or fragment")
    if endpoint.scheme == "http" and (os.environ.get("LLM_API_KEY") or os.environ.get("LLM_HTTP_HEADERS")):
        try:
            loopback = ip_address(host).is_loopback
        except ValueError:
            loopback = host.rstrip(".").lower() == "localhost"
        if not loopback:
            raise LLMError("use HTTPS or a loopback SSH tunnel for authenticated HTTP requests")
    req = urllib.request.Request(base + "/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    if os.environ.get("LLM_API_KEY"):
        req.add_header("Authorization", "Bearer " + os.environ["LLM_API_KEY"])
    if headers := os.environ.get("LLM_HTTP_HEADERS"):
        try:
            extra = json.loads(headers)
        except json.JSONDecodeError as e:
            raise LLMError("LLM_HTTP_HEADERS must be a JSON object of string headers") from e
        if not isinstance(extra, dict) or not all(isinstance(v, str) for v in extra.values()):
            raise LLMError("LLM_HTTP_HEADERS must be a JSON object of string headers")
        for key, value in extra.items():
            req.add_header(key, value)
    try:
        with urllib.request.build_opener(_NoRedirect).open(req, timeout=timeout) as r:
            data = json.load(r)
    except urllib.error.HTTPError:
        raise
    except OSError as e:
        raise LLMError(f"cannot reach {base}: {e}") from e
    except (ValueError, http.client.HTTPException):
        raise LLMError("invalid HTTP exchange with model endpoint; check headers and JSON response") from None
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise LLMError("model endpoint returned no chat completion") from None
    if content is not None and not isinstance(content, str):
        raise LLMError("model endpoint returned non-text message content")
    return content or ""


# ---------------------------------------------------------------- helpers
def _check_shape(value, schema: dict, path: str = "$") -> None:
    """Поля и типы из схем этих примеров. Содержательные проверки остаются в самих демо."""
    types = {"object": dict, "array": list, "string": str, "integer": int}
    kind = schema.get("type")
    if kind in types and type(value) is not types[kind]:
        raise LLMError(f"{path}: expected {kind}")
    if kind == "object":
        props = schema.get("properties", {})
        missing = set(schema.get("required", [])) - value.keys()
        extra = value.keys() - props.keys() if schema.get("additionalProperties") is False else set()
        if missing or extra:
            raise LLMError(f"{path}: missing keys {sorted(missing)}, extra keys {sorted(extra)}")
        for key in props.keys() & value.keys():
            _check_shape(value[key], props[key], f"{path}.{key}")
    if kind == "array":
        for i, item in enumerate(value):
            _check_shape(item, schema.get("items", {}), f"{path}[{i}]")


def _parse_json(text: str | None) -> dict:
    if not text:
        raise LLMError("empty answer")
    text = re.sub(r"^\s*<think>.*?</think>", "", text, flags=re.S).strip()  # local reasoning models (Qwen etc.)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # JSON inside a ```json fence or surrounded by prose: take the first {...} that parses as a whole object
    decoder = json.JSONDecoder()
    for i, ch in enumerate(text):
        if ch == "{":
            try:
                obj, _ = decoder.raw_decode(text[i:])
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict):
                return obj
    raise LLMError(f"no JSON object in answer: {text[:200]!r}")


def _log(msg: str) -> None:
    if os.environ.get("LLM_QUIET") != "1":
        print(f"  [llm] {msg}", file=sys.stderr)


if __name__ == "__main__":  # quick check: python3 common/llm.py "Привет!"
    print(ask(" ".join(sys.argv[1:]) or "Скажи одно слово: работает?", model="fast"))
