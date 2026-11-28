"""Guardrails for data/radar.json, used before any automated publish.

Usage:  python scripts/validate_radar.py [--base REF]
Checks the file's structure, then compares it with the version at --base (default: HEAD)
and fails if the edition changes more than a weekly refresh should.
Exit code 0 = safe to publish. Standard library only.
"""
import argparse, json, re, subprocess, sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATH = "data/radar.json"

# Limits for one weekly edition. Raise them deliberately, not from the agent.
MAX_ADDED, MAX_REMOVED, MAX_MOVED = 5, 3, 5
MIN_TOOLS, MAX_TOOLS = 60, 130
STATUSES = {None, "new", "up", "down"}
URL = re.compile(r"^https://[^\s]+$")
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def check_structure(d, errs):
    for k in ("title", "author", "updated", "edition", "rings", "categories", "tools", "shifts", "links"):
        if k not in d:
            errs.append(f"missing top-level key: {k}")
    try:
        date.fromisoformat(d.get("updated", ""))
    except ValueError:
        errs.append("updated must be YYYY-MM-DD")
    if not isinstance(d.get("edition"), int) or d["edition"] < 1:
        errs.append("edition must be a whole number from 1")
    if len(d.get("rings", [])) != 3:
        errs.append("there must be exactly 3 rings")
    cats = {c.get("id") for c in d.get("categories", [])}
    if len(cats) != 8:
        errs.append("there must be exactly 8 categories")
    tools = d.get("tools", [])
    if not MIN_TOOLS <= len(tools) <= MAX_TOOLS:
        errs.append(f"tool count {len(tools)} outside {MIN_TOOLS}-{MAX_TOOLS}")
    seen_id, seen_name = set(), set()
    for t in tools:
        tid = t.get("id", "?")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", tid or ""):
            errs.append(f"{tid}: id must be lowercase-kebab-case")
        if tid in seen_id:
            errs.append(f"{tid}: duplicate id")
        name = (t.get("name") or "").strip().lower()
        if not name:
            errs.append(f"{tid}: missing name")
        elif name in seen_name:
            errs.append(f"{tid}: duplicate name {t['name']!r}")
        seen_id.add(tid); seen_name.add(name)
        if t.get("category") not in cats:
            errs.append(f"{tid}: unknown category {t.get('category')!r}")
        if t.get("ring") not in (0, 1, 2):
            errs.append(f"{tid}: ring must be 0, 1 or 2")
        if t.get("status") not in STATUSES:
            errs.append(f"{tid}: status must be null, new, up or down")
        if t.get("url") is not None and not URL.match(t["url"]):
            errs.append(f"{tid}: url must be an https link or null")
        desc = t.get("description") or ""
        if not 20 <= len(desc) <= 160:
            errs.append(f"{tid}: description should be 20-160 characters")
        gh = t.get("github")
        if gh is not None and not re.fullmatch(r"[\w.-]+/[\w.-]+", gh):
            errs.append(f"{tid}: github must be owner/repo or null")
    hl = d.get("highlights", [])
    if not isinstance(hl, list) or len(hl) > 4:
        errs.append("highlights must be a list of at most 4 items")
    else:
        for h in hl:
            if not 20 <= len(h.get("text", "")) <= 200:
                errs.append(f"highlight {h.get('text', '')[:30]!r}: text should be 20-200 characters")
            if not URL.match(h.get("url") or ""):
                errs.append(f"highlight {h.get('text', '')[:30]!r}: needs an https source url")
    shifts = d.get("shifts", [])
    if not 3 <= len(shifts) <= 6:
        errs.append("there must be 3-6 shifts")
    for s in shifts:
        for k in ("icon", "title", "text", "color"):
            if not s.get(k):
                errs.append(f"shift {s.get('title', '?')!r}: missing {k}")
        if s.get("color") and not HEX.match(s["color"]):
            errs.append(f"shift {s.get('title')!r}: color must be #rrggbb")
        if len(s.get("text", "")) > 170:
            errs.append(f"shift {s.get('title')!r}: text over 170 characters")


def check_changes(old, new, errs):
    o = {t["id"]: t for t in old["tools"]}
    n = {t["id"]: t for t in new["tools"]}
    added, removed = n.keys() - o.keys(), o.keys() - n.keys()
    moved = [i for i in n.keys() & o.keys() if n[i]["ring"] != o[i]["ring"]]
    if len(added) > MAX_ADDED: errs.append(f"{len(added)} tools added (max {MAX_ADDED})")
    if len(removed) > MAX_REMOVED: errs.append(f"{len(removed)} tools removed (max {MAX_REMOVED})")
    if len(moved) > MAX_MOVED: errs.append(f"{len(moved)} ring moves (max {MAX_MOVED})")
    for i in moved:
        step = n[i]["ring"] - o[i]["ring"]
        if abs(step) != 1:
            errs.append(f"{i}: moved {abs(step)} rings at once (max 1)")
        want = "up" if step < 0 else "down"
        if n[i]["status"] != want:
            errs.append(f"{i}: moved {'in' if step < 0 else 'out'} so status must be {want!r}")
    for i in added:
        if n[i]["status"] != "new":
            errs.append(f"{i}: added this edition so status must be 'new'")
        if not n[i].get("url"):
            errs.append(f"{i}: new tools need a url so readers can check them")
    for i in n.keys() & o.keys():
        if i not in moved and n[i]["status"] is not None:
            errs.append(f"{i}: status {n[i]['status']!r} but it was neither added nor moved this edition")
    for k in ("rings", "categories", "links", "author"):
        if old.get(k) != new.get(k):
            errs.append(f"{k} changed; the refresh must not edit it")
    changed = added or removed or moved or old.get("shifts") != new.get("shifts")
    if new.get("updated") != old.get("updated"):
        if new.get("updated") < old.get("updated"):
            errs.append("'updated' moved backwards")
        if new.get("edition") != old.get("edition", 0) + 1:
            errs.append(f"new date needs edition {old.get('edition', 0) + 1} (run scripts/new_edition.py)")
        if old.get("edition") and not (ROOT / "archive" / old["updated"] / "data" / "radar.json").exists():
            errs.append(f"edition {old['edition']} was not archived to archive/{old['updated']}/ (run scripts/new_edition.py)")
    elif changed:
        errs.append("content changed but this is still last edition's date (run scripts/new_edition.py)")
    elif "edition" in old and new.get("edition") != old.get("edition"):
        errs.append("edition changed without a new date")
    return sorted(added), sorted(removed), sorted(moved)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="HEAD", help="git ref to compare against")
    a = ap.parse_args()
    errs = []
    try:
        new = json.loads((ROOT / PATH).read_text())
    except (OSError, json.JSONDecodeError) as e:
        sys.exit(f"FAIL: cannot read {PATH}: {e}")
    check_structure(new, errs)
    try:
        old = json.loads(subprocess.run(["git", "show", f"{a.base}:{PATH}"], cwd=ROOT,
                                        capture_output=True, text=True, check=True).stdout)
        added, removed, moved = check_changes(old, new, errs)
        print(f"vs {a.base}: +{len(added)} {added}  -{len(removed)} {removed}  moved {len(moved)} {moved}")
    except subprocess.CalledProcessError:
        print(f"(no {PATH} at {a.base}; structure checks only)")
    if errs:
        print("FAIL:\n  " + "\n  ".join(errs))
        sys.exit(1)
    print(f"OK: {len(new['tools'])} tools, edition {new['updated']}")


if __name__ == "__main__":
    main()
