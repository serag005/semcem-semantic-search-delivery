"""Step 3: search. Returns product ids ranked by meaning + a similarity score."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .departments import match_department_query
from .embedder import embed_query
from .synonyms import STOPWORDS, covered_tokens, expand_query, matched_groups, with_prefix_variants
from .text_utils import normalize, tokens

# Small, deliberate boosts on top of the cosine similarity (which sits roughly
# in the 0.7-0.9 range for this model, so these are noticeable but gentle).
NAME_TOKEN_BOOST = 0.04     # per query word found in the product name (max 3 counted)
DEPARTMENT_BOOST = 0.06     # query is just a department word, e.g. "ماركت"


class SemcemSearch:
    def __init__(self, index_dir="index"):
        d = Path(index_dir)
        self.emb = np.load(d / "embeddings.npy")
        self.meta = pd.read_csv(d / "products_meta.csv").fillna("")
        self.ids = self.meta["product_id"].to_numpy()
        self.names = [with_prefix_variants(n) for n in self.meta["name_normalized"].astype(str)]
        self.dept = self.meta["department"].astype(str).to_numpy()
        self.info = json.loads((d / "index_info.json").read_text(encoding="utf-8"))
        self._cache = {}

    def _query_vec(self, q):
        if q not in self._cache:
            if len(self._cache) > 5000:
                self._cache.clear()
            self._cache[q] = embed_query(q)
        return self._cache[q]

    def search(self, query, top_k=20, department=None):
        """Return a list of {product_id, score, name, department}."""
        qn = normalize(query)
        if not qn:
            return []
        # synonyms (Arabic / Egyptian / English) are added to the query text
        scores = self.emb @ self._query_vec(expand_query(qn))

        # light keyword boost: query word (or a synonym of it) inside the product name
        groups = matched_groups(qn)
        covered = covered_tokens(groups)   # a word that belongs to a synonym group counts once, as the group
        q_tokens = [t for t in with_prefix_variants(qn).split()
                    if len(t) > 1 and t not in STOPWORDS and t not in covered]
        if q_tokens or groups:
            hits = np.zeros(len(scores), dtype=np.float32)
            for i, nm in enumerate(self.names):
                words = set(nm.split())
                padded = f" {nm} "
                h = sum(1 for t in q_tokens if t in words)
                h += sum(1 for g in groups if any(f" {t} " in padded for t in g))
                hits[i] = min(h, 3)
            scores = scores + NAME_TOKEN_BOOST * hits

        dept = match_department_query(query)
        if dept:
            scores = scores + DEPARTMENT_BOOST * (self.dept == dept)
        if department:
            scores = np.where(self.dept == department, scores, -1.0)

        top_k = max(1, min(int(top_k), len(scores)))
        order = np.argpartition(-scores, top_k - 1)[:top_k]
        order = order[np.argsort(-scores[order])]
        return [
            {"product_id": int(self.ids[i]), "score": round(float(scores[i]), 4),
             "name": self.meta["name"].iloc[i], "department": str(self.dept[i])}
            for i in order
        ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query")
    ap.add_argument("--index", default="index")
    ap.add_argument("--top", type=int, default=10)
    args = ap.parse_args()
    s = SemcemSearch(args.index)
    for r in s.search(args.query, args.top):
        print(f"{r['product_id']:>5}  {r['score']:.3f}  [{r['department']}]  {r['name']}")


if __name__ == "__main__":
    main()
