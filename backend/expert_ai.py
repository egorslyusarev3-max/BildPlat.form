import os, io, re, json, base64, urllib.request, urllib.error
import fitz, openpyxl
from PIL import Image

KEY = "sk-T5fs3L6JuqgITVov63dQeNpTJi5fIweW"
API_URL = "https://" + "api.proxyapi.ru" + "/v1/chat/completions"
PROGRESS_STATE = {"pct": 0, "label": "Ожидание"}

def call_cloud_llm(messages: list, max_tok: int = 8000):
    err = ""
    # 1. Приоритет локального GPU-сервера (RTX 5090 Ollama/vLLM), если запущен на ПК
    routes = [
        ("http://127.0.0", "ollama", "qwen2.5vl:32b"),
        (API_URL, KEY, "google/gemini-2.5-flash"),
        (API_URL, KEY, "google/gemini-2.5-pro"),
    ]
    for url, tok, mdl in routes:
        try:
            t_out = 180 if "127.0.0.1" in url else 95
            req = urllib.request.Request(
                url,
                data=json.dumps({"model": mdl, "messages": messages, "max_tokens": max_tok, "temperature": 0.12}).encode("utf-8"),
                headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"}
            )
            res = json.loads(urllib.request.urlopen(req, timeout=t_out).read().decode("utf-8", errors="replace"))
            return True, res["choices"][0]["message"]["content"].strip(), mdl
        except Exception as e:
            if "127.0.0.1" not in url:
                err = str(e)[:140]
    return False, f"Ошибка шлюза ({err})", ""


