"""
CLI to build FAISS vector index for `openclaw-stock-kb`.

Usage:
  python utils/build_stock_kb_vector_index.py
  python utils/build_stock_kb_vector_index.py --model sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
  python utils/build_stock_kb_vector_index.py --persist-dir ReportEngine/openclaw-stock-kb/.vector_store
"""

from __future__ import annotations

import argparse
from pathlib import Path

import sys

# Ensure project root is in sys.path for importing the `utils.*` namespace package.
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from utils.stock_kb_vectorstore import (
    VectorStoreConfig,
    build_vector_index,
    default_vector_persist_dir,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--backend",
        type=str,
        default="tfidf",
        choices=["st_faiss", "tfidf"],
        help="Vector backend: tfidf (offline, no HF) or st_faiss (needs local embedding model cache).",
    )
    parser.add_argument(
        "--model",
        type=str,
        default="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        help="sentence-transformers model name",
    )
    parser.add_argument(
        "--persist-dir",
        type=str,
        default=str(default_vector_persist_dir()),
        help="Directory to persist FAISS index and metadata",
    )
    parser.add_argument(
        "--chunk-max-chars",
        type=int,
        default=1200,
        help="Max chars per chunk",
    )
    parser.add_argument(
        "--chunk-overlap-chars",
        type=int,
        default=120,
        help="Overlap chars between chunks",
    )
    args = parser.parse_args()

    persist_dir = Path(args.persist_dir)
    cfg = VectorStoreConfig(
        persist_dir=persist_dir,
        model_name=args.model,
        chunk_max_chars=args.chunk_max_chars,
        chunk_overlap_chars=args.chunk_overlap_chars,
        backend=args.backend,
    )
    stats = build_vector_index(cfg)
    print("Build done:", stats)


if __name__ == "__main__":
    main()

