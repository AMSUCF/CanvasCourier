# Course Courier

*~\*~ Your course files, flown to Canvas by carrier pigeon ~\*~*

Write a Canvas course as a folder of plain text files. Course Courier shows
you, module by module, what has changed since Canvas last saw it, and sends
one module, just what changed, or the entire course. It can also turn a
course that is already in Canvas into such a folder.

No API token: you sign in to Canvas in an ordinary browser window, and the
tool works as you while it is running. The sign-in is held in memory only
and written nowhere, unless you tick **Stay signed in**.

**The site, with pictures: <https://amsucf.github.io/CanvasCourier/>**

## Get it

Download the newest zip from the
[site](https://amsucf.github.io/CanvasCourier/#download) or the
[releases page](https://github.com/AMSUCF/CanvasCourier/releases), and unzip
it somewhere you will find it again.

You need **Python 3.11 or newer** and **Chrome or Edge**.

## Start

| On… | Do this |
| --- | --- |
| Windows | Double-click `start.bat` |
| a Mac | Double-click `start.command` |
| Linux, or any terminal | `./start.sh` |

The first start sets itself up (a minute or two); after that the page opens
straight away, with a sample course, *BASK 101: Underwater Basket Weaving*,
ready to poke.

**Read [GUIDE.md](GUIDE.md)** for the tour. It is also on the page itself,
under *The Guide*, and [on the site](https://amsucf.github.io/CanvasCourier/guide/).

## How it treats your Canvas course

- It **never deletes**. (The one exception: a line you take out of a
  module's list is taken out of the module, if this tool put it there. The
  page or assignment itself stays.)
- It **leaves alone anything students can already see**, unless you ask for
  that module by name.
- **Draft never hides**: sending as Draft adds new things unpublished and
  leaves published things published.
- It does not read or touch quizzes, announcements, groups, external tools
  or grades.

## Where things stand

This is new. Everything it does is exercised by its tests against a pretend
Canvas, which is only as good as its author's understanding of the real
one. **Try it on a sandbox course before a live one**, and expect to find
something the pretend Canvas got wrong. When you do,
[say so here](https://github.com/AMSUCF/CanvasCourier/issues): that is how
the pretend Canvas gets better.

Course Courier is not made by, or connected with, Instructure, the makers of
Canvas.

## What is in the download

| | |
| --- | --- |
| `GUIDE.md` | The friendly guide: start here. |
| `FORMAT.md` | Every setting a course folder can have. |
| `CHANGELOG.md` | What is new in each version. |
| `sample-course/` | A pretend course, with notes in every file. |
| `courses/` | Where imported and new courses are put. It appears when you make one. |
| `start.bat`, `start.command`, `start.sh` | Double-click to run. |
| `courier/` | The tool. |

Inside `courier/`:

| File | What it does |
| --- | --- |
| `gui.py`, `gui.html`, `doc.html` | The page, and the small local server behind it. |
| `course.py` | Reads a course folder. |
| `render.py` | Markdown to the HTML Canvas wants; follows links between files. |
| `plan.py` | Works out exactly what would be sent, part by part. |
| `changes.py` | Compares that with what was last sent. |
| `deploy.py` | Sends it. |
| `files.py` | Uploads files, once each. |
| `imscc.py`, `html2md.py` | Turns a Canvas export into a course folder. |
| `browser_login.py`, `canvas_session.py`, `canvas_client.py` | Signing in, and talking to Canvas. |
| `store.py`, `workspace.py`, `fileio.py` | What is remembered, and where. |
| `__main__.py` | The command line (`python -m courier --help`). |

## Private files

Never commit, share or print:

- `.session.json`: your Canvas session, as good as a password while it lasts.
  It exists only while **Stay signed in** is ticked (it is off unless you
  turn it on); otherwise the sign-in is never written to disk.
- `.courier/` inside a course folder: the tool's notes on what it has sent.

Both are in `.gitignore`, and so is `courses/`: your own courses are yours
to keep wherever you like, not part of the tool.

## Working on the tool

This repository holds a few things the download leaves out:

| | |
| --- | --- |
| `tests/` | The tests, and the pretend Canvas they run against (`tests/mock_canvas.py`). |
| `_config.yml`, `site/` | The site. GitHub Pages builds it from `main`; its long pages are `GUIDE.md`, `FORMAT.md` and `CHANGELOG.md` themselves. |
| `tools/site_art.py` | Draws the site's logo and pigeon from the tool's own. |
| `tools/screenshots.py` | Takes the site's pictures again, from the real page. |
| `tools/release.py`, [RELEASING.md](RELEASING.md) | How a new version is made. |
| `.github/workflows/` | The tests on Windows, Mac and Linux; the release; the site. |

```sh
python -m venv .venv
.venv/bin/pip install -r requirements-dev.txt     # Windows: .venv\Scripts\pip
.venv/bin/python -m pytest                        # everything
.venv/bin/python -m pytest -m "not real_browser"  # skip the tests that open Chrome
```

The tests marked `real_browser` drive a real Chrome or Edge, headless,
against the pretend Canvas's sign-in page. Set `CANVAS_BROWSER` to the
browser's path if it is not found.

Nothing in the tests touches the network or a real course.

The tests of the site build it the way GitHub does, which needs Ruby; where
there is none they are skipped. [RELEASING.md](RELEASING.md) says how to
set that up, and how to look at the site before it is published.

## Licence

No licence has been chosen yet.
