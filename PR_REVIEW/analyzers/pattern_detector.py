"""
Quick pattern-based detection for common C/C++ issues.
Catches things before LLM even sees the diff.
"""
import re
from typing import List, Dict
from analyzers.diff_parser import ChangedLine


# Pattern definitions: (regex, category, severity, message_template, cwe)
PATTERNS = [
    # Security: unsafe functions
    (r'\bgets\s*\(', "security", "critical",
     "Use of unsafe function 'gets()' — replace with fgets()", "CWE-242"),
    (r'\bstrcpy\s*\([^)]*\)', "security", "critical",
     "Use of unsafe function 'strcpy()' — use strncpy() or strlcpy()", "CWE-120"),
    (r'\bstrcat\s*\([^)]*\)', "security", "critical",
     "Use of unsafe function 'strcat()' — use strncat()", "CWE-120"),
    (r'\bsprintf\s*\([^)]*\)', "security", "critical",
     "Use of unsafe function 'sprintf()' — use snprintf()", "CWE-120"),
    (r'\bscanf\s*\([^,]*,\s*[^&]', "security", "high",
     "scanf without & may cause buffer overflow", "CWE-120"),

    # Security: format string
    (r'\bprintf\s*\(\s*[a-zA-Z_][a-zA-Z0-9_]*\s*\)', "security", "critical",
     "Format string may be user-controlled — use printf(\"%s\", var)", "CWE-134"),

    # Security: hardcoded secrets
    (r'(?i)(password|api[_-]?key|secret|token)\s*=\s*"[^"]{8,}"',
     "security", "critical",
     "Hardcoded secret detected — use environment variables", "CWE-798"),

    # Memory: malloc without free check
    (r'\bmalloc\s*\([^)]*\)', "memory", "high",
     "malloc() result must be checked for NULL before use", "CWE-690"),

    # Memory: new without delete pair (heuristic)
    (r'\bnew\s+\w+', "memory", "medium",
     "Verify corresponding delete exists (or use smart pointers)", ""),

    # UB: signed overflow risk
    (r'\b(abs|labs|llabs)\s*\(', "ub", "medium",
     "abs() on INT_MIN is undefined behavior", "CWE-190"),

    # UB: shift operations
    (r'<<\s*\d{6,}|>>\s*\d{6,}', "ub", "high",
     "Large shift amount may exceed bit width", "CWE-758"),

    # Concurrency
    (r'\bpthread_create\s*\([^)]*\)', "concurrency", "high",
     "Verify pthread_create return value and thread lifecycle", ""),
    (r'\bstd::thread\s+', "concurrency", "high",
     "Ensure std::thread is joined or detached before destruction", ""),

    # Style: magic numbers
    (r'^\s*[^/]*\b(if|while|for)\s*\(.*[<>=!]=?\s*\d{3,}', "style", "low",
     "Magic number — consider using a named constant", ""),

    # Error handling: unchecked return
    (r'^\s*(fopen|malloc|calloc|realloc|open|socket)\s*\(', "error_handling", "high",
     "Return value must be checked", ""),

    # Performance: pass by value of large types
    (r'(std::vector|std::string|std::map|std::set)\s+\w+\s*\)', "performance", "medium",
     "Pass by const reference to avoid unnecessary copy", ""),

    # Security: integer overflow in size
    (r'\b(malloc|calloc|new)\s*\(\s*[^)]*\*[^)]*\)', "security", "high",
     "Integer overflow possible in size calculation", "CWE-190"),
]


def detect_patterns(added_lines: List[ChangedLine]) -> List[Dict]:
    """Run pattern detection on added lines."""
    findings = []

    for line in added_lines:
        for pattern, category, severity, message, cwe in PATTERNS:
            if re.search(pattern, line.content):
                findings.append({
                    "file": line.file,
                    "line": line.line_number,
                    "category": category,
                    "severity": severity,
                    "message": message,
                    "cwe": cwe,
                    "source": "pattern_detector",
                    "snippet": line.content.strip()[:100]
                })

    return findings
