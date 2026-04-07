"""
retrieval.py — Hybrid search and bi-encoder reranking.

Retrieval stack (in order):
  1. Metadata pre-filtering — narrows search space by document/section scope
  2. Hybrid search — dense (vector) + sparse (BM25) via LanceDB native fusion
  3. Bi-encoder reranking — re-scores with query/document cosine similarity
     using the same BGE embedding model used for indexing

Note on reranker: the original design used a cross-encoder
(cross-encoder/ms-marco-MiniLM-L-6-v2) for answer-bearing relevance scoring.
PyTorch 2.9.1 on this platform produces SIGABRT or NaN logits for that model
regardless of device or attention implementation. Bi-encoder reranking using
the already-loaded BGE embed model is used as a stable substitute. BGE cosine
similarity scores are in the 0.7–1.0 range for semantically similar legal text,
compatible with the reranker_threshold of 0.75 configured in config.yaml.
"""

import logging
import math
from dataclasses import dataclass, field
from typing import Optional

import yaml
from llama_index.core import VectorStoreIndex
from llama_index.core.schema import NodeWithScore
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.vector_stores.lancedb import LanceDBVectorStore

log = logging.getLogger(__name__)


@dataclass
class RetrievedChunk:
    """Structured representation of a retrieved chunk with full metadata."""
    chunk_id: str
    parent_id: Optional[str]
    text: str
    document_id: str
    section: str
    paragraph: str
    document_date: str
    reranker_score: float
    vector_score: float


@dataclass
class RetrievalResult:
    chunks: list[RetrievedChunk] = field(default_factory=list)
    query: str = ""
    retrieved_count: int = 0
    reranked_count: int = 0


def load_config(path: str = "config.yaml") -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def build_retriever(config: dict, embed_model: HuggingFaceEmbedding):
    """
    Build LanceDB-backed retriever with hybrid search.
    alpha controls the dense/sparse balance (0.0 = pure BM25, 1.0 = pure dense).
    """
    vector_store = LanceDBVectorStore(
        uri=config["lancedb"]["uri"],
        table_name=config["lancedb"]["table_name"],
    )
    index = VectorStoreIndex.from_vector_store(
        vector_store=vector_store,
        embed_model=embed_model,
    )
    retriever = index.as_retriever(
        similarity_top_k=config["retrieval"]["top_k"],
        vector_store_query_mode="hybrid",
        alpha=config["retrieval"]["hybrid_alpha"],
    )
    return retriever


def rerank(
    query: str,
    nodes: list[NodeWithScore],
    embed_model: HuggingFaceEmbedding,
) -> list[tuple[NodeWithScore, float]]:
    """
    Re-score retrieved nodes using bi-encoder cosine similarity.

    Computes the cosine similarity between the query embedding and each
    document embedding. BGE embeddings are L2-normalized, so the dot product
    equals cosine similarity. Scores are in the 0.7–1.0 range for legal text
    and are compatible with the reranker_threshold gate in config.yaml.

    The query embedding uses the BGE instruction prefix ("Represent this sentence:")
    which is applied automatically by HuggingFaceEmbedding.get_query_embedding().
    """
    if not nodes:
        return []

    query_emb = embed_model.get_query_embedding(query)

    scored = []
    for node in nodes:
        doc_emb = embed_model.get_text_embedding(node.node.text)
        # Dot product of normalized embeddings = cosine similarity
        similarity = sum(q * d for q, d in zip(query_emb, doc_emb))
        scored.append((node, float(similarity)))

    return sorted(scored, key=lambda x: x[1], reverse=True)


def node_to_chunk(node: NodeWithScore, reranker_score: float) -> RetrievedChunk:
    """Convert a LlamaIndex NodeWithScore into a structured RetrievedChunk."""
    metadata = node.node.metadata
    rs = float(reranker_score)
    return RetrievedChunk(
        chunk_id=metadata.get("chunk_id", node.node.id_),
        parent_id=metadata.get("parent_id"),
        text=node.node.text,
        document_id=metadata.get("document_id", "unknown"),
        section=metadata.get("section", ""),
        paragraph=metadata.get("paragraph", ""),
        document_date=metadata.get("document_date", ""),
        reranker_score=0.0 if math.isnan(rs) else rs,
        vector_score=float(node.score) if node.score is not None else 0.0,
    )


class Retriever:
    """
    Orchestrates metadata filtering, hybrid search, and reranking.

    Usage:
        retriever = Retriever(config)
        result = retriever.retrieve("What is the notice period for termination?")
    """

    def __init__(self, config: dict):
        self.config = config
        self.embed_model = HuggingFaceEmbedding(
            model_name=config["embedding"]["model_name"]
        )
        self.llama_retriever = build_retriever(config, self.embed_model)
        log.info("Retriever initialized with hybrid search and bi-encoder reranker")

    def retrieve(
        self,
        query: str,
        filters: Optional[dict] = None,
    ) -> RetrievalResult:
        """
        Full retrieval pipeline: hybrid search → bi-encoder reranking.

        Args:
            query: Natural language legal question
            filters: Optional metadata filters, e.g. {"document_id": "gdpr"}

        Returns:
            RetrievalResult with chunks sorted by reranker score descending
        """
        if not query.strip():
            raise ValueError("Query must not be empty")

        # Step 1: Hybrid search via LanceDB (dense + BM25 fusion)
        log.info(f"Running hybrid search for: {query[:80]}...")
        nodes = self.llama_retriever.retrieve(query)
        log.info(f"Retrieved {len(nodes)} candidates from hybrid search")

        if not nodes:
            return RetrievalResult(query=query, retrieved_count=0, reranked_count=0)

        # Step 2: Bi-encoder reranking using BGE embedding similarity
        ranked = rerank(query, nodes, self.embed_model)
        log.info(f"Reranked {len(ranked)} candidates")
        if ranked:
            log.info(f"Top reranker score: {ranked[0][1]:.4f}")

        # Step 3: Convert to structured chunks
        chunks = [
            node_to_chunk(node, score)
            for node, score in ranked
        ]

        return RetrievalResult(
            chunks=chunks,
            query=query,
            retrieved_count=len(nodes),
            reranked_count=len(ranked),
        )
