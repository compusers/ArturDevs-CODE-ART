"""Spanish Mexican-oriented G2P and explicit IPA overrides for the reviewed CTC vocabulary.

Rules are approximate for singing; the acoustic model and listening review determine
whether a timing candidate is usable. No phonemizer service or network dependency.
"""
import unicodedata

# Cnam-LMSSC/wav2vec2-spanish-phonemizer vocabulary, pinned model revision.
IPA = ("|", "a", "b", "d", "e", "f", "i", "j", "k", "l", "m", "n", "o",
       "p", "r", "s", "t", "u", "w", "x", "ð", "ŋ", "ɛ", "ɡ", "ɣ", "ɪ",
       "ɲ", "ɾ", "ʃ", "ʊ", "ʎ", "ʒ", "ʝ", "ː", "β", "θ", "[UNK]", "[PAD]", "<s>", "</s>")
IDS = {phone: index for index, phone in enumerate(IPA)}
BLANK = IDS["[PAD]"]
DELIMITER = IDS["|"]
# Allophones allow continuous singing and regional variants without forcing them.
ALTERNATIVES = {
    "b": ("b", "β"), "d": ("d", "ð"), "ɡ": ("ɡ", "ɣ"),
    "n": ("n", "ŋ"), "e": ("e", "ɛ"), "i": ("i", "ɪ", "j"),
    "u": ("u", "ʊ", "w"), "ʝ": ("ʝ", "j", "ʎ", "ʒ"),
    "s": ("s", "θ"), "ɾ": ("ɾ", "r")
}
ALPHABET = set("abcdefghijklmnñopqrstuvwxyzáéíóúü")
ACCENTS = str.maketrans("áéíóú", "aeiou")

def key(word):
    value = unicodedata.normalize("NFC", word.casefold())
    while value and not value[0].isalnum():
        value = value[1:]
    while value and not value[-1].isalnum():
        value = value[:-1]
    return value

def pronunciation(word):
    """Basic grapheme-to-IPA; unsupported spellings need an explicit override."""
    raw = key(word)
    if not raw or any(c not in ALPHABET for c in raw):
        raise ValueError("unsupported spelling; add an IPA pronunciation override")
    w = raw.translate(ACCENTS)
    phones = []
    i = 0
    while i < len(w):
        c = w[i]
        n = w[i+1:i+2]
        after = w[i+2:i+3]
        if c+n == "ch":
            phones.extend(("t", "ʃ")); i += 2; continue
        if c+n == "ll":
            phones.append("ʝ"); i += 2; continue
        if c+n == "rr":
            phones.append("r"); i += 2; continue
        if c == "q" and n == "u" and after in ("e", "i"):
            phones.append("k"); i += 2; continue
        if c == "g" and n in ("u", "ü") and after in ("e", "i"):
            phones.append("ɡ")
            if n == "ü": phones.append("w")
            i += 2; continue
        if c == "h":
            pass
        elif c == "c":
            phones.append("s" if n in ("e", "i") else "k")
        elif c == "g":
            phones.append("x" if n in ("e", "i") else "ɡ")
        elif c in ("j",):
            phones.append("x")
        elif c == "x":
            # General /ks/, with explicit exception for the common Mexican toponym.
            phones.extend(("x",) if w in ("mexico", "mexicano", "mexicana", "mexicanos", "mexicanas") else ("k", "s"))
        elif c == "r":
            phones.append("r" if i == 0 or w[i-1] in "nls" else "ɾ")
        elif c == "y":
            phones.append("i" if i == len(w)-1 else "ʝ")
        else:
            phones.append({"z":"s", "v":"b", "ñ":"ɲ", "ü":"u", "q":"k"}.get(c,c))
        i += 1
    if not phones or any(p not in IDS for p in phones):
        raise ValueError("unsupported pronunciation; add an IPA override")
    return phones

def encode_words(words, overrides=None):
    """Return per-word sequences of alternative phone-ID sets; overrides are exact IPA."""
    if overrides is None: overrides = {}
    if not isinstance(overrides, dict) or len(overrides)>1000:
        raise ValueError("IPA overrides must be a bounded object")
    lexicon = {}
    for w, phones in overrides.items():
        if not isinstance(w,str) or not 1<=len(w)<=80 or not key(w) or not isinstance(phones,list) or not 1<=len(phones)<=40:
            raise ValueError("invalid IPA override")
        if any(not isinstance(p,str) or p not in IDS or IDS[p] in (BLANK,DELIMITER,36,38,39) for p in phones):
            raise ValueError("unsupported IPA override token")
        lexicon[key(w)] = [(IDS[p],) for p in phones]
    result = []
    for index, word in enumerate(words):
        exact = lexicon.get(key(word))
        if exact is not None:
            result.append(exact); continue
        try:
            phones = pronunciation(word)
        except ValueError as exc:
            raise ValueError(f"word {index+1}: {exc}") from exc
        result.append([tuple(IDS[p] for p in ALTERNATIVES.get(phone,(phone,))) for phone in phones])
    return result
