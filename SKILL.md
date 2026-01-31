---
name: agent-memory
description: Five-layer persistent memory system for AI agents. Use when you need to remember conversations, learn from mistakes, track entities/relationships, or search past context. Provides episodic logs, semantic search (Qdrant), knowledge graph (FalkorDB), procedural heuristics, and self-improvement tracking. Works standalone or integrates with Moltbot's memory_search.
---

# Agent Memory

Persistent, searchable, structured memory that improves over time.

## Quick Start

```bash
# Initialize memory in your workspace
python3 scripts/init.py /path/to/workspace/memory

# Or use directly in Python
python3 -c "
from src.memory import Memory
m = Memory('./memory')
m.log('Had a conversation about trading')
m.learn('Always verify stop losses manually', tags=['trading'])
"
```

## Layers

| Layer | Storage | Purpose |
|-------|---------|---------|
| **Episodic** | Markdown + JSON | Conversation logs with timestamps |
| **Semantic** | Qdrant | Vector similarity search |
| **Knowledge Graph** | FalkorDB/JSON | Entities & relationships |
| **Procedural** | heuristics.md | Learned rules from experience |
| **Meta-Cognition** | JSONL | Self-improvement tracking |

## Core Operations

### Log Episodes
```python
from src.memory import Memory
m = Memory('./memory')

# Log a conversation
m.log("Discussed trading strategies with Andy", 
      participants=["Andy", "Pip"],
      topics=["trading", "polymarket"])
```

### Learn Heuristics
```python
# Record a lesson learned
m.learn(
    "Bankr stop losses may not execute automatically",
    context="Trading with Bankr",
    source="failure",  # or "success", "observation"
    tags=["trading", "risk"]
)

# Search heuristics
rules = m.procedural.search("trading")
```

### Knowledge Graph
```python
# Add entities
m.add_entity("person", "Andy", {"role": "human"})
m.add_entity("token", "VIRTUAL", {"chain": "base"})

# Add relationships
m.add_relationship("agent:pip", "token:virtual", "holds")

# Query
rels = m.graph.query_relationships("agent:pip", rel_type="holds")
```

### Search Across Layers
```python
# Search all layers at once
results = m.search("trading strategies")
# Returns: {"semantic": [...], "procedural": [...], "graph": [...]}
```

### Track Retrieval Quality
```python
# After a search, record if it was helpful
m.feedback("trading strategies", is_helpful=True)

# Get improvement suggestions
suggestions = m.suggestions()
```

## CLI Usage

```bash
# Log an episode
python3 -m src.cli --memory-path ./memory log "Conversation content"

# Add a heuristic
python3 -m src.cli learn "Rule learned" --context "When this applies" --tags trading risk

# Search memories
python3 -m src.cli search "query" --layers semantic procedural

# Knowledge graph operations
python3 -m src.cli graph add-entity person "Andy" --props '{"role": "human"}'
python3 -m src.cli graph add-rel agent:pip works_with person:andy
python3 -m src.cli graph query agent:pip

# View stats
python3 -m src.cli stats
python3 -m src.cli suggestions
```

## Configuration

The system works with zero config using JSON backends. For production:

```python
Memory('./memory', config={
    'semantic_backend': 'qdrant',      # requires Qdrant server
    'graph_backend': 'falkordb',       # requires FalkorDB
    'embedding_model': 'nomic-embed-text'  # requires Ollama
})
```

### Minimal Setup (No Dependencies)
- Procedural layer: Just markdown files
- Knowledge graph: JSON file backend
- Episodic: Markdown + JSON files

### Full Setup
```bash
# Qdrant for semantic search
docker run -p 6333:6333 qdrant/qdrant

# Ollama for embeddings
ollama pull nomic-embed-text

# FalkorDB for graph (optional)
docker run -p 6379:6379 falkordb/falkordb
```

## Integration with Moltbot

This skill complements Moltbot's built-in `memory_search`. Use both:

- **memory_search**: Quick semantic search over MEMORY.md and memory/*.md
- **agent-memory**: Structured storage with knowledge graph and heuristics

Recommended workflow:
1. Use episodic layer for detailed conversation logs
2. Use procedural layer for lessons learned
3. Use knowledge graph for entities you interact with
4. Let meta-cognition track what's working

## File Structure

After initialization:
```
memory/
├── episodes/           # Episodic logs (markdown + JSON)
│   ├── 2026-01-31.md
│   └── *.json
├── heuristics.md       # Procedural memory
├── graph.json          # Knowledge graph (JSON backend)
└── stats.jsonl         # Meta-cognition tracking
```

## References

- [API Details](references/api.md) — Full Python API reference
- [Architecture](references/architecture.md) — System design details
