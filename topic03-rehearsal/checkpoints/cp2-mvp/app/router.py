"""Deterministic, intentionally bounded stand-in for model/retrieval in the rehearsal."""
import json
import os
import re
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

KB = json.loads((Path(__file__).resolve().parent.parent / "data/knowledge.json").read_text())
SPECIAL = {
    "en": ("immediate danger", "legal appeal", "social assistance"),
    "fr": ("danger immédiat", "appel juridique", "aide sociale"),
    "es": ("peligro inmediato", "apelación legal", "asistencia social"),
    "zh": ("紧急危险", "法律申诉", "社会救助"),
    "ar": ("خطر فوري", "استئناف قانوني", "مساعدة اجتماعية"),
}
ALT = {
    "en":"Ask the fictional service desk to review this report manually.",
    "fr":"Demandez au service fictif de vérifier ce signalement.",
    "es":"Solicite al servicio ficticio que revise este informe.",
    "zh":"请虚构服务台人工核查此报告。",
    "ar":"اطلب من مكتب الخدمة التخيلي مراجعة هذا البلاغ.",
}

def normalize(value):
    return " ".join(value.casefold().split())

def redact(value):
    value = re.sub(r"(?i)\b[\w.+-]+@[\w.-]+\.\w+\b", "[redacted email]", value)
    return re.sub(r"(?<!\w)\+?\d(?:[ ().-]*\d){6,14}(?!\w)", "[redacted number]", value)

def route(message, mode=None):
    asset = re.search(r"\bDEMO-[A-Z]{2}-\d{3}\b", message)
    asset = asset.group() if asset else ""
    phrase = normalize(re.sub(r"\bDEMO-[A-Z]{2}-\d{3}\b", "", message).strip(" .;:"))
    hold = dict(language="unknown", topic="unsupported", department="Human specialist",
                urgency="manual review", asset=asset, source="", reply="", reply_en="",
                message_en="Translation unavailable; obtain a human translation.", alternate="")
    for lang, terms in SPECIAL.items():
        if any(term in phrase for term in terms):
            return hold | {"language": lang, "topic": "specialist", "urgency": "specialist review"}
    mode = mode or os.environ.get("ROUTER_MODE", "fixture")
    if mode == "nai":
        from app.model import classify
        try:
            result = classify(redact(message), tuple(KB))
            topic, lang, urgency = (result[k] for k in ("topic", "language", "urgency"))
            if topic not in KB or lang not in ALT or urgency != "routine":
                return hold | {"language": lang if lang in ALT else "unknown",
                               "topic": "specialist" if topic == "specialist" else "unsupported"}
            item = KB[topic]
            return dict(language=lang, topic=topic, department=item["department"], urgency=urgency, asset=asset,
                        source=item["code"], reply=item["reply"][lang], reply_en=item["reply"]["en"],
                        alternate=ALT[lang], message_en=redact(result["message_en"]))
        except (OSError, ValueError, IndexError, KeyError, TypeError):
            return hold | {"message_en": "Service unavailable; obtain a human translation."}
    if mode != "fixture":
        raise ValueError("Unknown routing mode")
    for topic, item in KB.items():
        for lang, term in item["terms"].items():
            if phrase == normalize(term):
                return dict(language=lang, topic=topic, department=item["department"], urgency="routine",
                            asset=asset, source=item["code"], reply=item["reply"][lang],
                            reply_en=item["reply"]["en"], message_en=item["terms"]["en"], alternate=ALT[lang])
    return hold

@contextmanager
def open_db():
    with closing(sqlite3.connect(os.getenv("DB_PATH", "one-city.db"))) as db:
        db.row_factory = sqlite3.Row
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS cases(id INTEGER PRIMARY KEY, message TEXT, route TEXT, status TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, case_id INTEGER, action TEXT, changed BOOLEAN, at TEXT DEFAULT CURRENT_TIMESTAMP)")
            yield db

def add_case(db, message):
    message = redact(message.strip())
    if not message or len(message) > 500:
        raise ValueError("Message length")
    r = route(message)
    status = "pending" if r["source"] else "held"
    i = db.execute("INSERT INTO cases(message,route,status) VALUES(?,?,?)",
                   (message, json.dumps(r, ensure_ascii=False), status)).lastrowid
    db.execute("INSERT INTO audit(case_id,action,changed) VALUES(?,?,?)",(i,"routed" if r["source"] else "held",0))
    return i

def decide(db, i, action, replacement=""):
    row = db.execute("SELECT * FROM cases WHERE id=?",(i,)).fetchone()
    if not row or row["status"] != "pending" or action not in {"approve", "edit", "reject"}:
        raise ValueError("No pending decision")
    r = json.loads(row["route"])
    changed = False
    status = {"approve":"approved internally","reject":"rejected","edit":"pending"}[action]
    if action == "edit":
        if replacement not in {r["reply"],r["alternate"]}:
            raise ValueError("Replacement outside curated source")
        changed = replacement != r["reply"]
        if changed:
            r["reply"] = replacement
            r["reply_en"] = ALT["en"]
    updated = db.execute("UPDATE cases SET route=?,status=? WHERE id=? AND status='pending' AND route=?",
                         (json.dumps(r,ensure_ascii=False),status,i,row["route"])).rowcount
    if updated != 1:
        raise ValueError("Decision became stale")
    db.execute("INSERT INTO audit(case_id,action,changed) VALUES(?,?,?)",(i,action,changed))
