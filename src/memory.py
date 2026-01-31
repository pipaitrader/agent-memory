"""Unified Memory System - Combines all five layers."""

from typing import Dict, Any, Optional, List
from pathlib import Path

from .episodic import EpisodicMemory
from .procedural import ProceduralMemory
from .semantic import SemanticMemory
from .knowledge_graph import KnowledgeGraph
from .metacognition import MetaCognition


class Memory:
    """Unified interface to all memory layers.
    
    Usage:
        memory = Memory("./memory")
        
        # Log a conversation
        memory.log("Discussed trading strategies with Andy")
        
        # Learn a rule
        memory.learn("Always verify stop losses manually")
        
        # Search across all layers
        results = memory.search("trading strategies")
        
        # Add to knowledge graph
        memory.add_entity("person", "Andy", {"role": "human"})
        memory.add_relationship("andy", "pip", "collaborates_with")
    """
    
    def __init__(
        self,
        base_path: str = "./memory",
        config: Optional[Dict[str, Any]] = None
    ):
        self.base_path = Path(base_path)
        self.config = config or {}
        
        # Initialize all layers
        self.episodic = EpisodicMemory(
            base_path=str(self.base_path / "episodes")
        )
        
        self.procedural = ProceduralMemory(
            path=str(self.base_path / "heuristics.md")
        )
        
        self.semantic = SemanticMemory(
            backend=self.config.get("semantic_backend", "qdrant"),
            embedding_model=self.config.get("embedding_model", "nomic-embed-text")
        )
        
        self.graph = KnowledgeGraph(
            backend=self.config.get("graph_backend", "json"),
            db_path=str(self.base_path / "graph.json")
        )
        
        self.meta = MetaCognition(
            stats_path=str(self.base_path / "stats.jsonl")
        )
    
    # === Convenience Methods ===
    
    def log(
        self,
        content: str,
        participants: Optional[List[str]] = None,
        topics: Optional[List[str]] = None,
        index: bool = True
    ) -> str:
        """Log an episode and optionally index for semantic search."""
        episode_id = self.episodic.log(content, participants, topics)
        
        if index:
            try:
                self.semantic.index(content, source=episode_id, metadata={
                    "participants": participants,
                    "topics": topics
                })
            except Exception as e:
                # Don't fail if semantic indexing fails
                print(f"Warning: Could not index episode: {e}")
        
        return episode_id
    
    def learn(
        self,
        rule: str,
        context: Optional[str] = None,
        source: str = "observation",
        tags: Optional[List[str]] = None
    ):
        """Add a learned heuristic."""
        self.procedural.add(rule, context, source, tags)
    
    def search(
        self,
        query: str,
        layers: Optional[List[str]] = None,
        limit: int = 5
    ) -> Dict[str, List[Any]]:
        """Search across multiple memory layers.
        
        Args:
            query: Search query
            layers: Which layers to search (default: all)
            limit: Max results per layer
            
        Returns:
            Dict with results from each layer
        """
        if layers is None:
            layers = ["semantic", "procedural", "episodic", "graph"]
        
        results = {}
        
        if "semantic" in layers:
            try:
                semantic_results = self.semantic.search(query, limit=limit)
                results["semantic"] = semantic_results
                self.meta.log_retrieval(
                    query=query,
                    layer="semantic",
                    results_count=len(semantic_results),
                    top_result_score=semantic_results[0].score if semantic_results else None
                )
            except Exception as e:
                results["semantic"] = {"error": str(e)}
        
        if "procedural" in layers:
            proc_results = self.procedural.search(query)
            results["procedural"] = proc_results[:limit]
            self.meta.log_retrieval(
                query=query,
                layer="procedural",
                results_count=len(proc_results)
            )
        
        if "graph" in layers:
            graph_results = self.graph.search_entities(query)
            results["graph"] = graph_results[:limit]
            self.meta.log_retrieval(
                query=query,
                layer="graph",
                results_count=len(graph_results)
            )
        
        return results
    
    def add_entity(
        self,
        entity_type: str,
        name: str,
        properties: Optional[Dict[str, Any]] = None,
        **kwargs
    ):
        """Add an entity to the knowledge graph."""
        return self.graph.add_entity(entity_type, name, properties, **kwargs)
    
    def add_relationship(
        self,
        source_id: str,
        target_id: str,
        rel_type: str,
        **kwargs
    ):
        """Add a relationship to the knowledge graph."""
        return self.graph.add_relationship(source_id, target_id, rel_type, **kwargs)
    
    def feedback(self, query: str, is_helpful: bool, notes: Optional[str] = None):
        """Provide feedback on a retrieval."""
        self.meta.add_feedback(
            query=query,
            feedback="positive" if is_helpful else "negative",
            notes=notes
        )
    
    def stats(self) -> Dict[str, Any]:
        """Get memory system statistics."""
        return self.meta.get_stats()
    
    def suggestions(self) -> List[str]:
        """Get improvement suggestions."""
        return self.meta.get_improvement_suggestions()
