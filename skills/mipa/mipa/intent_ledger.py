"""M-M1 — Intent Ledger (mipa).

Persiste cada design_intent con id y version en mipa/state/intents.json.
Re-derivar desde estado, no desde memoria del chat -> ahorra iteraciones.

API:
  register_intent(objective, guardrails=None, success_criteria=None, **fields)
  get(intent_id) / search(q) / all() / stats() / validate_intent(intent)
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone

SCHEMA = "mipa-intents/1.0"
BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "state", "intents.json")
_REQUIRED = ("objective", "guardrails", "success_criteria")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _load() -> dict:
    if os.path.exists(BASE):
        try:
            with open(BASE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (OSError, json.JSONDecodeError):
            pass
    return {"schema": SCHEMA, "updated_at": None, "intents": {}}


def _save(data: dict) -> None:
    data["updated_at"] = _now()
    os.makedirs(os.path.dirname(BASE), exist_ok=True)
    tmp = BASE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, BASE)


def _content_hash(objive: str, guardrails, criteria) -> str:
    payload = json.dumps([objive.strip().lower(), sorted(guardrails or []), sorted(criteria or [])], ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def _next_id(data: dict) -> str:
    nums = [int(k[4:]) for k in data["intents"] if k.startswith("INT-")]
    return f"INT-{(max(nums) + 1 if nums else 1):04d}"


def register_intent(objective: str, guardrails=None, success_criteria=None, **fields) -> dict:
    data = _load()
    h = _content_hash(objective, guardrails, success_criteria)
    for entry in data["intents"].values():
        if entry.get("content_hash") == h:
            entry["version"] += 1
            entry["updated_at"] = _now()
            entry.update(fields)
            _save(data)
            return entry
    intent = {
        "id": _next_id(data),
        "version": 1,
        "content_hash": h,
        "objective": objective.strip(),
        "guardrails": list(guardrails or []),
        "success_criteria": list(success_criteria or []),
        "sources": list(fields.get("sources") or []),
        "findings_refs": list(fields.get("findings_refs") or []),
        "context": fields.get("context"),
        "created_at": _now(),
        "updated_at": _now(),
    }
    data["intents"][intent["id"]] = intent
    _save(data)
    return intent


def get(intent_id: str):
    return _load()["intents"].get(intent_id)


def search(q: str):
    q = q.lower()
    return [e for e in _load()["intents"].values()
            if q in e["objective"].lower() or q in str(e.get("context") or "").lower()]


def all_intents() -> dict:
    return _load()["intents"]


def stats() -> dict:
    data = _load()["intents"]
    return {"count": len(data), "with_sources": sum(1 for e in data.values() if e["sources"]),
            "with_criteria": sum(1 for e in data.values() if e["success_criteria"])}


def validate_intent(intent: dict) -> dict:
    missing = [f for f in _REQUIRED if not intent.get(f)]
    return {"ok": not missing, "missing": missing, "id": intent.get("id")}
