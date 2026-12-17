# Making a release

A release is a numbered version that people can download: a zip on the
[releases page](https://github.com/AMSUCF/CanvasCourier/releases), offered by
the big yellow button on the [site](https://amsucf.github.io/CanvasCourier/).

## Once

1. **The site.** In the repository's *Settings → Pages*, under *Build and
   deployment*: **Source: Deploy from a branch**, **Branch: main**, folder
   **/ (root)**. GitHub then builds the site by itself each time `main`
   changes. (This is how it is set now. Leave it there: the site is made
   for exactly this setting.)
2. **Choose a licence**, and add it as `LICENSE`. There is none yet, and a
   release is the moment people start copying the code.

## Each release

1. **Pick the number.** Two numbers, `X.Y`: `Y` goes up for something new,
   `X` when course folders that worked before need changing. A release that
   only fixes something adds a third: `X.Y.1`.
2. **Write it down in two places**, and commit to `main`:
   - `courier/__init__.py`: `__version__ = "X.Y"`
   - `CHANGELOG.md`: a new section at the top, headed `## [X.Y]`, saying
     what is new in words a teacher would use. This text becomes the
     release's notes, and the site's *What's new* page.
3. **Wait for the tests** on that commit to go green (*Actions → Tests*).
4. **Release it**, whichever way you like:
   - on GitHub's **Releases** page, *Draft a new release*, with the new tag
     `vX.Y` on `main`, and *Publish*. The title and notes can be left
     empty: the notes are filled in from the changelog;
   - or *Actions → Release → Run workflow*, on `main`;
   - or push a tag: `git tag vX.Y && git push origin vX.Y`.

The tag is always `v` and the number in `courier/__init__.py`. The *Release*
workflow then:

- stops, and says why, if the version, the changelog and the tag disagree,
  or if that version already has its download;
- runs the tests again;
- makes `course-courier-X.Y.zip` and attaches it to the release;
- asks GitHub to build the site again, so its Download button offers it.

**If the tag and the code disagree** (a release was published as `v2.0`
while the code still says `1.3`), the workflow fails and the release has no
download. Nothing is broken: the site goes on offering the last release that
has one. Delete that release *and its tag* on GitHub, set the number (step
2), and publish it again.

**Taking a release back.** Deleting a release on GitHub leaves its tag
behind, and the tag is what stops the same number being released again. So
it is two steps:

1. On the **Releases** page, open the release and press the bin (*Delete*).
2. Still on the Releases page, switch from *Releases* to **Tags**, and
   delete the tag of the same name there (the three dots beside it).

## Trying it first, on your own computer

```sh
python tools/release.py check        # the version and the changelog agree
python tools/release.py notes        # what the release notes will say
python tools/release.py zip dist     # dist/course-courier-X.Y.zip
```

The zip is made from the **last commit**, not from the files as they are on
disk, so commit first. Unzip it somewhere else and start it, the way someone
downloading it would.

## What goes in the zip

Everything committed, except what `.gitattributes` marks `export-ignore`:
the tests, `tools/`, `site/`, `.github/` and the notes for people working on
the tool. Because it is made from a commit, it cannot pick up a sign-in, a
settings file or anyone's course from the folder you are working in.

To leave something else out, add a line to `.gitattributes`.
`tests/test_release.py` checks what is, and is not, inside.

## The site

GitHub Pages builds the site from `main`, with Jekyll. `_config.yml`, at the
top of the repository, tells it what the site is made of:

| | |
| --- | --- |
| `site/index.html`, `site/404.html` | The front page, and the "not found" page. The front page is kept to four windows: what it is, how it works, what to know first, how to get it. |
| `site/_layouts/doc.html` | The frame around the long pages. |
| `GUIDE.md`, `FORMAT.md`, `CHANGELOG.md` | The long pages themselves: *The Guide*, *Every setting*, *What's new*. There is one copy of each, and the tool shows the same ones. |
| `site/_includes/` | The Download box, and the logo and pigeon. |
| `site/style.css`, `site/img/` | The look, and the pictures. |

Everything else at the top of the repository is listed under `exclude` in
`_config.yml`, so that it is not published. **A new file or folder at the
top needs a line there** (and one in `.gitattributes`, if the download
should not have it either). `tests/test_site.py` fails until it has one.

The Download box offers the newest release that has its zip attached. A
release without one, such as one whose workflow failed, is passed over.

Which release that is gets worked out while the site is built, and GitHub
does not build the site again just because a release was published. The
*Release* workflow asks for that itself, as its last step. If the button
ever lags behind the newest release, ask by hand: *Actions → Rebuild the
site → Run workflow*. It changes nothing in the repository.

### Looking at it before it is published

Building the site the way GitHub does needs Ruby (3.3 is what the tests
use), once:

```sh
cd site
bundle install
```

and then, each time:

```sh
cd site
bundle exec jekyll serve --source .. --config ../_config.yml
```

It prints an address to open. (Start it from `site/`, as here: that is what
makes it use GitHub's own settings.)

The tests in `tests/test_site.py` build it the same way and check every
link. Without Ruby they are skipped on your computer; GitHub always runs
them (*Actions → Tests → The site*).

### The pictures and the logo

The pictures are of the real page, running against the tests' pretend
Canvas. Each is a close-up of one part of it (the front page has its own
logo and menu, and does not need a second set in a picture). When the
page's look changes, take them again:

```sh
python tools/screenshots.py
```

That needs what the tests need (`requirements-dev.txt`) and Chrome or Edge
(set `CANVAS_BROWSER` to its path if it is not found). The page asks for
Comic Sans MS, or Comic Neue where that is missing: take the pictures on a
computer that has one of them, or they will not look like what people see.

The logo and the pigeon are drawn from the same grids of dots as the tool's
own page. If those grids change:

```sh
python tools/site_art.py
```

## If the repository moves or is renamed

**The site follows by itself.** Nothing in `_config.yml` or in the site's
pages says where the site lives: GitHub works that out from the repository
it is building. (The addresses used to be written out there. Then the
repository was renamed, every page went on asking for its stylesheet at the
old address, and the site lost its look. Do not put `url`, `baseurl` or
`repository` back into `_config.yml`; the tests refuse them.)

The site's *old* address stops working, though: GitHub forwards the old
address of a repository, but not of its site.

**The tool's own copy needs changing by hand**, because a downloaded copy
cannot ask anyone where its home is:

1. `HOMEPAGE` and `RELEASES` in `courier/__init__.py`.
2. The addresses written out in `README.md`, `GUIDE.md` and this file.
3. A new release, so that the download carries the new addresses.
   Releases already downloaded keep the old ones: their link to the
   releases page still arrives, their link to the site does not.

`tests/test_site.py` checks that the three places in step 1 and 2 agree.
