"""Meta-Cognition Layer - Self-improvement through retrieval tracking."""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict


@dataclass
class RetrievalEvent:
    """A single memory retrieval event."""
    timestamp: str
    query: str
    layer: str  # episodic, semantic, graph, procedural
    results_count: int
    top_result_score: Optional[float]
    feedback: Optional[str]  # positive, negative, neutral
    notes: Optional[str]


class MetaCognition:
    """Track and analyze memory retrieval quality for self-improvement."""
    
    def __init__(self, stats_path: str = "./memory/stats.jsonl"):
        self.stats_path = Path(stats_path)
        self.stats_path.parent.mkdir(parents=True, exist_ok=True)
    
    def log_retrieval(
        self,
        query: str,
        layer: str,
        results_count: int,
        top_result_score: Optional[float] = None,
        feedback: Optional[str] = None,
        notes: Optional[str] = None
    ) -> RetrievalEvent:
        """Log a retrieval event.
        
        Args:
            query: The search query
            layer: Which memory layer was queried
            results_count: Number of results returned
            top_result_score: Score of best result (if available)
            feedback: User feedback (positive/negative/neutral)
            notes: Additional notes
        """
        event = RetrievalEvent(
            timestamp=datetime.utcnow().isoformat() + "Z",
            query=query,
            layer=layer,
            results_count=results_count,
            top_result_score=top_result_score,
            feedback=feedback,
            notes=notes
        )
        
        # Append to JSONL file
        with open(self.stats_path, "a") as f:
            f.write(json.dumps(asdict(event)) + "\n")
        
        return event
    
    def add_feedback(self, query: str, feedback: str, notes: Optional[str] = None):
        """Add feedback for a recent retrieval.
        
        This helps track which retrievals were useful vs not.
        """
        # Log as a feedback event
        self.log_retrieval(
            query=query,
            layer="feedback",
            results_count=0,
            feedback=feedback,
            notes=notes
        )
    
    def get_stats(self, days: int = 7) -> Dict[str, Any]:
        """Get retrieval statistics for the last N days.
        
        Returns:
            Dictionary with stats by layer, feedback distribution, etc.
        """
        from datetime import timedelta
        
        cutoff = (datetime.utcnow() - timedelta(days=days)).isoformat()
        
        events = []
        if self.stats_path.exists():
            with open(self.stats_path) as f:
                for line in f:
                    if line.strip():
                        event = json.loads(line)
                        if event["timestamp"] >= cutoff:
                            events.append(event)
        
        if not events:
            return {"total_retrievals": 0, "no_data": True}
        
        # Calculate stats
        by_layer = {}
        feedback_counts = {"positive": 0, "negative": 0, "neutral": 0, "none": 0}
        total_score = 0
        scored_count = 0
        
        for event in events:
            layer = event["layer"]
            if layer != "feedback":
                by_layer[layer] = by_layer.get(layer, 0) + 1
                
                if event.get("top_result_score"):
                    total_score += event["top_result_score"]
                    scored_count += 1
            
            fb = event.get("feedback") or "none"
            feedback_counts[fb] = feedback_counts.get(fb, 0) + 1
        
        return {
            "total_retrievals": len([e for e in events if e["layer"] != "feedback"]),
            "by_layer": by_layer,
            "feedback": feedback_counts,
            "avg_top_score": total_score / scored_count if scored_count > 0 else None,
            "period_days": days
        }
    
    def get_improvement_suggestions(self) -> List[str]:
        """Analyze stats and suggest improvements."""
        stats = self.get_stats(days=7)
        suggestions = []
        
        if stats.get("no_data"):
            return ["Not enough data yet. Keep using the memory system!"]
        
        # Check feedback ratio
        fb = stats.get("feedback", {})
        total_fb = fb.get("positive", 0) + fb.get("negative", 0)
        if total_fb > 0:
            negative_ratio = fb.get("negative", 0) / total_fb
            if negative_ratio > 0.3:
                suggestions.append(
                    f"High negative feedback rate ({negative_ratio:.0%}). "
                    "Consider adding more specific metadata to memories."
                )
        
        # Check average score
        avg_score = stats.get("avg_top_score")
        if avg_score and avg_score < 0.7:
            suggestions.append(
                f"Low average retrieval score ({avg_score:.2f}). "
                "Try using more specific queries or re-indexing memories with better chunking."
            )
        
        # Check layer distribution
        by_layer = stats.get("by_layer", {})
        if by_layer:
            total = sum(by_layer.values())
            for layer, count in by_layer.items():
                if count / total > 0.8:
                    suggestions.append(
                        f"Heavy reliance on {layer} layer ({count/total:.0%}). "
                        "Consider using other memory layers for variety."
                    )
        
        if not suggestions:
            suggestions.append("Memory system performing well! No immediate improvements needed.")
        
        return suggestions
    
    def export_for_analysis(self) -> List[Dict[str, Any]]:
        """Export all events for external analysis."""
        events = []
        if self.stats_path.exists():
            with open(self.stats_path) as f:
                for line in f:
                    if line.strip():
                        events.append(json.loads(line))
        return events
