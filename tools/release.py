"""What a release of Course Courier is made from.

    python tools/release.py check          the version and the changelog agree
    python tools/release.py check v1.0     ... and so does this tag
    python tools/release.py notes          this version's part of CHANGELOG.md
    python tools/release.py zip [FOLDER]   course-courier-X.Y.zip (default: dist/)

The version is written once, in courier/__init__.py. The zip is what people
download: the tool, its guide and the sample course, with a folder named
after the version at the top. It is made by `git archive`, so it holds only
what is committed (never a sign-in, a settings file or anyone's course), and
it leaves out what .gitattributes marks `export-ignore`: the tests, this
folder, the site and the other things only someone working on the tool
needs.

RELEASING.md has the steps; .github/workflows/release.yml runs them.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "course-courier"
VERSION = r"\d+\.\d+(\.\d+)?"                      # 1.2, or 1.2.1


def version() -> str:
    """The number in courier/__init__.py, read without importing the tool."""
    text = (ROOT / "courier" / "__init__.py").read_text(encoding="utf-8")
    found = re.search(r'^__version__ = "([^"]+)"$', text, re.M)
    if not found:
        raise SystemExit("courier/__init__.py has no line like: __version__ = \"1.2\"")
    number = found.group(1)
    if not re.fullmatch(VERSION, number):
        raise SystemExit(f"The version should be two or three numbers, like 1.2 or 1.2.1, "
                         f"not {number!r}")
    return number


def notes(number: str | None = None) -> str:
    """What CHANGELOG.md says about this version: the text under its
    `## [X.Y.Z]` heading, up to the next version's."""
    number = number or version()
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    found = re.search(rf"^## \[{re.escape(number)}\][^\n]*\n(.*?)(?=^## \[|\Z)", text,
                      re.M | re.S)
    body = found.group(1).strip() if found else ""
    if not body:
        raise SystemExit(f"CHANGELOG.md says nothing about {number}: add a section headed "
                         f"## [{number}] and say what is new.")
    return body


def check(tag: str | None = None) -> str:
    """The version, once the changelog (and the tag, if given) agree with it."""
    number = version()
    notes(number)
    if tag and tag != f"v{number}":
        raise SystemExit(f"The tag is {tag}, but courier/__init__.py says the version is "
                         f"{number}: the tag for that is v{number}. Change one to match the "
                         f"other. (RELEASING.md has the steps.)")
    return number


def make_zip(folder: Path) -> Path:
    """The download, made from the last commit."""
    number = version()
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / f"{NAME}-{number}.zip"
    try:
        subprocess.run(["git", "-C", str(ROOT), "archive", "--format=zip",
                        "--worktree-attributes", f"--prefix={NAME}-{number}/",
                        "-o", str(out.resolve()), "HEAD"], check=True)
    except (OSError, subprocess.CalledProcessError) as e:
        raise SystemExit(f"Could not make the zip (this needs git, and a commit to make it "
                         f"from): {e}")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="the version and the changelog (and a tag) agree")
    c.add_argument("tag", nargs="?", default="")
    sub.add_parser("notes", help="this version's part of the changelog")
    z = sub.add_parser("zip", help="make the download")
    z.add_argument("folder", nargs="?", default="dist")
    args = ap.parse_args(argv)
    if args.cmd == "check":
        print(check(args.tag or None))
    elif args.cmd == "notes":
        print(notes())
    else:
        print(make_zip(Path(args.folder)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
