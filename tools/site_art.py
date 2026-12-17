"""Draws the site's logo and pigeon from the tool's own grids of dots.

    python tools/site_art.py            write the files
    python tools/site_art.py --check    say whether they are up to date

The tool's page (courier/gui.html) draws its name and its pigeon from small
grids of dots, in its script. The site cannot run that script while GitHub
builds it, so the same pictures are kept as ready-made files:

    site/_includes/logo.svg     the name, in rainbow dots
    site/_includes/pigeon.svg   the pigeon, for the top of each page
    site/_includes/zero.svg     one lit 0, for the front page's counter
    site/pigeon.svg             the pigeon again, as the site's icon

Run this again if the grids in courier/gui.html ever change.
tests/test_site.py fails when the files and the grids disagree.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"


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
        return f'<svg xmlns="http://www.w3.org/2000/svg" {box}>{dots}</svg>'
    return (f'<svg class="pigeon" {box} role="img" '
            f'aria-label="A pixel pigeon with a letter in its beak" '
            f'xmlns="http://www.w3.org/2000/svg">{dots}</svg>')


def digit_svg(digit: str = "0") -> str:
    """One lit digit of a counter, like the tool's "Parcels delivered"."""
    letters, _, _ = _grids()
    grid = letters[digit]
    dots = "".join(_rect(i % 5, i // 5, "#39ff14") for i in range(35) if grid[i] == "#")
    return (f'<svg viewBox="0 0 5 7" shape-rendering="crispEdges" aria-hidden="true" '
            f'xmlns="http://www.w3.org/2000/svg">{dots}</svg>')


def drawings() -> dict[Path, str]:
    """Each file this makes, and what belongs in it."""
    return {
        SITE / "_includes" / "logo.svg": logo_svg() + "\n",
        SITE / "_includes" / "pigeon.svg": pigeon_svg() + "\n",
        SITE / "_includes" / "zero.svg": digit_svg("0") + "\n",
        SITE / "pigeon.svg": pigeon_svg(standalone=True) + "\n",
    }


def stale() -> list[Path]:
    """The files that are missing, or no longer match the grids."""
    return [path for path, wanted in drawings().items()
            if not path.is_file() or path.read_text(encoding="utf-8") != wanted]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true",
                    help="change nothing; say whether the files are up to date")
    args = ap.parse_args(argv)
    if args.check:
        old = stale()
        for path in old:
            print(f"out of date: {path.relative_to(ROOT).as_posix()}")
        return 1 if old else 0
    for path, wanted in drawings().items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(wanted, encoding="utf-8", newline="\n")
        print(path.relative_to(ROOT).as_posix())
    return 0


if __name__ == "__main__":
    sys.exit(main())
