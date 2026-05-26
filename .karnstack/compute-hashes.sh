#!/usr/bin/env bash
# Emit SHA-256 hashes for every karnstack-canonical file as JSON:
#
#   {
#     ".github/workflows/verify-stages.yml": "<sha256hex>",
#     ".karnstack/compute-hashes.sh":        "<sha256hex>",
#     ".karnstack/parse-stages.sh":          "<sha256hex>",
#     ".karnstack/sync.sh":                  "<sha256hex>",
#     ".mise.toml":                          "<sha256hex>",
#     "tests/test_stage01_token_bucket.py":  "<sha256hex>",
#     ...
#   }
#
# karnstack's /api/v1/byox/verify endpoint compares this map against the
# canonical set recorded for this template version. Any mismatch rejects
# the verification with reason `files_modified`.
#
# Files included:
#   - the workflow file itself + the two helper scripts
#   - .mise.toml
#   - every tests/test_stage*.py
#
# Files NOT included: ratelimit/__init__.py (your implementation),
# README.md, LICENSE, pyproject.toml.

set -euo pipefail

if command -v sha256sum >/dev/null 2>&1; then
  hash_file() { sha256sum "$1" | awk '{print $1}'; }
elif command -v shasum >/dev/null 2>&1; then
  hash_file() { shasum -a 256 "$1" | awk '{print $1}'; }
else
  echo "neither sha256sum nor shasum found" >&2
  exit 1
fi

declare -a FILES=(
  ".github/workflows/verify-stages.yml"
  ".karnstack/compute-hashes.sh"
  ".karnstack/parse-stages.sh"
  ".karnstack/sync.sh"
  ".mise.toml"
)

shopt -s nullglob
for f in tests/test_stage*.py; do
  FILES+=("$f")
done
shopt -u nullglob

JSON="{}"
for f in "${FILES[@]}"; do
  if [ ! -f "$f" ]; then
    echo "missing canonical file: $f" >&2
    exit 1
  fi
  sha=$(hash_file "$f")
  JSON=$(echo "$JSON" | jq --arg k "$f" --arg v "$sha" '. + {($k): $v}')
done

echo "$JSON" | jq -S .
