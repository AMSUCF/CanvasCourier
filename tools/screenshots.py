"""Takes the site's pictures of the tool (site/img/*.png).

    python tools/screenshots.py

Run it again whenever the page changes enough for the pictures to be out
of date. It needs what the tests need (requirements-dev.txt) and a Chrome,
Edge or Chromium on this computer.

Nothing real is involved. The tool is started on a throwaway copy of its
own folder, connected to the tests' pretend Canvas, and its page is driven
through the browser the way tests/test_page.py drives it. Two things are
relabelled for the pictures, because a pretend Canvas has a pretend
address and the tool is running from a temporary folder: the address is
shown as canvas.example.edu, and the folder as Documents/course-courier.
The person signed in is called Robin Reed.
"""
from __future__ import annotations

import base64
import json
import os
import shutil
import sys
import tempfile
import threading
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["NO_PROXY"] = os.environ["no_proxy"] = "127.0.0.1,localhost"
if hasattr(os, "geteuid") and os.geteuid() == 0:
    os.environ.setdefault("CANVAS_BROWSER_ARGS", "--no-sandbox")

from courier import browser_login, canvas_session, gui, workspace  # noqa: E402
from courier import course as C  # noqa: E402
from tests import make_imscc, mock_canvas  # noqa: E402
from tests.test_page import Tab  # noqa: E402

OUT = ROOT / "site" / "img"
WHO = "Robin Reed"
RELABEL = """((swaps) => {
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = walk.nextNode(); n; n = walk.nextNode())
    for (const [from, to] of swaps)
      if (n.nodeValue.includes(from)) n.nodeValue = n.nodeValue.replaceAll(from, to);
})(%s)"""


def main() -> int:
    if browser_login.find_browser() is None:
        raise SystemExit("This needs Chrome, Edge or Chromium (set CANVAS_BROWSER to its path).")
    work = Path(tempfile.mkdtemp(prefix="courier-pictures-"))
    home = work / "tool"
    shutil.copytree(ROOT / "sample-course", home / "sample-course",
                    ignore=shutil.ignore_patterns(".courier"))
    workspace.HOME = home
    canvas_session.SESSION_FILE = work / ".session.json"
    world, canvas, files = mock_canvas.start()
    browser_login.sign_in = lambda base, say=print, **kw: (
        world.browser_cookies(), {"id": 1, "name": WHO})
    # a day before the sample course's term starts, so nothing is open to students
    C.Course.now = lambda self: datetime(2026, 12, 1, 12, 0, tzinfo=self.tz)
    export = work / "bask-101-export.imscc"
    make_imscc.build_export(export)

    app = gui.App()
    httpd = gui.make_server(app)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    tab = Tab()
    OUT.mkdir(parents=True, exist_ok=True)

    def size(width, height):
        tab.dev.call("Emulation.setDeviceMetricsOverride", {
            "width": width, "height": height, "deviceScaleFactor": 1, "mobile": False})

    swaps = json.dumps([["127.0.0.1", "canvas.example.edu"],
                        [str(home), "Documents/course-courier"]])
    tab.dev.call("Emulation.setScrollbarsHidden", {"hidden": True})

    def shot(name):
        tab.js(RELABEL % swaps)
        data = tab.dev.call("Page.captureScreenshot", {"format": "png"})["data"]
        (OUT / f"{name}.png").write_bytes(base64.b64decode(data))
        print(OUT / f"{name}.png")

    try:
        size(720, 560)
        tab.go(gui.app_url(app))
        tab.says("Where should this course go?")
        tab.js("(() => { const i = document.querySelector('#verdict .canvas-link');"
               f" i.value = {json.dumps(world.canvas_base + '/courses/42')};"
               " i.form.requestSubmit(); })()")
        tab.says("Nothing has gone to Canvas yet.")
        tab.click("#verdict .btn.primary")                     # Send the entire course
        tab.wait("document.querySelector('#confirm').open")
        tab.click("#confirm input[name=confirm-mode]")         # Draft
        tab.click("#confirm .btn.primary")
        tab.says("Delivered!", "#run")
        tab.says("Canvas is up to date.")
        tab.js("document.querySelector('#run').scrollIntoView(); scrollBy(0, -8)")
        shot("delivered")

        # one file is edited, the way a person would
        page = home / "sample-course" / "modules" / "week-1-reeds" / "first-weave.md"
        text = page.read_text(encoding="utf-8").replace("points: 20", "points: 25")
        page.write_text(text + "\nBring a towel. You will get wet.\n", encoding="utf-8")
        tab.js("document.querySelector('#run .actions .btn:last-child')?.click(); scrollTo(0, 0)")
        tab.click("#verdict .eyebrow .btn")                    # Look again
        tab.says("Only Week 1: Reeds and Rivers has changed.")
        size(1280, 860)
        tab.wait("innerWidth === 1280")
        shot("sorting-office")

        size(720, 560)
        tab.wait("innerWidth === 720")
        tab.click("#row-module\\:week-1-reeds .row-acts .btn")  # See changes
        tab.wait("!!document.querySelector('#detail table.fields')")
        # bring the part that changed to the top of the window's own scroll
        tab.js("(() => { const body = document.querySelector('#detail .win-body');"
               " const part = document.querySelector('#detail table.fields').closest('.part');"
               " body.scrollTop += part.getBoundingClientRect().top"
               " - body.getBoundingClientRect().top - 10; })()")
        shot("see-changes")
        tab.click("#detail .dlg-x")

        tab.click("#nav-import")
        tab.wait("!!document.querySelector('#wizard input[type=file]')")
        node = tab.dev.call("Runtime.evaluate", {
            "expression": "document.querySelector('#wizard input[type=file]')"})
        tab.dev.call("DOM.setFileInputFiles", {
            "files": [str(export)], "objectId": node["result"]["objectId"]})
        tab.wait("!!document.querySelector('#wizard .counts')")
        shot("import")
        errors = tab.js("window.__errors")
        if errors:
            raise SystemExit(f"the page's script complained: {errors}")
    finally:
        tab.close()
        app.stop()
        httpd.shutdown()
        for server in (canvas, files):
            server.shutdown()
        shutil.rmtree(work, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
