"""Weekly trend collector for the AI Builder's Radar.

Collects objective signals for every tool in data/radar.json:
  * GitHub stars, archived flag and last push (GitHub REST API)
  * Weekly downloads from PyPI (pypistats.org) and npm (api.npmjs.org)
and discovers fast-growing new repos on GitHub that are not on the radar yet.

Writes:
  data/metrics/<date>.json and data/metrics/latest.json   (used by the page's tooltips)
  reports/<date>.md and reports/latest.md                (pull-request body for review)

It never changes rings. Ring moves stay a human decision; this script only gathers evidence.
Standard library only. Set GITHUB_TOKEN for higher GitHub rate limits.
"""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
METRICS = ROOT / "data" / "metrics"
REPORTS = ROOT / "reports"

# Review thresholds: tune these as the radar matures.
RULES = {
    "emerging_to_rising": {"downloads_week": 250_000, "stars": 15_000},
    "rising_to_mainstream": {"downloads_week": 3_000_000, "stars": 60_000},
    "decline_pct_4w": -25.0,       # 4-week downloads drop that flags a tool for review
    "stale_days": 180,             # no commits for this long flags a tool for review
}
DISCOVERY_TOPICS = ["ai-agents", "mcp", "llm", "rag", "agentic-ai"]
DISCOVERY_DAYS = 90
UA = {"User-Agent": "ai-stack-radar (+https://github.com/nishant7k/ai-stack-radar)"}


def get_json(url, headers=None, retries=2):
    h = {**UA, **(headers or {})}
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return None
            if attempt == retries:
                raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == retries:
                raise
        time.sleep(2 * (attempt + 1))


def gh_headers():
    tok = os.environ.get("GITHUB_TOKEN")
    h = {"Accept": "application/vnd.github+json"}
    if tok:
        h["Authorization"] = f"Bearer {tok}"
    return h


def github_repo(slug):
    d = get_json(f"https://api.github.com/repos/{slug}", gh_headers())
    if not d:
        return None
    return {"stars": d.get("stargazers_count"), "archived": d.get("archived", False), "pushed_at": d.get("pushed_at")}


def pypi_week(pkg):
    d = get_json(f"https://pypistats.org/api/packages/{urllib.parse.quote(pkg.lower())}/recent")
    time.sleep(0.6)  # pypistats is rate limited
    return (d or {}).get("data", {}).get("last_week")


def npm_week(pkg):
    d = get_json(f"https://api.npmjs.org/downloads/point/last-week/{pkg}")
    return (d or {}).get("downloads")


def collect(radar):
    out, errors = {}, []
    streak = 0
    for t in radar["tools"]:
        m = {}
        try:
            if t.get("github"):
                g = github_repo(t["github"])
                if g:
                    m.update(g)
                else:
                    errors.append(f"{t['name']}: GitHub repo {t['github']} not found")
            dl = [x for x in (pypi_week(t["pypi"]) if t.get("pypi") else None,
                              npm_week(t["npm"]) if t.get("npm") else None) if x is not None]
            if dl:
                m["downloads_week"] = sum(dl)
            streak = 0
        except Exception as e:  # keep going; report what failed
            errors.append(f"{t['name']}: {e}")
            streak += 1
            if streak >= 5:  # e.g. 403 on every repo: fail fast instead of retrying ~90 tools
                errors.append("aborted after 5 consecutive failures (network or access problem)")
                break
        if m:
            out[t["id"]] = m
    return out, errors


def discover(radar):
    known = {t["github"].lower() for t in radar["tools"] if t.get("github")}
    since = (date.today() - timedelta(days=DISCOVERY_DAYS)).isoformat()
    seen = {}
    for topic in DISCOVERY_TOPICS:
        q = urllib.parse.quote(f"topic:{topic} created:>{since}")
        d = get_json(f"https://api.github.com/search/repositories?q={q}&sort=stars&order=desc&per_page=15", gh_headers())
        time.sleep(2)  # search API: 30 requests/min with a token
        for r in (d or {}).get("items", []):
            slug = r["full_name"]
            if slug.lower() in known or slug in seen:
                continue
            seen[slug] = {"repo": slug, "stars": r["stargazers_count"], "description": (r.get("description") or "")[:140],
                          "created": r["created_at"][:10], "topic": topic}
    return sorted(seen.values(), key=lambda x: -x["stars"])[:12]


def snapshot_before(day, max_age=None, min_age=1):
    """Most recent dated snapshot at least min_age days before `day` (and within max_age if given)."""
    best = None
    for f in METRICS.glob("????-??-??.json"):
        d = date.fromisoformat(f.stem)
        age = (day - d).days
        if age >= min_age and (max_age is None or age <= max_age) and (best is None or d > best[0]):
            best = (d, f)
    return (best[0], json.loads(best[1].read_text())["tools"]) if best else (None, {})


def pct(new, old):
    if new is None or not old:
        return None
    return (new - old) / old * 100


def fmt(n):
    if n is None:
        return "–"
    return f"{n/1e6:.1f}M" if n >= 1e6 else f"{n/1e3:.1f}k" if n >= 1e3 else str(n)


def fpct(p):
    return "–" if p is None else f"{p:+.1f}%"


def build_report(radar, today, cur, errors, found):
    names = {t["id"]: t for t in radar["tools"]}
    cats = {c["id"]: c["name"] for c in radar["categories"]}
    rings = [r["name"] for r in radar["rings"]]
    prev_d, prev = snapshot_before(today)
    m4_d, m4 = snapshot_before(today, max_age=35, min_age=21)

    rows = []
    for tid, m in cur.items():
        t = names[tid]
        p, o = prev.get(tid, {}), m4.get(tid, {})
        rows.append({"t": t, "m": m,
                     "stars_1w": pct(m.get("stars"), p.get("stars")),
                     "stars_4w": pct(m.get("stars"), o.get("stars")),
                     "dl_4w": pct(m.get("downloads_week"), o.get("downloads_week"))})

    def over(m, rule):
        return (m.get("downloads_week") or 0) >= rule["downloads_week"] or (m.get("stars") or 0) >= rule["stars"]

    sug = []
    for r in rows:
        t, m = r["t"], r["m"]
        stars, dl = m.get("stars") or 0, m.get("downloads_week") or 0
        before = prev.get(t["id"])
        # Flag a promotion only when a threshold is newly crossed (or on the first run),
        # so a tool you've deliberately kept in its ring isn't re-flagged every week.
        if t["ring"] in (1, 2):
            rule = RULES["emerging_to_rising" if t["ring"] == 2 else "rising_to_mainstream"]
            if over(m, rule) and (before is None or not over(before, rule)):
                move = "Emerging → Rising" if t["ring"] == 2 else "Rising → Mainstream"
                sug.append(f"▲ **{t['name']}** ({move}?): {fmt(stars)} stars, {fmt(dl)} downloads/week")
        if r["dl_4w"] is not None and r["dl_4w"] <= RULES["decline_pct_4w"]:
            sug.append(f"▼ **{t['name']}**: downloads {fpct(r['dl_4w'])} over ~4 weeks. Check whether it is losing ground")
        if m.get("archived"):
            sug.append(f"⚠️ **{t['name']}**: GitHub repo is archived. Consider moving out or removing")
        elif m.get("pushed_at"):
            idle = (datetime.now(timezone.utc) - datetime.fromisoformat(m["pushed_at"].replace("Z", "+00:00"))).days
            if idle >= RULES["stale_days"]:
                sug.append(f"⚠️ **{t['name']}**: no commits for {idle} days")

    key = "stars_4w" if m4 else "stars_1w"
    movers = sorted([r for r in rows if r[key] is not None], key=lambda r: -r[key])[:10]

    L = [f"# Weekly radar signals · {today.isoformat()}", "",
         "Automated evidence for review. **Nothing here changes a ring by itself.** "
         "Edit `data/radar.json` in this PR (ring, `status`: `new`/`up`/`down`, `updated`) if you agree, then merge.", ""]
    L += [f"Compared with snapshot {prev_d or '— (first run)'}; 4-week baseline {m4_d or '— (not enough history yet)'}.", ""]
    L += ["## Suggested reviews", ""] + ([f"- {s}" for s in sug] or ["- Nothing crossed a threshold this week."]) + [""]
    L += [f"## Top movers by GitHub stars ({'≈4 weeks' if m4 else '1 week'})", "",
          "| Tool | Category | Ring | Stars | Δ stars | Downloads/wk | Δ downloads (4w) |", "|---|---|---|---|---|---|---|"]
    for r in movers:
        t, m = r["t"], r["m"]
        L.append(f"| {t['name']} | {cats[t['category']]} | {rings[t['ring']]} | {fmt(m.get('stars'))} | {fpct(r[key])} | {fmt(m.get('downloads_week'))} | {fpct(r['dl_4w'])} |")
    if not movers:
        L.append("| (needs at least two weekly snapshots) | | | | | | |")
    L += ["", f"## New repos to consider (created in the last {DISCOVERY_DAYS} days, not on the radar)", ""]
    L += [f"- [{d['repo']}](https://github.com/{d['repo']}) · ★ {fmt(d['stars'])} · `{d['topic']}` · {d['description']}" for d in found] or ["- None found."]
    if errors:
        L += ["", "<details><summary>Fetch problems</summary>", ""] + [f"- {e}" for e in errors] + ["", "</details>"]
    L += ["", "_Signals are a starting point: stars and downloads favour Python/JS libraries and miss managed services and standards._"]
    return "\n".join(L) + "\n"


def main():
    radar = json.loads((ROOT / "data" / "radar.json").read_text())
    today = date.today()
    METRICS.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)

    cur, errors = collect(radar)
    try:
        found = discover(radar)
    except Exception as e:
        found, errors = [], errors + [f"discovery: {e}"]

    snap = {"date": today.isoformat(), "tools": cur}
    (METRICS / f"{today.isoformat()}.json").write_text(json.dumps(snap, indent=1))
    (METRICS / "latest.json").write_text(json.dumps(snap, indent=1))
    report = build_report(radar, today, cur, errors, found)
    (REPORTS / f"{today.isoformat()}.md").write_text(report)
    (REPORTS / "latest.md").write_text(report)
    print(f"Collected {len(cur)} tools, {len(errors)} problems, {len(found)} discoveries")
    if not cur:
        sys.exit("No metrics collected — check network access / rate limits")


if __name__ == "__main__":
    main()
