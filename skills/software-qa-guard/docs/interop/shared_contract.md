# Shared interop contract — mipa ⇄ software-qa-guard (v1)

Single source of truth for cross-skill state and handoff. This file is the canonical
contract; the short block in each skill's SKILL.md records this file's SHA256 so a
divergence is detectable. To change the contract: edit this file in BOTH skills
(keep them byte-identical), bump `v`, and update the hash recorded in both SKILL.md.

## 1. Canonical state file (Muxeator project data — never in a skill dir)
Path:  <Muxeator project>/skill_state/interop_state.json
Owner: shared. Both skills read and write it atomically (write tmp + replace).
A failed write is appended to Muxeator append-only audits/ (JSONL) and never
interrupts the other skill. Schema v:1:

{
  "v": 1,
  "project": "<id or name>",
  "updated_at": "<ISO-8601>",
  "owner": "mipa" | "software-qa-guard",
  "phase": "analysis|design|implementation|qa|audit|handoff",
  "targets": { "muxeator": true },
  "open": [ { "id": "X-1", "title": "", "owner": "mipa",
              "state": "open|todo|in-progress|done|blocked" } ],
  "notes": []
}

## 2. Handoff protocol (one direction per phase — no deadlocks)
- A finished phase appends EXACTLY ONE event to Muxeator audits/ (JSONL):
  {"skill":"<name>","phase":"<from>","to":"<next>","ok":true,"detail":"..."}
- "done" requires that phase's entries in `open` to have left state `open`.
- `updated_at` stale (> 24h) with owner != current skill -> re-read, not overwrite.
- Never unilaterally clear or rewrite another skill's `open` items.
- State is monotonic within a single run.

## 3. Muxeator profile (active when targets.muxeator == true)
- Respect AGENTS.md layering: core/ has NO Qt; ui/ imports core/; media I/O only via
  workers in core/. No single-machine paths, no secrets in code/CLI/logs.
- Exactness: durations/offsets are integer ms (offset_ms); no float on them.
- Gate before calling any work "done":
    python -m pytest tests -q
    python scripts/verify_anti_catastrophe.py
    python scripts/audit_visible_i18n.py   # if visible text changed
- A partial result (half-mux, unrendered track, missing gate) is reported PARTIAL,
  never "done". List what is missing + last failing step's log.
- Every visible string goes through t("key") with es/ca/en/ru (+ any new) updated;
  fallback never raises KeyError on screen.
