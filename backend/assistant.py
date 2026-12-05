# -*- coding: utf-8 -*-
"""assistant.py — ИИ-помощник платформы BildPlat.form.
Локальный режим (без ключей) + облачный режим при наличии API-ключа."""
import os, re, json, datetime
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api", tags=["assistant"])

_state = {"section": "?", "passport": {}, "works": [], "registry": [], "updated": ""}

def set_project_context(section="?", passport=None, works=None, registry=None):
    _state["section"] = section
    _state["passport"] = passport or {}
    _state["works"] = works or []
    _state["registry"] = registry or []
    _state["updated"] = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")

NORMS = {
    "КЖ": "СП 70.13330.2012 (несущие и ограждающие конструкции), СП 63.13330.2018 (бетон и ж/б конструкции), СП 14.13330.2018 (сейсмика)",
    "ОВ": "СП 73.13330.2016 (внутренние санитарно-технические системы), СП 60.13330.2020 (отопление, вентиляция и кондиционирование)",
    "ВК": "СП 73.13330.2016 (внутренние сети), СП 30.13330.2020 (внутренний водопровод и канализация)",
    "ЭО": "СП 76.13330.2016 (электроустановки), ПУЭ изд. 7",
    "АС": "СП 45.13330.2017 (земляные сооружения, основания и фундаменты), СП 71.13330.2017 (изоляционные и отделочные покрытия)",
}

class Msg(BaseModel):
    message: str

# ---------------- локальный «мозг» ----------------
def _local_reply(text: str) -> str:
    t = " ".join(text.lower().split())
    p = _state["passport"]
    sec = _state["section"]

    if re.search(r"(что ты умеешь|помощь|функции|возможности|привет|здравству)", t):
        return ("Я — помощник платформы по АОСР. Умею:\n"
                "1) анализировать загруженные файлы (Excel, PDF, Word) — раздел, паспорт проекта, объёмы;\n"
                "2) вести реестр актов скрытых работ;\n"
                "3) подсказывать нормативы по разделам;\n"
                "4) отвечать по контексту проекта (загрузите файлы через тестовую вкладку).\n"
                "Спросите: «какой норматив для гидроизоляции?», «сколько актов в реестре?», «что в п. 4?»")

    if "норматив" in t or re.search(r"(сп \d|санпин|гост)", t):
        for key in NORMS:
            if key.lower() in t:
                return f"Нормативы по разделу {key}: {NORMS[key]}."
        if re.search(r"гидроизоля", t): return "Гидроизоляция: СП 71.13330.2017."
        if re.search(r"испытан|воздуховод", t): return "Испытание воздуховодов: СП 73.13330.2016, разд. 6."
        return ("Назовите раздел — " + ", ".join(NORMS) + " — или уточните вид работ. "
                f"По текущему проекту ({sec}) применяется: {NORMS.get(sec, 'определите раздел')}.")
    if re.search(r"гидроизоля", t): return "Гидроизоляция: СП 71.13330.2017."
    if re.search(r"испытан|воздуховод", t): return "Испытание воздуховодов: СП 73.13330.2016, разд. 6."

    if re.search(r"(реестр|сколько актов)", t):
        n = len(_state["registry"])
        if n:
            lines = "\n".join(f"{i+1}. {a.get('name','')[:70]}" for i, a in enumerate(_state["registry"][:10]))
            return f"В реестре {n} актов (обновлено {_state['updated'] or '-'}):\n{lines}"
        return ("Реестр пока пуст — загрузите альбом РД через тестовую вкладку, "
                "и я соберу его из найденных работ.")

    if re.search(r"(объ[её]м|сколько (м|бет|грун))", t):
        if _state["works"]:
            frag = "\n".join(f"- {w.get('name','')[:80]}: {', '.join(w.get('volumes', []))}"
                              for w in _state["works"][:8])
            return f"Найденные работы и объёмы:\n{frag}"
        return "Объёмы появятся после анализа файлов — загрузите РД во вкладке теста."

    if re.search(r"(сертификат|паспорт(?!а))", t):
        return ("В п. 4 актов сертификаты и паспорта материалов не перечисляются — "
                "они выносятся в отдельный реестр сертификатов качества со ссылками из п. 3 каждого акта.")

    if re.search(r"(паспорт проекта|шифр|проект|объект)", t):
        if p:
            return ("Паспорт проекта: " + "; ".join(f"{k}: {v}" for k, v in p.items() if v))
        return "Паспорт не определён — загрузите титульный лист РД."

    if sec != "?" and sec.lower() in t:
        return f"Текущий раздел — {sec}. Нормативная база: {NORMS.get(sec, '—')}."

    return ("Не понял вопрос. Могу ответить про: реестр актов, объёмы работ, нормативы (СП), "
            "паспорт проекта, состав акта АОСР. Или переформулируйте — при подключённом облачном режиме "
            "я отвечу свободной фразой.")

# ---------------- облачный режим (опционально) ----------------
def _cloud(text: str):
    key = os.environ.get("YANDEXGPT_API_KEY") or os.environ.get("OPENAI_API_KEY")
    if not key:
        return None
    is_yandex = "YANDEXGPT_API_KEY" in os.environ
    if is_yandex:
        url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
        folder = os.environ.get("YANDEXGPT_FOLDER_ID", "")
        if not folder:
            return None
        body = {"modelUri": f"gpt://{folder}/yandexgpt-lite",
                "completionOptions": {"temperature": 0.3, "maxTokens": 1000},
                "messages": [{"role": "system", "content": "Ты — ИИ-помощник по составлению АОСР в приложении."
                                 f" Контекст проекта: раздел {_state['section']}, паспорт {_state['passport']}."},
                             {"role": "user", "content": text}]}
        headers = {"Authorization": f"Api-Key {key}", "Content-Type": "application/json"}
    else:
        url = "https://api.openai.com/v1/chat/completions"
        body = {"model": "gpt-4o-mini", "max_tokens": 1000,
                "messages": [{"role": "system", "content": "Ты — ИИ-помощник по составлению АОСР в приложении."
                                  f" Контекст проекта: раздел {_state['section']}, паспорт {_state['passport']}."},
                             {"role": "user", "content": text}]}
        headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    try:
        import urllib.request
        req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read())
        if is_yandex:
            return data["result"]["alternatives"][0]["message"]["text"]
        return data["choices"][0]["message"]["content"]
    except Exception:
        return None

@router.post("/assistant")
async def assistant_endpoint(msg: Msg):
    reply_cloud = _cloud(msg.message)
    if reply_cloud:
        return {"reply": reply_cloud, "mode": "cloud"}
    return {"reply": _local_reply(msg.message), "mode": "local"}

@router.get("/assistant/status")
async def assistant_status():
    return {"mode": "cloud" if (os.environ.get("YANDEXGPT_API_KEY") or os.environ.get("OPENAI_API_KEY")) else "local",
            "section": _state["section"], "passport": _state["passport"],
            "works_count": len(_state["works"]), "registry_count": len(_state["registry"])}
