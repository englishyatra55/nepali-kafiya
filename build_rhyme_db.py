import json
import re
import unicodedata
from collections import defaultdict

INPUT_FILE = "sabdakosh.json"
CHUNK_SIZE = 25000

MATRA_OR_MARK = re.compile(r"[\u0900-\u0903\u093C\u093E-\u094D\u0951-\u0957\u0962-\u0963]")
CONSONANT = re.compile(r"[\u0915-\u0939\u0958-\u095F]")

SOUND_FOLD = str.maketrans({
    "ण": "न",
    "श": "स",
    "ष": "स",
    "ई": "इ",
    "ी": "ि",
    "ऊ": "उ",
    "ू": "ु",
})

def fold_sound(text: str) -> str:
    return unicodedata.normalize("NFC", text).translate(SOUND_FOLD)

def aksharas(text: str):
    text = unicodedata.normalize("NFC", text)
    out = []
    i = 0
    while i < len(text):
        start = i
        i += 1
        while i < len(text) and MATRA_OR_MARK.match(text[i]):
            if text[i] == "\u094D" and i + 1 < len(text) and CONSONANT.match(text[i + 1]):
                i += 2
            else:
                i += 1
        out.append(text[start:i])
    return out

def rhyme_key(word: str) -> str:
    units = aksharas(fold_sound(word))
    if not units:
        return ""
    if len(units) == 1:
        return units[-1]
    prev = units[-2]
    last = units[-1]
    vowel_part = "".join(ch for ch in prev if MATRA_OR_MARK.match(ch) or ch in "अआइउऋएऐओऔ")
    if not vowel_part:
        vowel_part = "अ"
    return f"{vowel_part}{last}"

def extract_meaning(entry: dict) -> str:
    parts = []
    for d in (entry.get("definitions") or []):
        if not isinstance(d, dict):
            continue
        pos = unicodedata.normalize("NFC", str(d.get("part_of_speech") or "").strip())
        senses = []
        for s in (d.get("senses") or []):
            t = unicodedata.normalize("NFC", str(s).strip())
            if t and t not in senses:
                senses.append(t)
        if senses:
            joined = "؛ ".join(senses)
            parts.append(f"({pos}) {joined}" if pos else joined)
    return " | ".join(parts)

with open(INPUT_FILE, "r", encoding="utf-8") as f:
    data = json.load(f)

words = []
word_to_id = {}
sound_buckets = defaultdict(list)
meanings = {}

for row in data:
    if not isinstance(row, dict):
        continue
    raw = row.get("word")
    if not raw:
        continue
    w = re.sub(r"[\s०-९0-9]+$", "", unicodedata.normalize("NFC", str(raw).strip())).strip()
    if not w:
        continue

    if w not in word_to_id:
        wid = len(words)
        word_to_id[w] = wid
        words.append(w)
        key = rhyme_key(w)
        if key:
            sound_buckets[key].append(wid)

    m = extract_meaning(row)
    if m:
        if w not in meanings:
            meanings[w] = m
        elif m not in meanings[w]:
            meanings[w] = f"{meanings[w]} | {m}"

with open("radif_words.json", "w", encoding="utf-8") as f:
    json.dump(words, f, ensure_ascii=False, separators=(",", ":"))

with open("qafiya_r2.json", "w", encoding="utf-8") as f:
    json.dump(dict(sound_buckets), f, ensure_ascii=False, separators=(",", ":"))

items = list(meanings.items())
manifest = []
for i in range(0, len(items), CHUNK_SIZE):
    fname = f"meanings_{i // CHUNK_SIZE}.json"
    with open(fname, "w", encoding="utf-8") as f:
        json.dump(dict(items[i:i + CHUNK_SIZE]), f, ensure_ascii=False, separators=(",", ":"))
    manifest.append(fname)

with open("meanings_manifest.json", "w", encoding="utf-8") as f:
    json.dump(manifest, f, ensure_ascii=False)

print(f"Words: {len(words):,} | Sound buckets: {len(sound_buckets):,} | Meanings: {len(meanings):,}")
