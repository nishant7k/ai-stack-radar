"""Start a new weekly edition: archive the current one, then bump the edition.

Usage:  python scripts/new_edition.py [--date YYYY-MM-DD]
Editions are dated the Monday of the current week (the scheduled publish day), even when
the run happens later in the week, so dates always line up with the weekly schedule.

1. Copies the current edition, as a complete working page, to archive/<its date>/
   (index.html, 2d.html, data/radar.json, data/metrics/latest.json, icons). The 3D library is
   shared: the archived page loads it from the site's own assets/vendor/.
2. Updates archive/index.json and regenerates the archive/index.html listing.
3. Bumps data/radar.json: edition + 1, updated = today, every status reset to null,
   and this week's highlights emptied for the new edition.
After this, edit data/radar.json for the week's changes and run validate_radar.py.
Standard library only.
"""
import argparse, html, json, shutil, sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RADAR = ROOT / "data" / "radar.json"
ARCHIVE = ROOT / "archive"
COPY = ["index.html", "2d.html", "data/radar.json", "data/metrics/latest.json", "assets/favicon.svg", "assets/icon-180.png"]


def publish_monday(today=None) -> str:
    """Editions are dated the Monday they are scheduled for, so a late or re-run
    catch-up (say on Tuesday) still produces that week's Monday edition."""
    today = today or date.today()
    return (today - timedelta(days=today.weekday())).isoformat()


def period(updated: str):
    end = date.fromisoformat(updated)
    return (end - timedelta(days=6)).isoformat(), end.isoformat()


def nice_range(a: str, b: str) -> str:
    a, b = date.fromisoformat(a), date.fromisoformat(b)
    if a.year != b.year:
        return f"{a.day} {a:%b %Y} – {b.day} {b:%b %Y}"
    if a.month != b.month:
        return f"{a.day} {a:%b} – {b.day} {b:%b %Y}"
    return f"{a.day} – {b.day} {b:%b %Y}"


def summary(e):
    parts = [f"+{e['new']} new" if e.get("new") else "", f"{e['up']} moved in" if e.get("up") else "",
             f"{e['down']} moved out" if e.get("down") else ""]
    return " · ".join(p for p in parts if p) or "no ring changes"


def write_listing(entries, current):
    rows = "\n".join(
        f'      <a class="row" href="{e["date"]}/"><b>Edition {e["edition"]:02d}</b>'
        f'<span>{html.escape(nice_range(e["from"], e["to"]))}</span><em>{e["tools"]} tools · {summary(e)}</em></a>'
        for e in entries)
    cur = nice_range(*period(current["updated"]))
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Past editions · AI Builder's Radar</title>
<link rel="icon" href="../assets/favicon.svg" type="image/svg+xml">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:#050507;background-image:radial-gradient(900px 400px at 50% -160px,rgba(96,165,250,.14),transparent 70%);background-repeat:no-repeat;color:#f5f7fb;font-family:Inter,system-ui,sans-serif;padding:48px 16px;-webkit-font-smoothing:antialiased}}
main{{max-width:720px;margin:0 auto}}
.k{{font-size:12px;font-weight:700;letter-spacing:2.6px;text-transform:uppercase;color:#8f98ab}}
h1{{font-size:clamp(30px,5vw,44px);font-weight:800;letter-spacing:-1px;margin:10px 0 8px}}
p{{color:#c2c9d6;line-height:1.6;margin-bottom:26px}}
a{{color:inherit;text-decoration:none}}
.row{{display:flex;gap:16px;align-items:baseline;flex-wrap:wrap;background:#0c0d12;border:1px solid rgba(255,255,255,.07);border-radius:14px;padding:16px 20px;margin-bottom:10px;transition:border-color .2s,background .2s}}
.row:hover{{border-color:rgba(147,197,253,.5);background:#12141a}}
.row b{{font-size:16px;min-width:110px}}.row span{{color:#c2c9d6;flex:1}}.row em{{font-style:normal;font-size:13px;color:#8f98ab}}
.row.now{{border-color:rgba(74,222,128,.35)}}.row.now b{{color:#4ade80}}
</style>
</head>
<body>
<main>
  <div class="k">AI Builder's Radar</div>
  <h1>Past editions</h1>
  <p>Every weekly edition is kept here exactly as it was published, so you can see how the AI agent stack has shifted over time.</p>
  <a class="row now" href="../"><b>Edition {current["edition"]:02d}</b><span>{html.escape(cur)} · latest</span><em>{len(current["tools"])} tools</em></a>
{rows}
</main>
</body>
</html>
"""
    (ARCHIVE / "index.html").write_text(page)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=publish_monday(), help="date of the new edition (default: this week's Monday)")
    a = ap.parse_args()
    radar = json.loads(RADAR.read_text())
    old, new = radar["updated"], a.date
    if date.fromisoformat(new) <= date.fromisoformat(old):
        sys.exit(f"Edition {radar['edition']} is dated {old}; a new edition needs a later date than that.")

    dest = ARCHIVE / old
    if dest.exists():
        print(f"archive/{old}/ already exists; leaving it as is")
    else:
        for rel in COPY:
            src = ROOT / rel
            if src.exists():
                (dest / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dest / rel)
        page = dest / "index.html"
        page.write_text(page.read_text().replace('src="assets/vendor/', 'src="../../assets/vendor/'))
        print(f"Archived edition {radar['edition']} to archive/{old}/")

    idx_path = ARCHIVE / "index.json"
    entries = json.loads(idx_path.read_text()) if idx_path.exists() else []
    entries = [e for e in entries if e["date"] != old]
    f, t = period(old)
    st = [tool.get("status") for tool in radar["tools"]]
    entries.append({"edition": radar["edition"], "date": old, "from": f, "to": t, "tools": len(radar["tools"]),
                    "new": st.count("new"), "up": st.count("up"), "down": st.count("down")})
    entries.sort(key=lambda e: e["date"], reverse=True)
    idx_path.write_text(json.dumps(entries, indent=2) + "\n")

    radar["edition"] += 1
    radar["updated"] = new
    for tool in radar["tools"]:
        tool["status"] = None
    radar["highlights"] = []
    RADAR.write_text(json.dumps(radar, indent=2, ensure_ascii=False))
    write_listing(entries, radar)
    print(f"Started edition {radar['edition']} dated {new} ({nice_range(*period(new))}); {len(entries)} archived")


if __name__ == "__main__":
    main()
