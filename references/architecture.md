# Architecture

## Overview

Agent Memory implements a five-layer memory system inspired by human cognition:

```
┌─────────────────────────────────────────────────────────────────┐
│                         Memory System                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐        │
│  │ Episodic │  │ Semantic │  │Knowledge │  │Procedural│        │
│  │  Memory  │  │  Memory  │  │  Graph   │  │  Memory  │        │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘        │
│       │             │             │             │                │
│       └─────────────┴─────────────┴─────────────┘                │
│                           │                                      │
│                    ┌──────┴──────┐                              │
│                    │Meta-Cognition│                              │
│                    └─────────────┘                              │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## Data Flow

```
Conversation
     │
     ▼
┌─────────────────┐
│ Episode Logged  │──────────────────────────────┐
└────────┬────────┘                              │
         │                                       │
         ▼                                       ▼
┌─────────────────┐                    ┌─────────────────┐
│    Chunked      │                    │Entity Extraction│
└────────┬────────┘                    └────────┬────────┘
         │                                      │
         ▼                                      ▼
┌─────────────────┐                    ┌─────────────────┐
│Embedded (Ollama)│                    │ Knowledge Graph │
└────────┬────────┘                    └─────────────────┘
         │
         ▼
┌─────────────────┐
│Indexed (Qdrant) │
└─────────────────┘

         │
         ▼
┌─────────────────┐
│Implicit Feedback│
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│Lessons/Heuristic│
└─────────────────┘
```

## Layer Details

### 1. Episodic Memory

**Purpose**: Raw conversation logs with full context.

**Storage**:
- Markdown files (human-readable, one per day)
- JSON files (machine-readable, one per episode)

**Schema**:
```json
{
  "id": "20260131_143022_123456",
  "timestamp": "2026-01-31T14:30:22.123456Z",
  "content": "...",
  "participants": ["Andy", "Pip"],
  "topics": ["trading", "polymarket"],
  "metadata": {}
}
```

### 2. Semantic Memory

**Purpose**: Find relevant memories by meaning, not keywords.

**How it works**:
1. Content is chunked (500 chars with overlap)
2. Each chunk is embedded via Ollama
3. Vectors stored in Qdrant
4. Search returns similar chunks by cosine similarity

**Backends**:
- Qdrant (recommended, requires Docker)
- ChromaDB (alternative)
- None (disable semantic search)

### 3. Knowledge Graph

**Purpose**: Track entities and their relationships over time.

**Bi-temporal tracking**:
- **Valid time**: When the fact was true in reality
- **Transaction time**: When the agent learned it

**Example**:
```
Entity: "VIRTUAL token"
  valid_from: 2024-01-15  (when token launched)
  recorded_at: 2026-01-30  (when Pip learned about it)
  
Relationship: Pip -> holds -> VIRTUAL
  valid_from: 2026-01-30  (when Pip bought it)
  recorded_at: 2026-01-30  (same, recorded immediately)
```

**Backends**:
- JSON (zero dependencies, good for small graphs)
- FalkorDB (recommended for large graphs)

### 4. Procedural Memory

**Purpose**: Lessons learned from experience.

**Format**: Human-readable markdown with structured metadata.

**Example**:
```markdown
### Bankr stop losses may not execute automatically

- **Rule**: Bankr stop losses may not execute automatically - manually verify
- **Context**: Trading with Bankr
- **Learned**: 2026-01-31 05:54 UTC
- **Source**: failure
- **Tags**: trading, bankr, risk
```

### 5. Meta-Cognition

**Purpose**: Track retrieval quality for self-improvement.

**What it tracks**:
- Every search query
- Which layer was queried
- Number of results
- Top result score
- User feedback (helpful/not helpful)

**Output**:
- Statistics on layer usage
- Suggestions for improvement
- Feedback ratios

## Design Principles

### 1. Progressive Enhancement
- Works with zero dependencies (JSON backends)
- Add Qdrant for better semantic search
- Add FalkorDB for larger knowledge graphs

### 2. Human Readable
- Episodic logs are markdown (can read in any editor)
- Heuristics are markdown
- JSON files are pretty-printed

### 3. Bi-Temporal by Default
- Know when facts became true
- Know when you learned them
- Support historical queries

### 4. Self-Improving
- Track what works and what doesn't
- Generate actionable suggestions
- Learn from feedback
