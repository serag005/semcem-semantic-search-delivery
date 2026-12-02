"""Embedding model wrapper.

Uses nanoe5: the multilingual-e5-small model (Arabic + English) bundled inside
the pip package, 4-bit quantized, CPU only. No PyTorch, no model download,
no API key, no per-search cost.

To use a different model later, only these two functions need to change; the
rest of the code just needs unit-length float vectors.
"""
import numpy as np


def embed_passages(texts, batch_size=64) -> np.ndarray:
    import nanoe5
    out = []
    for i in range(0, len(texts), batch_size):
        out.append(np.asarray(nanoe5.passage(list(texts[i:i + batch_size])), dtype=np.float32))
    return np.vstack(out)


def embed_query(text) -> np.ndarray:
    import nanoe5
    return np.asarray(nanoe5.query(text), dtype=np.float32)
