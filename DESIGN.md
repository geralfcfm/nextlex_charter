# Design Note

## Chunking Strategy

Legal meaning is context-dependent: a clause in isolation can mean something different than within its section. Flat fixed-size chunking splits legal statements mid-thought and produces ambiguous citations.

The system uses **hierarchical chunking** with two node tiers:

- **Child nodes (256 tokens, 50-token overlap):** The retrieval unit. Sized to fit within BGE-small's 512-token ceiling with room for the query prefix. Overlap prevents cross-boundary splits from losing sentence context.
- **Parent nodes (1024 tokens, no overlap):** The citation unit. Section boundaries are semantically hard in legal text — a clause in Section 3 does not inherit meaning from Section 2. At 1024 tokens, a parent node captures a complete legal section.

Retrieval operates on children. Citations point to parents. This gives clause-level precision and section-level verifiability — the unit an attorney can locate in the source document.

## Retrieval Approach

Two signals are fused at retrieval time:

**Hybrid search (dense + BM25):** Dense vector search finds semantically similar passages but misses exact legal terms, statute numbers, and defined terms. BM25 finds exact term matches but misses paraphrased provisions. Legal queries require both. LanceDB fuses the two natively (HNSW + tantivy BM25) with a configurable alpha blending parameter.

**Bi-encoder reranking:** The retriever returns candidates ranked by similarity. The reranker rescores them by answer-bearing relevance — whether the (query, chunk) pair actually contains an answer, not just related content. Topical similarity is not the same as answer-bearing relevance, and a legal system must distinguish the two before generating anything. The current implementation uses BGE-small cosine similarity as a stable substitute for a cross-encoder (which produces NaN logits on Apple Silicon with PyTorch 2.9.1). Production deployment should restore cross-encoder reranking.

Pre-generation gates run before the LLM is called: score gating (weak retrieval), contradiction detection, and ambiguity detection. These fail fast and cheaply — a GPT-4o classification call is an order of magnitude cheaper than a generation call that will be discarded.

## Citation Strategy

Citations are verified mechanically, not trusted to the LLM:

1. Each retrieved chunk is wrapped with its metadata (`Document ID`, `Section`, `Chunk ID`, `Date`) in the context block. The LLM copies identifiers from these blocks — citation is mechanical, not interpretive.
2. Every `chunk_id` in the output is checked against the retrieved set post-generation. Citations not in the retrieved set are removed; if all citations are hallucinated, the answer is discarded.
3. The LLM's self-reported confidence is cross-checked against objective reranker scores. It is never upgraded — only confirmed or downgraded. Overconfidence in legal contexts is more dangerous than underconfidence.

## Production Scaling and Hardening

**Storage:** Replace LanceDB (embedded) with Qdrant (clustered). Data isolation must be architectural — collection-per-tenant enforced by the storage layer, not query filters. A filter misconfiguration in a shared index is a data liability.

**Ingestion:** Move to an async job queue (Celery + Redis) with incremental ingestion and corpus versioning. Adding a document today requires full re-ingestion.

**Query path:** Async pipeline with streaming output, retrieval cache, and embedding cache. Per-stage latency monitoring with p95 alerts; a spike in `weak_retrieval` rate is a leading indicator of retrieval regression.

**Governance:** Model and charter changes require regression gate approval before promotion. Charter changes use staged rollout (5% → 25% → 100%) with sign-off at each stage. Answers below medium confidence require human review. PII detection and redaction before ingestion; data residency controls for EU tenants.

**Reranker:** Restore cross-encoder reranking on x86/GPU hardware. The current bi-encoder substitute provides weaker answer-bearing relevance signal, reflected in confidence downgrades at the margin.
