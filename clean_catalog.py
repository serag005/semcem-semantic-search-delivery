"""Step 1: clean the product export and write a removal report.

Usage:
    python clean_catalog.py path/to/products.xlsx --out data

product_id = the row number in the ORIGINAL file (first product = 1).
It is assigned BEFORE any cleaning, so ids never shift when rows are removed.
Rows are removed only for the reasons listed in RULES below. Everything
suspicious-but-usable is kept and flagged in the 'flags' column instead.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

import pandas as pd

from semcem_search.departments import department_for
from semcem_search.text_utils import normalize

JUNK_NAME_RE = re.compile(r"^\s*untitled", re.I)
SYMBOL_ONLY_RE = re.compile(r"^[\W\d_]+$", re.UNICODE)  # only digits / symbols


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def junk_name_reason(name: str, desc: str):
    n = (name or "").strip()
    if not n:
        return "empty name"
    if JUNK_NAME_RE.match(n):
        return "name is 'Untitled...'"
    if SYMBOL_ONLY_RE.match(n):
        return "name is only digits/symbols"
    if len(n) <= 2:
        return "name 1-2 characters"
    if len(n) <= 4 and len((desc or "").strip()) < 50:
        return "name <= 4 characters and no real description"
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--out", default="data")
    args = ap.parse_args()

    src = Path(args.input)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    df = pd.read_excel(src)
    total = len(df)
    # serial number = row in the original file (1-based), assigned first
    df.insert(0, "product_id", range(1, total + 1))

    name = df["name"].fillna("").astype(str)
    desc = df["description"].fillna("").astype(str)
    thumb = df["thumbnail_img"].fillna("").astype(str).str.strip()

    reason = pd.Series([None] * total, index=df.index, dtype="object")
    steps = []

    def apply(step_label, mask):
        """Mark rows in `mask` (not already removed) with step_label."""
        mask = mask & reason.isna()
        reason[mask] = step_label
        steps.append({"rule": step_label, "removed": int(mask.sum())})

    # 1. junk names
    junk = pd.Series([junk_name_reason(n, d) for n, d in zip(name, desc)], index=df.index, dtype="object")
    for r in junk.dropna().unique():
        apply(f"junk name: {r}", junk == r)

    # 2. exact duplicates: same name + same vendor + same description (keep the first)
    vendor = df["vendor"].fillna("").astype(str).str.strip().str.lower()
    key = name.str.strip().str.lower() + "||" + vendor + "||" + desc.str.strip().str.lower()
    live = reason.isna()
    dup1 = pd.Series(False, index=df.index)
    dup1[live] = key[live].duplicated(keep="first")
    apply("duplicate: same name, vendor and description", dup1)

    # 3. same name + same (non-empty) description from a different vendor
    key2 = name.str.strip().str.lower() + "||" + desc.str.strip().str.lower()
    live = reason.isna() & (desc.str.strip() != "")
    dup2 = pd.Series(False, index=df.index)
    dup2[live] = key2[live].duplicated(keep="first")
    apply("duplicate: same name and same description (other vendor)", dup2)

    # 4. no image link (we use the image link as the second identifier)
    apply("no thumbnail image link", thumb == "")

    keep = reason.isna()
    removed = df[~keep].copy()
    removed.insert(1, "removal_reason", reason[~keep])
    cleaned = df[keep].copy()

    # flags: kept on purpose, but worth knowing about
    price = pd.to_numeric(cleaned["unit_price"], errors="coerce")
    flags = pd.Series("", index=cleaned.index, dtype="object")

    def flag(mask, label):
        nonlocal flags
        flags = flags.where(~mask, flags + (label + ";"))

    flag(price.isna() | (price <= 0), "missing_price")
    flag((price > 0) & (price < 5), "suspicious_price")
    flag(cleaned["description"].fillna("").astype(str).str.strip() == "", "empty_description")
    flag((cleaned["description"].fillna("").astype(str).str.strip().str.len().between(1, 49)), "short_description")
    flag(cleaned["category_id"].isna(), "missing_category")
    nv = cleaned["name"].fillna("").astype(str).str.strip().str.lower() + "||" + \
        cleaned["vendor"].fillna("").astype(str).str.strip().str.lower()
    flag(nv.duplicated(keep=False), "same_name_and_vendor_as_another_product")
    cleaned["flags"] = flags.str.rstrip(";")

    cleaned["department"] = [department_for(n, c) for n, c in zip(cleaned["name"], cleaned["category_id"])]
    cleaned["name_normalized"] = cleaned["name"].map(normalize)

    # strings_to_urls=False: some image cells hold very long comma-separated URL lists
    with pd.ExcelWriter(out / "cleaned_products.xlsx", engine="xlsxwriter",
                        engine_kwargs={"options": {"strings_to_urls": False}}) as xw:
        cleaned.to_excel(xw, index=False)
    cleaned.to_csv(out / "cleaned_products.csv", index=False, encoding="utf-8-sig")
    removed[["product_id", "removal_reason", "name", "vendor", "unit_price", "thumbnail_img"]].to_csv(
        out / "removed_products.csv", index=False, encoding="utf-8-sig")

    # category map (editable) for the client's team
    from semcem_search.departments import CATEGORY_TO_DEPARTMENT
    cat_counts = df["category_id"].value_counts()
    pd.DataFrame(
        [{"category_id": int(c), "products_in_file": int(n), "department_guess": CATEGORY_TO_DEPARTMENT.get(int(c), "")}
         for c, n in cat_counts.items()]
    ).to_csv(out / "category_map.csv", index=False, encoding="utf-8-sig")

    report = {
        "source_file": src.name,
        "source_sha256": sha256(src),
        "total_rows": total,
        "removal_steps": steps,
        "removed_total": int((~keep).sum()),
        "valid_total": int(keep.sum()),
        "flag_counts": {
            f: int(cleaned["flags"].str.contains(f).sum())
            for f in ["missing_price", "suspicious_price", "empty_description", "short_description", "missing_category", "same_name_and_vendor_as_another_product"]
        },
        "department_counts": cleaned["department"].replace("", "(unknown)").value_counts().to_dict(),
        "note": "product_id = row number in the original file (first product = 1).",
    }
    (out / "cleaning_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"total {total} | removed {report['removed_total']} | valid {report['valid_total']}")
    for s in steps:
        print(f"  - {s['rule']}: {s['removed']}")
    print("flags:", report["flag_counts"])
    print("departments:", report["department_counts"])


if __name__ == "__main__":
    main()
