"""Install the interop contract into any project (idempotent).
Usage: python install.py --project <path> [--profile <name>]
Copies the canonical kit structure into a project: writes skill_state/ directories,
CONTRACT_POINTER.txt with SHA256 of the canonical CONTRACT.md, and an
optional per-project profile addendum. Existing state is never overwritten;
only a malformed CONTRACT_POINTER.txt is repaired.
"""
import argparse, os, shutil, sys
from datetime import datetime, timezone

CANON = os.path.dirname(os.path.abspath(__file__))


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def contract_version(text):
    """Extract the semver from the canonical CONTRACT.md header lines."""
    for line in text.splitlines()[:8]:
        if " v" in line:
            v = line.split(" v", 1)[1].strip()
            parts = v.split(".")
            if len(parts) == 3 and all(x.isdigit() for x in parts):
                return v
    return "UNKNOWN"


def sha256(p):
    import hashlib
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--profile", help="optional per-project profile name, e.g. muxeator")
    a = ap.parse_args()
    project = os.path.abspath(a.project)
    if not os.path.isdir(project):
        print("ERROR: project dir not found:", project)
        return 1
    root = os.path.join(project, "skill_state")
    for sub in ["events", "audits", "artifacts", "profiles", "locks"]:
        os.makedirs(os.path.join(root, sub), exist_ok=True)
    canon = os.path.join(CANON, "CONTRACT.md")
    canon_text = open(canon, encoding="utf-8").read()
    h = sha256(canon)
    ptr = os.path.join(root, "CONTRACT_POINTER.txt")
    cur = None
    if os.path.exists(ptr):
        try:
            cur = open(ptr, encoding="utf-8").read().split("\n")[1]
        except (IndexError, UnicodeDecodeError):
            cur = None  # malformed pointer -> repaired below
    if cur == h:
        print("already installed (hash matches):", h)
    else:
        with open(ptr, "w", encoding="utf-8") as f:
            f.write("CANONICAL CONTRACT v" + contract_version(canon_text) + "\n" + h + "\ncanonical path: " + canon + "\ninstalled: " + utc() + "\ntarget: " + project + "\n")
        print("installed pointer, hash:", h)
    # Bootstrap shared state (CONTRACT §1): create interop_state.json if missing
    state_path = os.path.join(root, "interop_state.json")
    if not os.path.exists(state_path):
        try:
            import contract
            contract.save_state(project, contract.load_state(project))
            print("bootstrap interop_state.json (canonical default)")
        except Exception as e:
            print("WARNING: state bootstrap failed:", e)
    if a.profile:
        prof = os.path.join(root, "profiles", a.profile + ".md")
        if not os.path.exists(prof):
            with open(prof, "w", encoding="utf-8") as f:
                f.write(f"# Project profile: {a.profile}\n\nPer-project addenda to the canonical contract.\n")
            print("created profile stub:", prof)
    print("done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
