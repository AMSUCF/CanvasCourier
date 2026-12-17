"""Course Courier: keep a Canvas course as a folder of plain text files.

    python -m courier            opens the page in your browser

See GUIDE.md for the friendly tour and FORMAT.md for every field.
"""

# The one place the version is written. A release is this number, a section
# of CHANGELOG.md with the same number, and a git tag "v" + this number
# (RELEASING.md; tools/release.py checks the three agree). Two numbers, or
# three when a release only fixes something: 1.0, 1.1, 1.1.1.
__version__ = "1.0.1"

# Where the tool lives on the web. The page links to these; nothing is ever
# fetched from them.
HOMEPAGE = "https://amsucf.github.io/CanvasCourier/"
RELEASES = "https://github.com/AMSUCF/CanvasCourier/releases"
