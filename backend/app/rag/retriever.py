"""Hybrid Retriever (Dense Qdrant + BM25Okapi -> RRF) và CrossEncoder Reranker."""

from typing import List, Optional, Tuple

import numpy as np
from langchain_core.documents import Document
from rank_bm25 import BM25Okapi

from app.config import Settings
from app.rag.utils import bm25_tokenize, rrf_fuse


def doc_key(doc: Document) -> Tuple[str, int]:
    return (str(doc.metadata.get("support_id", "")), int(doc.metadata.get("chunk", 0)))


class HybridRetriever:
    """Thread-safe Hybrid Retriever sử dụng Qdrant + BM25Okapi + Reranker."""

    def __init__(self, vectorstore, docs: List[Document], reranker, settings: Settings):
        self.vectorstore = vectorstore
        self.docs = docs
        self.reranker = reranker
        self.settings = settings
        tokenized_corpus = [bm25_tokenize(d.page_content) for d in docs]
        self._bm25 = BM25Okapi(tokenized_corpus)

    def dense_search(self, query: str, k: int) -> List[Document]:
        return self.vectorstore.similarity_search(query, k=k)

    def bm25_search(self, query: str, k: int) -> List[Document]:
        if not self.docs:
            return []
        q_tokens = bm25_tokenize(query)
        scores = np.asarray(self._bm25.get_scores(q_tokens))
        top_k = min(k, len(self.docs))
        order = np.argsort(-scores)[:top_k]
        return [self.docs[int(i)] for i in order]

    def hybrid_retrieve(
        self,
        query: str,
        k_dense: Optional[int] = None,
        k_bm25: Optional[int] = None,
    ) -> List[Tuple[Document, float]]:
        kd = k_dense or self.settings.K_DENSE
        kb = k_bm25 or self.settings.K_BM25
        dense_docs = self.dense_search(query, kd)
        bm25_docs = self.bm25_search(query, kb)
        return rrf_fuse((dense_docs, bm25_docs), key_fn=doc_key, rrf_k=self.settings.RRF_K)

    def rerank(
        self,
        query: str,
        docs: List[Document],
        top_k: int,
    ) -> List[Tuple[Document, float]]:
        if not docs:
            return []
        pairs = [(query, d.page_content) for d in docs]
        scores = self.reranker.predict(pairs, batch_size=16, show_progress_bar=False)
        scores_arr = np.asarray(scores)
        order = np.argsort(-scores_arr)[:top_k]
        return [(docs[int(i)], float(scores_arr[int(i)])) for i in order]
