#!/bin/sh
# fox_safari installer wrapper: ./install.sh [options], see: ./install.sh --help
cd "$(dirname "$0")" && exec python3 install.py "$@"
