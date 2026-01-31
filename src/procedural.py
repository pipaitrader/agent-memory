"""Procedural Memory Layer - Learned rules and heuristics."""

import re
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any


class ProceduralMemory:
    """Store and retrieve learned heuristics and rules."""
    
    def __init__(self, path: str = "./memory/heuristics.md"):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize file if it doesn't exist
        if not self.path.exists():
            self._init_file()
    
    def _init_file(self):
        """Create initial heuristics file."""
        content = """# Heuristics & Learned Rules

Rules learned from experience. Updated automatically as the agent learns.

## Format

Each heuristic follows this format:
- **Rule**: The learned rule
- **Context**: When this applies
- **Learned**: Date learned
- **Source**: How this was learned (success/failure/observation)

---

## Active Heuristics

<!-- Heuristics are added below this line -->

"""
        self.path.write_text(content)
    
    def add(
        self,
        rule: str,
        context: Optional[str] = None,
        source: str = "observation",
        tags: Optional[List[str]] = None
    ) -> None:
        """Add a new heuristic.
        
        Args:
            rule: The rule/lesson learned
            context: When this rule applies
            source: How learned (success/failure/observation)
            tags: Optional tags for categorization
        """
        timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
        
        entry = f"""
### {rule[:50]}{'...' if len(rule) > 50 else ''}

- **Rule**: {rule}
- **Context**: {context or 'General'}
- **Learned**: {timestamp}
- **Source**: {source}
{f"- **Tags**: {', '.join(tags)}" if tags else ""}

"""
        # Append to file
        with open(self.path, "a") as f:
            f.write(entry)
    
    def list_all(self) -> List[Dict[str, Any]]:
        """Parse and return all heuristics."""
        content = self.path.read_text()
        heuristics = []
        
        # Parse markdown format
        pattern = r'### (.+?)\n\n- \*\*Rule\*\*: (.+?)\n- \*\*Context\*\*: (.+?)\n- \*\*Learned\*\*: (.+?)\n- \*\*Source\*\*: (.+?)(?:\n- \*\*Tags\*\*: (.+?))?(?:\n\n|\Z)'
        
        for match in re.finditer(pattern, content, re.DOTALL):
            heuristics.append({
                "title": match.group(1).strip(),
                "rule": match.group(2).strip(),
                "context": match.group(3).strip(),
                "learned": match.group(4).strip(),
                "source": match.group(5).strip(),
                "tags": [t.strip() for t in match.group(6).split(",")] if match.group(6) else []
            })
        
        return heuristics
    
    def search(self, query: str) -> List[Dict[str, Any]]:
        """Search heuristics by keyword."""
        query_lower = query.lower()
        return [
            h for h in self.list_all()
            if query_lower in h["rule"].lower() 
            or query_lower in h["context"].lower()
            or any(query_lower in tag.lower() for tag in h["tags"])
        ]
    
    def get_by_tag(self, tag: str) -> List[Dict[str, Any]]:
        """Get heuristics by tag."""
        tag_lower = tag.lower()
        return [
            h for h in self.list_all()
            if any(tag_lower == t.lower() for t in h["tags"])
        ]
