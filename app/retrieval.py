"""Retriever factory shared by the answer chain (app.ask) and the eval (eval.run).

Every retriever has the same LangChain interface: invoke(query) -> list[Document],
ranked best-first, at most k documents. The query is a dict:

    {"tr": "Turkish question", "en": "English translation"}   # "en" only if translated

The question is translated once (app.translate); each branch then takes its language:

              ┌─ "tr" ─► dense ──┐
    query ────┼─ "en" ─► dense ──┼─► RRF (EnsembleRetriever) ─► top k
              └─ "en" ─► BM25 ───┘

- dense: embedding similarity in Qdrant (meaning; synonyms, Turkish <-> English)
- bm25:  keyword scores in memory (exact terms: "PopQA", "Recall@100", "Figure 1")
- fusion: Reciprocal Rank Fusion. Each chunk gets sum(weight / (RRF_C + rank)) over the
  lists it appears in; rank-based, so BM25 scores (e.g. 12.7) and cosine similarities
  (e.g. 0.83) never have to be put on the same scale. Dense branches weigh 1, BM25
  branches bm25_weight (BM25_WEIGHT, D54); only the ratio matters for the ranking.
"""

from collections.abc import Mapping
from functools import lru_cache
from operator import itemgetter
from typing import TypedDict

from langchain_classic.retrievers import EnsembleRetriever
from langchain_core.documents import Document
from langchain_core.runnables import Runnable, RunnableLambda

from app.bm25 import load_bm25_retriever
from app.rerank import RERANKERS, SentenceTransformerCrossEncoder, with_reranker
from app.vectorstore import get_vectorstore

RRF_C = 60  # from the original RRF paper; damps the gap between neighbouring top ranks


class Query(TypedDict, total=False):
    tr: str  # the question as asked
    en: str  # its English translation (translated variants only)


# variant -> branches as (query language, search engine). The ablation table in code.
BRANCHES: dict[str, list[tuple[str, str]]] = {
    "dense": [("tr", "dense")],
    "bm25": [("tr", "bm25")],
    "hybrid": [("tr", "dense"), ("tr", "bm25")],
    "dense_en": [("en", "dense")],
    "bm25_en": [("en", "bm25")],
    "dense_tr_en": [("tr", "dense"), ("en", "dense")],
    "hybrid_en": [("tr", "dense"), ("en", "dense"), ("en", "bm25")],
    # each engine in its best language, one vote each (hybrid_en gives dense 2 of 3 votes)
    "dense_tr_bm25_en": [("tr", "dense"), ("en", "bm25")],
}
RETRIEVERS = tuple(BRANCHES)


def needs_translation(name: str, reranker: str = "") -> bool:
    """Does the variant (or its reranker) read the English translation?"""
    reranker_lang = RERANKERS[reranker][1] if reranker else None
    return reranker_lang == "en" or any(lang == "en" for lang, _ in BRANCHES[name])


def uses_dense(name: str) -> bool:
    return any(engine == "dense" for _, engine in BRANCHES[name])


def compose(
    name: str, engines: Mapping[str, Runnable], k: int, bm25_weight: float = 1.0
) -> Runnable[Query, list[Document]]:
    """Wire the branches of a variant to the given engines (str -> list[Document]).

    bm25_weight: RRF weight of each BM25 branch; dense branches weigh 1. In hybrid_en,
    1 gives dense 2 of 3 votes; 2 makes BM25 count as much as both dense branches.
    """
    branches = [
        RunnableLambda(itemgetter(lang)) | engines[engine] for lang, engine in BRANCHES[name]
    ]
    cut = RunnableLambda(lambda docs: docs[:k])
    if len(branches) == 1:
        return branches[0] | cut
    # EnsembleRetriever types its input as str, but only passes it on to each branch
    # unchanged (langchain-classic 1.1.0, rank_fusion); tests/test_retrieval.py pins this.
    ensemble = EnsembleRetriever(
        retrievers=branches,
        weights=[bm25_weight if engine == "bm25" else 1.0 for _, engine in BRANCHES[name]],
        c=RRF_C,
        id_key="chunk_id",  # the same chunk from several lists counts once, scores added
    )
    # Several lists fuse into more unique chunks than any one list; keep the top k.
    return ensemble | cut


@lru_cache
def get_cross_encoder(reranker: str) -> SentenceTransformerCrossEncoder:
    """Loaded once per process; the eval reads its truncation counter."""
    return SentenceTransformerCrossEncoder(RERANKERS[reranker][0])


def build_retriever(
    name: str,
    k: int,
    model: str | None = None,
    reranker: str = "",
    candidates: int = 20,
    depth: int = 20,
    bm25_weight: float = 1.0,
) -> Runnable[Query, list[Document]]:
    """k documents from variant `name`; with a reranker: `candidates` reranked down to k.

    depth: how many results each branch returns before fusion (at least k). RRF rewards
    a chunk found by several branches, which it can only see if the lists are deep
    enough: with depth = k, the fused top k depends on k itself (D37).
    """
    if name not in BRANCHES:
        raise ValueError(f"unknown retriever {name!r}; choose from {RETRIEVERS}")
    if reranker:
        if reranker not in RERANKERS:
            raise ValueError(f"unknown reranker {reranker!r}; choose from {tuple(RERANKERS)}")
        base = build_retriever(
            name, candidates, model, depth=max(depth, candidates), bm25_weight=bm25_weight
        )
        return with_reranker(base, get_cross_encoder(reranker), RERANKERS[reranker][1], k)
    depth = max(depth, k)
    engines: dict[str, Runnable] = {}  # each engine built once, shared by its branches
    if uses_dense(name):
        engines["dense"] = get_vectorstore(model).as_retriever(search_kwargs={"k": depth})
    if any(engine == "bm25" for _, engine in BRANCHES[name]):
        engines["bm25"] = load_bm25_retriever(k=depth)
    return compose(name, engines, k, bm25_weight)
