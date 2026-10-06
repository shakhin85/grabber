#!/usr/bin/env bash
# Готовит прогон: run-id, evidence-каталог, изолированная routing.db, фикстуры, локальный http.server.
# Готовность: в stdout строка `READY run-id=<id> port=<port>`.
set -euo pipefail
SK="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export VG_RUN_ID="$(date +%Y%m%dT%H%M%S)-$$"
echo "$VG_RUN_ID" > "$SK/evidence/.current"
source "$SK/scripts/lib.sh"
mkdir -p "$VG_EV" "$VG_TMP/www"

# фикстуры (scaffolding верификации, убираются в cleanup)
cat > "$VG_TMP/www/page.html" <<'HTML'
<html><head><title>VG fixture</title></head><body>
<h1>Verify Heading</h1><p>Hello <b>grabber</b>, see <a href="http://127.0.0.1/x">the link</a>.</p>
<ul><li>alpha</li><li>beta</li></ul></body></html>
HTML
cp "$VG_TMP/www/page.html" "$VG_TMP/doc.html"

# свободный порт, свой http.server на 127.0.0.1; PID сохраняем и убиваем только его
PORT=$(python3 -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1]);s.close()')
( cd "$VG_TMP/www" && exec python3 -m http.server "$PORT" --bind 127.0.0.1 >"$VG_TMP/http.log" 2>&1 ) &
echo $! > "$VG_TMP/http.pid"
for _ in $(seq 1 25); do
  curl -fsS -o /dev/null "http://127.0.0.1:$PORT/page.html" 2>/dev/null && break
  sleep 0.2
done
curl -fsS -o /dev/null "http://127.0.0.1:$PORT/page.html" || { echo "http.server не поднялся" >&2; exit 1; }

cat > "$VG_TMP/run.env" <<ENV
export GRABBER_ROUTING_DB="$VG_TMP/routing.db"
export VG_PORT=$PORT
export VG_URL=http://127.0.0.1:$PORT/page.html
export VG_DOC="$VG_TMP/doc.html"
ENV
echo "READY run-id=$VG_RUN_ID port=$PORT" | tee "$VG_EV/launch.txt"
