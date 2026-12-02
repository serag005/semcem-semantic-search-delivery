"""Department and color knowledge.

IMPORTANT: category_id in the export is a number with no name. The mapping
below (CATEGORY_TO_DEPARTMENT) is our best guess from reading product names.
It is only used to add a department word to the search text, so a wrong guess
slightly weakens a search, it never hides a product. Edit
data/category_map.csv (generated from this file) if your real mapping differs.
"""
import re
from .text_utils import normalize

# Department -> words people may type for it (Arabic + English).
DEPARTMENTS = {
    "Market": ["ماركت", "بقالة", "سوبر ماركت", "مواد غذائية", "market", "grocery", "supermarket", "food"],
    "Fashion": ["أزياء", "موضة", "ملابس", "fashion", "clothing", "clothes"],
    "Home & Decor": ["ديكور", "مستلزمات المنزل", "أدوات منزلية", "home", "decor", "home decor"],
    "Health & Beauty": ["صحة وجمال", "جمال", "تجميل", "عناية", "health", "beauty", "cosmetics", "personal care"],
    "Home Appliances": ["أجهزة منزلية", "أجهزة كهربائية", "appliances", "home appliances", "electronics"],
    "Sports & Fitness": ["رياضة", "لياقة", "جيم", "sports", "fitness", "gym", "workout"],
    "Stationery & Office": ["أدوات مكتبية", "قرطاسية", "مكتب", "stationery", "office"],
    "Automotive": ["سيارات", "قطع غيار", "automotive", "car", "cars"],
}

# category_id -> department (best guess from product names; see note above)
CATEGORY_TO_DEPARTMENT = {
    2: "Fashion", 6: "Fashion", 7: "Fashion", 14: "Fashion", 17: "Fashion", 20: "Fashion",
    22: "Fashion", 49: "Fashion", 51: "Fashion", 52: "Fashion", 53: "Fashion", 56: "Fashion",
    89: "Fashion",
    4: "Market", 10: "Market", 19: "Market", 37: "Market", 66: "Market", 73: "Market",
    8: "Health & Beauty", 34: "Health & Beauty", 35: "Health & Beauty", 48: "Health & Beauty",
    64: "Health & Beauty",
    27: "Home & Decor", 69: "Home & Decor", 79: "Home & Decor", 88: "Home & Decor",
    28: "Home Appliances",
    30: "Sports & Fitness", 43: "Sports & Fitness",
    # 62 is deliberately NOT mapped: it mixes notebooks, handmade bags, cushions and clay pots.
}

# High-precision product words checked BEFORE the category (the category ids
# are mixed: e.g. 62 holds notebooks, handmade bags and clay pots).
# Order matters: first match wins.
_KEYWORD_RULES = [
    ("Automotive", r"سياره|سيارات|for car|car air|car sunshade|\bمحرك\b|اطارات"),
    ("Home Appliances", r"\btv\b|تلفزيون|خلاط|blender|غلايه|kettle|مبرد مياه|water dispenser|ثلاجه|مكواه|عجان|مروحه|\bfan\b|سخان|ميكروويف|microwave|\bwatts?\b|\bوات\b|شفاط|mixer"),
    ("Health & Beauty", r"عطر|perfume|سيروم|serum|شامبو|shampoo|لوشن|lotion|مزيل عرق|deodorant|scrub|كريم|بلسم|conditioner|ماسك|مرطب|skin|hair care|makeup|مكياج"),
    ("Stationery & Office", r"نوت بوك|notebook|دفتر|اجنده|قلم|stationery|مكتب"),
    ("Sports & Fitness", r"رياضي|رياضيه|workout|compression|كمبورشن|ملاكمه|boxing|\bgym\b|\bجيم\b|تمارين|fitness|يوجا"),
    ("Market", r"\b(?:ال)?(?:عسل|تمر|تمور|زيت|قهوه|شاي)\b|honey|dates|بهارات|spice|pepper|coffee|\btea\b|سهلب|عصير|juice|دقيق|flour|شوفان|oats|معمول|شيكولاته|chocolate|منظف|مبيض|مبيد|غسيل|صابون|معطر|cleaner|detergent|soap"),
    ("Home & Decor", r"ملايه|ملاءه|فوط|سجاده|طقم عشاء|اطباق|dish|مخده|وساده|خداديه|ستاير|ستائر|مفرش|لانش بوكس|lunch ?box|clay|ماكرامي|macrame|cushion|ديكور|decor"),
    ("Fashion", r"فستان|dress|عباي|اسدال|قفطان|kaftan|بنطل|بنطال|pants|jeans|جينز|تيشيرت|t shirt|tshirt|قميص|shirt|جاكيت|jacket|هودي|hoodie|سويت شيرت|حذاء|جزمه|shoes|sneakers|شنطه|bag|clutch|كلاتش|بلوزه|blouse|بيجاما|pajama"),
]
_KEYWORD_RULES = [(d, re.compile(rx)) for d, rx in _KEYWORD_RULES]


def department_for(name, category_id) -> str:
    """Return a department name, or '' when unknown."""
    text = normalize(name)
    for dept, rx in _KEYWORD_RULES:
        if rx.search(text):
            return dept
    try:
        cid = int(category_id)
    except (TypeError, ValueError):
        return ""
    return CATEGORY_TO_DEPARTMENT.get(cid, "")


# Color stems -> Arabic + English words added to the search text, so a query
# like "اخضر" / "خضراء" / "green" finds the same products.
_COLORS = [
    (r"خضر|green", "اخضر خضراء green"),
    (r"احمر|حمرا|red|bordeaux|burgundy|بوردو", "احمر حمراء red"),
    (r"ازرق|زرقا|blue|navy|كحلي", "ازرق زرقاء blue"),
    (r"اسود|سودا|black", "اسود سوداء black"),
    (r"ابيض|بيضا|white|offwhite", "ابيض بيضاء white"),
    (r"اصفر|صفرا|yellow|mustard|خردل", "اصفر صفراء yellow"),
    (r"وردي|pink|fuchsia|فوشيا", "وردي pink"),
    (r"بنفسج|purple|lavender|violet|موف", "بنفسجي purple"),
    (r"بني|brown|chocolate brown|coffee color", "بني brown"),
    (r"رمادي|gr[ae]y|رصاصي", "رمادي grey"),
    (r"بيج|beige", "بيج beige"),
    (r"برتقال|orange", "برتقالي orange"),
    (r"ذهب|gold", "ذهبي gold"),
    (r"فض[يه]|silver", "فضي silver"),
]
def _word_safe(rx: str) -> str:
    """English alternatives must match whole words ('red' must not match 'required')."""
    parts = []
    for alt in rx.split("|"):
        parts.append(rf"\b{alt}\b" if alt.isascii() else alt)
    return "|".join(parts)


_COLORS = [(re.compile(_word_safe(rx)), words) for rx, words in _COLORS]


def color_words(text) -> str:
    t = normalize(text)
    found = [words for rx, words in _COLORS if rx.search(t)]
    return " ".join(found)


def department_synonyms(dept: str) -> str:
    return " ".join(DEPARTMENTS.get(dept, []))


def match_department_query(query: str):
    """If the query is just a department word (e.g. 'ماركت'), return its name."""
    q = normalize(query)
    if not q:
        return None
    for dept, words in DEPARTMENTS.items():
        names = {normalize(w) for w in words} | {normalize(dept)}
        if q in names:
            return dept
    return None
