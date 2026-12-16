# Making a release

A release is a numbered version that people can download: a zip on the
[releases page](https://github.com/AMSUCF/CanvasManager/releases), offered by
the big yellow button on the [site](https://amsucf.github.io/CanvasManager/).

## Once, before the first release

1. **Turn on the site.** In the repository's *Settings → Pages*, under
   *Build and deployment*, set **Source: GitHub Actions**. Then run the
   *Site* workflow once (*Actions → Site → Run workflow*). Until a release
   exists, its Download box says the first one is still being packed.
2. **Choose a licence**, and add it as `LICENSE`. There is none yet, and a
   release is the moment people start copying the code.

## Each release

1. **Pick the number.** Three numbers, `X.Y.Z`:
   - `Z` goes up for a fix;
   - `Y` goes up for something new;
   - `X` goes up when course folders that worked before need changing.
2. **Write it down in two places**, and commit to `main`:
   - `courier/__init__.py`: `__version__ = "X.Y.Z"`
   - `CHANGELOG.md`: a new section at the top, headed `## [X.Y.Z]`, saying
     what is new in words a teacher would use. This text becomes the
     release's notes, and the site's *What's new* page.
3. **Wait for the tests** on that commit to go green (*Actions → Tests*).
4. **Release it.** Either:
   - *Actions → Release → Run workflow*, on `main`; or
   - push a tag: `git tag vX.Y.Z && git push origin vX.Y.Z`

That is all. The *Release* workflow then:

- refuses if the version, the changelog and the tag disagree, or if that
  version is already released;
- runs the tests again;
- makes `course-courier-X.Y.Z.zip`;
- publishes the release, with the changelog section as its notes;
- asks the *Site* workflow to rebuild, so the Download button offers it.

## Trying it first, on your own computer

```sh
python tools/release.py check        # the version and the changelog agree
python tools/release.py notes        # what the release notes will say
python tools/release.py zip dist     # dist/course-courier-X.Y.Z.zip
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

`site/` holds the templates and pictures; `tools/build_site.py` fills them
in. The long pages (*The Guide*, *Every setting*, *What's new*) are made from
`GUIDE.md`, `FORMAT.md` and `CHANGELOG.md`, so there is one copy of each to
keep right. The *Site* workflow rebuilds it whenever any of those change on
`main`.

```sh
python tools/build_site.py _site                    # as it is before any release
python tools/build_site.py _site --release v0.1.0   # with a Download button
```

Open `_site/index.html` in a browser to look. (The "page not found" page
only looks right on the real site: its links start at `/CanvasManager/`.)

The pictures are of the real page, running against the tests' pretend
Canvas. When the page's look changes, take them again:

```sh
python tools/screenshots.py
```

That needs what the tests need (`requirements-dev.txt`) and Chrome or Edge
(set `CANVAS_BROWSER` to its path if it is not found). The page asks for
Comic Sans MS, or Comic Neue where that is missing: take the pictures on a
computer that has one of them, or they will not look like what people see.

## If the repository moves or is renamed

Change `HOMEPAGE` and `RELEASES` in `courier/__init__.py`. The page, the
site and its "page not found" links all read them from there. The addresses
written out in `README.md`, `GUIDE.md` and this file need changing by hand.
