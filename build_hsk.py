"""Build hsk3_vocab.json from drkameleon/complete-hsk-vocabulary.

Source: https://github.com/drkameleon/complete-hsk-vocabulary (complete.json)
Uses the "new-N" level tags, i.e. the HSK 3.0 standard (GF 0025-2021).
HSK 3.0 publishes levels 7-9 as one combined band ("new-7"), so that band
is written under the single key "7-9".

Usage: python3 build_hsk.py path/to/complete.json [out.json]
"""
import json
import sys


def build(entries):
    out = {}
    for n in range(1, 8):
        tag = f"new-{n}"
        level = {}
        for e in entries:
            if tag not in e["level"]:
                continue
            for i, f in enumerate(e["forms"]):
                # Skip secondary forms that are only dictionary variant glyphs
                # (e.g. 妳 listed as "variant of 奶").
                if i > 0 and f["traditional"] != e["forms"][0]["traditional"] and all(
                    "variant of" in m for m in f["meanings"]
                ):
                    continue
                trad = f["traditional"]
                item = level.setdefault(trad, {"simplified": e["simplified"], "readings": []})
                if item["simplified"] != e["simplified"]:
                    raise ValueError(f"{trad}: {item['simplified']} vs {e['simplified']}")
                pinyin = f["transcriptions"]["pinyin"]
                meanings = f["meanings"]
                existing = next((r for r in item["readings"] if r["pinyin"] == pinyin), None)
                if existing:
                    existing["meanings"] += [m for m in meanings if m not in existing["meanings"]]
                else:
                    item["readings"].append({"pinyin": pinyin, "meanings": list(meanings)})
        # Drop surname-only readings (e.g. "Bái") when the word has another reading.
        for item in level.values():
            rs = item["readings"]
            keep = [r for r in rs if not all(m.startswith("surname ") for m in r["meanings"])]
            if keep:
                item["readings"] = keep
        out["7-9" if n == 7 else str(n)] = level
    return out


if __name__ == "__main__":
    src = sys.argv[1]
    dst = sys.argv[2] if len(sys.argv) > 2 else "hsk3_vocab.json"
    with open(src, encoding="utf-8") as fh:
        data = build(json.load(fh))
    with open(dst, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    for k, v in data.items():
        print(k, len(v))
