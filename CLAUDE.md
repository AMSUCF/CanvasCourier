# Course Courier: notes for Claude

The repository is `CanvasManager`; the tool it holds is called **Course
Courier** everywhere a person reads (the page, the guide, the site, the zip).

- **What it is.** A local web page (`courier/gui.py`, `courier/gui.html`)
  over one pipeline: course folder → `course.load` → `render` → `plan` →
  `changes` → `deploy.send`. Read `README.md` and `GUIDE.md` before changing
  how any of it behaves; `FORMAT.md` is the reference for course folders.
- **Canvas sign-in.** There is no API token. The tool opens a Chrome/Edge
  window for the person to sign in (`courier/browser_login.py`), then works
  on that session's cookies plus Canvas's CSRF header
  (`courier/canvas_client.py`). The session is held in the running
  program's memory only (`courier/canvas_session.py`) and must not be
  written to disk by default. Only the page's **Stay signed in** box saves
  it, to `.session.json`.
- **Private files.** `.session.json`, `.courier/`, `.courier-settings.json`,
  `.courier-page.json`, `.uploads/` and `courses/` are gitignored. Never
  commit them, print them or copy them elsewhere. A session file is as
  secret as a password.
- **Promises the tool keeps.** It never deletes from Canvas; it leaves alone
  what students can already see unless asked for that module by name; Draft
  never hides. A change that weakens one of these needs the person's say-so
  and a line in `CHANGELOG.md`.
- **Anything new the deployer sends** must be added to the snapshot in
  `courier/changes.py`, or the page will not notice it changing.
- **The page.** Late-90s homepage look on a modern, responsive, accessible
  base. System fonts only; nothing is fetched from another site (the page's
  content-security policy forbids it, and so do the site's tests). Calm mode
  must keep working. Words on the page are plain and for teachers, not
  programmers.
- **Tests.** `python -m pytest` (needs `requirements-dev.txt`). They run
  against a pretend Canvas, `tests/mock_canvas.py`; nothing touches the
  network or a real course. Those marked `real_browser` open the local
  Chrome/Edge headless (`-m "not real_browser"` leaves them out;
  `CANVAS_BROWSER` names the browser if it is not found). The pretend Canvas
  is only as good as our understanding of the real one: when the two
  differ, fix the pretend one and add a test.
- **One version number**, in `courier/__init__.py`. A release needs a
  matching `## [X.Y.Z]` section in `CHANGELOG.md`. `RELEASING.md` has the
  steps; `tools/release.py` and `.github/workflows/release.yml` carry them
  out. Do not tag or release unless asked.
- **The download** is `git archive` of the last commit, less whatever
  `.gitattributes` marks `export-ignore`. A new top-level file or folder
  that people who only use the tool do not need gets a line there;
  `tests/test_release.py` checks the zip.
- **The site** (`site/`, built by `tools/build_site.py`, published by
  `.github/workflows/site.yml`) takes its long pages from `GUIDE.md`,
  `FORMAT.md` and `CHANGELOG.md`: change those, not copies. Its pictures
  come from `tools/screenshots.py`; take them again when the page's look
  changes. `tests/test_site.py` checks every link.
- **Launchers.** `start.bat` keeps CRLF line endings, `start.sh` and
  `start.command` LF and their executable bit. The launchers and the tool
  itself use only Python and what `requirements.txt` lists.
