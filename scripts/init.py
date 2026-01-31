#!/usr/bin/env python3
"""Initialize agent-memory in a workspace."""

import sys
import os

# Add parent dir to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.memory import Memory


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 scripts/init.py <memory_path>")
        print("Example: python3 scripts/init.py /data/workspace/memory")
        sys.exit(1)
    
    memory_path = sys.argv[1]
    
    print(f"Initializing agent-memory at: {memory_path}")
    
    # Initialize creates all directories and files
    memory = Memory(memory_path)
    
    print(f"""
✅ Agent Memory initialized!

Files created:
  {memory_path}/
  ├── episodes/       # Conversation logs
  ├── heuristics.md   # Learned rules
  ├── graph.json      # Knowledge graph
  └── stats.jsonl     # Retrieval tracking

Quick start:
  from src.memory import Memory
  m = Memory('{memory_path}')
  m.log('Your first memory')
  m.learn('Your first lesson')
""")


if __name__ == "__main__":
    main()
