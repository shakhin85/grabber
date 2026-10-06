#!/usr/bin/env bash
# Read-only: годен ли этот прогон для drive? exit 0 = годен. Пишет doctor.txt в evidence.
set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"; vg_need_run
source "$VG_TMP/run.env" 2>/dev/null || { echo "FAIL нет run.env — запусти launch.sh"; exit 1; }
rc=0
chk() { if eval "$2" >/dev/null 2>&1; then echo "ok   $1"; else echo "FAIL $1"; rc=1; fi; }
{
  chk "tmux в PATH" "command -v tmux"
  chk "uv в PATH" "command -v uv"
  chk "grabber --help (exit 0)" "cd '$VG_REPO' && uv run grabber --help"
  chk "routing.db изолирована во временный каталог" "[[ '$GRABBER_ROUTING_DB' == '$VG_TMP'/* ]]"
  chk "http.server жив и это наш PID" "kill -0 \$(cat '$VG_TMP/http.pid') && ps -o args= -p \$(cat '$VG_TMP/http.pid') | grep -q 'http.server $VG_PORT'"
  chk "фикстура отдаётся по $VG_URL" "curl -fsS '$VG_URL'"
  chk "фикстура convert на месте" "test -s '$VG_DOC'"
  echo "info репо=$VG_REPO ветка=$(git -C "$VG_REPO" rev-parse --abbrev-ref HEAD) коммит=$(git -C "$VG_REPO" rev-parse --short HEAD)"
  echo "info логи пишутся в $VG_REPO/logs/grabber.log (не изолируются)"
  echo "--- grabber doctor (stderr-таблица; backend not-installed не блокер для convert)"
  (cd "$VG_REPO" && uv run grabber doctor 2>&1 | sed 's/\x1b\[[0-9;]*m//g')
} | tee "$VG_EV/doctor.txt"
exit $rc
