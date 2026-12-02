"""Small, editable synonym groups: Arabic, Egyptian dialect and English.

If a query contains any term of a group, the other terms are added to the
query before it is embedded (and a product whose name contains any term of the
group gets a small boost). Add or edit groups freely; no rebuild of the index
is needed, because this only touches the query.

All terms are written in the normalized form (see text_utils.normalize):
no tashkeel, ا for أ/إ/آ, ي for ى, ه for ة.
"""
from .text_utils import normalize

_GROUPS = [
    ["تلفزيون", "تلفاز", "شاشه", "tv", "television", "smart tv"],
    ["ثلاجه", "فريزر", "fridge", "refrigerator", "freezer"],
    ["خلاط", "blender"],
    ["غلايه", "kettle"],
    ["غساله", "washing machine"],
    ["مكواه", "iron"],
    ["مواعين", "اطباق", "اواني", "dishes", "plates", "dish soap", "منظف اطباق"],
    ["منظف", "تنظيف", "cleaner", "cleaning"],
    ["جزمه", "حذاء", "كوتشي", "shoes", "sneakers"],
    ["تيشيرت", "تيشرت", "t shirt", "tshirt", "tee"],
    ["بنطلون", "بنطال", "pants", "trousers"],
    ["جاكيت", "جاكت", "jacket"],
    ["فستان", "dress"],
    ["شنطه", "حقيبه", "bag", "handbag"],
    ["عطر", "برفان", "perfume", "fragrance"],
    ["عسل", "honey"],
    ["قهوه", "كوفي", "coffee"],
    ["تمر", "تمور", "dates"],
    ["شاي", "tea"],
    ["ملابس", "هدوم", "لبس", "clothes", "clothing", "wear"],
    ["هديه", "هدايا", "gift", "gifts"],
    ["اطفال", "طفل", "كيدز", "ولادي", "بناتي", "kids", "children", "boys", "girls"],
    ["رجالي", "رجال", "للرجال", "men", "mens"],
    ["حريمي", "حريمى", "نسائي", "نساء", "للنساء", "ladies", "women", "womens"],
    ["رياضه", "رياضي", "رياضيه", "sports", "sport", "workout", "gym", "fitness"],
    ["سياره", "عربيه", "car", "auto"],
    ["كريم", "cream"],
    ["شامبو", "shampoo"],
    ["مكياج", "ميكب", "makeup"],
    ["دفتر", "نوت بوك", "notebook"],
    ["قلم", "اقلام", "pen", "pens"],
    ["ملايه", "ملاءه", "مفرش", "bed sheet", "bedsheet"],
    ["سجاده", "prayer mat", "prayer rug"],
    ["نضاره", "شمسيه", "umbrella"],
    # colors (masculine / feminine / English)
    ["اخضر", "خضراء", "خضرا", "green"],
    ["احمر", "حمراء", "حمرا", "red"],
    ["ازرق", "زرقاء", "زرقا", "blue"],
    ["اسود", "سوداء", "سودا", "black"],
    ["ابيض", "بيضاء", "بيضا", "white"],
    ["اصفر", "صفراء", "صفرا", "yellow"],
    ["وردي", "pink"],
    ["بنفسجي", "موف", "purple"],
    ["بني", "brown"],
    ["رمادي", "رصاصي", "grey", "gray"],
    ["بيج", "beige"],
    ["برتقالي", "orange"],
    ["ذهبي", "gold"],
    ["فضي", "silver"],
]

# One-way groups: if the query has a TRIGGER word, the MEMBERS are added to the
# query (e.g. "ملابس" -> shirt, pants, ...). A member alone does not trigger the group.
_ONE_WAY = [
    (["ملابس", "هدوم", "لبس", "clothes", "clothing"],
     ["تيشيرت", "بنطلون", "فستان", "طقم", "بدله", "قميص", "shirt", "pants", "leggings",
      "shorts", "hoodie", "outfit", "set", "dress"]),
]

# words that carry no product meaning (ignored by the name-word boost only)
STOPWORDS = {normalize(w) for w in """
حاجه حاجات عايز عاوز عايزه ابغي اريد اشتري ابحث عن لو في من علي على الي ب ل بتاع بتاعت بيها بيه
اغسل اجيب هجيب ايه ازاي فين مناسب مناسبه جديد جديده احسن افضل
for the a an of and or with in to my i want need buy looking best new
""".split()}

_PADDED = []
for g in _GROUPS:
    terms = [normalize(t) for t in g]
    _PADDED.append(terms)

_ONE_WAY_N = [([normalize(t) for t in trig], [normalize(m) for m in mem]) for trig, mem in _ONE_WAY]


def _contains(padded_text: str, term: str) -> bool:
    return f" {term} " in padded_text


def with_prefix_variants(text_normalized: str) -> str:
    """Add each word again without the Arabic article 'ال' (المواعين -> مواعين)."""
    out = []
    for w in text_normalized.split():
        out.append(w)
        if w.startswith("ال") and len(w) > 4:
            out.append(w[2:])
    return " ".join(out)


def matched_groups(text: str):
    """Concepts (lists of terms) that have a term in `text`.

    Symmetric groups match on any member; one-way groups only on their trigger
    words, and then stand for trigger + members.
    """
    padded = f" {with_prefix_variants(normalize(text))} "
    out = [g for g in _PADDED if any(_contains(padded, t) for t in g)]
    out += [trig + mem for trig, mem in _ONE_WAY_N if any(_contains(padded, t) for t in trig)]
    return out


def covered_tokens(groups) -> set:
    """All words that belong to the matched concepts (so they are not counted twice)."""
    return {t for g in groups for t in g}


def expand_query(query_normalized: str) -> str:
    """Append the other terms of every matched group (max 6 extra terms per group)."""
    extra = []
    padded = f" {with_prefix_variants(query_normalized)} "
    for g in matched_groups(query_normalized):
        for t in g:
            if not _contains(padded, t) and t not in extra:
                extra.append(t)
            if len(extra) >= 24:
                break
    return query_normalized + (" " + " ".join(extra) if extra else "")
