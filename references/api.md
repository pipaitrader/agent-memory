# API Reference

## Memory Class

The unified interface to all memory layers.

```python
from src.memory import Memory

memory = Memory(
    base_path="./memory",
    config={
        "semantic_backend": "qdrant",  # or None to disable
        "graph_backend": "json",       # or "falkordb"
        "embedding_model": "nomic-embed-text"
    }
)
```

### Methods

#### `log(content, participants=None, topics=None, index=True) -> str`
Log an episode. Returns episode ID.

```python
episode_id = memory.log(
    "Discussed trading strategies",
    participants=["Andy", "Pip"],
    topics=["trading", "crypto"]
)
```

#### `learn(rule, context=None, source="observation", tags=None)`
Add a learned heuristic.

```python
memory.learn(
    "Always verify stop losses manually",
    context="Trading with Bankr",
    source="failure",
    tags=["trading", "risk"]
)
```

#### `search(query, layers=None, limit=5) -> dict`
Search across memory layers.

```python
results = memory.search("trading", layers=["procedural", "semantic"])
# Returns: {"procedural": [...], "semantic": [...]}
```

#### `add_entity(entity_type, name, properties=None) -> Entity`
Add entity to knowledge graph.

```python
entity = memory.add_entity("person", "Andy", {"role": "human"})
```

#### `add_relationship(source_id, target_id, rel_type) -> Relationship`
Add relationship between entities.

```python
rel = memory.add_relationship("agent:pip", "person:andy", "works_with")
```

#### `feedback(query, is_helpful, notes=None)`
Record feedback on a retrieval.

```python
memory.feedback("trading strategies", is_helpful=True)
```

#### `stats() -> dict`
Get memory system statistics.

#### `suggestions() -> list`
Get improvement suggestions based on usage.

---

## EpisodicMemory

```python
from src.episodic import EpisodicMemory

episodic = EpisodicMemory("./memory/episodes")
```

### Methods

- `log(content, participants, topics, metadata) -> str`
- `get(episode_id) -> dict`
- `list_recent(limit=10) -> list`
- `search_by_date(date_str) -> list`

---

## ProceduralMemory

```python
from src.procedural import ProceduralMemory

procedural = ProceduralMemory("./memory/heuristics.md")
```

### Methods

- `add(rule, context, source, tags)`
- `list_all() -> list`
- `search(query) -> list`
- `get_by_tag(tag) -> list`

---

## KnowledgeGraph

```python
from src.knowledge_graph import KnowledgeGraph

graph = KnowledgeGraph(backend="json", db_path="./memory/graph.json")
```

### Methods

- `add_entity(entity_type, name, properties, valid_from) -> Entity`
- `add_relationship(source_id, target_id, rel_type, properties) -> Relationship`
- `get_entity(entity_id) -> Entity`
- `query_relationships(entity_id, rel_type, direction) -> list`
- `search_entities(query, entity_type) -> list`

### Bi-Temporal Tracking

Every entity and relationship tracks:
- `valid_from` / `valid_to`: When the fact was true in reality
- `recorded_at`: When the agent learned this

---

## SemanticMemory

```python
from src.semantic import SemanticMemory

semantic = SemanticMemory(
    backend="qdrant",
    collection_name="agent_memory",
    embedding_model="nomic-embed-text"
)
```

### Methods

- `index(content, source, metadata) -> list[str]` - Returns chunk IDs
- `search(query, limit=5, min_score=0.7) -> list[SearchResult]`
- `delete_by_source(source) -> status`

---

## MetaCognition

```python
from src.metacognition import MetaCognition

meta = MetaCognition("./memory/stats.jsonl")
```

### Methods

- `log_retrieval(query, layer, results_count, top_result_score, feedback)`
- `add_feedback(query, feedback, notes)`
- `get_stats(days=7) -> dict`
- `get_improvement_suggestions() -> list`
