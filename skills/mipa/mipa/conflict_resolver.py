"""M-M3 — Conflict Resolver (mipa).

Detecta solapamientos entre skills (ej. QA pide UI, UI pide QA), decide
ownership y bloquea en core.active_locks (timeout 24h).

API:
  detect(requests) -> conflictos [{intent, skills}]
  resolve(requests) -> {ownership, locks, conflicts}
  acquire_lock(resource, owner) / release_lock(resource)

Requests: [{"skill": "ui-ux-pro-max", "intent": "brief X"}, ...]
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone

LOCK_TIMEOUT_H = 24
# skill_state del workspace (padre de la carpeta de la skill)
LOCK_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                         "skill_state", "locks")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def detect(requests) -> list:
    by_intent: dict = {}
    for r in requests:
        by_intent.setdefault(r["intent"].strip().lower(), []).append(r["skill"])
    return [{"intent": intent, "skills": skills} for intent, skills in by_intent.items() if len(skills) > 1]


def resolve(requests) -> dict:
    ownership = {}
    for r in requests:  # primera peticion gana (estable)
        key = r["intent"].strip().lower()
        ownership.setdefault(key, r["skill"])
    locks = []
    for intent, skill in ownership.items():
        if acquire_lock("mipa-" + intent, owner=skill):
            locks.append(intent)
    return {"ownership": ownership, "locks": locks, "conflicts": detect(requests)}


def acquire_lock(resource: str, owner: str = "mipa") -> bool:
    lock = os.path.join(LOCK_DIR, resource + ".lock")
    os.makedirs(LOCK_DIR, exist_ok=True)
    if os.path.exists(lock):
        try:
            info = json.load(open(lock, "r", encoding="utf-8"))
            if info.get("until") and info["until"] > _now().isoformat(timespec="seconds"):
                return False
        except (OSError, json.JSONDecodeError):
            pass
    until = (_now() + timedelta(hours=LOCK_TIMEOUT_H)).isoformat(timespec="seconds")
    with open(lock, "w", encoding="utf-8") as f:
        json.dump({"owner": owner, "until": until}, f)
    return True


def release_lock(resource: str) -> bool:
    lock = os.path.join(LOCK_DIR, resource + ".lock")
    if os.path.exists(lock):
        os.remove(lock)
        return True
    return False
