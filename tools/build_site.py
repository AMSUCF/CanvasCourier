"""Builds Course Courier's site: the pages at the address in
courier.HOMEPAGE.

    python tools/build_site.py                      into _site/
    python tools/build_site.py OUT --release v0.1.0

The front page is site/index.html. The long pages are the Markdown files
the tool itself shows (GUIDE.md, FORMAT.md) and CHANGELOG.md, poured into
site/page.html, so the site never says something different from the guide
in the download. The logo and the pigeon are drawn from the grids of dots
in courier/gui.html, the same ones the tool's page draws them from.

--release is the tag of the newest release, and decides what the Download
box offers. With none (there is no release yet) it says so, instead of
offering a link that goes nowhere. .github/workflows/site.yml asks GitHub
which release is newest and passes it in.

Nothing on the built pages is fetched from anywhere else.
"""
from __future__ import annotations

import argparse
import html
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from courier import HOMEPAGE, RELEASES, render  # noqa: E402

SITE = ROOT / "site"
REPO = RELEASES.rsplit("/", 1)[0]               # https://github.com/OWNER/NAME
# the long pages: folder on the site -> (file, title, what a search engine shows)
PAGES = {
    "guide": ("GUIDE.md", "The Guide",
              "The friendly guide to Course Courier: starting it, a tour of the page, your "
              "first delivery, importing a course from Canvas, and what is kept where."),
    "format": ("FORMAT.md", "Every setting, explained",
               "The reference for a Course Courier course folder: every file and every "
               "setting."),
    "changes": ("CHANGELOG.md", "What's new",
                "What changed in each release of Course Courier."),
}


# --- pictures made of dots -------------------------------------------------------------------

def _grids() -> tuple[dict, list, dict]:
    """The letters, the pigeon and its colours, as courier/gui.html has them."""
    page = (ROOT / "courier" / "gui.html").read_text(encoding="utf-8")

    def block(name: str, close: str) -> str:
        found = re.search(rf"const {name} = [\[{{](.*?){re.escape(close)};", page, re.S)
        if not found:
            raise SystemExit(f"courier/gui.html no longer has `const {name}`: the site "
                             "draws its logo and pigeon from it")
        return found.group(1)

    letters = dict(re.findall(r"(\w): '([.#]{35})'", block("DOTS", "}")))
    bird = re.findall(r"'([^']+)'", block("BIRD", "]"))
    ink = dict(re.findall(r"(\w): '(#[0-9a-fA-F]{6})'", block("INK", "}")))
    if not letters or not bird or not ink:
        raise SystemExit("the dot grids in courier/gui.html could not be read")
    return letters, bird, ink


def _rect(x: float, y: float, fill: str) -> str:
    return f'<rect x="{x:g}" y="{y:g}" width="1.02" height="1.02" fill="{fill}"/>'


def logo_svg(text: str = "COURSE COURIER") -> str:
    """The name in rainbow dots, with a purple shadow."""
    letters, _, _ = _grids()
    wide = len(text) * 6 - 1
    shadow, lit = [], []
    for n, ch in enumerate(text):
        grid = letters.get(ch)
        for i in range(35 if grid else 0):
            if grid[i] != "#":
                continue
            x, y = n * 6 + i % 5, i // 5
            shadow.append(_rect(x + .6, y + .6, "#5b0a8c"))
            lit.append(_rect(x, y, f"hsl({round(300 * x / wide)}, 100%, {58 - y * 2}%)"))
    return (f'<svg class="logo" viewBox="0 0 {wide + 1} 8" shape-rendering="crispEdges" '
            f'aria-hidden="true" xmlns="http://www.w3.org/2000/svg">'
            f'{"".join(shadow)}{"".join(lit)}</svg>')


def pigeon_svg(standalone: bool = False) -> str:
    """The pixel pigeon. standalone: a file of its own (the site's icon)."""
    _, bird, ink = _grids()
    dots = "".join(_rect(x, y, ink[ch]) for y, line in enumerate(bird)
                   for x, ch in enumerate(line) if ch in ink)
    box = f'viewBox="0 0 {len(bird[0])} {len(bird)}" shape-rendering="crispEdges"'
    if standalone:
        return f'<svg xmlns="http://www.w3.org/2000/svg" {box}>{dots}</svg>\n'
    return (f'<svg class="pigeon" {box} role="img" '
            f'aria-label="A pixel pigeon with a letter in its beak" '
            f'xmlns="http://www.w3.org/2000/svg">{dots}</svg>')


# --- filling in the pages --------------------------------------------------------------------

def fill(template: str, **blanks: str) -> str:
    """The template with each {{name}} filled in. A blank left over, or a
    value nobody asked for, is a mistake."""
    out = template
    for name, value in blanks.items():
        if "{{" + name + "}}" not in out:
            raise SystemExit(f"the template has no {{{{{name}}}}} to fill in")
        out = out.replace("{{" + name + "}}", value)
    left = re.findall(r"\{\{\w+\}\}", out)
    if left:
        raise SystemExit(f"nothing was given for {', '.join(sorted(set(left)))}")
    return out


def download_box(release: str | None) -> str:
    """What the Download box offers: the newest release, or the truth that
    there is none yet."""
    if not release:
        return f'''      <p class="sign cyan">THE FIRST RELEASE IS STILL BEING PACKED.</p>
      <div class="get">
        <a class="btn big" href="{REPO}">See the source on GitHub</a>
        <small>There is nothing to download yet. When there is, it will be here, and on the
          <a href="{RELEASES}">releases page</a>.</small>
      </div>'''
    if not re.fullmatch(r"v\d+\.\d+\.\d+", release):
        raise SystemExit(f"--release should be a tag like v1.2.3, not {release!r}")
    number = release[1:]
    return f'''      <div class="get">
        <a class="btn big primary" href="{RELEASES}/download/{release}/course-courier-{number}.zip">Download Course Courier {number} <span aria-hidden="true">⇩</span></a>
        <small>A small zip file. <a href="changes/">What is new in it</a> ·
          <a href="{RELEASES}">every release</a></small>
      </div>'''


def markdown_page(folder: str) -> str:
    """One of the Markdown files, as a page of the site."""
    from markdown_it import MarkdownIt
    source, title, description = PAGES[folder]
    text = (ROOT / source).read_text(encoding="utf-8")
    body = MarkdownIt("commonmark", {"html": False}).enable("table").render(text)
    body = render._heading_ids(body)
    here = {name: f"../{where}/" for where, (name, _, _) in PAGES.items()}

    def link(m: re.Match) -> str:
        target, anchor = m.group(1), m.group(2) or ""
        if urlsplit(target).scheme or target.startswith(("#", "/")) or not target:
            return m.group(0)
        # another of the long pages, or else a file in the repository
        where = here.get(target.removeprefix("./")) or f"{REPO}/blob/main/{target}"
        return f'href="{where}{anchor}"'

    body = re.sub(r'href="([^"#]*)(#[^"]*)?"', link, body)
    menu = "".join(
        f'<a href="../{where}/"{" aria-current=" + chr(34) + "page" + chr(34) if where == folder else ""}>'
        f'{html.escape(label)}</a>' for where, (_, label, _) in PAGES.items())
    menu = '<a href="../">Front page</a>' + menu
    return fill((SITE / "page.html").read_text(encoding="utf-8"),
                title=html.escape(title), description=html.escape(description, quote=True),
                source=source, menu=menu, body=body, repo=REPO,
                pigeon=pigeon_svg(), logo=logo_svg())


def build(out: Path, release: str | None = None) -> Path:
    """Write the whole site into `out` (emptied first)."""
    out = Path(out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / "index.html").write_text(
        fill((SITE / "index.html").read_text(encoding="utf-8"), home=HOMEPAGE, repo=REPO,
             pigeon=pigeon_svg(), logo=logo_svg(), download=download_box(release)),
        encoding="utf-8")
    for folder in PAGES:
        (out / folder).mkdir()
        (out / folder / "index.html").write_text(markdown_page(folder), encoding="utf-8")
    base = urlsplit(HOMEPAGE).path                  # /NAME/: where the site sits on its host
    (out / "404.html").write_text(
        fill((SITE / "404.html").read_text(encoding="utf-8"), base=base,
             pigeon=pigeon_svg(), logo=logo_svg()), encoding="utf-8")
    (out / "pigeon.svg").write_text(pigeon_svg(standalone=True), encoding="utf-8")
    shutil.copy(SITE / "style.css", out / "style.css")
    shutil.copytree(SITE / "img", out / "img")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", nargs="?", default=str(ROOT / "_site"))
    ap.add_argument("--release", default="",
                    help="the newest release's tag, such as v0.1.0 (none: say there is "
                         "no release yet)")
    args = ap.parse_args(argv)
    print(build(Path(args.out), args.release.strip() or None))
    return 0


if __name__ == "__main__":
    sys.exit(main())
