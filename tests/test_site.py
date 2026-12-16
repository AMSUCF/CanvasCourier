"""The site (tools/build_site.py): it builds, every link on it leads
somewhere, it fetches nothing from anywhere else, and its Download box
never offers what does not exist."""
import importlib.util
import re
import struct
from pathlib import Path

import pytest

import courier

ROOT = Path(__file__).resolve().parents[1]

spec = importlib.util.spec_from_file_location("build_site", ROOT / "tools" / "build_site.py")
build_site = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_site)


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    return build_site.build(tmp_path_factory.mktemp("site") / "out", release="v1.2.3")


def pages(site):
    return sorted(site.rglob("*.html"))


def test_the_pages_are_all_there(site):
    made = {p.relative_to(site).as_posix() for p in site.rglob("*") if p.is_file()}
    for wanted in ("index.html", "guide/index.html", "format/index.html", "changes/index.html",
                   "404.html", "style.css", "pigeon.svg", "img/sorting-office.png"):
        assert wanted in made, wanted
    for page in pages(site):
        text = page.read_text(encoding="utf-8")
        assert not re.search(r"\{\{\w+\}\}", text), page          # no blank left unfilled
        assert text.startswith("<!doctype html>") and '<html lang="en">' in text


def test_the_long_pages_are_the_tools_own_files(site):
    guide = (site / "guide" / "index.html").read_text(encoding="utf-8")
    assert '<h2 id="start-it-up">Start it up</h2>' in guide
    assert "<title>Course Courier: The Guide</title>" in guide
    # links between the Markdown files become links between the pages
    assert 'href="../format/"' in guide and 'href="../changes/"' in guide
    assert "FORMAT.md" not in re.sub(r"<footer.*", "", guide.split("<article")[1], flags=re.S)
    assert "<table>" in (site / "format" / "index.html").read_text(encoding="utf-8")
    changes = (site / "changes" / "index.html").read_text(encoding="utf-8")
    assert f"[{courier.__version__}]</h2>" in changes


def test_every_link_and_picture_on_the_site_leads_somewhere(site):
    ids = {p: set(re.findall(r'\bid="([^"]+)"', p.read_text(encoding="utf-8")))
           for p in pages(site)}
    base = build_site.urlsplit(courier.HOMEPAGE).path
    checked = 0
    for page in pages(site):
        text = page.read_text(encoding="utf-8")
        for target in re.findall(r'(?:href|src)="([^"]*)"', text):
            if re.match(r"[a-z][a-z0-9+.-]*:", target):         # https:, mailto:, canvas:
                continue
            path, _, anchor = target.partition("#")
            if path.startswith(base):                           # the lost-page page's links
                found = site / path[len(base):]
            elif path:
                found = (page.parent / path).resolve()
            else:
                found = page
            if found.is_dir():
                found = found / "index.html"
            assert found.is_file(), f"{page.relative_to(site)}: {target} is not on the site"
            if anchor and found.suffix == ".html":
                assert anchor in ids[found], f"{page.relative_to(site)}: {target} has no #{anchor}"
            checked += 1
    assert checked > 60


def test_nothing_is_fetched_from_anywhere_else(site):
    for page in pages(site):
        text = page.read_text(encoding="utf-8")
        for tag in re.findall(r"<(?:script|link|img|iframe|source|video|audio)\b[^>]*>", text):
            if tag.startswith("<link") and 'rel="stylesheet"' not in tag and 'rel="icon"' not in tag:
                continue
            for address in re.findall(r'(?:src|href)="([^"]*)"', tag):
                assert not re.match(r"(?:[a-z]+:)?//", address), f"{page.name}: {tag}"
    css = (site / "style.css").read_text(encoding="utf-8")
    assert "@import" not in css and "url(" not in css


def test_the_download_box_offers_the_newest_release(site):
    front = (site / "index.html").read_text(encoding="utf-8")
    assert (f'href="{courier.RELEASES}/download/v1.2.3/course-courier-1.2.3.zip"' in front)
    assert "Download Course Courier 1.2.3" in front
    assert "STILL BEING PACKED" not in front


def test_with_no_release_yet_the_site_says_so(tmp_path):
    out = build_site.build(tmp_path / "out")
    front = (out / "index.html").read_text(encoding="utf-8")
    assert "THE FIRST RELEASE IS STILL BEING PACKED." in front
    assert "/download/" not in front and ".zip\"" not in front


def test_a_release_tag_that_is_not_one_is_refused(tmp_path):
    with pytest.raises(SystemExit, match="a tag like v1.2.3"):
        build_site.build(tmp_path / "out", release="latest")


def test_the_logo_and_the_pigeon_are_the_tools_own(site):
    front = (site / "index.html").read_text(encoding="utf-8")
    logo = re.search(r'<svg class="logo".*?</svg>', front, re.S).group(0)
    assert logo.count("<rect") > 300                            # the dotted letters, twice
    pigeon = (site / "pigeon.svg").read_text(encoding="utf-8")
    assert pigeon.startswith("<svg xmlns=") and pigeon.count("<rect") > 100


def test_pictures_are_the_size_the_page_says(site):
    """The width and height written on each <img> are the picture's own, so
    the page does not jump as pictures arrive."""
    front = (site / "index.html").read_text(encoding="utf-8")
    seen = 0
    for src, wide, high in re.findall(
            r'<img src="([^"]+)" width="(\d+)" height="(\d+)"', front):
        data = (site / src).read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n", src
        assert struct.unpack(">II", data[16:24]) == (int(wide), int(high)), src
        seen += 1
    assert seen == front.count("<img ") == 4
    for tag in re.findall(r"<img\b[^>]*>", front):
        assert re.search(r'alt="[^"]{20,}"', tag), tag           # each says what it shows


def test_the_site_and_the_tool_name_the_same_addresses(site):
    front = (site / "index.html").read_text(encoding="utf-8")
    assert f'content="{courier.HOMEPAGE}"' in front
    assert courier.HOMEPAGE.rstrip("/").rsplit("/", 1)[-1] == \
        courier.RELEASES.rstrip("/").rsplit("/", 2)[-2]           # one repository
    assert courier.HOMEPAGE in (ROOT / "GUIDE.md").read_text(encoding="utf-8")
