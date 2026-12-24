#!/usr/bin/env python3
"""rails.py - Project Rails Base CLI.

Deploy and verify project root "rails" files for agent-driven projects.
Generic templates in templates/, adaptation via .rails/config.json.
Principles: additive (never overwrite without --force), idempotent, verifiable.

Usage:
    python rails.py deploy --project <path> [--config <path>] [--force]
    python rails.py verify --project <path>
    python rails.py map    --project <path>
"""
import argparse, hashlib, json, os, sys, datetime
from pathlib import Path

RAILS_VERSION = "1.2.0"
SCHEMA = "project-rails/1.0"

RAILS_FILES = [
    "PROJECT_CONTEXT_ANCHOR.md",
    "CONTEXT_INDEX.md",
    "ARCHITECTURE.md",
    "CONTRIBUTING.md",
    "DEPENDENCIES.md",
    "PROJECT_STRUCTURE.md",
    "ATTRIBUTION.md",
    "PROJECT_MAP.md",
    "README.md",
    "STATUS_REPORT.md",
    "LICENSE",
    "CHANGELOG.md",
    ".editorconfig",
    ".gitignore",
]

def now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while True:
            blk = f.read(65536)
            if not blk:
                break
            h.update(blk)
    return h.hexdigest()

def load_config(project):
    cfg_path = project / ".rails" / "config.json"
    if cfg_path.exists():
        try:
            return json.load(open(cfg_path, encoding="utf-8"))
        except Exception:
            pass
    return {
        "project": project.name,
        "stack": "",
        "entry_point": "",
        "author": "",
        "license": "",
        "languages": ["es"],
        "generated_at": now(),
    }

def write_config(project, cfg):
    d = project / ".rails"
    d.mkdir(exist_ok=True)
    tmp = d / "config.json.tmp"
    json.dump(cfg, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    os.replace(tmp, d / "config.json")

def fill(text, cfg):
    subs = {
        "{{NOMBRE_PROYECTO}}": cfg.get("project", ""),
        "{{STACK}}": cfg.get("stack", "Python"),
        "{{ENTRY_POINT}}": cfg.get("entry_point", ""),
        "{{AUTOR}}": cfg.get("author", ""),
        "{{LICENCIA}}": cfg.get("license", ""),
        "{{IDIOMAS}}": ", ".join(cfg.get("languages", ["es"])),
        "{{FECHA}}": now()[:10],
        "{{RAILS_VERSION}}": RAILS_VERSION,
    }
    for k, v in subs.items():
        text = text.replace(k, v)
    return text

def update_manifest(project, files):
    d = project / ".rails"
    d.mkdir(exist_ok=True)
    mpath = d / "manifest.json"
    manifest = {"schema": SCHEMA, "rails_version": RAILS_VERSION, "files": {}}
    if mpath.exists():
        try:
            manifest = json.load(open(mpath, encoding="utf-8"))
        except Exception:
            pass
    manifest["rails_version"] = RAILS_VERSION
    existing = manifest.get("files", {}) or {}
    manifest["files"] = {**existing, **files}  # merge, no sobrescribir
    tmp = mpath.with_suffix(".tmp")
    json.dump(manifest, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    os.replace(tmp, mpath)

def deploy(project, cfg, force=False):
    tmpl_dir = Path(__file__).parent / "templates"
    made, skipped, forced = [], [], []
    for name in RAILS_FILES:
        src = tmpl_dir / (name + ".tmpl")
        if not src.exists():
            skipped.append(name + " (template missing)"); continue
        dst = project / name
        if dst.exists():
            if force:
                dst.write_text(fill(src.read_text(encoding="utf-8"), cfg), encoding="utf-8")
                forced.append(name)
            else:
                skipped.append(name)
            continue
        dst.write_text(fill(src.read_text(encoding="utf-8"), cfg), encoding="utf-8")
        made.append(name)
    anchor_synced = sync_anchor(project)  # derivadas .sha256/.json idempotentes
    update_manifest(project, {f: "rails" for f in made + forced})
    return made, skipped, forced

def sync_anchor(project):
    """Regenera las proyecciones derivadas del ancla (.sha256/.json).

    Son derivadas: nunca se editan a mano. Solo se escriben si faltan o si
    el hash del .md difiere; preserva last_update cuando nada cambio.
    """
    anchor_md = project / "PROJECT_CONTEXT_ANCHOR.md"
    if not anchor_md.exists():
        return False, False
    cfg = load_config(project)
    real = sha256_file(anchor_md)
    md5 = hashlib.md5(anchor_md.read_bytes()).hexdigest()
    sha_path = project / "PROJECT_CONTEXT_ANCHOR.sha256"
    json_path = project / "PROJECT_CONTEXT_ANCHOR.json"
    wrote_sha = wrote_json = False
    stale_sha = not sha_path.exists()
    if not stale_sha:
        try:
            stale_sha = sha_path.read_text(encoding="utf-8").strip().splitlines()[0].strip().lower() != real.lower()
        except Exception:
            stale_sha = True
    if stale_sha:
        tmp = project / "PROJECT_CONTEXT_ANCHOR.sha256.tmp"
        tmp.write_text(real + "\n", encoding="utf-8")
        os.replace(tmp, sha_path)
        wrote_sha = True
    old = {}
    if json_path.exists():
        try:
            old = json.load(open(json_path, encoding="utf-8"))
        except Exception:
            old = {}
    if old.get("checksum_sha256", "").lower() != real.lower() or old.get("checksum_md5", "") != md5:
        new = {
            "project": cfg.get("project", project.name),
            "anchor_file": "PROJECT_CONTEXT_ANCHOR.md",
            "last_update": now(),
            "version": "1.0.0",
            "checksum_md5": md5,
            "checksum_sha256": real,
        }
        tmp = project / "PROJECT_CONTEXT_ANCHOR.json.tmp"
        json.dump(new, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        os.replace(tmp, json_path)
        wrote_json = True
    return wrote_sha, wrote_json

def verify(project):
    problems = []
    missing = [f for f in RAILS_FILES if not (project / f).exists()]
    if missing:
        problems.append("missing rails files: " + ", ".join(missing))
    anchor_md = project / "PROJECT_CONTEXT_ANCHOR.md"
    anchor_sha = project / "PROJECT_CONTEXT_ANCHOR.sha256"
    anchor_json = project / "PROJECT_CONTEXT_ANCHOR.json"
    if anchor_md.exists():
        real = sha256_file(anchor_md)
        sha_state = "missing" if not anchor_sha.exists() else (
            "ok" if anchor_sha.read_text(encoding="utf-8").strip().splitlines()[0].strip().lower() == real.lower() else "drift")
        if sha_state != "ok":
            problems.append("ANCHOR DRIFT: .sha256 " + sha_state + " vs .md (regenerate: rails.py deploy --project <path>)")
        json_state = "missing" if not anchor_json.exists() else "unreadable"
        if anchor_json.exists():
            try:
                d = json.load(open(anchor_json, encoding="utf-8"))
                json_state = "ok" if d.get("checksum_sha256", "").lower() == real.lower() else "out-of-sync"
            except Exception:
                pass
        if json_state != "ok":
            problems.append("PROJECT_CONTEXT_ANCHOR.json " + json_state + " (regenerate: rails.py deploy --project <path>)")
    md, js = project / "PROJECT_MAP.md", project / "PROJECT_MAP.json"
    if js.exists() and not md.exists():
        problems.append("PROJECT_MAP.md missing (run: rails.py map)")
    elif md.exists() and js.exists():
        # S21 una vista por dato: el aviso de frescura solo aplica a vistas
        # AUTO-GENERATED de rails; los punteros/stubs del proyecto no.
        head = md.read_text(encoding="utf-8", errors="replace")[:200]
        if "AUTO-GENERATED" in head and js.stat().st_mtime > md.stat().st_mtime:
            problems.append("PROJECT_MAP.md older than PROJECT_MAP.json - regenerate with rails.py map")
    lic_path = project / "LICENSE"
    lic_note = None
    if lic_path.exists() and "{{LICENCIA}}" in lic_path.read_text(encoding="utf-8"):
        lic_note = "LICENSE sin declarar: fija \"license\" en .rails/config.json y re-deploya con --force"
    if problems:
        print("RAILS VERIFY - PROBLEMS:")
        for p in problems:
            print(" -", p)
        return 1
    if lic_note:
        print("RAILS VERIFY - AVISO:", lic_note)
    print("RAILS VERIFY - OK (%d files, anchor intact)" % len(RAILS_FILES))
    return 0

def build_map(project):
    js = project / "PROJECT_MAP.json"
    if not js.exists():
        print("PROJECT_MAP.json not found; nothing to map")
        return 1
    d = json.load(open(js, encoding="utf-8"))
    files = d.get("files", d) if isinstance(d, dict) else d
    lines = ["<!-- PROJECT-RAILS AUTO-GENERATED v%s - do not edit by hand -->" % RAILS_VERSION,
             "",
             "# PROJECT_MAP.md - readable map of the repository",
             "",
             "Generated from PROJECT_MAP.json (%d entries) - %s" % (len(files), now()),
             ""]
    if isinstance(files, list):
        entries = []
        for it in files:
            if isinstance(it, dict):
                entries.append(it.get("path") or it.get("file") or next(iter(it.values())))
            else:
                entries.append(str(it))
        for f in sorted(entries):
            lines.append("- " + str(f))
    elif isinstance(files, dict):
        for k in sorted(files):
            v = files[k]
            if isinstance(v, dict):
                lines.append("- %s: %s" % (k, v.get("desc", "")))
            else:
                lines.append("- " + k)
    md = project / "PROJECT_MAP.md"
    tmp = md.with_suffix(".tmp")
    tmp.write_text("\n".join(lines), encoding="utf-8")
    os.replace(tmp, md)
    print("PROJECT_MAP.md regenerated (%d entries)" % len(files))
    return 0

def main():
    ap = argparse.ArgumentParser(description="Project Rails Base")
    ap.add_argument("cmd", choices=["deploy", "verify", "map"])
    ap.add_argument("--project", required=True)
    ap.add_argument("--config")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    project = Path(a.project).resolve()
    if not project.is_dir():
        print("invalid project:", project); return 2
    cfg = load_config(project)
    if a.cmd == "deploy":
        made, skipped, forced = deploy(project, cfg, a.force)
        write_config(project, cfg)
        print("RAILS DEPLOY v%s - project %s" % (RAILS_VERSION, project.name))
        print("  created:   %d" % len(made))
        print("  preserved (additive): %d" % len(skipped))
        if forced: print("  overwritten (--force): %d" % len(forced))
        print("  config: .rails/config.json - manifest: .rails/manifest.json")
        return 0
    if a.cmd == "verify":
        return verify(project)
    if a.cmd == "map":
        return build_map(project)
    return 2

if __name__ == "__main__":
    sys.exit(main())
