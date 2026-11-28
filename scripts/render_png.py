"""Render the radar page to a PNG for LinkedIn.

Usage:  python scripts/render_png.py [--out assets/ai-stack-radar.png] [--chrome /path/to/chrome]
Serves the repo over a local HTTP server (the page fetches JSON), opens index.html?export=1
at a fixed 1600px width, and takes a full-page screenshot at 2x.
"""
import argparse, functools, http.server, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="assets/ai-stack-radar.png")
    ap.add_argument("--chrome", default=None, help="optional Chrome/Chromium executable")
    a = ap.parse_args()

    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/index.html?export=1"

    out = ROOT / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        kw = {"executable_path": a.chrome} if a.chrome else {}
        browser = p.chromium.launch(**kw)
        page = browser.new_page(viewport={"width": 1600, "height": 900}, device_scale_factor=2)
        page.goto(url)
        page.wait_for_selector("body[data-ready='1']", timeout=30000)
        page.wait_for_timeout(800)  # let web fonts settle
        page.screenshot(path=str(out), full_page=True)
        browser.close()
    srv.shutdown()
    print(f"Wrote {out.relative_to(ROOT)}")

if __name__ == "__main__":
    main()
