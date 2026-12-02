#!/usr/bin/env bash
# Rebuilds the lru-licensing dataset from a CSV file.
#
# Usage (from anywhere), giving the path to your CSV:
#
#     apps/back-end/bin/import-lru-licensing.sh path/to/your-data.csv
#
# The CSV must contain the columns named by the "from" fields in
# bin/lru-licensing-config.template.json; edit that file (not the generated
# dataset config.json) to change columns, fields, filters or the popup.
#
# Rows without coordinates are dropped. Pass --keep-unlocated as a second
# argument to keep them.
set -euo pipefail

BACKEND_DIR="$(cd "$(dirname "$0")/.." && pwd)"
DATASET_DIR="$BACKEND_DIR/test/data/datasets/lru-licensing"

CSV="${1:?Usage: $0 path/to/data.csv}"
CSV="$(cd "$(dirname "$CSV")" && pwd)/$(basename "$CSV")"

[ -f "$CSV" ] || { echo "No such file: $CSV" >&2; exit 1; }

# The importer refuses to write into an existing directory, so build into a
# temporary one and swap it in only if the import succeeds.
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

# Turn vocab columns (borough, licence type, holder, agent) into term IDs and
# generate the config's term lists from the data.
python3 "$BACKEND_DIR/bin/prepare-lru-licensing.py" \
  "$BACKEND_DIR/bin/lru-licensing-config.template.json" \
  "$CSV" "$TMP_DIR/config.json" "$TMP_DIR/data.csv" ${2:-}

(cd "$BACKEND_DIR" && npm run -s dataset -- import "$TMP_DIR/config.json" "$TMP_DIR/data.csv" "$TMP_DIR/out")

rm -rf "$DATASET_DIR"
mv "$TMP_DIR/out" "$DATASET_DIR"
echo "Dataset written to $DATASET_DIR"
