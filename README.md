# AI Builder's Radar

A curated, weekly-refreshed map of the AI agent stack: **about 90 tools across 8 layers**, placed in three rings from proven to emerging.

**Live radar:** https://nishant7k.github.io/ai-stack-radar

[![AI Builder's Radar in 3D](assets/ai-stack-radar-3d.png)](https://nishant7k.github.io/ai-stack-radar)

Prefer a flat map? Open the [2D radar](https://nishant7k.github.io/ai-stack-radar/2d.html).

## The layers

| Layer | What it's for |
|---|---|
| 🧩 Agent frameworks | Build agents and multi-agent workflows |
| 📚 RAG & vector stores | Ground answers in your own data |
| 🔍 Observability & evals | Trace, test and score agent behaviour |
| 🔌 Protocols & standards | How agents talk to tools and to each other |
| ☁️ Models, serving & gateways | Host, route and run models |
| 🧠 Runtime, memory & sandboxes | Where agents run, remember and act |
| 🛡️ Guardrails & security | Keep agents safe and compliant |
| 🛠️ Low-code & builders | Agents and automations with little code |

## The rings

- **Mainstream:** proven at scale, a safe default for most teams.
- **Rising:** production-ready and gaining fast, worth a pilot.
- **Emerging:** new or fast-moving, watch and experiment.

Placements are my own view as an architect working on enterprise AI modernisation, kept current each week by a research agent working under fixed rules (below). They aren't exhaustive, and they aren't vendor rankings.

## Using the radar

- **Spin the 3D radar** by dragging it, and zoom by scrolling or pinching. The higher the tier, the more proven the tool; the taller the pin, the more GitHub stars.
- **Click a tool**, in the list or on the radar, to fly to it and see what it does, with GitHub stars and weekly downloads.
- **Share a tool:** clicking adds it to the address, e.g. [`#langgraph`](https://nishant7k.github.io/ai-stack-radar/#langgraph). The link opens with that tool spotlighted.
- **Filter** by layer, by maturity ring, or search by name.
- **2D radar** (top right) opens the flat map, with every tool listed beside it. Its **edition card** shows the edition number, the week it covers and when the next one is due. **All editions ☰** opens a side menu of every edition, with what changed in each.
- **This week in the stack** lists the 2–4 developments that mattered most that week, each linked to its source.
- Markers on the 2D radar: ◉ new this edition · ▲ moved in · ▼ moved out.

## How it stays current

Every Monday morning (UK time) a Claude cloud agent publishes a new numbered edition on its own:

1. archives last week's edition, exactly as published, to [`archive/<date>/`](archive/) and starts the next one (`scripts/new_edition.py`);
2. collects **GitHub stars**, **PyPI/npm weekly downloads**, repo health and **fast-growing new repos** (`scripts/collect_signals.py`);
3. researches the past week in each layer from primary sources: releases, launches, deprecations, standards;
4. updates [`data/radar.json`](data/radar.json): new tools, ring moves, the week's sourced highlights and the "shifts" cards;
5. must pass [`scripts/validate_radar.py`](scripts/validate_radar.py), which caps each edition at 5 additions, 3 removals and 5 ring moves (one ring at a time), checks every entry and confirms last week was archived;
6. re-renders the share images (`scripts/render_png.py`), then opens and merges a pull request titled **Radar edition &lt;NN&gt; · &lt;date&gt;** with every change and its sources.

The agent's full instructions are in [`docs/refresh-brief.md`](docs/refresh-brief.md). To see what changed in any week, or why, read that week's pull request. A quiet week with no changes is a normal outcome, and still gets its own edition.

**If a Monday run fails:** a freshness check ([`.github/workflows/freshness.yml`](.github/workflows/freshness.yml)) runs every Tuesday and opens an issue if the live edition is more than 8 days old, then closes it once a fresh edition is live. Until then the page shows "Last updated" rather than a missed "Next edition" date.

**Past editions:** every edition stays online at [`/archive/`](https://nishant7k.github.io/ai-stack-radar/archive/), each as a working copy of the page as it was published, so you can compare how the stack has moved.

## Suggest a tool or a ring change

Open an issue using the **Suggest a tool** template, and include your production experience or adoption signals.

## Editing the radar

Everything lives in [`data/radar.json`](data/radar.json):

```jsonc
{
  "id": "langgraph",            // unique slug
  "name": "LangGraph",
  "category": "frameworks",     // one of the category ids
  "ring": 0,                    // 0 Mainstream · 1 Rising · 2 Emerging
  "description": "…",
  "url": "https://…",
  "github": "langchain-ai/langgraph",  // optional: enables star tracking
  "pypi": "langgraph",                 // optional: enables download tracking
  "npm": null,                         // optional
  "status": null                       // "new" | "up" | "down" for this edition, else null
}
```

To publish an edition by hand, run `python3 scripts/new_edition.py` first (it archives the current edition and sets the new `edition` and `updated`), then make your edits. Category colours, ring descriptions and the "shifts" cards are in the same file. Run `python3 scripts/validate_radar.py` before committing.

## Run locally

```bash
python3 -m http.server 8000           # open http://localhost:8000
python3 scripts/collect_signals.py    # optional: GITHUB_TOKEN=… for higher rate limits
python3 scripts/new_edition.py        # start a new edition (archives the current one)
python3 scripts/validate_radar.py     # check data/radar.json
pip install playwright && python -m playwright install chromium
python3 scripts/render_png.py         # writes the 2D and 3D images in assets/
```

Open the page through the local server, not by double-clicking `index.html`: browsers block a page opened as a file from loading `data/radar.json`.

## Repository layout

| Path | What it is |
|---|---|
| `index.html` | The 3D radar, the default page |
| `2d.html` | The flat 2D radar |
| `assets/vendor/` | three.js, the 3D library, kept in the repo so the page needs no outside script |
| `data/radar.json` | Tools, rings, categories and "shifts" (the only file a new edition edits) |
| `data/metrics/`, `reports/` | Weekly signals and reports, written by the collector |
| `archive/` | Every past edition as a working page (`archive/<date>/`), plus the Past editions list |
| `scripts/` | Edition switch-over, signal collector, validator and share-image renderer |
| `docs/refresh-brief.md` | Instructions for the weekly research agent |
| `.github/workflows/weekly-update.yml` | Manual, stats-only run of the collector (opens a PR) |
| `.github/workflows/freshness.yml` | Tuesday check that the weekly edition was published |

## One-time GitHub setup

1. **Settings → Pages:** deploy from branch `main`, folder `/ (root)`.
2. **Weekly agent:** a Claude cloud scheduled task running *Follow docs/refresh-brief.md* every Monday, with the Claude GitHub app installed on this repo.
3. **Optional, for the manual workflow:** *Settings → Actions → General → Workflow permissions*: choose *Read and write permissions* and tick *Allow GitHub Actions to create and approve pull requests*.

---

Made by **Nishant Kumar** · [LinkedIn](https://www.linkedin.com/in/nishant7k) · [Newsletter](https://nishant.beehiiv.com)
