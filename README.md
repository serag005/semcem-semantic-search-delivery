# semcem semantic search — بحث ذكي لمنتجات semcem

العربي أولاً، والإنجليزي بعده. / Arabic first, English below.

---

## بالعربي

### ده إيه؟

بحث بالمعنى (Semantic Search) لمنتجات الموقع، بيفهم العربي والإنجليزي. يعني لو العميل كتب "اخضر" أو "خضراء" أو "green" هيرجعله نفس المنتجات، ولو كتب "ماركت" هيرجع منتجات قسم الماركت، حتى لو الكلمة مش مكتوبة في اسم المنتج.

الكود بيرجع **قايمة بأرقام المنتجات مترتبة بالأقرب للمعنى + درجة التشابه**. المبرمج عندكم بياخد الأرقام دي ويعرض المنتجات بتصميم الموقع الحالي. الدمج في الموقع نفسه مش جزء من الشغل ده.

### الموديل وتكلفة التشغيل

- الموديل: multilingual-e5-small (بيدعم عربي وإنجليزي)، متضمَّن جوه حزمة pip اسمها `nanoe5`، فمفيش تحميل ولا API key ولا مصاريف شهرية.
- بيشتغل على المعالج (CPU) بس، من غير PyTorch ولا كارت شاشة.
- الأرقام اللي اتقاست على جهاز بمعالجين (2 cores): البحث الواحد حوالي 30 ملي ثانية، والذاكرة حوالي 120 ميجا، وملف الفهرس حوالي 6.5 ميجا لـ 4,236 منتج.
- بناء الفهرس بالكامل (مرة واحدة، أو لما المنتجات تتغير) أخد حوالي 10 دقايق على الجهاز ده. على سيرفر أقوى هيكون أسرع.

### المتطلبات

- Python 3.10 أو أحدث (اتجرب على 3.13 بس).
- نظام Linux (x86_64 أو ARM) أو macOS بمعالج Apple Silicon. حزمة `nanoe5` مفيهاش نسخة جاهزة لـ Windows ولا macOS Intel، فلو السيرفر Windows قولولي.
- لو السيرفر استضافة مشتركة (shared hosting) مفيهاش Python، الكود مش هيشتغل عليها. محتاج VPS أو سيرفر فيه Python (أو جهاز منفصل تشغلوا عليه البحث ويكلمه الموقع).

### التشغيل (4 خطوات)

```bash
pip install -r requirements.txt

# 1) تنضيف ملف المنتجات (ادّيله ملف الإكسل الأصلي)
python clean_catalog.py products.xlsx --out data

# 2) بناء الفهرس
python build_index.py --data data --index index

# 3) تجربة بحث
python -m semcem_search.search "ماركت" --top 10

# 4) (اختياري) تشغيله كـ endpoint
uvicorn api:app --host 127.0.0.1 --port 8000
# مثال:  GET http://127.0.0.1:8000/search?q=اخضر&limit=20
```

الـ endpoint بيرجع:

```json
{"query": "اخضر", "results": [{"product_id": 3181, "score": 0.9386}, {"product_id": 1156, "score": 0.9277}]}
```

ملحوظة: خلّي الـ endpoint على `127.0.0.1` (داخلي) وخلّي الباك إند هو اللي يكلمه، ومتفتحوش للإنترنت زي ما هو.

أو من كود Python مباشرة:

```python
from semcem_search.search import SemcemSearch
s = SemcemSearch("index")
s.search("عباية سوداء", top_k=20)   # -> [{"product_id": 3381, "score": 0.98, ...}, ...]
```

### أهم حاجة: رقم المنتج (product_id)

الملف اللي اتبعت مفيهوش ID، فاستخدمنا **الرقم التسلسلي = ترتيب الصف في الملف الأصلي (أول منتج = 1)**. الرقم ده اتحط قبل أي تنضيف، فمتغيرش لما بنشيل صفوف. ولينك الصورة (`thumbnail_img`) موجود كمعرّف تاني للتأكد.

⚠️ لو الملف اتصدّر تاني بترتيب مختلف، الأرقام هتتغير. ملف `cleaning_report.json` فيه بصمة (SHA-256) للملف الأصلي اللي اشتغلنا عليه. وأحسن حل: ضيفوا عمود ID حقيقي من قاعدة بياناتكم في ملف المنتجات، وساعتها اربطوا بيه.

### محتويات الحزمة

| الملف | الوصف |
|---|---|
| `clean_catalog.py` | تنضيف الملف + تقرير المحذوف |
| `build_index.py` | بناء الفهرس (يتشغل تاني كل ما المنتجات تتغير) |
| `semcem_search/` | كود البحث (`search.py`) والتطبيع العربي والمرادفات والأقسام |
| `api.py` | endpoint اختياري (FastAPI) |
| `data/cleaned_products.xlsx` و `.csv` | الملف النضيف (4,236 منتج) |
| `data/removed_products.csv` | المنتجات المحذوفة (255) وسبب حذف كل واحد |
| `data/cleaning_report.json` | ملخص التنضيف والأعداد |
| `data/category_map.csv` | تخمين ربط أرقام التصنيفات بالأقسام (انظر تحت) |
| `data/sample_search_results.txt` | نتايج تجريبية لعينة بحث |
| `index/` | الفهرس الجاهز (يشتغل على طول من غير ما تبنوه) |

### التنضيف: إيه اللي اتشال وإيه اللي فضل

المنتج بيتشال في الحالات دي بس (والأعداد الدقيقة في `cleaning_report.json`):

- اسم مش مفهوم: "Untitled..." أو أرقام/رموز بس أو حرف أو حرفين.
- تكرار حقيقي: نفس الاسم ونفس البائع ونفس الوصف (بنفضل أول واحد).
- مفيش لينك صورة.

حاجات **فضلت** بس اتعلّم عليها في عمود `flags`: بدون سعر، وصف قصير أو فاضي، من غير تصنيف، ونفس الاسم والبائع لمنتج تاني (ممكن يكون لون أو مقاس مختلف). كل صف اتشال موجود في `removed_products.csv` لو حابين ترجعوه.

أعمدة `published` و`approved` في الملف فاضية في معظم الصفوف، فمقدرناش نعتمد عليهم. لو فيه منتجات مش المفروض تظهر في البحث (مخفية أو مش معتمدة)، فلتروها من عندكم بعد ما البحث يرجع الأرقام.

### الأقسام

التصنيفات في الملف أرقام بس. ربطناها بأقسام الموقع بالتخمين من أسماء المنتجات (+ كلمات مفتاحية)، والتخمين ده بس بيضيف اسم القسم ومرادفاته (زي: ماركت = بقالة = سوبر ماركت) لنص البحث. لو غلط في منتج أو اتنين بيضعّف نتيجتهم بس، مش بيخفيهم. لو عندكم الجدول الحقيقي للأقسام، عدّلوا `CATEGORY_TO_DEPARTMENT` في `semcem_search/departments.py` وأعيدوا خطوتين 1 و2.

### لما تنزلوا منتجات جديدة

صدّروا ملف المنتجات الجديد وشغّلوا خطوة 1 و2 تاني. (بياخد دقايق حسب قوة السيرفر.) ولو الترتيب اتغير راجعوا تحذير الـ product_id فوق.

### تعديل المرادفات

ملف `semcem_search/synonyms.py` فيه مجموعات كلمات (عربي، مصري، إنجليزي) زي: تلفزيون = شاشة = TV، مواعين = أطباق، الألوان بمذكّرها ومؤنّثها. تقدروا تضيفوا مجموعات من غير ما تعيدوا بناء الفهرس. المرادفات بتتحط في نص البحث بس.

### حدود لازم تعرفوها (بصراحة)

- ده موديل صغير ومضغوط عشان يشتغل من غير تكلفة. بيفهم المعنى كويس في أغلب الحالات، لكن:
  - اللهجة والأخطاء الإملائية الكبيرة مش مضمونة. الفروق البسيطة زي الهمزة والتاء المربوطة والياء مطبَّعة، لكن جملة بلهجة غريبة ممكن تطلع نتايج ضعيفة.
  - الربط بين العربي والإنجليزي للكلمات النادرة أضعف من الكلمات الشائعة. المرادفات (فوق) بتساعد في ده.
- لو المنتج مش موجود في الموقع أصلاً (مثلاً "ثلاجة" ومفيش غير مبرد مياه بثلاجة)، البحث هيرجع أقرب حاجة، مش "مفيش نتايج". لو عايزين تخفوا النتايج الضعيفة، حطوا حد أدنى لـ `score` على حسب تجربتكم (النتايج الضعيفة بتبقى قريبة من 0.86 وطالع).
- `score` درجة ترتيب مش نسبة مئوية، وممكن تعدّي 1.0 شوية لأن فيه تعزيز بسيط للكلمات المطابقة في الاسم.
- ما اتعملش اختبار على مستخدمين حقيقيين. نتايج العينة في `data/sample_search_results.txt`.

---

## English

### What this is

Semantic (meaning-based) product search for semcem.com that understands Arabic and English. "اخضر", "خضراء" and "green" return the same products, and "ماركت" returns Market-department products even though the word is not in the product names.

It returns a **ranked list of product ids with a similarity score**. Your developer takes those ids and renders the products in the existing site design. Integrating it into the site is not part of this package.

### Model and running cost

- Model: multilingual-e5-small (Arabic + English), bundled inside the pip package `nanoe5` (4-bit quantized). No download, no API key, no per-search cost.
- CPU only, no PyTorch, no GPU.
- Measured on a 2-core machine: about 30 ms per search, about 120 MB RAM, a 6.5 MB index for 4,236 products.
- Building the whole index (once, or whenever products change) took about 10 minutes on that machine. Expect faster on a stronger server.

### Requirements

- Python 3.10 or newer (tested on 3.13 only).
- Linux (x86_64 or ARM) or macOS on Apple Silicon. `nanoe5` has no prebuilt wheel for Windows or Intel Macs.
- A server where you can run Python (a VPS or similar). Typical shared PHP hosting without Python will not work; in that case run the search on a separate small machine that the site calls.

### Quick start

```bash
pip install -r requirements.txt
python clean_catalog.py products.xlsx --out data      # 1) clean the catalog
python build_index.py --data data --index index       # 2) build the index
python -m semcem_search.search "ماركت" --top 10        # 3) try a search
uvicorn api:app --host 127.0.0.1 --port 8000          # 4) optional HTTP endpoint
# GET /search?q=green&limit=20  ->  {"query": "green", "results": [{"product_id": 3181, "score": 0.9386}, ...]}
```

Keep the endpoint on 127.0.0.1 and let your backend call it; do not expose it to the internet as is.

### Product ids (important)

The export has no ID column, so `product_id` = **the row number in the original file (first product = 1)**, assigned before any cleaning so ids never shift when rows are removed. `thumbnail_img` (the image link) is the second identifier. If the file is re-exported in a different order, the ids will change; `cleaning_report.json` stores the SHA-256 of the file we worked on. Best fix: add a real ID column from your database to the export and join on it.

### Cleaning rules

Removed (255 rows, each listed with its reason in `data/removed_products.csv`): unclear names ("Untitled...", digits/symbols only, 1–2 characters), exact duplicates (same name, vendor and description), and rows with no image link. Kept but flagged in the `flags` column: missing price, short/empty description, missing category, and same name and vendor as another product (may just be another color/size). The `published` and `approved` columns are empty in most rows, so they were not used for filtering; filter hidden or unapproved products on your side.

### Departments

`category_id` is a bare number, so we mapped it to the site's departments by reading product names plus keyword rules. This only adds the department name and its synonyms to a product's search text, so a wrong guess weakens one product's ranking; it never hides it. If you have the real mapping, edit `CATEGORY_TO_DEPARTMENT` in `semcem_search/departments.py` and rerun steps 1 and 2.

### When products change

Export again and rerun steps 1 and 2 (minutes, depending on the server). Re-check the product_id note above if the row order changed.

### Editing synonyms

`semcem_search/synonyms.py` holds synonym groups (Arabic, Egyptian dialect, English), e.g. تلفزيون = شاشة = TV, مواعين = أطباق, colors in masculine and feminine forms. You can add groups without rebuilding the index, because they only affect the query.

### Honest limits

- This is a small, compressed model chosen so it runs at no cost. It handles most meaning-based searches well, but:
  - Dialect and heavy misspellings are not guaranteed. Small variations (hamza, ta marbuta, ya) are normalized; unusual phrasing may give weak results.
  - Matching Arabic to English for rare words is weaker than for common words. The synonym list helps.
- If a product does not exist on the site (e.g. "ثلاجة" when there is only a water dispenser with a built-in fridge), search returns the closest items rather than "no results". To hide weak matches, set a minimum `score` based on your own testing (weak matches sit around 0.86 and below).
- `score` is a ranking score, not a percentage, and can slightly exceed 1.0 because of a small boost for words that match the product name.
- It was not tested with real users. Sample results are in `data/sample_search_results.txt`.
