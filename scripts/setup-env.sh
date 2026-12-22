#!/usr/bin/env bash
# Finva — yerel .env üretici / Generates a local .env with fresh RS256 keys.
# Usage: ./scripts/setup-env.sh   (will not overwrite an existing .env)
set -euo pipefail
cd "$(dirname "$0")/.."

if [ -f .env ]; then
  echo ".env already exists — not touching it."; exit 0
fi
command -v openssl >/dev/null || { echo "openssl is required"; exit 1; }

tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
openssl genrsa -out "$tmp/private.pem" 2048 2>/dev/null
openssl rsa -in "$tmp/private.pem" -pubout -out "$tmp/public.pem" 2>/dev/null
# Single-line PEM with literal \n (the backend normalises it)
priv="$(awk 'NF{printf "%s\\n",$0}' "$tmp/private.pem")"
pub="$(awk 'NF{printf "%s\\n",$0}' "$tmp/public.pem")"

cp .env.example .env
python3 - "$priv" "$pub" <<'PY'
import sys, re, pathlib
priv, pub = sys.argv[1], sys.argv[2]
p = pathlib.Path(".env"); s = p.read_text()
s = s.replace("<rs256-private-key-pem-content>", priv).replace("<rs256-public-key-pem-content>", pub)
p.write_text(s)
PY
echo ".env created. Set GEMINI_API_KEY in .env to enable the AI agents."
