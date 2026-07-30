"""
In-memory store for reviews with real-time stats.
In production, replace with a database (PostgreSQL, MongoDB, etc.)
"""
from datetime import datetime
from typing import List, Dict
import threading


class ReviewStore:
    """Thread-safe in-memory store for code reviews."""
    
    def __init__(self):
        self._lock = threading.Lock()
        self.reviews: List[Dict] = []
        self.stats = {
            "total_reviews": 0,
            "issues_caught": 0,
            "critical_blocked": 0,
            "high_caught": 0,
            "medium_caught": 0,
            "low_caught": 0,
            "files_reviewed": set(),
            "languages": set(),
            "start_time": datetime.now()
        }
    
    def add_review(self, review: Dict):
        """Add a new review and update stats."""
        with self._lock:
            self.reviews.insert(0, review)  # Most recent first
            
            # Update stats
            self.stats["total_reviews"] += 1
            self.stats["issues_caught"] += len(review.get("findings", []))
            self.stats["critical_blocked"] += review.get("stats", {}).get("critical", 0)
            self.stats["high_caught"] += review.get("stats", {}).get("high", 0)
            self.stats["medium_caught"] += review.get("stats", {}).get("medium", 0)
            self.stats["low_caught"] += review.get("stats", {}).get("low", 0)
            
            # Track files/languages
            for f in review.get("files", []):
                self.stats["files_reviewed"].add(f.get("filename", ""))
                self.stats["languages"].add(f.get("language", ""))
    
    def get_stats(self) -> Dict:
        """Get current statistics."""
        with self._lock:
            elapsed = (datetime.now() - self.stats["start_time"]).total_seconds()
            avg_time = 8.2 if self.stats["total_reviews"] == 0 else elapsed / max(self.stats["total_reviews"], 1)
            
            return {
                "total_reviews": self.stats["total_reviews"],
                "issues_caught": self.stats["issues_caught"],
                "critical_blocked": self.stats["critical_blocked"],
                "high_caught": self.stats["high_caught"],
                "medium_caught": self.stats["medium_caught"],
                "low_caught": self.stats["low_caught"],
                "avg_review_time": round(avg_time, 1),
                "files_reviewed": len(self.stats["files_reviewed"]),
                "languages": list(self.stats["languages"]),
                "uptime_seconds": int(elapsed)
            }
    
    def get_recent_reviews(self, limit: int = 10) -> List[Dict]:
        """Get recent reviews."""
        with self._lock:
            return self.reviews[:limit]
    
    def get_review(self, review_id: str) -> Dict:
        """Get specific review by ID."""
        with self._lock:
            for review in self.reviews:
                if review.get("id") == review_id:
                    return review
            return None


# Global store instance
store = ReviewStore()
