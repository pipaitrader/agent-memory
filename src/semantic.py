"""Semantic Memory Layer - Vector embeddings for similarity search."""

import json
import hashlib
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class SearchResult:
    """A search result from semantic memory."""
    content: str
    score: float
    metadata: Dict[str, Any]
    source: str


class SemanticMemory:
    """Vector-based semantic search over memory content."""
    
    def __init__(
        self,
        backend: str = "qdrant",
        collection_name: str = "agent_memory",
        embedding_model: str = "nomic-embed-text",
        qdrant_url: str = "http://localhost:6333"
    ):
        self.backend = backend
        self.collection_name = collection_name
        self.embedding_model = embedding_model
        self.qdrant_url = qdrant_url
        self._client = None
    
    def _get_client(self):
        """Lazy-load the Qdrant client."""
        if self._client is None:
            if self.backend == "qdrant":
                try:
                    from qdrant_client import QdrantClient
                    self._client = QdrantClient(url=self.qdrant_url)
                except ImportError:
                    raise ImportError("Install qdrant-client: pip install qdrant-client")
        return self._client
    
    def _embed(self, text: str) -> List[float]:
        """Generate embedding for text using Ollama."""
        import subprocess
        import json
        
        result = subprocess.run(
            ["ollama", "embeddings", self.embedding_model, text],
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0:
            # Fallback: try curl to Ollama API
            import requests
            response = requests.post(
                "http://localhost:11434/api/embeddings",
                json={"model": self.embedding_model, "prompt": text}
            )
            return response.json()["embedding"]
        
        return json.loads(result.stdout)["embedding"]
    
    def _chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
        """Split text into overlapping chunks."""
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]
            
            # Try to break at sentence boundary
            if end < len(text):
                last_period = chunk.rfind('. ')
                if last_period > chunk_size // 2:
                    chunk = chunk[:last_period + 1]
                    end = start + last_period + 1
            
            chunks.append(chunk.strip())
            start = end - overlap
        
        return chunks
    
    def index(
        self,
        content: str,
        source: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[str]:
        """Index content for semantic search.
        
        Args:
            content: Text content to index
            source: Source identifier (e.g., file path, episode ID)
            metadata: Additional metadata
            
        Returns:
            List of chunk IDs indexed
        """
        client = self._get_client()
        chunks = self._chunk_text(content)
        chunk_ids = []
        
        for i, chunk in enumerate(chunks):
            # Generate deterministic ID
            chunk_id = hashlib.md5(f"{source}:{i}:{chunk[:50]}".encode()).hexdigest()
            
            embedding = self._embed(chunk)
            
            # Upsert to Qdrant
            from qdrant_client.models import PointStruct
            
            client.upsert(
                collection_name=self.collection_name,
                points=[PointStruct(
                    id=chunk_id,
                    vector=embedding,
                    payload={
                        "content": chunk,
                        "source": source,
                        "chunk_index": i,
                        **(metadata or {})
                    }
                )]
            )
            chunk_ids.append(chunk_id)
        
        return chunk_ids
    
    def search(
        self,
        query: str,
        limit: int = 5,
        min_score: float = 0.7
    ) -> List[SearchResult]:
        """Search for similar content.
        
        Args:
            query: Search query
            limit: Maximum results to return
            min_score: Minimum similarity score (0-1)
            
        Returns:
            List of search results
        """
        client = self._get_client()
        query_embedding = self._embed(query)
        
        results = client.search(
            collection_name=self.collection_name,
            query_vector=query_embedding,
            limit=limit,
            score_threshold=min_score
        )
        
        return [
            SearchResult(
                content=r.payload["content"],
                score=r.score,
                metadata={k: v for k, v in r.payload.items() if k not in ["content", "source"]},
                source=r.payload["source"]
            )
            for r in results
        ]
    
    def delete_by_source(self, source: str) -> int:
        """Delete all chunks from a source."""
        client = self._get_client()
        
        from qdrant_client.models import Filter, FieldCondition, MatchValue
        
        result = client.delete(
            collection_name=self.collection_name,
            points_selector=Filter(
                must=[FieldCondition(key="source", match=MatchValue(value=source))]
            )
        )
        
        return result.status
