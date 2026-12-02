#!/usr/bin/env python3
"""Prepares a licence CSV file for the mykomap dataset importer.

The importer requires every vocab-typed column to hold a term ID that is
defined in the config. This script:

  * turns each vocab column's value into an ID (non-alphanumerics -> "_",
    leading digit prefixed with "_", empty -> "NA");
  * fills the config template's vocab term lists with ID -> original label;
  * drops rows without coordinates, unless --keep-unlocated is given.

Usage:
  prepare-lru-licensing.py TEMPLATE.json INPUT.csv OUT_CONFIG.json OUT.csv [--keep-unlocated]
"""
import csv
import json
import re
import sys

csv.field_size_limit(10**9)


def slug(value: str) -> str:
    value = value.strip()
    if not value:
        return "NA"
    s = re.sub(r"[^A-Za-z0-9]", "_", value)
    if s[0].isdigit():
        s = "_" + s
    return s


def has_coord(v: str) -> bool:
    v = (v or "").strip()
    if v.lower() in ("", "na", "nan", "null"):
        return False
    try:
        float(v)
        return True
    except ValueError:
        return False


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    keep_unlocated = "--keep-unlocated" in sys.argv
    if len(args) != 4:
        sys.exit(__doc__)
    template_path, in_csv, out_config, out_csv = args

    with open(template_path, encoding="utf-8") as f:
        config = json.load(f)

    # Map CSV column -> vocab id, for every vocab-typed itemProp.
    vocab_cols = {}
    for spec in config["itemProps"].values():
        if spec.get("type") == "vocab":
            vocab_id = spec["uri"].rstrip(":")
            vocab_cols[spec["from"]] = vocab_id
    lang = config["languages"][0]
    terms = {
        v: config["vocabs"][v][lang]["terms"] for v in set(vocab_cols.values())
    }

    lat_col = config["itemProps"]["lat"]["from"]
    lng_col = config["itemProps"]["lng"]["from"]
    kept = dropped = 0

    with open(in_csv, newline="", encoding="utf-8") as fin, open(
        out_csv, "w", newline="", encoding="utf-8"
    ) as fout:
        reader = csv.DictReader(fin)
        writer = csv.DictWriter(fout, fieldnames=reader.fieldnames, quoting=csv.QUOTE_ALL)
        writer.writeheader()
        for row in reader:
            if not keep_unlocated and not (
                has_coord(row.get(lat_col)) and has_coord(row.get(lng_col))
            ):
                dropped += 1
                continue
            for col, vocab_id in vocab_cols.items():
                label = (row.get(col) or "").strip()
                key = slug(label)
                terms[vocab_id].setdefault(key, label or "NA")
                row[col] = key
            writer.writerow(row)
            kept += 1

    # Sort term lists by label so filter drop-downs are alphabetical.
    for vocab_id, t in terms.items():
        config["vocabs"][vocab_id][lang]["terms"] = dict(
            sorted(t.items(), key=lambda kv: kv[1].lower())
        )

    with open(out_config, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=1)

    print(f"Rows kept: {kept}, dropped (no coordinates): {dropped}")
    for vocab_id, t in terms.items():
        print(f"  vocab {vocab_id}: {len(t)} terms")


if __name__ == "__main__":
    main()
