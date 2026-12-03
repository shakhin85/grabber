#!/usr/bin/env bash
# Драйвер: одна фича в отдельной tmux-сессии (свой сокет -L). Использование: drive.sh convert|doctor|fetch|mcp
# Evidence: <feature>.transcript (pane как видит пользователь), .stdout, .stderr, .rc, results.tsv
set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"; vg_need_run
source "$VG_TMP/run.env"
F="${1:?feature: convert|doctor|fetch|mcp}"
S="vg-$F"; OUT="$VG_EV/$F"
case "$F" in
  convert) CMD="uv run grabber convert '$VG_DOC'"; EXPECT_RC=0; PAT='# Verify Heading';;
  doctor)  CMD="uv run grabber doctor";           EXPECT_RC=0; PAT='pip-check';;
  fetch)   CMD="uv run grabber fetch '$VG_URL'";  EXPECT_RC=0; PAT='# Verify Heading';;
  mcp)     CMD="uv run python -c 'from grabber.mcp_server import mcp; print(mcp.name)'"; EXPECT_RC=0; PAT='grabber';;
  *) echo "неизвестная фича $F" >&2; exit 2;;
esac
echo "$S" >> "$VG_TMP/sessions.txt"
export GRABBER_ROUTING_DB
cat > "$VG_TMP/run-$F.sh" <<RUN
#!/usr/bin/env bash
cd '$VG_REPO'
$CMD >'$OUT.stdout' 2>'$OUT.stderr'
rc=\$?
printf '\$ %s\n' $(printf '%q' "$CMD"); cat '$OUT.stdout'; cat '$OUT.stderr'; echo "exit=\$rc"
echo \$rc >'$OUT.rc'
sleep 30
RUN
tmux -L "$VG_SOCK" new-session -d -s "$S" -x 160 -y 50 "bash '$VG_TMP/run-$F.sh'"
for _ in $(seq 1 150); do [ -s "$OUT.rc" ] && break; sleep 0.2; done
tmux -L "$VG_SOCK" capture-pane -p -t "$S" -S - > "$OUT.transcript" 2>/dev/null
RC=$(cat "$OUT.rc" 2>/dev/null || echo timeout)
if [ "$RC" = "$EXPECT_RC" ] && cat "$OUT.stdout" "$OUT.stderr" | grep -q -- "$PAT"; then V=PASS; else V=FAIL; fi
printf '%s\t%s\trc=%s\tcmd=%s\n' "$F" "$V" "$RC" "$CMD" | tee -a "$VG_EV/results.tsv"
[ "$V" = PASS ]
