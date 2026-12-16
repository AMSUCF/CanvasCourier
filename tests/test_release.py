"""What a release is made from (tools/release.py): one version number, a
changelog that says something about it, and a zip holding the tool and
nothing private or half-made."""
import importlib.util
import shutil
import stat
import subprocess
import zipfile
from pathlib import Path

import pytest

import courier

ROOT = Path(__file__).resolve().parents[1]


def _tool(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


release = _tool("release")


def test_the_version_is_written_once_and_the_changelog_knows_it():
    assert release.version() == courier.__version__
    assert release.check() == courier.__version__
    assert release.check(f"v{courier.__version__}") == courier.__version__
    said = release.notes()
    assert said and not said.startswith("## ") and "## [" not in said


def test_a_tag_that_is_not_this_version_is_refused():
    with pytest.raises(SystemExit, match="Change one to match the other"):
        release.check("v99.0.0")
    with pytest.raises(SystemExit, match="Change one to match the other"):
        release.check(courier.__version__)                  # the tag starts with a v


def test_a_version_the_changelog_has_not_heard_of_is_refused():
    with pytest.raises(SystemExit, match="CHANGELOG.md says nothing about 99.0.0"):
        release.notes("99.0.0")


def test_the_page_and_canvas_are_told_the_same_version():
    from courier import canvas_client
    assert canvas_client.USER_AGENT.startswith(f"CourseCourier/{courier.__version__} ")


def test_the_command_line_says_its_version(capsys):
    from courier import __main__ as cli
    with pytest.raises(SystemExit) as stop:
        cli.main(["--version"])
    assert stop.value.code == 0
    assert capsys.readouterr().out.strip() == f"Course Courier {courier.__version__}"


@pytest.fixture(scope="module")
def download(tmp_path_factory):
    """The zip, made from the last commit. Skipped where there is no git, or
    this folder is not a repository (an unzipped download, say)."""
    if shutil.which("git") is None:
        pytest.skip("no git here")
    inside = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--verify", "HEAD"],
                            capture_output=True)
    if inside.returncode != 0:
        pytest.skip("not a git repository")
    return zipfile.ZipFile(release.make_zip(tmp_path_factory.mktemp("dist")))


def test_the_download_holds_the_tool_and_nothing_else(download):
    top = f"course-courier-{courier.__version__}/"
    names = download.namelist()
    assert names and all(n.startswith(top) for n in names)
    inside = {n[len(top):] for n in names}
    for wanted in ("README.md", "GUIDE.md", "FORMAT.md", "CHANGELOG.md", "requirements.txt",
                   "start.bat", "start.command", "start.sh", "courier/__main__.py",
                   "courier/gui.html", "courier/doc.html", "sample-course/course.yml",
                   "sample-course/files/basket-anatomy.pdf"):
        assert wanted in inside, wanted
    # what only someone working on the tool needs stays in the repository
    tops = {n.split("/")[0] for n in inside if n}
    assert not tops & {"tests", "tools", "site", ".github", "pytest.ini",
                       "requirements-dev.txt", "RELEASING.md", "CLAUDE.md", "_site", "dist"}
    # and nothing of anybody's own, ever
    for n in inside:
        leaf = n.rstrip("/").rsplit("/", 1)[-1]
        assert leaf not in (".session.json", ".courier-settings.json", ".courier-page.json",
                            ".courier", ".uploads", ".venv", "courses"), n


def test_the_launchers_arrive_ready_to_double_click(download):
    top = f"course-courier-{courier.__version__}/"
    for name in ("start.sh", "start.command"):
        info = download.getinfo(top + name)
        assert stat.S_IMODE(info.external_attr >> 16) & 0o111, f"{name} is not executable"
        assert b"\r" not in download.read(info)
    bat = download.read(top + "start.bat")
    assert b"\r\n" in bat and b"\n" not in bat.replace(b"\r\n", b"")    # Windows line ends


def test_everything_the_tool_reads_at_run_time_is_in_the_download(download):
    """Each file the code opens beside itself is shipped."""
    top = f"course-courier-{courier.__version__}/"
    inside = {n[len(top):] for n in download.namelist()}
    for path in (ROOT / "courier").glob("*"):
        if path.is_file():
            assert f"courier/{path.name}" in inside or path.suffix == ".pyc", path.name
    for doc in ("GUIDE.md", "FORMAT.md", "CHANGELOG.md"):          # the page serves these
        assert doc in inside
