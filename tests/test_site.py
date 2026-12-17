"""The site: what GitHub Pages builds from this repository.

Two kinds of test live here.

The first kind reads the site's own files, and runs anywhere: the addresses
agree with the tool's, nothing at the top of the repository is published by
accident, the front page stays short, what it shows is the tool's own, and
nothing is fetched from another site.

The second kind builds the site the way GitHub does (Jekyll, with GitHub's
own settings, from site/Gemfile) and looks at what comes out: every link
leads somewhere, and the Download box never offers what does not exist.
Those need Ruby and `bundle install` (see RELEASING.md); without them they
are skipped, unless REQUIRE_JEKYLL is set, as it is where GitHub runs them.
"""
import importlib.util
import os
import re
import shutil
import struct
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

import pytest
import yaml

import courier

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
CONFIG = yaml.safe_load((ROOT / "_config.yml").read_text(encoding="utf-8"))
# Where the site lives, and which repository it is: GitHub works both out
# while it builds the site. Here they come from the tool's own addresses.
BASE = urlsplit(courier.HOMEPAGE).path               # /NAME/: where the site sits on its host
REPOSITORY = urlsplit(courier.RELEASES).path.strip("/").removesuffix("/releases")   # OWNER/NAME

spec = importlib.util.spec_from_file_location("site_art", ROOT / "tools" / "site_art.py")
site_art = importlib.util.module_from_spec(spec)
spec.loader.exec_module(site_art)


def sources():
    """The files the site's pages are written in."""
    return [SITE / "index.html", SITE / "404.html",
            *sorted((SITE / "_layouts").glob("*.html")),
            *sorted((SITE / "_includes").glob("*.html"))]


# --- without building anything ---------------------------------------------------------------

def test_where_the_site_lives_is_not_written_down():
    """GitHub fills in the site's address from the repository it is building.
    Written out in _config.yml, the address goes stale the day the repository
    is renamed: every page then asks for its stylesheet at the old address,
    and the site loses its look. (It happened.)"""
    for key in ("url", "baseurl", "repository", "source_url"):
        assert key not in CONFIG, f"_config.yml sets `{key}`: leave it to GitHub"
    owner, name = REPOSITORY.split("/")
    for page in sources():
        text = page.read_text(encoding="utf-8").lower()
        assert name.lower() not in text and f"{owner.lower()}." not in text, \
            f"{page.name} has the repository's address written out"
    # the tool's own copy of the addresses is of one repository, and the guide's is the same
    assert courier.HOMEPAGE == f"https://{owner.lower()}.github.io/{name}/"
    assert courier.RELEASES == f"https://github.com/{REPOSITORY}/releases"
    assert courier.HOMEPAGE in (ROOT / "GUIDE.md").read_text(encoding="utf-8")


def test_nothing_at_the_top_of_the_repository_is_published_by_accident():
    """GitHub publishes whatever it is not told to leave out. So every file
    and folder at the top is either part of the site, or on the list."""
    part_of_the_site = {"_config.yml", "site", *[d["scope"]["path"] for d in CONFIG["defaults"]]}
    left_out = {name.rstrip("/") for name in CONFIG["exclude"]}
    listed = subprocess.run(["git", "-C", str(ROOT), "ls-files"], capture_output=True, text=True)
    if listed.returncode != 0:
        pytest.skip("not a git checkout")
    top = {line.split("/")[0] for line in listed.stdout.splitlines()}
    for name in sorted(top):
        if name.startswith("."):                     # Jekyll leaves dot-files out by itself
            continue
        assert name in part_of_the_site | left_out, \
            f"{name} would be published on the site: add it to `exclude` in _config.yml"
    # and the long pages are the three the tool's own page shows
    from courier import gui
    assert {d["scope"]["path"] for d in CONFIG["defaults"]} == {name for name, _ in gui.DOCS.values()}
    assert [p["url"] for p in CONFIG["long_pages"]] == \
        [d["values"]["permalink"] for d in CONFIG["defaults"]]


def test_the_logo_and_the_pigeon_are_the_tools_own():
    assert site_art.stale() == [], "run: python tools/site_art.py"
    logo = (SITE / "_includes" / "logo.svg").read_text(encoding="utf-8")
    assert logo.startswith('<svg class="logo"') and logo.count("<rect") > 300
    pigeon = (SITE / "pigeon.svg").read_text(encoding="utf-8")
    assert pigeon.startswith("<svg xmlns=") and pigeon.count("<rect") > 100


def test_the_front_page_is_four_windows():
    """What it is, how it works, what to know first, how to get it. The
    page was once eleven windows and said most things twice; before adding
    one, see whether it belongs in the Guide instead."""
    front = (SITE / "index.html").read_text(encoding="utf-8")
    titles = re.findall(r'<div class="win-title"><h2 id="[a-z-]+">([^<]+)</h2>', front)
    assert titles == ["What is this?", "How it works", "Good to know", "Download"]
    assert len(re.findall(r'<section class="win\b', front)) == len(titles)
    # the download is offered in one place, and one big button leads to it
    assert front.count("{% include download.html %}") == 1
    assert front.count('id="download"') == 1 and front.count('href="#download"') == 1


def test_what_the_front_page_shows_is_the_tools_own():
    """The stamps are named as the tool names them, and the file it shows
    is the sample course's own."""
    front = (SITE / "index.html").read_text(encoding="utf-8")
    page = (ROOT / "courier" / "gui.html").read_text(encoding="utf-8")
    names = dict(re.findall(r"(\w+): '([^']+)'", re.search(r"const STATUS = \{(.*?)\};", page).group(1)))
    stamps = dict(re.findall(r'<span class="stamp (\w+)">([^<]+)</span>', front))
    assert stamps == {kind: names[kind] for kind in ("same", "changed", "new")}

    name = re.search(r'<figure class="notepad">\s*<figcaption>([^<]+)</figcaption>', front).group(1)
    shown = re.search(r'<pre class="file">(.*?)</pre>', front, re.S).group(1)
    real = next((ROOT / "sample-course").rglob(name)).read_text(encoding="utf-8")
    _, settings, words = shown.split("---\n")
    for line in settings.splitlines():
        assert any(r.startswith(line) for r in real.splitlines()), f"{name} has no line: {line}"
    assert " ".join(words.split()) in " ".join(real.split())


def test_nothing_is_fetched_from_anywhere_else():
    for page in sources():
        text = page.read_text(encoding="utf-8")
        for tag in re.findall(r"<(?:script|link|img|iframe|source|video|audio)\b[^>]*>", text):
            if tag.startswith("<link") and 'rel="stylesheet"' not in tag and 'rel="icon"' not in tag:
                continue
            for address in re.findall(r'(?:src|href)="([^"]*)"', tag):
                assert not re.match(r"(?:[a-z]+:)?//", address), f"{page.name}: {tag}"
    css = (SITE / "style.css").read_text(encoding="utf-8")
    assert "@import" not in css and "url(" not in css


def test_pictures_are_the_size_the_page_says():
    """The width and height written on each <img> are the picture's own, so
    the page does not jump as pictures arrive."""
    front = (SITE / "index.html").read_text(encoding="utf-8")
    seen = 0
    for name, wide, high in re.findall(
            r"<img src=\"\{\{ '/site/img/([a-z-]+\.png)' \| relative_url \}\}\" "
            r'width="(\d+)" height="(\d+)"', front):
        data = (SITE / "img" / name).read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n", name
        assert struct.unpack(">II", data[16:24]) == (int(wide), int(high)), name
        seen += 1
    assert seen == front.count("<img ") == 3
    # and no picture is kept that the page does not show
    assert {p.name for p in (SITE / "img").iterdir()} == \
        set(re.findall(r"/site/img/([a-z-]+\.png)", front))
    for tag in re.findall(r"<img\b[^>]*>", front):
        assert re.search(r'alt="[^"]{20,}"', tag), tag           # each says what it shows


# --- built the way GitHub builds it ----------------------------------------------------------

def _bundle():
    """The `bundle` command, if this computer can build the site with it."""
    exe = shutil.which("bundle")
    if exe:
        env = {**os.environ, "BUNDLE_GEMFILE": str(SITE / "Gemfile")}
        try:
            if subprocess.run([exe, "check"], cwd=SITE, env=env, capture_output=True,
                              timeout=120).returncode == 0:
                return exe
        except (OSError, subprocess.TimeoutExpired):
            pass
    if os.environ.get("REQUIRE_JEKYLL"):
        pytest.fail("REQUIRE_JEKYLL is set, but `bundle check` in site/ does not pass")
    pytest.skip("building the site needs Ruby and `bundle install` in site/ (RELEASING.md)")


def release(tag, published, *zips, draft=False, prerelease=False):
    """A release, as GitHub describes one to the site while building it."""
    return {"tag_name": tag, "draft": draft, "prerelease": prerelease, "published_at": published,
            "assets": [{"name": name, "browser_download_url":
                        f"{courier.RELEASES}/download/{tag}/{name}"} for name in zips]}


def build(out: Path, releases: list, home: str = courier.HOMEPAGE,
          repository: str = REPOSITORY) -> Path:
    """The site, built into `out` as GitHub Pages builds it, for a
    repository with these releases. `home` and `repository` are where the
    site lives and which repository it is, as GitHub fills them in."""
    bundle = _bundle()
    where = urlsplit(home)
    pretend = out.parent / f"{out.name}.yml"
    pretend.write_text(yaml.safe_dump({
        "url": f"{where.scheme}://{where.netloc}", "baseurl": where.path.rstrip("/"),
        "repository": repository, "github": {"releases": releases}}), encoding="utf-8")
    # Started from site/, where the Gemfile is: that is what makes Jekyll
    # load GitHub's own settings (the github-pages gem).
    # Left to itself, the build asks GitHub about the repository's releases.
    # Here it is given an address where nobody answers, so that what it
    # knows is only what this test told it, with or without a connection.
    env = {**os.environ, "JEKYLL_ENV": "production", "BUNDLE_GEMFILE": str(SITE / "Gemfile"),
           "PAGES_API_URL": "http://127.0.0.1:9", "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"}
    for name in ("JEKYLL_GITHUB_TOKEN", "PAGES_REPO_NWO"):
        env.pop(name, None)
    done = subprocess.run(
        [bundle, "exec", "jekyll", "build", "--safe", "--source", str(ROOT),
         "--destination", str(out), "--config", f"{ROOT / '_config.yml'},{pretend}"],
        cwd=SITE, capture_output=True, text=True, timeout=600, env=env)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "Liquid" not in done.stdout + done.stderr, done.stdout + done.stderr
    return out


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    return build(tmp_path_factory.mktemp("site") / "out",
                 [release("v1.2.3", "2026-03-01T00:00:00Z", "course-courier-1.2.3.zip")])


def pages(site):
    return sorted(site.rglob("*.html"))


def test_only_the_site_is_published(site):
    assert {p.name for p in site.iterdir()} == \
        {"index.html", "404.html", "guide", "format", "changes", "site"}
    made = {p.relative_to(site).as_posix() for p in site.rglob("*") if p.is_file()}
    assert made == {"index.html", "404.html", "guide/index.html", "format/index.html",
                    "changes/index.html", "site/style.css", "site/pigeon.svg",
                    *[f"site/img/{p.name}" for p in (SITE / "img").iterdir()]}
    for page in pages(site):
        text = page.read_text(encoding="utf-8")
        assert "{{" not in text and "{%" not in text, page       # nothing left unfilled
        assert text.startswith("<!doctype html>") and '<html lang="en">' in text
        assert "Liquid error" not in text


def test_the_long_pages_are_the_tools_own_files(site):
    guide = (site / "guide" / "index.html").read_text(encoding="utf-8")
    assert '<h2 id="start-it-up">Start it up</h2>' in guide
    assert "<title>Course Courier: The Guide</title>" in guide
    # links between the Markdown files become links between the pages
    assert f'href="{BASE}format/"' in guide and f'href="{BASE}changes/"' in guide
    assert "FORMAT.md" not in re.sub(r"<footer.*", "", guide.split("<article")[1], flags=re.S)
    assert "<table>" in (site / "format" / "index.html").read_text(encoding="utf-8")
    changes = (site / "changes" / "index.html").read_text(encoding="utf-8")
    assert f"[{courier.__version__}]</h2>" in changes
    assert re.search(r'aria-current="page">What(\'|&#39;)s new</a>', changes)


def test_the_long_pages_say_what_the_tools_own_pages_say(site):
    """GitHub turns the Markdown into a page with one program, the tool with
    another. Whatever they do differently must not change the words."""
    from courier import gui

    def words(page):
        """What a page says, letter for letter. The spaces are left out:
        GitHub colours the examples, which cuts them into pieces."""
        inside = page.split("<article", 1)[1].split(">", 1)[1].split("</article>")[0]
        inside = re.sub(r"<[^>]+>", "", inside)
        for entity, char in (("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'), ("&#39;", "'"),
                             ("&#x27;", "'"), ("&amp;", "&")):
            inside = inside.replace(entity, char)
        return "".join(inside.split())

    for where, (name, title) in gui.DOCS.items():
        tools = gui._doc_html(name, title, "nonce").decode("utf-8")
        sites = (site / where.strip("/") / "index.html").read_text(encoding="utf-8")
        ours, theirs = words(tools), words(sites)
        at = next((i for i, (a, b) in enumerate(zip(ours, theirs)) if a != b),
                  min(len(ours), len(theirs)))
        assert ours == theirs, (f"{name}: the tool says ...{ours[max(0, at - 60):at + 60]!r}... "
                                f"where the site says ...{theirs[max(0, at - 60):at + 60]!r}...")


def test_every_link_and_picture_on_the_site_leads_somewhere(site):
    ids = {p: set(re.findall(r'\bid="([^"]+)"', p.read_text(encoding="utf-8")))
           for p in pages(site)}
    checked = 0
    for page in pages(site):
        text = page.read_text(encoding="utf-8")
        for target in re.findall(r'(?:href|src)="([^"]*)"', text):
            if re.match(r"[a-z][a-z0-9+.-]*:", target):         # https:, mailto:, canvas:
                continue
            path, _, anchor = target.partition("#")
            if path.startswith(BASE):
                found = site / path[len(BASE):]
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


def test_the_lost_page_finds_its_way_from_any_depth(site):
    lost = (site / "404.html").read_text(encoding="utf-8")
    for target in re.findall(r'(?:href|src)="([^"]*)"', lost):
        assert target.startswith(BASE), target


def test_renaming_the_repository_moves_every_link_with_it(tmp_path):
    """Nothing on the site remembers the repository's name: built for a
    repository called something else, every page asks for its stylesheet,
    its pictures and its other pages under the new name."""
    out = build(tmp_path / "out", [], home="https://someone.example/Another-Name/",
                repository="someone/Another-Name")
    for page in pages(out):
        text = page.read_text(encoding="utf-8")
        assert '<link rel="stylesheet" href="/Another-Name/site/style.css">' in text, page
        for target in re.findall(r'(?:href|src)="(/[^"]*)"', text):
            assert target.startswith("/Another-Name/"), f"{page.relative_to(out)}: {target}"
        # (the guide's own words name the site, as they must inside the tool: not those)
        frame = re.sub(r"<article.*?</article>", "", text, flags=re.S)
        assert BASE not in frame and REPOSITORY not in frame, page
    front = (out / "index.html").read_text(encoding="utf-8")
    assert 'href="https://github.com/someone/Another-Name"' in front
    assert 'href="https://github.com/someone/Another-Name/issues"' in front
    assert 'content="https://someone.example/Another-Name/"' in front        # og:url
    guide = (out / "guide" / "index.html").read_text(encoding="utf-8")
    assert 'href="https://github.com/someone/Another-Name/blob/main/GUIDE.md"' in guide


def test_the_download_box_offers_the_newest_release(site):
    front = (site / "index.html").read_text(encoding="utf-8")
    zip_ = f'href="{courier.RELEASES}/download/v1.2.3/course-courier-1.2.3.zip"'
    assert front.count(zip_) == 1                               # offered once
    assert "Download Course Courier 1.2.3" in front
    assert "still being packed" not in front
    assert urlsplit(courier.RELEASES).path in front


def test_with_no_release_yet_the_site_says_so(tmp_path):
    front = (build(tmp_path / "out", []) / "index.html").read_text(encoding="utf-8")
    assert front.count("The first release is still being packed.") == 1
    assert "/download/" not in front and '.zip"' not in front


def test_only_a_published_release_with_its_own_zip_is_offered(tmp_path):
    """A release someone made by hand, with nothing attached; one whose tag
    is not a version; a draft; a pre-release: none of them is a download.
    Of the ones that are, the last one published wins, whatever the order
    GitHub lists them in."""
    out = build(tmp_path / "out", [
        release("v", "2026-06-01T00:00:00Z", "course-courier-0.1.0.zip"),
        release("v9.0", "2026-05-01T00:00:00Z"),
        release("v1.2", "2026-01-01T00:00:00Z", "course-courier-1.2.zip"),
        release("v1.10.1", "2026-02-01T00:00:00Z", "notes.txt", "course-courier-1.10.1.zip"),
        release("v8.0", None, "course-courier-8.0.zip", draft=True),
        release("v7.0", "2026-04-01T00:00:00Z", "course-courier-7.0.zip", prerelease=True),
    ])
    front = (out / "index.html").read_text(encoding="utf-8")
    assert "Download Course Courier 1.10.1" in front
    offered = set(re.findall(r'href="[^"]*/download/([^"/]+)/[^"]*\.zip"', front))
    assert offered == {"v1.10.1"}

    out = build(tmp_path / "none", [release("v", "2026-06-01T00:00:00Z", "course-courier-0.1.0.zip"),
                                     release("v1.0", "2026-06-02T00:00:00Z")])
    assert "The first release is still being packed." in (out / "index.html").read_text("utf-8")
