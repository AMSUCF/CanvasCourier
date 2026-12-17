# What's new in Course Courier

Every release is listed here, newest first. The version you have is at the
bottom of the tool's page, and `python -m courier --version` prints it.

The numbers go *big change* . *new thing*, with a third now and then for a
release that only fixes something. The tool is young: try a new version on
a practice course before a live one.

## [1.0.1]

A new address, and nothing else.

- Course Courier's home on the web has moved. The site is now at
  [amsucf.github.io/CanvasCourier](https://amsucf.github.io/CanvasCourier/),
  and new versions are on
  [its releases page](https://github.com/AMSUCF/CanvasCourier/releases).
  The Guide's link to the site led nowhere in 1.0; in this version it
  arrives.
- Nothing about how the tool works has changed. Your course folders, and
  what the tool remembers about them, carry on as they are.

## [1.0]

The first release.

### The page

- A page in your browser, served from your own computer, that shows module
  by module what has changed in your course files since Canvas last had
  them, and what exactly changed inside each part.
- Send one module, only what changed, or the entire course, as **Draft** or
  **Published**.
- "Look inside" shows each page the way Canvas will show it, before
  anything is sent.
- **Calm mode**, for when the 1998 look should hold still.

### Your course as files

- A course is a folder: `course.yml`, a folder per module, and a Markdown
  file per page, assignment and discussion, with rubrics, due dates, files,
  pictures and captioned videos.
- A sample course, *BASK 101: Underwater Basket Weaving*, with notes in
  every file.
- **Import from Canvas**: turn a Canvas course export (`.imscc`) into such a
  folder.

### How it treats Canvas

- It never deletes anything in Canvas.
- It leaves alone what students can already see, unless you ask for that
  module by name.
- Sending as Draft never hides something that is already published.

### Signing in

- No API token. You sign in to Canvas in an ordinary Chrome or Edge window.
- The sign-in is held in the running program's memory and written nowhere.
  **Stay signed in** is there for a computer that is yours alone.

### Also

- Everything the page does can be typed: `python -m courier --help`.
