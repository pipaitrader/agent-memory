#!/usr/bin/env python3
"""Agent Memory CLI."""

import argparse
import json
import sys
from pathlib import Path

from .memory import Memory


def main():
    parser = argparse.ArgumentParser(
        description="Agent Memory - Five-layer memory system for AI agents"
    )
    
    parser.add_argument(
        "--memory-path", "-m",
        default="./memory",
        help="Path to memory directory"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Commands")
    
    # Init command
    init_parser = subparsers.add_parser("init", help="Initialize memory system")
    
    # Log command
    log_parser = subparsers.add_parser("log", help="Log an episode")
    log_parser.add_argument("content", help="Episode content")
    log_parser.add_argument("--participants", "-p", nargs="+", help="Participants")
    log_parser.add_argument("--topics", "-t", nargs="+", help="Topics")
    
    # Learn command
    learn_parser = subparsers.add_parser("learn", help="Add a heuristic")
    learn_parser.add_argument("rule", help="The rule/lesson learned")
    learn_parser.add_argument("--context", "-c", help="When this applies")
    learn_parser.add_argument("--source", "-s", default="observation", help="How learned")
    learn_parser.add_argument("--tags", "-t", nargs="+", help="Tags")
    
    # Search command
    search_parser = subparsers.add_parser("search", help="Search memories")
    search_parser.add_argument("query", help="Search query")
    search_parser.add_argument("--layers", "-l", nargs="+", help="Layers to search")
    search_parser.add_argument("--limit", "-n", type=int, default=5, help="Max results")
    
    # Graph commands
    graph_parser = subparsers.add_parser("graph", help="Knowledge graph operations")
    graph_subparsers = graph_parser.add_subparsers(dest="graph_command")
    
    add_entity_parser = graph_subparsers.add_parser("add-entity", help="Add an entity")
    add_entity_parser.add_argument("type", help="Entity type")
    add_entity_parser.add_argument("name", help="Entity name")
    add_entity_parser.add_argument("--props", "-p", help="Properties as JSON")
    
    add_rel_parser = graph_subparsers.add_parser("add-rel", help="Add a relationship")
    add_rel_parser.add_argument("source", help="Source entity ID")
    add_rel_parser.add_argument("rel_type", help="Relationship type")
    add_rel_parser.add_argument("target", help="Target entity ID")
    
    query_parser = graph_subparsers.add_parser("query", help="Query the graph")
    query_parser.add_argument("entity_id", help="Entity ID to query")
    
    # Stats command
    stats_parser = subparsers.add_parser("stats", help="Show memory statistics")
    stats_parser.add_argument("--days", "-d", type=int, default=7, help="Days to analyze")
    
    # Suggestions command
    subparsers.add_parser("suggestions", help="Get improvement suggestions")
    
    # Heuristics command
    subparsers.add_parser("heuristics", help="List all heuristics")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    memory = Memory(args.memory_path)
    
    if args.command == "init":
        print(f"✓ Initialized memory system at {args.memory_path}")
        
    elif args.command == "log":
        episode_id = memory.log(
            args.content,
            participants=args.participants,
            topics=args.topics
        )
        print(f"✓ Logged episode: {episode_id}")
        
    elif args.command == "learn":
        memory.learn(
            args.rule,
            context=args.context,
            source=args.source,
            tags=args.tags
        )
        print(f"✓ Added heuristic: {args.rule[:50]}...")
        
    elif args.command == "search":
        results = memory.search(args.query, layers=args.layers, limit=args.limit)
        
        for layer, layer_results in results.items():
            print(f"\n{'='*50}")
            print(f"📚 {layer.upper()}")
            print(f"{'='*50}")
            
            if isinstance(layer_results, dict) and "error" in layer_results:
                print(f"  Error: {layer_results['error']}")
                continue
                
            if not layer_results:
                print("  No results")
                continue
                
            for i, result in enumerate(layer_results, 1):
                if hasattr(result, 'content'):
                    print(f"\n  {i}. [Score: {result.score:.2f}]")
                    print(f"     {result.content[:200]}...")
                elif isinstance(result, dict):
                    print(f"\n  {i}. {result.get('rule', result.get('name', str(result)))}")
                else:
                    print(f"\n  {i}. {result}")
    
    elif args.command == "graph":
        if args.graph_command == "add-entity":
            props = json.loads(args.props) if args.props else {}
            entity = memory.add_entity(args.type, args.name, props)
            print(f"✓ Added entity: {entity.id}")
            
        elif args.graph_command == "add-rel":
            rel = memory.add_relationship(args.source, args.rel_type, args.target)
            print(f"✓ Added relationship: {rel.id}")
            
        elif args.graph_command == "query":
            entity = memory.graph.get_entity(args.entity_id)
            if entity:
                print(f"\n📊 Entity: {entity.name}")
                print(f"   Type: {entity.type}")
                print(f"   Properties: {json.dumps(entity.properties, indent=2)}")
                
                rels = memory.graph.query_relationships(args.entity_id)
                if rels:
                    print(f"\n   Relationships:")
                    for rel, other in rels:
                        print(f"   - {rel.type} → {other.name}")
            else:
                print(f"Entity not found: {args.entity_id}")
    
    elif args.command == "stats":
        stats = memory.stats()
        print("\n📊 Memory Statistics")
        print(f"{'='*40}")
        print(json.dumps(stats, indent=2))
    
    elif args.command == "suggestions":
        suggestions = memory.suggestions()
        print("\n💡 Improvement Suggestions")
        print(f"{'='*40}")
        for s in suggestions:
            print(f"  • {s}")
    
    elif args.command == "heuristics":
        heuristics = memory.procedural.list_all()
        print(f"\n📖 Heuristics ({len(heuristics)} total)")
        print(f"{'='*40}")
        for h in heuristics:
            print(f"\n  • {h['rule']}")
            print(f"    Context: {h['context']}")
            print(f"    Learned: {h['learned']}")


if __name__ == "__main__":
    main()
