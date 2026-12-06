"""Build hsk3_vocab.json from the 2025 HSK 3.0 examination syllabus.

Sources:
  * Words, levels, pinyin and part of speech: the HSK Examination Syllabus
    (新版HSK考试大纲, Center for Language Education and Cooperation, Nov 2025),
    the document the HSK 3.0 exam is based on, as extracted by harukicoder/hsk30:
    https://github.com/harukicoder/hsk30 (corpus/syllabus2025/syllabus2025_entries.tsv)
  * Traditional forms: ivankra/hsk30, which pairs each word of the 2021 HSK
    standard (GF 0025-2021) with its traditional form:
    https://github.com/ivankra/hsk30 (hsk30-expanded.csv). Words it lacks get
    the traditional form from CC-CEDICT.
  * English meanings: CC-CEDICT
    https://www.mdbg.net/chinese/export/cedict/cedict_1_0_ts_utf-8_mdbg.txt.gz

Output: {level: [ {simplified, traditional, pinyin, pos, meaning}, ... ]}
in syllabus order. The syllabus grades levels 7-9 as one band, keyed "7-9".

The simplified word is the master. Each entry has exactly one traditional
form, one pinyin reading (the one the syllabus gives) and one short English
meaning (the first one or two CC-CEDICT senses of that reading that fit the
syllabus's part of speech). A word appears more than once when the syllabus
lists it more than once (e.g. 还 hái at level 1 and 还 huán at level 3, or
会 "can" at level 1 and 会 "meeting" at level 3).

Usage: python3 build_hsk.py syllabus2025_entries.tsv hsk30-expanded.csv cedict_ts.u8 [out.json]
"""
import csv
import json
import re
import sys
import unicodedata

# Items that have no CC-CEDICT entry (mostly phrases and names that the
# official list includes as words).
MANUAL_MEANINGS = {
    "嗯": "(interjection) yes; OK; hm",
    "血": "blood",
    "精彩纷呈": "full of brilliant highlights",
    "口哨儿": "whistle",
}

# Hand-picked meanings for common words where CC-CEDICT's sense order gives the
# wrong idea (e.g. 穿 "to bore through" rather than "to wear"), keyed by
# (simplified, syllabus pinyin, main part of speech).
OVERRIDES = {
    ("穿", "chuān", "V"): "to wear; to put on",
    ("会", "huì", "V"): "can; to know how to; will",
    ("会", "huì", "N"): "meeting; gathering",
    ("在", "zài", "V"): "at; in; to be (located) at",
    ("对不起", "duìbuqǐ", "V"): "sorry; excuse me",
    ("分", "fēn", "M"): "minute; cent; point (score)",
    ("太", "tài", "Adv"): "too (much); very",
    ("一下", "yíxià", "Num"): "(after a verb) briefly; a bit",
    ("里", "lǐ", "N"): "inside; in",
    ("字", "zì", "N"): "character; word",
    ("晚", "wǎn", "Adj"): "late; evening",
    ("不错", "búcuò", "Adj"): "not bad; pretty good",
    ("考", "kǎo", "V"): "to take an exam; to test",
    ("动", "dòng", "V"): "to move",
    ("让", "ràng", "V"): "to let; to make (sb do sth)",
    ("酒店", "jiǔdiàn", "N"): "hotel",
    ("意思", "yìsi", "N"): "meaning; idea",
    ("正", "zhèng", "Adv"): "just; in the middle of (doing)",
    ("跟", "gēn", "Prep"): "with; and; to follow",
    ("表", "biǎo", "N"): "table; form; watch",
    ("号", "hào", "N"): "number; day of the month; size",
    ("被", "bèi", "Prep"): "(passive marker) by",
    ("台", "tái", "M"): "classifier for machines; platform; stage",
    ("和", "hé", "Adj"): "harmonious; peaceful; gentle",
    ("比", "bǐ", "V"): "to compare; than",
    ("往", "wǎng", "V"): "to go (towards); towards",
}


def load_cedict(path):
    """Map 'TRAD|SIMP[pinyin]' to its list of senses (all lines merged), and
    'TRAD|SIMP' and 'SIMP' to the lists of those full keys (for the fallback
    lookup)."""
    cedict, by_chars = {}, {}
    pat = re.compile(r"^(\S+) (\S+) \[([^\]]*)\] /(.*)/\s*$")
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("#"):
                continue
            m = pat.match(line)
            if m:
                trad, simp, py, defs = m.groups()
                key = f"{trad}|{simp}[{py}]"
                if key not in cedict:
                    by_chars.setdefault(f"{trad}|{simp}", []).append(key)
                    by_chars.setdefault(simp, []).append(key)
                cedict.setdefault(key, []).extend(defs.split("/"))
    return cedict, by_chars


def toneless(py):
    """'Zhōng yī' / 'zhong1 yi1' -> 'zhongyi'."""
    py = unicodedata.normalize("NFD", py.lower()).replace("u\u0308", "v").replace("u:", "v")
    return "".join(c for c in py if c.isascii() and c.isalpha())


TONE_MARKS = {"\u0304": "1", "\u0301": "2", "\u030c": "3", "\u0300": "4"}


def tones(py):
    """'Zhōngguó' / 'Zhong1 guo2' -> '12'. Neutral tones are left out."""
    py = unicodedata.normalize("NFD", py)
    return "".join(TONE_MARKS.get(c, c if c in "1234" else "") for c in py)


def same_reading(a, b, strict):
    """Same pinyin, ignoring case and spacing (and tones unless strict)."""
    return toneless(a) == toneless(b) and (not strict or tones(a) == tones(b))


def cedict_keys(by_chars, chars, pinyin):
    """CC-CEDICT keys for these characters with this reading: exact tones
    first, then ignoring tones (the syllabus marks tone sandhi, e.g. yíxià
    where CC-CEDICT has yi1 xia4)."""
    keys = by_chars.get(chars, [])
    for strict in (True, False):
        found = [k for k in keys if same_reading(k.split("[", 1)[1][:-1], pinyin, strict)]
        if found:
            # Lower-case readings first: "Bai3" is the surname, "bai3" the word.
            return sorted(found, key=lambda k: k.split("[", 1)[1][0].isupper())
    return []


# Syllabus part-of-speech labels -> the English tags fits() understands.
POS_EN = {"动": "V", "名": "N", "形": "Adj", "副": "Adv", "量": "M", "连": "Conj",
          "代": "Pron", "介": "Prep", "助": "Aux", "数": "Num", "数量": "Num",
          "后缀": "Suffix", "前缀": "Prefix", "叹": "Int", "拟声": "Ono"}


def pos_tags(pos):
    """'量、（名）' -> ['M', 'N'] (main part of speech first)."""
    return [POS_EN.get(p, p) for p in re.split(r"[、（）()，,/ ]+", pos) if p]


def traditional(row, tags, ivankra, cedict, by_chars):
    """Traditional form of this word in this reading."""
    simp, py = row["word"], row["pinyin"]
    for strict in (True, False):
        cands = [r for r in ivankra.get(simp, []) if same_reading(r["Pinyin"], py, strict)]
        if cands:
            # Several (e.g. 面 face / 麵 noodles): prefer the matching part of speech.
            for r in cands:
                if tags and tags[0] in r["POS"].split("/"):
                    return r["Traditional"]
            return cands[0]["Traditional"]
    # Not in the 2021 list: take CC-CEDICT's, preferring an entry with real
    # senses over one that is only "variant of ...".
    keys = cedict_keys(by_chars, simp, py)
    keys.sort(key=lambda k: not any(s and not SKIP_SENSE.match(s) for s in cedict[k]))
    if keys:
        return keys[0].split("|", 1)[0]
    if ivankra.get(simp):
        return ivankra[simp][0]["Traditional"]
    if by_chars.get(simp):
        return by_chars[simp][0].split("|", 1)[0]
    # Last resort, character by character (口哨儿 -> 口哨兒).
    out = ""
    for c in simp:
        keys = sorted(by_chars.get(c, []), key=lambda k: k.split("[", 1)[1][0].isupper())
        if not keys:
            return None
        out += keys[0].split("|", 1)[0]
    return out


SKIP_SENSE = re.compile(r"^(CL:|variant of|old variant|erhua variant|erhua form of|colloquial pr\.|surname [A-Z]|see |also written|also pr\.|abbr\. for|Taiwan pr\.|\(Tw\)|\(old\)|\(archaic\))")
# Literary, classical and dialect senses are used only when nothing else is left.
RARE_SENSE = re.compile(r"^\((?:literary|classical|dialect|old)\) ")
# "variant of 復習|复习[fu4 xi2]", "see 仿傚|仿效[fang3 xiao4]", "variant of 火爆[huo3 bao4]"
REF = re.compile(r"^(?:variant of|old variant of|erhua variant of|erhua form of|see|abbr\. for|also written) (?:(\S+?)\|)?(\S+?)\[([^\]]+)\]")
FUNCTION_POS = {"Aux", "Part", "Int", "Ono"}
MAX_LEN = 50


def resolve(senses, cedict, by_chars, depth=0):
    """Real senses of an entry; follows 'variant of' / 'see' / 'abbr. for'
    cross-references when the entry has nothing else."""
    real = [s for s in senses if s and not SKIP_SENSE.match(s)]
    common = [s for s in real if not RARE_SENSE.match(s)]
    if common or real or depth > 2:
        return common or real
    for s in senses:
        m = REF.match(s)
        if m:
            trad, simp, py = m.groups()
            py = re.sub(r"\s*:\s*", ":", py)   # CC-CEDICT typo: "nu : 3"
            key = f"{trad or simp}|{simp}[{py}]"
            target = cedict.get(key)
            if target is None:
                for k in by_chars.get(simp, []):
                    if toneless(k.split("[", 1)[1]) == toneless(py):
                        target = cedict[k]
                        break
            if target:
                return resolve(target, cedict, by_chars, depth + 1)
    return []


def fits(sense, pos):
    """Does this CC-CEDICT sense fit the HSK part of speech?"""
    bare = re.sub(r"^(\([^)]*\)\s*)+", "", sense)   # "(bound form) to follow" -> "to follow"
    verb = bare.startswith("to ")
    clf = "classifier" in sense
    affix = sense.startswith(("prefix", "suffix"))
    if pos == "V":
        return verb
    if pos == "M":
        return clf
    if pos in ("Prefix", "Suffix"):
        return affix or pos.lower() in sense
    if pos in FUNCTION_POS:
        return sense.startswith("(") or "particle" in sense or "marker" in sense
    return not (verb or clf or affix)


def tidy(sense):
    """Drop measure-word notes and pinyin from cross-references in a sense."""
    sense = re.sub(r"\s*\(?CL:[^)]*\)?$", "", sense)
    sense = re.sub(r"\s*\((?:CL:|variant of |(?:Taiwan|colloquial|also|old) pr\.)[^)]*\)", "", sense)
    sense = re.sub(r",? e\.g\. .*$", "", sense)
    sense = re.sub(r"(?:\S+?\|)?(\S+?)\[[a-zA-Z0-9: ]+\]", r"\1", sense)
    sense = re.sub(r"[\u3400-\u9fff]+\|([\u3400-\u9fff]+)", r"\1", sense)
    return sense.strip()


def pick_meaning(senses, pos):
    """One English meaning: the first one or two CC-CEDICT senses that fit the
    HSK part of speech (or the first senses, if none fit), up to about MAX_LEN
    chars."""
    first_pos = pos[0] if pos else ""
    chosen = [s for s in senses if fits(s, first_pos)] if first_pos else []
    chosen = [tidy(s) for s in (chosen or senses)]
    chosen = [s for s in chosen if s]
    # Prefer a sense short enough to read on a card.
    short = [s for s in chosen if len(s) <= 2 * MAX_LEN]
    chosen = short or chosen
    out = chosen[0]
    for s in chosen[1:2]:
        if len(out) + 2 + len(s) > MAX_LEN or s in out:
            break
        out += "; " + s
    return out


def build(rows, ivankra_rows, cedict, by_chars):
    ivankra = {}
    for r in ivankra_rows:
        if not r["Example"]:
            ivankra.setdefault(r["Simplified"], []).append(r)
    out = {}
    missing = []
    for r in rows:
        # "shéi/shuí": keep the first reading only.
        r = dict(r, pinyin=r["pinyin"].split("/")[0].strip())
        simp, py = r["word"], r["pinyin"]
        tags = pos_tags(r["pos"])
        trad = traditional(r, tags, ivankra, cedict, by_chars)
        keys = cedict_keys(by_chars, f"{trad}|{simp}", py) or cedict_keys(by_chars, simp, py)
        senses = None
        for k in keys:
            senses = resolve(cedict[k], cedict, by_chars)
            if senses:
                break
        if (simp, py, tags[0] if tags else "") in OVERRIDES:
            meaning = OVERRIDES[simp, py, tags[0] if tags else ""]
        elif senses:
            meaning = pick_meaning(senses, tags)
        elif simp in MANUAL_MEANINGS:
            meaning = MANUAL_MEANINGS[simp]
        else:
            missing.append(f"{r['index']} {simp} {py}")
            continue
        if trad is None:
            missing.append(f"{r['index']} {simp} {py} (no traditional form)")
            continue
        out.setdefault(r["level"], []).append({
            "simplified": simp,
            "traditional": trad,
            "pinyin": py,
            "pos": "/".join(tags),
            "meaning": meaning,
        })
    if missing:
        raise SystemExit("No meaning for:\n  " + "\n  ".join(missing))
    return out


if __name__ == "__main__":
    syllabus_path, ivankra_path, cedict_path = sys.argv[1:4]
    dst = sys.argv[4] if len(sys.argv) > 4 else "hsk3_vocab.json"
    with open(syllabus_path, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    with open(ivankra_path, encoding="utf-8") as fh:
        ivankra_rows = list(csv.DictReader(fh))
    data = build(rows, ivankra_rows, *load_cedict(cedict_path))
    with open(dst, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    for k, v in data.items():
        print(k, len(v))
