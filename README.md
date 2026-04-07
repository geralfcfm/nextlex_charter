# Nextlex Legal Research Prototype

A compact legal research workflow that accepts a document corpus, retrieves relevant
authority, and returns grounded, cited answers to narrow legal questions. Designed
around a single judgment call: **topical similarity is not the same as answer-bearing
relevance**, and a legal AI system must distinguish the two before generating anything.

---

## Architecture

```
Query
  ↓
[Retrieval]           Hybrid search (dense + BM25) → bi-encoder reranking
  ↓
[Pre-generation]      Score gating · conflict detection · ambiguity detection
  ↓
[Generation]          claude-sonnet-4-6 · T=0.0 · charter verbatim in system prompt
  ↓
[Verification]        Citation verification · confidence calibration
  ↓
[Rendering]           JSON → attorney-readable output
```

**Stack:** LlamaIndex · LanceDB · BGE-small-en-v1.5 · Claude Sonnet 4.6 · GPT-4o

---

## Setup

```bash
# 1. Create and activate virtual environment
python -m venv .venv && source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set API keys
export ANTHROPIC_API_KEY=your_anthropic_key
export OPENAI_API_KEY=your_openai_key

# 4. Download legal corpus (GDPR, CCPA, Apache License 2.0)
python download_corpus.py

# 5. Ingest documents — embeds chunks and builds FTS index for hybrid search
python ingest.py --docs ./documents/

# 6. Run a query
python query.py --question "What is the maximum fine for a serious GDPR violation?"

# 7. Run the evaluation harness
python eval/evaluate.py --test-cases eval/test_cases.yaml --output eval/results.json
```

---

## Project Structure

```
nextlex/
├── charters/
│   └── legal_qa_v1.0.0.yaml          # Q&A prompt charter — versioned, separate from code
├── eval/
│   ├── judge_charter_v1.0.0.yaml     # LLM-as-judge prompt — versioned separately
│   ├── test_cases.yaml               # Ground truth: 10 queries, expected outputs, annotated chunks
│   ├── evaluate.py                   # Three-layer evaluation harness
│   └── results.json                  # Last evaluation run output
├── examples/
│   └── sample_outputs.md             # Representative queries with grounded outputs
├── documents/                        # Corpus populated by download_corpus.py
│   └── manifest.json                 # Document IDs, dates, source URLs
├── DESIGN.md                         # Design note: chunking, retrieval, citation, production path
├── config.yaml                       # All tunable parameters: thresholds, models, top_k
├── download_corpus.py                # Fetches GDPR, CCPA, Apache 2.0 from public sources
├── ingest.py                         # Loading, hierarchical chunking, LanceDB indexing
├── retrieval.py                      # Hybrid search + bi-encoder reranking
├── generation.py                     # Three-stage generation pipeline
├── verification.py                   # Citation verification + confidence calibration
├── render.py                         # JSON → attorney-readable output
├── query.py                          # Pipeline orchestrator
└── requirements.txt
```

---

## Design Decisions

### Chunking: hierarchical over flat

Legal meaning is context-dependent. A clause in isolation can mean something different
than in the context of its section. Flat fixed-size chunking splits legal statements
mid-thought and produces ambiguous citations.

```
Document → Section (parent, 1024 tokens) → Clause (child, 256 tokens, 50 overlap)
```

**Child nodes (256 tokens, 50 overlap):** Retrieval unit. Captures a complete legal
statement within the 512-token ceiling of BGE-small. Overlap of 50 tokens (~20%)
prevents cross-boundary splits from losing sentence context.

**Parent nodes (1024 tokens, no overlap):** Citation unit. Section boundaries are
semantically hard in legal text — a clause in Section 3 does not inherit meaning from
Section 2. At 1024 tokens, five sections fit alongside the system prompt and query
within the LLM context window.

Retrieval operates on child nodes. Citations point to parent nodes. This gives
clause-level precision and section-level verifiability — the unit an attorney locates
in the source document.

### Retrieval: hybrid search + reranking

**Why hybrid search:** Dense vector search finds semantically similar passages but
misses exact legal terms, statute numbers, and defined terms. BM25 finds exact term
matches but misses paraphrased provisions. Legal queries require both. LanceDB fuses
the two signals natively via tantivy (BM25) + HNSW (dense). The FTS index must be
created explicitly after ingestion — `ingest.py` does this automatically.

**Why reranking:** The retriever returns candidates ranked by similarity. The reranker
rescores them by answer-bearing relevance — whether the (query, chunk) pair actually
contains an answer, not just related content. A chunk about GDPR penalties is
topically similar to a query about maximum fines. A chunk containing Article 83(5)'s
specific figures is answer-bearing. The reranker separates these; vector similarity
alone cannot.

**Implementation note:** The design called for a cross-encoder reranker
(`cross-encoder/ms-marco-MiniLM-L-6-v2`), but PyTorch 2.9.1 on Apple Silicon
produces SIGABRT or NaN logits for cross-encoder inference regardless of device or
attention implementation. The prototype uses bi-encoder cosine similarity (BGE-small)
as a stable substitute. BGE scores for relevant legal text are in the 0.70–0.90 range,
and the confidence threshold is calibrated accordingly. Production deployment on
x86/GPU hardware should restore cross-encoder reranking.

### Model routing: dual-provider

Generation, classification, and judging use different models from different providers:

| Task | Model | Rationale |
|---|---|---|
| Answer generation | `claude-sonnet-4-6` (Anthropic) | Conservative under uncertainty, strict JSON contracts, calibrated for legal Q&A |
| Pre-generation classification (conflict, ambiguity) | `gpt-4o` (OpenAI) | GPT-4o-mini produced systematic false positives on tiered GDPR provisions and multi-part questions; gpt-4o eliminates these at acceptable cost |
| LLM-as-judge (citation support, rubric scoring) | `gpt-4o` (OpenAI) | Cross-provider from the generator — a Claude-based judge evaluating Claude's own output would introduce self-consistency bias, systematically favoring Claude's answer patterns |

### Prompt charter as a versioned artifact

All LLM behavior is governed by `/charters/legal_qa_v1.0.0.yaml`. The system prompt
is the charter verbatim — not assembled at runtime, not embedded in application code.
This makes behavioral changes reviewable, auditable, and rollback-able independently
of code changes. The judge prompt is versioned separately at
`/eval/judge_charter_v1.0.0.yaml`.

Breaking change definition: any modification to output schema, guardrail rules, or
failure mode enum requires a MAJOR version bump. Previous charter versions are retained
and restorable immediately.

### Configuration externalization

All tunable parameters — confidence thresholds, top_k, model names, max output tokens
— live in `config.yaml`. This means threshold calibration from evaluation results
does not require code changes, and model upgrades are a one-line config edit auditable
via git history.

---

## Failure Modes

The system declines specifically, not generically. Five distinct failure modes produce
different user-facing messages and different downstream actions:

| Mode | Condition | Attorney-facing behavior |
|---|---|---|
| `weak_retrieval` | Max score below both thresholds | Decline; suggest query rephrasing with more specific legal terminology |
| `insufficient_evidence` | Chunks retrieved but not answer-bearing | Decline; surface what was found and why it does not answer the question |
| `ambiguous_question` | Query maps to multiple legal interpretations | List interpretations; request clarification on which applies |
| `conflicting_sources` | Retrieved chunks make incompatible claims on the same point | Surface both positions with citations and dates; do not resolve — that requires legal judgment |
| `out_of_scope` | No relevant material in retrieval | Decline; state corpus boundary explicitly |

`weak_retrieval` and `insufficient_evidence` are distinct. The first is a retrieval
failure. The second is a retrieval success paired with a generation failure. Conflating
them removes actionable information from the attorney.

---

## Citation and Grounding

Citations are verified mechanically, not trusted to the LLM:

1. **Context blocks:** each retrieved chunk is wrapped with its metadata
   (`Document ID`, `Section`, `Chunk ID`, `Date`) before being passed to the LLM.
   The LLM copies identifiers from these blocks — citation is mechanical, not
   interpretive.
2. **Mechanical verification:** every `chunk_id` in the output is checked against
   the retrieved set in `verification.py`. Citations with IDs not in the retrieved
   set are flagged and the answer is discarded.
3. **Semantic verification (judge):** GPT-4o checks whether the cited source text
   directly supports the specific claim.
4. **Confidence calibration:** the LLM's self-reported confidence is cross-checked
   against objective reranker scores post-generation. It is never upgraded — only
   confirmed or downgraded. Overconfidence in legal contexts is more dangerous than
   underconfidence.

---

## Evaluation

Three independent failure surfaces are measured separately. A bug in retrieval should
not be masked by a strong generation step and vice versa.

**Layer 1 — Retrieval quality** (did the right chunks surface?)
- `Recall@10` — fraction of ground truth answer-bearing chunks in the top-10
- `Precision@10` — fraction of top-10 results that are relevant
- `MRR` — is the most answer-bearing chunk ranked first?
- Reranker calibration — do answer-bearing chunks score above the confidence threshold?

**Layer 2 — Grounding quality** (are citations real and supported?)
- `Citation accuracy` — chunk IDs exist in the retrieved set (mechanical)
- `Citation support rate` — cited chunk directly supports the claim (GPT-4o judge)
- `Hallucination rate` — answers with at least one hallucinated citation
- `Failure mode precision` — correct failure mode classification rate

**Layer 3 — Answer quality** (is the answer correct and complete?)
- `Correctness` — expected key facts present (automated substring check)
- `Rubric score` (GPT-4o judge) — four dimensions, weighted:
  Accuracy (40%) · Grounding (30%) · Scope adherence (20%) · Clarity (10%)
  Scale: 0–3. Passing threshold: 2.0

**Regression gate** — blocks charter or model promotion if any metric fails:

```
recall_at_k:              >= 0.80   ✓ 0.89
citation_accuracy:        >= 0.95   ✓ 1.00
hallucination_rate:       <= 0.05   ✓ 0.00
rubric_score:             >= 2.00   ✓ 2.88
failure_mode_precision:   >= 0.80   ✓ 0.80
```

Last run: **PASSED** (10 test cases, 5 failure mode cases, 5 answerable cases).

Note: `failure_mode_precision` is at the gate boundary due to non-determinism on tc_009
("What is the meaning of controller under GDPR?"). The pipeline alternates between
`insufficient_evidence` and `none` across runs because Article 4 (the definitions
article) is not reliably retrieved. This is a documented retrieval gap — see
`eval/test_cases.yaml` tc_009 notes for detail.

Test cases cover: answerable GDPR and Apache queries, CCPA consumer rights,
out-of-corpus out-of-scope (insider trading), data retention ambiguity,
cross-framework weak retrieval, and garbled-input weak retrieval.

---

## Known Limitations

**Section metadata accuracy:** Token-count-based chunking does not respect article
boundaries. When a chunk boundary falls before a section heading, the child node's
character offset maps to the previous section, producing incorrect section labels
(e.g., a chunk containing Article 4(7) may be labeled "Article 3"). The document text
and the answer are correct; only the section label in the citation is wrong.
Production fix: a structure-aware legal document parser that treats article and
section boundaries as primary chunking constraints.

**Paragraph citations:** Paragraph-level metadata (`¶N/A`) is sparse. The regex
extractor captures numbered paragraphs in GDPR article body text but not all
documents use that convention consistently. Attorneys can navigate to the section;
paragraph numbers are a precision improvement, not a correctness requirement.

**Bi-encoder reranking:** Cross-encoder reranking is the standard for answer-bearing
relevance scoring in RAG. The substitute bi-encoder (BGE cosine similarity) provides
weaker signal — it measures semantic similarity rather than directly scoring whether
the chunk answers the query. This is reflected in confidence downgrades at the margin.

**Conflicting sources detection:** The conflict classifier correctly identifies genuine
contradictions but cannot trigger when both conflicting chunks are not retrieved
simultaneously. For this corpus, GDPR and CCPA are complementary frameworks — a
company subject to both satisfies GDPR's stricter standard. True `conflicting_sources`
detection requires a corpus with genuinely incompatible provisions.

**Corpus scope and versioning:** The system answers only from the ingested document
set. Adding documents requires full re-ingestion. Incremental ingestion is a
production requirement not implemented here.

---

## Production Path

| Prototype | Production |
|---|---|
| LanceDB embedded | Qdrant clustered, collection-per-tenant |
| Synchronous ingestion | Async job queue (Celery + Redis) |
| Synchronous query | Async with streaming output |
| No caching | Retrieval cache + embedding cache (Redis) |
| Single region | Regional deployments per data residency requirements |
| Flat corpus | Incremental ingestion + corpus versioning with rollback |
| No auth | OAuth2/OIDC, matter-level permissions, index isolation |

**Multi-tenancy:** Data isolation must be architectural — index-per-tenant enforced by
the storage layer, not query filters. A filter misconfiguration in a shared index is a
data liability; a misconfigured tenant routing to the wrong collection is an
operational error. These are different risk profiles.

**Observability:** Every pipeline stage needs a `trace_id`, per-stage latency with p95
alerts, cost attribution per tenant and query type, continuous quality monitoring on
failure mode distribution (a sudden spike in `weak_retrieval` indicates a retrieval
regression), and a full audit log per legal record retention requirements.

**Governance:** Model changes require regression gate approval before promotion.
Charter changes require staged rollout (5% → 25% → 100%) with explicit sign-off at
each stage. Human review is required for answers below the medium-confidence threshold.
PII detection and redaction is required before ingestion for attorney work product.
EU tenants require data residency controls.

**LanceDB → Qdrant migration:** The LlamaIndex `VectorStoreIndex` abstraction means
this is a one-component swap. Retrieval logic, chunking strategy, confidence
thresholds, and the prompt charter are unchanged.
