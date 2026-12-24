"""Single implementation of the shared interop contract (versión viva: título de CONTRACT.md).
CLI: contract.py <cmd> --project <path> [args]
  state        print interop_state.json summary
  event        append event (JSON on stdin or --json)
  hash         SHA256 of file
  gate         SOC-1 check on event JSON
  migrate-v1-v2  convert frozen v1/v2.1 state to v2.2 (zonas + ui)
"""
import json, os, re, sys, uuid, hashlib, time, shutil
from datetime import datetime, timezone

_CANON_SKILLS_DIR = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills"))
_FALLBACK_SKILLS = ["buscatron-research", "mipa", "security-audit",
                    "software-qa-guard", "ui-ux-pro-max"]


def _discover_skills():
    """El directorio de skills del canon es la fuente única de SKILLS (v0.6.4,
    Tier 1 triaje 2026-12-22): la lista manual había divergido (faltaba
    security-audit desde canon-v0.5.0). §20: tmp-* y dot-dirs no participan.
    Fallback: última lista conocida si el canon es ilocalizable."""
    try:
        found = sorted(d for d in os.listdir(_CANON_SKILLS_DIR)
                       if not d.startswith((".", "tmp-"))
                       and os.path.isfile(os.path.join(_CANON_SKILLS_DIR, d, "SKILL.md")))
        return found or list(_FALLBACK_SKILLS)
    except OSError:
        return list(_FALLBACK_SKILLS)


SKILLS = _discover_skills()


def contract_version(path=None):
    """Versión canónica del contrato — fuente única: título de CONTRACT.md.

    Anti-deriva (idea cont. 14, 2026-12-22): antes estaba hardcodeada ("2.2.0")
    y divergía del canon (v2.7.x). Fallback "unknown" si CONTRACT.md es
    ilocalizable — nunca inventar una versión."""
    p = path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "CONTRACT.md")
    try:
        with open(p, encoding="utf-8") as f:
            m = re.search(r"v(\d+\.\d+\.\d+)", f.read(400))
        if m:
            return m.group(1)
    except OSError:
        pass
    return "unknown"


CONTRACT_VERSION = contract_version()  # stamps de estado (antes hardcode "2.2.0" — era deriva)


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def atomic_write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()


def ss_root(project):
    root = os.path.join(project, "skill_state")
    os.makedirs(root, exist_ok=True)
    for sub in ["events", "audits", "artifacts", "profiles", "locks"]:
        os.makedirs(os.path.join(root, sub), exist_ok=True)
    return root


def load_state(project):
    path = os.path.join(ss_root(project), "interop_state.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return {"schema": "universal-state/2.2", "zones": {**{s: {} for s in SKILLS + ["project"]}, "ui": {}}, "interop": {}}


def save_state(project, state):
    atomic_write(os.path.join(ss_root(project), "interop_state.json"), json.dumps(state, indent=2, ensure_ascii=False) + "\n")


def next_event_id(project):
    root = ss_root(project)
    ids = set()
    for fn in os.listdir(os.path.join(root, "events")):
        for line in open(os.path.join(root, "events", fn), encoding="utf-8"):
            try:
                ids.add(json.loads(line).get("id", ""))
            except Exception:
                pass
    day = utc()[:10].replace("-", "")
    i = 0
    while True:
        i += 1
        eid = f"e-{day}-{i:03d}"
        if eid not in ids:
            return eid


def append_event(project, ev):
    root = ss_root(project)
    ev.setdefault("id", next_event_id(project))
    ev.setdefault("ts", utc())
    ev.setdefault("status", "ok")
    log = os.path.join(root, "events", "events.jsonl")
    prev = open(log, encoding="utf-8").read() if os.path.exists(log) else ""
    atomic_write(log, prev + json.dumps(ev, ensure_ascii=False) + "\n")
    state = load_state(project)
    state["interop"].update({"version": CONTRACT_VERSION, "last_event_id": ev["id"], "last_sync": ev["ts"], "open_findings": state["interop"].get("open_findings", 0)})
    save_state(project, state)
    return ev


def cache_lookup(project, intent):
    """Return most recent event matching intent with cache_hit=False usable artifact."""
    root = ss_root(project)
    best = None
    log = os.path.join(root, "events", "events.jsonl")
    if os.path.exists(log):
        for line in open(log, encoding="utf-8"):
            try:
                e = json.loads(line)
                if intent and intent.lower() in str(e.get("intent", "")).lower():
                    best = e
            except Exception:
                pass
    return best


def hash_artifact(project, path, ext):
    h = sha256_file(path)
    dst = os.path.join(ss_root(project), "artifacts", h[:16] + "." + ext)
    if not os.path.exists(dst):
        shutil.copy2(path, dst)
    return h


def soc1_gate(ev):
    checks = {"artifact+hash": bool(ev.get("artifact_ref")) or any(a.get("sha256") for a in ev.get("artifacts", {}).values()), "verification": any(e.get("type") == "script" for e in ev.get("evidence", [])), "findings_closed": all(f.get("status") == "closed" for f in ev.get("findings", []))}
    return {"pass": all(checks.values()), "detail": checks}


def acquire_lock(project, resource):
    lock = os.path.join(ss_root(project), "locks", resource + ".lock")
    if os.path.exists(lock):
        try:
            info = json.load(open(lock, encoding="utf-8"))
            if info.get("until") and info["until"] > utc():
                return False
        except Exception:
            pass
    atomic_write(lock, json.dumps({"owner": "agent", "until": "2026-12-09T00:00:00+00:00"}))
    return True


def release_lock(project, resource):
    lock = os.path.join(ss_root(project), "locks", resource + ".lock")
    if os.path.exists(lock):
        os.remove(lock)


def migrate_v1_v2(project):
    root = ss_root(project)
    old = os.path.join(root, "interop_state.json")
    if os.path.exists(old):
        with open(old, encoding="utf-8") as f:
            data = json.load(f)
        if data.get("schema") == "universal-state/2.0" or "zones" in data:
            if not data.get("zones"):
                data["zones"] = {**{s: {} for s in SKILLS}, "ui": {}}
            if data.get("schema") in ("universal-state/2.0", "universal-state/2.1"):
                data["schema"] = "universal-state/2.2"
                data["zones"].setdefault("ui", {})
            data["interop"] = data.get("interop", {"version": CONTRACT_VERSION, "last_sync": utc()})
            save_state(project, data)
            print("migrated -> v2.2 (zones:", len(data["zones"]), ")")
            return
    legacy = os.path.join(root, "..")
    found = False
    for d in [os.path.join(project, "docs", "interop"), root]:
        for fn in os.listdir(d) if os.path.isdir(d) else []:
            if fn == "shared_contract.md" or fn.startswith("shared_contract"):
                found = True
    print("legacy profile found" if found else "no v1 state found")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    cmd = sys.argv[1]
    project = "."
    args = sys.argv[2:]
    if "--project" in args:
        project = args[args.index("--project") + 1]
    if cmd == "state":
        print(json.dumps(load_state(project), indent=2, ensure_ascii=False))
    elif cmd == "event":
        raw = args[-1] if args and args[-1].startswith("{") else None
        ev = json.loads(raw) if raw else json.load(sys.stdin)
        print(json.dumps(append_event(project, ev), ensure_ascii=False))
    elif cmd == "hash":
        print(sha256_file(args[-1]) if args else sha256_file(os.path.join(project, "skill_state", "interop_state.json")))
    elif cmd == "gate":
        print(json.dumps(soc1_gate(json.loads(args[-1])), ensure_ascii=False))
    elif cmd == "migrate-v1-v2":
        migrate_v1_v2(project)
    elif cmd == "cache":
        print(json.dumps(cache_lookup(project, args[-1] if args else ""), ensure_ascii=False, indent=2))
    else:
        print("unknown cmd", cmd)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
