#!/usr/bin/env bash
# Creates the isolated venv that hosts crawl4ai (kept separate from the main
# venv because crawl4ai==0.9.0 pins lxml<6, incompatible with Scrapling's
# lxml>=6.1.1 requirement — see docs/PRD.md §6).
#
# Not run automatically by M2: `grabber.core.engines.crawl4ai_engine` shells
# out to `.venv-crawl4ai/bin/python` at fetch time, so this only needs to run
# once per machine before crawl4ai fallback is usable.
set -euo pipefail

cd "$(dirname "$0")/.."

uv venv .venv-crawl4ai --python 3.12
# `uv venv` ships no pip inside the venv; install into it via uv's --python.
uv pip install -q --python .venv-crawl4ai/bin/python crawl4ai==0.9.0
.venv-crawl4ai/bin/crawl4ai-setup
