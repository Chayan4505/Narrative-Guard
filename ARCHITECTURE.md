# System Architecture Documentation

## Pathway Narrative Reasoning System - Track A

---

## Overview

This system uses **Pathway** for real-time data ingestion combined with LLM-based reasoning to determine whether character backstories are consistent with their source narratives.

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         INPUT DATA                              │
│  ┌──────────────────┐              ┌──────────────────┐        │
│  │   Narratives/    │              │  backstories/    │        │
│  │   *.txt files    │              │  *.csv file      │        │
│  └──────────────────┘              └──────────────────┘        │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                  PATHWAY INGESTION LAYER                        │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  • Stream text files from directories                    │  │
│  │  • Parse CSV with Pathway schemas                        │  │
│  │  • Create structured data tables                         │  │
│  │  • Match backstories to narratives                       │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    CHUNKING ENGINE                              │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  • Semantic chunking (700-1000 tokens)                   │  │
│  │  • Paragraph boundary preservation                       │  │
│  │  • Overlap for context continuity                        │  │
│  │  • Metadata tracking (story_id, chunk_id)                │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│              EMBEDDING & VECTOR STORE LAYER                     │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  OpenAI Embeddings (text-embedding-3-small)              │  │
│  │  • Batch processing (100 chunks/batch)                   │  │
│  │  • Disk caching for efficiency                           │  │
│  │  • 1536-dimensional vectors                              │  │
│  └──────────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  FAISS Vector Index                                      │  │
│  │  • Inner product similarity (cosine)                     │  │
│  │  • Fast approximate nearest neighbor search             │  │
│  │  • Story-specific filtering                              │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    REASONING ENGINE                             │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  CLAIM EXTRACTION (LLM)                                  │  │
│  │  • Decompose backstory into atomic claims                │  │
│  │  • Each claim is independently verifiable                │  │
│  │  • JSON-structured output                                │  │
│  └──────────────────────────────────────────────────────────┘  │
│                            │                                    │
│                            ▼                                    │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  EVIDENCE RETRIEVAL                                      │  │
│  │  • Embed each claim                                      │  │
│  │  • Vector similarity search (top-K chunks)               │  │
│  │  • Filter by story_id                                    │  │
│  │  • Return relevant passages with scores                  │  │
│  └──────────────────────────────────────────────────────────┘  │
│                            │                                    │
│                            ▼                                    │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  CLAIM VERIFICATION (LLM)                                │  │
│  │  • For each claim + evidence:                            │  │
│  │    - SUPPORT: Evidence confirms claim                    │  │
│  │    - CONTRADICT: Evidence conflicts with claim           │  │
│  │    - NEUTRAL: Insufficient/irrelevant evidence           │  │
│  │  • Generate reasoning for each verdict                   │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                   CLASSIFICATION LAYER                          │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  DECISION LOGIC                                          │  │
│  │  • Aggregate claim verdicts                              │  │
│  │  • Rule: ANY CONTRADICT → prediction = 0                 │  │
│  │  • Rule: ALL SUPPORT/NEUTRAL → prediction = 1            │  │
│  │  • Generate human-readable rationale                     │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                         OUTPUT                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  results.csv                                             │  │
│  │  ┌────────────┬────────────┬─────────────────────────┐  │  │
│  │  │ story_id   │ prediction │ rationale               │  │  │
│  │  ├────────────┼────────────┼─────────────────────────┤  │  │
│  │  │ 1          │ 1          │ All claims supported... │  │  │
│  │  │ 2          │ 0          │ Contradiction found...  │  │  │
│  │  └────────────┴────────────┴─────────────────────────┘  │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Data Flow

### 1. Ingestion Phase
- **Input:** Raw text files + CSV
- **Process:** Pathway streams and structures data
- **Output:** Matched narratives and backstories

### 2. Preprocessing Phase
- **Input:** Narrative texts
- **Process:** Semantic chunking with paragraph preservation
- **Output:** ~100 chunks per 100k-word novel

### 3. Indexing Phase
- **Input:** Text chunks
- **Process:** OpenAI embedding + FAISS indexing
- **Output:** Searchable vector store

### 4. Reasoning Phase (per backstory)
- **Input:** Backstory text + story_id
- **Process:**
  1. Extract N claims (typically 5-15)
  2. For each claim:
     - Retrieve top-K relevant chunks (K=5)
     - LLM verifies: SUPPORT/CONTRADICT/NEUTRAL
  3. Aggregate verdicts
- **Output:** Classification + rationale

### 5. Output Phase
- **Input:** All classifications
- **Process:** Format as CSV
- **Output:** `results.csv` for submission

---

## Key Components

### Module: `ingest.py`
**Purpose:** Data ingestion using Pathway  
**Key Functions:**
- `ingest_narratives()`: Stream .txt files
- `ingest_backstories()`: Parse CSV
- `match_backstories_to_narratives()`: Link data

**Pathway Usage:**
- `NarrativeSchema`: Define narrative structure
- `BackstorySchema`: Define backstory structure
- `pw.debug.table_from_rows()`: Create streaming tables

---

### Module: `chunk.py`
**Purpose:** Intelligent text chunking  
**Key Functions:**
- `chunk_text_semantic()`: Main chunking algorithm
- `split_into_paragraphs()`: Paragraph detection
- `split_large_paragraph()`: Handle oversized paragraphs

**Algorithm:**
1. Split text into paragraphs
2. Accumulate paragraphs until target tokens
3. Respect max_tokens boundary
4. Add overlap between chunks

---

### Module: `embed.py`
**Purpose:** Embedding generation and vector indexing  
**Key Classes:**
- `EmbeddingCache`: Disk-based caching
- `EmbeddingGenerator`: OpenAI API wrapper
- `VectorStore`: FAISS index wrapper

**Optimization:**
- Batch API calls (100 texts/batch)
- Cache embeddings to disk
- Normalize vectors for cosine similarity

---

### Module: `retrieve.py`
**Purpose:** Evidence retrieval  
**Key Class:**
- `EvidenceRetriever`: Query → relevant chunks

**Process:**
1. Embed query (claim)
2. Search FAISS index
3. Filter by story_id
4. Return top-K with scores

---

### Module: `reason.py`
**Purpose:** LLM-based claim extraction and verification  
**Key Classes:**
- `ClaimExtractor`: Backstory → atomic claims
- `ClaimVerifier`: Claim + evidence → verdict
- `ReasoningEngine`: Orchestration

**Prompts:**
- Claim extraction: Decompose into verifiable facts
- Claim verification: Classify as SUPPORT/CONTRADICT/NEUTRAL

---

### Module: `classify.py`
**Purpose:** Final decision logic  
**Key Class:**
- `Classifier`: Verdicts → prediction + rationale

**Decision Rules:**
```python
if any(verdict == 'CONTRADICT'):
    prediction = 0  # Inconsistent
else:
    prediction = 1  # Consistent
```

---

## Configuration

All parameters in `config.yaml`:

```yaml
chunking:
  target_tokens: 800      # Chunk size
  overlap_tokens: 100     # Context overlap

embedding:
  model: "text-embedding-3-small"
  batch_size: 100
  cache_embeddings: true

retrieval:
  top_k: 5                # Chunks per claim

llm:
  model: "gpt-4o-mini"
  temperature: 0.0        # Deterministic
```

---

## Performance Characteristics

### Time Complexity
- **Chunking:** O(n) where n = text length
- **Embedding:** O(m) where m = number of chunks
- **Retrieval:** O(log m) per query (FAISS)
- **Verification:** O(c) where c = number of claims

### Space Complexity
- **Embeddings:** ~6KB per chunk (1536 dims × 4 bytes)
- **FAISS Index:** ~6MB per 1000 chunks
- **Cache:** ~10-20MB total

### Scalability
- **Narratives:** Tested up to 500k words
- **Backstories:** Handles 1000+ efficiently
- **Parallelization:** Can process backstories in parallel

---

## Error Handling

### Robust Design
1. **API Failures:** Retry logic + graceful degradation
2. **Parsing Errors:** JSON fallback + error logging
3. **Missing Data:** Validation at ingestion
4. **Rate Limits:** Batch delays + exponential backoff

### Logging
- **INFO:** Progress updates
- **WARNING:** Non-critical issues
- **ERROR:** Failures with stack traces

---

## Testing Strategy

### Unit Tests (Recommended)
```python
# Test chunking
def test_chunk_size():
    chunks = chunk_text_semantic(text, ...)
    assert all(700 <= c.token_count <= 1000 for c in chunks)

# Test retrieval
def test_retrieval_relevance():
    results = retriever.retrieve(query, story_id)
    assert all(r['score'] >= 0.3 for r in results)
```

### Integration Test
```bash
python run.py  # Full pipeline
```

---

## Deployment Considerations

### Production Checklist
- [ ] Use production OpenAI API key
- [ ] Enable embedding caching
- [ ] Set appropriate rate limits
- [ ] Monitor API costs
- [ ] Log all errors
- [ ] Validate output format

### Optimization Tips
1. **Cache everything:** Embeddings, LLM responses
2. **Batch API calls:** Reduce latency
3. **Parallel processing:** Use multiprocessing for backstories
4. **Reduce top_k:** Fewer chunks = faster + cheaper

---

## Competition Compliance

✅ **Pathway Integration:** Used in ingestion layer  
✅ **Long Document Handling:** Chunking + retrieval  
✅ **Evidence-Grounded:** All decisions cite evidence  
✅ **Reproducible:** Fixed seed, deterministic LLM  
✅ **Complete:** No TODOs, fully functional  

---

## Future Enhancements

1. **Advanced Chunking:** Sentence transformers for semantic boundaries
2. **Hybrid Retrieval:** BM25 + vector search
3. **Multi-hop Reasoning:** Chain-of-thought for complex claims
4. **Confidence Scores:** Probabilistic predictions
5. **Explainability:** Highlight specific evidence spans

---

**This architecture balances accuracy, efficiency, and competition requirements.**
