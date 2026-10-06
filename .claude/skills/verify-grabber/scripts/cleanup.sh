#!/usr/bin/env bash
# Убирает только экземпляры этого прогона: свой tmux-сервер (-L) и свой http.server по сохранённому PID.
# Удаляет scratch ($VG_TMP). Каталог evidence не трогает.
set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"; vg_need_run
{
  tmux -L "$VG_SOCK" kill-server 2>/dev/null && echo "tmux-сервер $VG_SOCK остановлен" || echo "tmux-сервера $VG_SOCK нет"
  if [ -f "$VG_TMP/http.pid" ]; then
    P=$(cat "$VG_TMP/http.pid")
    if ps -o args= -p "$P" 2>/dev/null | grep -q "http.server"; then kill "$P" && echo "http.server pid=$P убит"; else echo "pid=$P уже не наш http.server"; fi
  fi
  rm -rf "$VG_TMP" && echo "scratch $VG_TMP удалён"
} | tee "$VG_EV/cleanup.log"
