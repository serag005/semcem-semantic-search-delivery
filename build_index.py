"""Step 2: build the search index from cleaned_products.csv.

Usage:
    python build_index.py --data data --index index

Run this again whenever the product list changes (after clean_catalog.py).
"""
import argparse
import json
import re
import time
from pathlib import Path

import numpy as np
import pandas as pd

from semcem_search.departments import color_words, department_synonyms
from semcem_search.embedder import embed_passages
from semcem_search.synonyms import matched_groups
from semcem_search.text_utils import normalize

DESC_CHARS = 220  # how much of the description goes into the search text


def clean_description(text) -> str:
    t = "" if pd.isna(text) else str(text)
    t = re.sub(r"[•●▪◦•]", " ", t)
    return re.sub(r"\s+", " ", t).strip()[:DESC_CHARS]


def build_search_text(row) -> str:
    name = "" if pd.isna(row["name"]) else str(row["name"])
    desc = clean_description(row["description"])
    variants = "" if pd.isna(row.get("variants")) else str(row["variants"]).replace("||", " ")
    vendor = "" if pd.isna(row["vendor"]) else str(row["vendor"])
    dept = row["department"] if isinstance(row["department"], str) else ""
    colors = color_words(f"{name} {variants} {desc[:120]}")
    # Arabic/English/Egyptian equivalents of words in the NAME (e.g. "Workout Set" also gets
    # "رياضه رياضي sports gym ..."), so an English-named product matches an Arabic query.
    syn = " ".join(t for g in matched_groups(name) for t in g)
    parts = [
        name, name,                      # name twice: it is the strongest signal
        syn,
        desc,
        vendor,
        variants,
        colors,
        department_synonyms(dept),
    ]
    return normalize(" . ".join(p for p in parts if p))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data")
    ap.add_argument("--index", default="index")
    args = ap.parse_args()

    data, idx = Path(args.data), Path(args.index)
    idx.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(data / "cleaned_products.csv")

    texts = [build_search_text(r) for _, r in df.iterrows()]
    t0 = time.time()
    emb = embed_passages(texts)
    secs = time.time() - t0

    np.save(idx / "embeddings.npy", emb.astype(np.float32))
    meta = df[["product_id", "name", "name_normalized", "department", "thumbnail_img", "flags"]].copy()
    meta["department"] = meta["department"].fillna("")
    meta["flags"] = meta["flags"].fillna("")
    meta.to_csv(idx / "products_meta.csv", index=False, encoding="utf-8-sig")
    info = {
        "model": "multilingual-e5-small (4-bit, via nanoe5)",
        "products": int(len(df)),
        "dim": int(emb.shape[1]),
        "embedding_seconds": round(secs, 1),
        "embeddings_mb": round(emb.nbytes / 1e6, 1),
    }
    (idx / "index_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(info)


if __name__ == "__main__":
    main()
