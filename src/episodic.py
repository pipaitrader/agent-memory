"""Episodic Memory Layer - Conversation logs with timestamps."""

import os
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any


class EpisodicMemory:
    """Store and retrieve conversation episodes."""
    
    def __init__(self, base_path: str = "./memory/episodes"):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
    
    def log(
        self,
        content: str,
        participants: Optional[List[str]] = None,
        topics: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """Log a conversation episode.
        
        Args:
            content: The conversation content
            participants: List of participants (e.g., ["user", "agent"])
            topics: List of topics discussed
            metadata: Additional metadata
            
        Returns:
            Episode ID
        """
        timestamp = datetime.utcnow()
        episode_id = timestamp.strftime("%Y%m%d_%H%M%S_%f")
        
        episode = {
            "id": episode_id,
            "timestamp": timestamp.isoformat() + "Z",
            "content": content,
            "participants": participants or [],
            "topics": topics or [],
            "metadata": metadata or {}
        }
        
        # Write to daily markdown file
        date_str = timestamp.strftime("%Y-%m-%d")
        md_path = self.base_path / f"{date_str}.md"
        
        with open(md_path, "a") as f:
            f.write(f"\n## {timestamp.strftime('%H:%M:%S')} - Episode {episode_id}\n\n")
            if participants:
                f.write(f"**Participants:** {', '.join(participants)}\n")
            if topics:
                f.write(f"**Topics:** {', '.join(topics)}\n")
            f.write(f"\n{content}\n")
            f.write("\n---\n")
        
        # Also write JSON for indexing
        json_path = self.base_path / f"{episode_id}.json"
        with open(json_path, "w") as f:
            json.dump(episode, f, indent=2)
        
        return episode_id
    
    def get(self, episode_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve an episode by ID."""
        json_path = self.base_path / f"{episode_id}.json"
        if json_path.exists():
            with open(json_path) as f:
                return json.load(f)
        return None
    
    def list_recent(self, limit: int = 10) -> List[Dict[str, Any]]:
        """List recent episodes."""
        episodes = []
        json_files = sorted(self.base_path.glob("*.json"), reverse=True)
        
        for json_path in json_files[:limit]:
            with open(json_path) as f:
                episodes.append(json.load(f))
        
        return episodes
    
    def search_by_date(self, date: str) -> List[Dict[str, Any]]:
        """Get all episodes for a specific date (YYYY-MM-DD)."""
        episodes = []
        for json_path in self.base_path.glob(f"{date.replace('-', '')}*.json"):
            with open(json_path) as f:
                episodes.append(json.load(f))
        return sorted(episodes, key=lambda x: x["timestamp"])
