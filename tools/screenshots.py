"""Takes the site's pictures of the tool (site/img/*.png).

    python tools/screenshots.py            # into site/img
    python tools/screenshots.py FOLDER     # somewhere else, to look first

Run it again whenever the page changes enough for the pictures to be out
of date. It needs what the tests need (requirements-dev.txt) and a Chrome,
Edge or Chromium on this computer.

Each picture is of one part of the page, not of the whole window: the
site's front page has its own logo and menu, and a picture with a second
logo and menu in it reads as a page inside a page. They are taken at twice
their size, so that they stay sharp on a good screen.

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
from tests import mock_canvas  # noqa: E402
from tests.test_page import Tab  # noqa: E402

OUT = ROOT / "site" / "img"
WHO = "Robin Reed"
RELABEL = """((swaps) => {
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = walk.nextNode(); n; n = walk.nextNode())
    for (const [from, to] of swaps)
      if (n.nodeValue.includes(from)) n.nodeValue = n.nodeValue.replaceAll(from, to);
})(%s)"""


def main(out: Path = OUT) -> int:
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

    app = gui.App()
    httpd = gui.make_server(app)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    tab = Tab()
    tab.motion("reduce")                    # the pigeon and the lights hold still for it
    out.mkdir(parents=True, exist_ok=True)

    def size(width, height):
        tab.dev.call("Emulation.setDeviceMetricsOverride", {
            "width": width, "height": height, "deviceScaleFactor": 2, "mobile": False})
        tab.wait(f"innerWidth === {width}")

    swaps = json.dumps([["127.0.0.1", "canvas.example.edu"],
                        [str(home), "Documents/course-courier"]])
    tab.dev.call("Emulation.setScrollbarsHidden", {"hidden": True})

    def shot(name, of, until=None):
        """A picture of one part of the page (`of`, a selector). With
        `until`, it stops at the bottom of that part inside it."""
        tab.js(RELABEL % swaps)
        x, y, wide, high = tab.js(
            "(() => { const r = document.querySelector(%s).getBoundingClientRect();"
            " return [r.left + scrollX, r.top + scrollY, r.width, r.height]; })()" % json.dumps(of))
        if until:
            high = tab.js("document.querySelector(%s).getBoundingClientRect().bottom + scrollY"
                          % json.dumps(until)) - y + 12
        data = tab.dev.call("Page.captureScreenshot", {
            "format": "png", "captureBeyondViewport": True,
            "clip": {"x": x, "y": y, "width": wide, "height": high, "scale": 1}})["data"]
        (out / f"{name}.png").write_bytes(base64.b64decode(data))
        print(out / f"{name}.png")

    try:
        size(440, 700)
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
        shot("delivered", "#run", until="#run ul.steps")

        # one file is edited, the way a person would
        page = home / "sample-course" / "modules" / "week-1-reeds" / "first-weave.md"
        text = page.read_text(encoding="utf-8").replace("points: 20", "points: 25")
        page.write_text(text + "\nBring a towel. You will get wet.\n", encoding="utf-8")
        tab.js("document.querySelector('#run .actions .btn:last-child')?.click(); scrollTo(0, 0)")
        tab.click("#verdict .eyebrow .btn")                    # Look again
        tab.says("Only Week 1: Reeds and Rivers has changed.")
        # the sorting office, and the first modules of the route under it
        size(1040, 800)
        shot("sorting-office", ".main", until="#row-module\\:week-1-reeds")

        size(440, 700)
        tab.click("#row-module\\:week-1-reeds .row-acts .btn")  # See changes
        tab.wait("!!document.querySelector('#detail table.fields')")
        tab.js("document.querySelector('#detail table.fields').closest('.part').id = 'pictured'")
        shot("see-changes", "#pictured")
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
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT))
