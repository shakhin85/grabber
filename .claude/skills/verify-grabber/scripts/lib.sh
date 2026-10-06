#!/usr/bin/env bash
# Общие переменные verify-grabber. Использование: source scripts/lib.sh
set -u
VG_SKILL="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VG_REPO="$(cd "$VG_SKILL/../../.." && pwd)"
VG_RUN_ID="${VG_RUN_ID:-$(cat "$VG_SKILL/evidence/.current" 2>/dev/null || true)}"
if [ -n "$VG_RUN_ID" ]; then
  VG_EV="$VG_SKILL/evidence/$VG_RUN_ID"          # evidence, cleanup его не трогает
  VG_TMP="${TMPDIR:-/tmp}/vg-$VG_RUN_ID"          # scratch: db, фикстуры, pid; cleanup удаляет
  VG_SOCK="vg-$VG_RUN_ID"                         # свой tmux-сокет: `tmux -L`, чужие сессии не видны
fi
vg_need_run() { [ -n "${VG_RUN_ID:-}" ] || { echo "нет run-id: сначала scripts/launch.sh" >&2; exit 2; }; }
