"""Verify an installed interop contract for a project.
Usage: python verify.py --project <path>
Checks: pointer exists + SHA256 matches canonical CONTRACT.md,
events/*.jsonl and audits/*.jsonl are valid JSONL, no stale lockfiles (>1h).
"""
import argparse, json, os, sys, time
from datetime import datetime, timezone


def utc():
    return datetime.now(timezone.utc)


def sha256(p):
    import hashlib
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project")
    ap.add_argument("project_pos", nargs="?", help="directorio del proyecto (posicional)")
    a = ap.parse_args()
    if not (a.project or a.project_pos):
        print("usage: verify.py --project <ruta> o verify.py <ruta>")
        sys.exit(2)
    project = os.path.abspath(a.project or a.project_pos)
    root = os.path.join(project, "skill_state")
    canon = os.path.join(os.path.dirname(os.path.abspath(__file__)), "CONTRACT.md")
    problems = []
    ptr = os.path.join(root, "CONTRACT_POINTER.txt")
    if not os.path.exists(ptr):
        problems.append("missing CONTRACT_POINTER.txt (run install.py)")
    elif sha256(canon) != open(ptr, encoding="utf-8").read().split("\n")[1]:
        problems.append("pointer hash != canonical CONTRACT.md hash")
    for d in ["events", "audits"]:
        base = os.path.join(root, d)
        if not os.path.isdir(base):
            continue
        for fn in sorted(os.listdir(base)):
            path = os.path.join(base, fn)
            if not fn.endswith(".jsonl"):
                continue
            with open(path, encoding="utf-8") as f:
                for i, line in enumerate(f, 1):
                    try:
                        json.loads(line)
                    except Exception:
                        problems.append(f"bad JSONL in {path} line {i}")
                        break
    # skill pointers (CONTRACT v2.4 §15, P1): si existen, deben ser JSON valido
    sp_dir = os.path.join(root, "skill_pointers")
    if os.path.isdir(sp_dir):
        for fn in sorted(os.listdir(sp_dir)):
            if not fn.endswith(".json"):
                continue
            try:
                d = json.load(open(os.path.join(sp_dir, fn), encoding="utf-8"))
                if not d.get("skill") or not d.get("canon", {}).get("sha256"):
                    problems.append("invalid skill pointer: " + fn)
            except Exception:
                problems.append("bad skill pointer JSON: " + fn)

    locks = os.path.join(root, "locks")
    if os.path.isdir(locks):
        for fn in os.listdir(locks):
            p = os.path.join(locks, fn)
            if time.time() - os.path.getmtime(p) > 3600:
                problems.append("stale lockfile: " + fn)
    if problems:
        print("VERIFY FAILED:")
        for x in problems:
            print(" -", x)
        return 1
    print("verify OK:", project)
    return 0


if __name__ == "__main__":
    sys.exit(main())
