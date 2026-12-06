#!/usr/bin/env bash
# Roda toda a suíte: gera o site, valida HTML/links/marcas, testa a lógica e testa no navegador (Chromium).
set -u
cd "$(dirname "$0")/.."
python3 build.py || exit 1
python3 tests/check_site.py || exit 1
node tests/test_cart_core.js | tail -1 || exit 1
python3 -m http.server 8765 >/dev/null 2>&1 &
SRV=$!
sleep 1
node tests/browser_test.js
CODE=$?
kill $SRV 2>/dev/null
exit $CODE
