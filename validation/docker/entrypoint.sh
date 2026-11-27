#!/bin/sh
set -eu
export TSE_PYTHON=/opt/venv/bin/python
exec xvfb-run -a -s '-screen 0 1440x1000x24 -nolisten tcp' "$@"
