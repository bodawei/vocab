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
    return prune_variants(out)


# Alternate forms that CC-CEDICT calls "variant of" but that are still in everyday
# use in Taiwan or Hong Kong, so prune_variants keeps entries written with them.
KEEP_VARIANT_CHARS = set("盃剋墻揹唸綫羣証鍾噁闇閑凈弔蘇舖蓆輓搾霑竪綉鈎銹彫")


def prune_variants(out):
    """Drop traditional keys that are archaic variant glyphs (e.g. 咊 for 和) or a
    simplified character posing as traditional (e.g. 从 next to 從).

    A key is dropped when another key in the same level has the same simplified
    form, its meanings say "variant of", and it contains a character that no
    non-variant key in any level uses (other than KEEP_VARIANT_CHARS).
    """
    candidates = set()
    for lv, words in out.items():
        groups = {}
        for trad, item in words.items():
            groups.setdefault(item["simplified"], []).append(trad)
        for trads in groups.values():
            if len(trads) < 2:
                continue
            for trad in trads:
                meanings = [m for r in words[trad]["readings"] for m in r["meanings"]]
                if any("variant of" in m for m in meanings):
                    candidates.add((lv, trad))
    primary = {c for lv, words in out.items() for trad in words
               if (lv, trad) not in candidates for c in trad}
    for lv, words in out.items():
        for trad in [t for t in words if (lv, t) in candidates]:
            if any(c not in primary and c not in KEEP_VARIANT_CHARS for c in trad):
                simp = words[trad]["simplified"]
                if sum(1 for it in words.values() if it["simplified"] == simp) > 1:
                    del words[trad]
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
