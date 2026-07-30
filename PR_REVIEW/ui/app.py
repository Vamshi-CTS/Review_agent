"""
AI Code Reviewer - Web UI
"""
import os
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from flask import Flask, render_template, request, jsonify
from analyzers.diff_parser import parse_unified_diff, filter_reviewable_files
from analyzers.pattern_detector import detect_patterns
from cpp_checklist import get_flat_checklist, get_critical_checks
from ui.review_store import store

# Try to import scanner
try:
    from ui.cpp_scanner import CppScanner
    SCANNER_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ Scanner import failed: {e}")
    CppScanner = None
    SCANNER_AVAILABLE = False

app = Flask(__name__)


def perform_review(diff_text, metadata=None):
    """Review a diff."""
    if metadata is None:
        metadata = {}
    
    start = time.time()
    files = parse_unified_diff(diff_text)
    reviewable = filter_reviewable_files(files)
    
    if not reviewable:
        return {
            "id": f"PR-{datetime.now().strftime('%H%M%S')}",
            "title": metadata.get("title", "Review"),
            "author": metadata.get("author", "user"),
            "branch": metadata.get("branch", "main"),
            "timestamp": datetime.now().isoformat(),
            "files_changed": 0,
            "lines_added": 0,
            "findings": [],
            "summary": "No C/C++ files in diff",
            "recommendation": "approve",
            "stats": {"critical": 0, "high": 0, "medium": 0, "low": 0, "total": 0},
            "review_time": 0.1
        }
    
    findings = []
    for f in reviewable:
        for pf in detect_patterns(f.added_lines):
            findings.append({
                "file": f.filename,
                "line": pf["line"],
                "priority": pf["severity"],
                "category": pf["category"],
                "message": pf["message"],
                "suggestion": "See C++ best practices",
                "cwe": pf.get("cwe"),
                "source": "pattern_detector"
            })
    
    stats = {
        "critical": sum(1 for f in findings if f["priority"] == "critical"),
        "high": sum(1 for f in findings if f["priority"] == "high"),
        "medium": sum(1 for f in findings if f["priority"] == "medium"),
        "low": sum(1 for f in findings if f["priority"] == "low"),
        "total": len(findings)
    }
    
    review = {
        "id": f"PR-{datetime.now().strftime('%H%M%S')}",
        "title": metadata.get("title", "Review"),
        "author": metadata.get("author", "user"),
        "branch": metadata.get("branch", "main"),
        "timestamp": datetime.now().isoformat(),
        "files_changed": len(reviewable),
        "lines_added": sum(len(f.added_lines) for f in reviewable),
        "findings": findings,
        "summary": f"Found {len(findings)} issues",
        "recommendation": "request_changes" if stats["critical"] > 0 else "comment",
        "stats": stats,
        "review_time": round(time.time() - start, 2)
    }
    
    store.add_review(review)
    return review


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/review/demo", methods=["POST"])
def api_review_demo():
    return jsonify(perform_review(
        """diff --git a/demo.cpp b/demo.cpp
@@ -1,3 +1,4 @@
 void test() {
+    strcpy(buf, input);
 }
""",
        {"title": "Demo Review", "author": "demo", "branch": "demo"}
    ))


@app.route("/api/review", methods=["POST"])
def api_review():
    data = request.json
    diff = data.get("diff", "")
    if not diff.strip():
        return jsonify({"error": "No diff"}), 400
    return jsonify(perform_review(diff, {
        "title": data.get("title", "Custom"),
        "author": data.get("author", "user"),
        "branch": data.get("branch", "custom")
    }))


# THIS IS THE ROUTE YOU NEED
@app.route("/api/scan", methods=["POST"])
def api_scan():
    if not SCANNER_AVAILABLE:
        return jsonify({"error": "Scanner not available"}), 500
    
    try:
        data = request.json
        path = data.get("path", "").strip()
        
        if not path:
            return jsonify({"error": "No path provided"}), 400
        
        scanner = CppScanner(path)
        result = scanner.scan_repository()
        return jsonify(result)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Scan failed: {str(e)}"}), 500


@app.route("/api/stats")
def api_stats():
    s = store.get_stats()
    return jsonify({
        **s,
        "checklist_items": len(get_flat_checklist()),
        "critical_checks": len(get_critical_checks()),
    })


# Initialize
store.add_review(perform_review(
    """diff --git a/demo.cpp b/demo.cpp
@@ -1,3 +1,4 @@
 void test() {
+    strcpy(buf, input);
 }
""",
    {"title": "Initial Demo", "author": "system", "branch": "main"}
))


if __name__ == "__main__":
    print("=" * 70)
    print("🌐 AI Code Reviewer - Web UI")
    print("=" * 70)
    print(f"\n✨ Open: http://localhost:5000")
    print(f"   Scanner available: {SCANNER_AVAILABLE}\n")
    app.run(host="0.0.0.0", port=5000, debug=True)
