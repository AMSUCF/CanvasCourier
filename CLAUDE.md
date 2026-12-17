# Course Courier: notes for Claude

The repository is `CanvasCourier` (it was `CanvasManager` at first); the tool
it holds is called **Course Courier** everywhere a person reads (the page,
the guide, the site, the zip).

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
- **One version number**, in `courier/__init__.py`: two numbers, or three
  for a release that only fixes something (`1.0`, `1.1`, `1.1.1`). A release
  needs a matching `## [X.Y]` section in `CHANGELOG.md` and the tag `vX.Y`.
  `RELEASING.md` has the steps; `tools/release.py` and
  `.github/workflows/release.yml` carry them out. Do not tag or release
  unless asked. Releases are usually published by hand on GitHub's Releases
  page; the workflow then attaches the zip, so it must keep working for a
  release that already exists.
- **The download** is `git archive` of the last commit, less whatever
  `.gitattributes` marks `export-ignore`. `tests/test_release.py` checks the
  zip.
- **The site** is built by GitHub Pages itself, from `main` (Settings >
  Pages > Deploy from a branch; Jekyll). There is no build step of ours:
  what is in `main` is what is published. `_config.yml` says what the site
  is made of (`site/`, plus `GUIDE.md`, `FORMAT.md` and `CHANGELOG.md` as
  its long pages: change those, not copies) and, under `exclude`, what is
  not. **A new file or folder at the top of the repository needs a line in
  `exclude`** (or it is published) and, if the download should not carry
  it, in `.gitattributes`. `tests/test_site.py` checks both, builds the
  site with GitHub's own gems (`site/Gemfile`; skipped without Ruby, never
  on GitHub) and follows every link. Its Liquid must stay within what
  GitHub Pages runs (Jekyll 3, the whitelisted plugins, no custom ones).
  The Download box is worked out at build time from the repository's
  releases, so the Release workflow ends by asking Pages for a rebuild;
  `rebuild-site.yml` does only that, for running by hand.
- **The site's address is never written down.** `_config.yml` has no `url`,
  `baseurl` or `repository`, and the pages use `relative_url` and
  `site.github.repository_url`: GitHub fills these in from the repository
  it is building. When they were written out, renaming the repository left
  every page asking for its stylesheet at the old address. Only the tool's
  own `HOMEPAGE` and `RELEASES` (`courier/__init__.py`) name the
  repository, with the links in `README.md`, `GUIDE.md` and `RELEASING.md`.
- **The site looks like the tool**: the same fonts, colours, windows,
  signs and stamps as `courier/gui.html`. When the page's look changes,
  change `site/style.css` with it, take the pictures again
  (`tools/screenshots.py`) and redraw the logo if its dots changed
  (`tools/site_art.py`).
- **The site's front page stays short**: four windows (what it is, how it
  works, what to know first, how to get it), each fact said once, one
  place to download. It was once eleven windows and confusing. Detail
  belongs in `GUIDE.md`. Its pictures are close-ups of parts of the tool's
  page, never the whole page: a picture with a second logo and menu in it
  reads as a page inside a page.
- **Launchers.** `start.bat` keeps CRLF line endings, `start.sh` and
  `start.command` LF and their executable bit. The launchers and the tool
  itself use only Python and what `requirements.txt` lists.
