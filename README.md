# AI Engineering Tech Radar

An opinionated, weekly-refreshed map of the AI agent stack: **89 tools across 8 layers**, placed in three rings from proven to emerging.

**Live radar:** https://nishant7k.github.io/ai-stack-radar

![AI Engineering Tech Radar](assets/ai-stack-radar.png)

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

Placements are my own view as an architect working on enterprise AI modernisation. They aren't exhaustive, and they aren't vendor rankings.

## How it stays current

Every Monday a GitHub Action:

1. collects **GitHub stars**, **PyPI/npm weekly downloads** and repo health for every tool (`scripts/collect_signals.py`);
2. looks for **fast-growing new repos** tagged `ai-agents`, `mcp`, `llm`, `rag` or `agentic-ai` that aren't on the radar yet;
3. re-renders the **LinkedIn PNG** (`scripts/render_png.py`);
4. opens a **pull request** with a report of suggested ring moves and the evidence for each.

Nothing moves automatically. I review the PR, edit `data/radar.json` if I agree, and merge. The site updates within a minute.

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

Change `updated` at the top when you publish a new edition. Category colours, ring descriptions and the "shifts" cards are in the same file.

## Run locally

```bash
python3 -m http.server 8000        # open http://localhost:8000
python3 scripts/collect_signals.py # optional: GITHUB_TOKEN=… for higher rate limits
pip install playwright && python -m playwright install chromium
python3 scripts/render_png.py      # writes assets/ai-stack-radar.png
```

## One-time GitHub setup

1. **Settings → Pages:** deploy from branch `main`, folder `/ (root)`.
2. **Settings → Actions → General → Workflow permissions:** choose *Read and write permissions* and tick *Allow GitHub Actions to create and approve pull requests*.
3. **Actions → Weekly radar update → Run workflow** to create the first snapshot.

---

Made by **Nishant Kumar** · [LinkedIn](https://www.linkedin.com/in/nishant7k) · [Newsletter](https://nishant.beehiiv.com)
