"""Render the radar pages to PNGs for LinkedIn, the README and link previews.

Usage:  python scripts/render_png.py [--out assets/ai-stack-radar.png] [--out3d assets/ai-stack-radar-3d.png]
                                     [--chrome /path/to/chrome]
Serves the repo over a local HTTP server (the pages fetch JSON) and takes 2x screenshots of
- 2d.html?export=1, full page at a fixed 1600px width
- index.html?export=1, the 3D radar as a 1200x630 link-preview card
"""
import argparse, functools, http.server, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="assets/ai-stack-radar.png")
    ap.add_argument("--out3d", default="assets/ai-stack-radar-3d.png")
    ap.add_argument("--chrome", default=None, help="optional Chrome/Chromium executable")
    a = ap.parse_args()

    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"

    with sync_playwright() as p:
        kw = {"executable_path": a.chrome} if a.chrome else {}
        # software WebGL, so the 3D page also renders on machines without a GPU
        browser = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"], **kw)
        for name, dest, (w, h), full in [("2d.html", a.out, (1600, 900), True), ("index.html", a.out3d, (1200, 630), False)]:
            out = ROOT / dest
            out.parent.mkdir(parents=True, exist_ok=True)
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
            page.goto(f"{base}/{name}?export=1")
            page.wait_for_selector("body[data-ready='1']", timeout=60000)
            page.wait_for_timeout(800)  # let web fonts settle
            page.screenshot(path=str(out), full_page=full)
            page.close()
            print(f"Wrote {out.relative_to(ROOT)}")
        browser.close()
    srv.shutdown()

if __name__ == "__main__":
    main()
