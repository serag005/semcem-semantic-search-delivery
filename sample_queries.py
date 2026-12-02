"""Prints top results for a list of test queries (used to produce the sample for review).

Usage: python sample_queries.py [--top 5] > sample_search_results.txt
"""
import argparse

from semcem_search.search import SemcemSearch

QUERIES = [
    "ماركت", "market", "اخضر", "خضراء", "green",
    "عسل", "قهوة", "منظف ارضيات", "حاجة اغسل بيها المواعين",
    "عباية سوداء", "عبايه", "تيشرت اخضر رجالي", "بنطلون جينز", "شنطة جلد",
    "ملابس رياضية", "عطر رجالي", "كريم للبشرة", "تلفزيون", "ثلاجة", "نوت بوك",
    "dress for girls", "men leather bag", "wedding gift",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--index", default="index")
    args = ap.parse_args()
    s = SemcemSearch(args.index)
    for q in QUERIES:
        print(f"\n=== {q}")
        for r in s.search(q, args.top):
            print(f"  {r['product_id']:>5}  {r['score']:.3f}  [{r['department']}]  {r['name']}")


if __name__ == "__main__":
    main()
