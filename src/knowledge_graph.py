"""Knowledge Graph Layer - Entities and relationships with bi-temporal tracking."""

import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, asdict


@dataclass
class Entity:
    """A node in the knowledge graph."""
    id: str
    type: str  # person, place, concept, event, etc.
    name: str
    properties: Dict[str, Any]
    valid_from: Optional[str] = None  # When this became true in reality
    valid_to: Optional[str] = None    # When this stopped being true
    recorded_at: Optional[str] = None # When we learned this


@dataclass
class Relationship:
    """An edge in the knowledge graph."""
    id: str
    source_id: str
    target_id: str
    type: str  # owns, knows, created, traded, etc.
    properties: Dict[str, Any]
    valid_from: Optional[str] = None
    valid_to: Optional[str] = None
    recorded_at: Optional[str] = None


class KnowledgeGraph:
    """Graph-based storage for entities and relationships.
    
    Supports bi-temporal tracking:
    - Valid time: When the fact was true in the real world
    - Transaction time: When the agent learned/recorded the fact
    """
    
    def __init__(
        self,
        backend: str = "falkordb",
        db_path: str = "./memory/graph.db",
        falkordb_url: str = "redis://localhost:6379"
    ):
        self.backend = backend
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.falkordb_url = falkordb_url
        self._client = None
        
        # For simple JSON backend (fallback)
        self._entities: Dict[str, Entity] = {}
        self._relationships: Dict[str, Relationship] = {}
        
        if backend == "json":
            self._load_json()
    
    def _load_json(self):
        """Load from JSON file (simple backend)."""
        if self.db_path.exists():
            data = json.loads(self.db_path.read_text())
            self._entities = {
                k: Entity(**v) for k, v in data.get("entities", {}).items()
            }
            self._relationships = {
                k: Relationship(**v) for k, v in data.get("relationships", {}).items()
            }
    
    def _save_json(self):
        """Save to JSON file."""
        data = {
            "entities": {k: asdict(v) for k, v in self._entities.items()},
            "relationships": {k: asdict(v) for k, v in self._relationships.items()}
        }
        self.db_path.write_text(json.dumps(data, indent=2))
    
    def _get_client(self):
        """Lazy-load FalkorDB client."""
        if self._client is None and self.backend == "falkordb":
            try:
                from falkordb import FalkorDB
                self._client = FalkorDB.from_url(self.falkordb_url)
            except ImportError:
                print("FalkorDB not installed, falling back to JSON backend")
                self.backend = "json"
                self._load_json()
        return self._client
    
    def add_entity(
        self,
        entity_type: str,
        name: str,
        properties: Optional[Dict[str, Any]] = None,
        valid_from: Optional[str] = None,
        entity_id: Optional[str] = None
    ) -> Entity:
        """Add or update an entity.
        
        Args:
            entity_type: Type of entity (person, place, concept, etc.)
            name: Name of the entity
            properties: Additional properties
            valid_from: When this became true (ISO timestamp)
            entity_id: Optional custom ID (auto-generated if not provided)
        """
        now = datetime.utcnow().isoformat() + "Z"
        
        if entity_id is None:
            entity_id = f"{entity_type}:{name}".lower().replace(" ", "_")
        
        entity = Entity(
            id=entity_id,
            type=entity_type,
            name=name,
            properties=properties or {},
            valid_from=valid_from or now,
            recorded_at=now
        )
        
        if self.backend == "json":
            self._entities[entity_id] = entity
            self._save_json()
        else:
            client = self._get_client()
            graph = client.select_graph("agent_memory")
            query = """
                MERGE (e:Entity {id: $id})
                SET e.type = $type, e.name = $name, 
                    e.properties = $properties,
                    e.valid_from = $valid_from, e.recorded_at = $recorded_at
                RETURN e
            """
            graph.query(query, {
                "id": entity_id,
                "type": entity_type,
                "name": name,
                "properties": json.dumps(properties or {}),
                "valid_from": valid_from or now,
                "recorded_at": now
            })
        
        return entity
    
    def add_relationship(
        self,
        source_id: str,
        target_id: str,
        rel_type: str,
        properties: Optional[Dict[str, Any]] = None,
        valid_from: Optional[str] = None
    ) -> Relationship:
        """Add a relationship between entities.
        
        Args:
            source_id: Source entity ID
            target_id: Target entity ID
            rel_type: Relationship type (owns, knows, created, etc.)
            properties: Additional properties
            valid_from: When this relationship became true
        """
        now = datetime.utcnow().isoformat() + "Z"
        rel_id = f"{source_id}-{rel_type}-{target_id}"
        
        rel = Relationship(
            id=rel_id,
            source_id=source_id,
            target_id=target_id,
            type=rel_type,
            properties=properties or {},
            valid_from=valid_from or now,
            recorded_at=now
        )
        
        if self.backend == "json":
            self._relationships[rel_id] = rel
            self._save_json()
        else:
            client = self._get_client()
            graph = client.select_graph("agent_memory")
            query = """
                MATCH (a:Entity {id: $source_id}), (b:Entity {id: $target_id})
                MERGE (a)-[r:RELATION {type: $rel_type}]->(b)
                SET r.properties = $properties, r.valid_from = $valid_from,
                    r.recorded_at = $recorded_at
                RETURN r
            """
            graph.query(query, {
                "source_id": source_id,
                "target_id": target_id,
                "rel_type": rel_type,
                "properties": json.dumps(properties or {}),
                "valid_from": valid_from or now,
                "recorded_at": now
            })
        
        return rel
    
    def get_entity(self, entity_id: str) -> Optional[Entity]:
        """Get an entity by ID."""
        if self.backend == "json":
            return self._entities.get(entity_id)
        else:
            client = self._get_client()
            graph = client.select_graph("agent_memory")
            result = graph.query("MATCH (e:Entity {id: $id}) RETURN e", {"id": entity_id})
            if result.result_set:
                node = result.result_set[0][0]
                return Entity(
                    id=node.properties["id"],
                    type=node.properties["type"],
                    name=node.properties["name"],
                    properties=json.loads(node.properties.get("properties", "{}")),
                    valid_from=node.properties.get("valid_from"),
                    recorded_at=node.properties.get("recorded_at")
                )
        return None
    
    def query_relationships(
        self,
        entity_id: str,
        rel_type: Optional[str] = None,
        direction: str = "both"  # "outgoing", "incoming", "both"
    ) -> List[Tuple[Relationship, Entity]]:
        """Query relationships for an entity.
        
        Returns list of (relationship, connected_entity) tuples.
        """
        results = []
        
        if self.backend == "json":
            for rel in self._relationships.values():
                if direction in ("outgoing", "both") and rel.source_id == entity_id:
                    if rel_type is None or rel.type == rel_type:
                        target = self._entities.get(rel.target_id)
                        if target:
                            results.append((rel, target))
                
                if direction in ("incoming", "both") and rel.target_id == entity_id:
                    if rel_type is None or rel.type == rel_type:
                        source = self._entities.get(rel.source_id)
                        if source:
                            results.append((rel, source))
        
        return results
    
    def search_entities(
        self,
        query: str,
        entity_type: Optional[str] = None
    ) -> List[Entity]:
        """Search entities by name or properties."""
        query_lower = query.lower()
        results = []
        
        if self.backend == "json":
            for entity in self._entities.values():
                if entity_type and entity.type != entity_type:
                    continue
                if query_lower in entity.name.lower():
                    results.append(entity)
                    continue
                for v in entity.properties.values():
                    if isinstance(v, str) and query_lower in v.lower():
                        results.append(entity)
                        break
        
        return results
