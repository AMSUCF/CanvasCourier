#!/bin/sh
# Course Courier: opens its page in your browser.
#
# The first time, this makes a private Python environment in .venv and
# installs what the tool needs (a minute or two; needs the internet).
# After that it starts straight away. It sets up again only when a newer
# copy of the tool, needing different things, has been put in this folder.
cd "$(dirname "$0")" || exit 1

if [ ! -x .venv/bin/python ]; then
  PY=$(command -v python3 || command -v python)
  if [ -z "$PY" ] || ! "$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'; then
    echo "Course Courier needs Python 3.11 or newer."
    echo "Get it from https://www.python.org/downloads/ and start this again."
    exit 1
  fi
  echo "Setting up Course Courier for the first time. This takes a minute or two..."
  if ! "$PY" -m venv .venv; then
    rm -rf .venv
    echo
    echo "The set-up did not finish. Start this again."
    exit 1
  fi
fi

# .venv/requirements.txt is a copy of the list that was last installed
if ! cmp -s requirements.txt .venv/requirements.txt; then
  if ! .venv/bin/python -m pip install --quiet --disable-pip-version-check -r requirements.txt; then
    echo
    echo "The set-up did not finish. Check the internet connection and start this again."
    exit 1
  fi
  cp requirements.txt .venv/requirements.txt
fi

exec .venv/bin/python -m courier "$@"
