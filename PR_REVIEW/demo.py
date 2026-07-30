"""
Complete Demo - No API Keys, No Internet, No Setup
Shows the full AI code review workflow with mock LLM data.

Run: python demo.py
"""
import os
from analyzers.diff_parser import parse_unified_diff, filter_reviewable_files
from analyzers.pattern_detector import detect_patterns
from cpp_checklist import format_for_prompt, get_critical_checks


# ============================================================
# SAMPLE BUGGY CODE (simulating a PR diff)
# ============================================================
BUGGY_DIFF = """diff --git a/user_manager.cpp b/user_manager.cpp
index 1234567..abcdefg 100644
--- a/user_manager.cpp
+++ b/user_manager.cpp
@@ -1,8 +1,15 @@
 #include <cstdio>
 #include <cstring>
 #include <cstdlib>
+#include <cstdlib>
 
 void processUser(char* input) {
     char buf[16];
-    // safe code
+    strcpy(buf, input);
+    printf(input);
 }
 
 int main(int argc, char** argv) {
+    const char* api_key = "sk-prod-abc123xyz789secret";
+    char* data = (char*)malloc(100);
+    
     if (argc > 1) {
         processUser(argv[1]);
     }
+    int result;
+    if (result > 0) {
+        printf("Success\\n");
+    }
+    return 0;
 }
"""


# ============================================================
# MOCK LLM REVIEW (simulates what an LLM would return)
# ============================================================
def mock_llm_review(diff_text):
    """Simulates an LLM review with realistic findings."""
    findings = [
        {
            "file": "user_manager.cpp",
            "line": 8,
            "priority": "Critical",
            "category": "security",
            "check_id": "buffer_bounds",
            "message": "Buffer overflow risk: strcpy() doesn't check destination size. Buffer 'buf' is 16 bytes but input can be arbitrary length.",
            "suggestion": "Use strncpy() with size limit:\nchar buf[16];\nstrncpy(buf, input, sizeof(buf) - 1);\nbuf[sizeof(buf) - 1] = '\\0';",
            "cwe": "CWE-120"
        },
        {
            "file": "user_manager.cpp",
            "line": 9,
            "priority": "Critical",
            "category": "security",
            "check_id": "format_string",
            "message": "Format string vulnerability: printf(input) allows user-controlled format specifiers, enabling arbitrary memory reads/writes.",
            "suggestion": "Use a literal format string:\nprintf(\"%s\", input);",
            "cwe": "CWE-134"
        },
        {
            "file": "user_manager.cpp",
            "line": 13,
            "priority": "Critical",
            "category": "security",
            "check_id": "hardcoded_secrets",
            "message": "Hardcoded API key detected. Secrets in source code can be extracted from version control history.",
            "suggestion": "Use environment variables:\nconst char* api_key = std::getenv(\"API_KEY\");\nif (!api_key) { /* error */ }",
            "cwe": "CWE-798"
        },
        {
            "file": "user_manager.cpp",
            "line": 14,
            "priority": "High",
            "category": "memory",
            "check_id": "malloc_null_check",
            "message": "malloc() return value not checked for NULL. Dereferencing NULL pointer causes undefined behavior.",
            "suggestion": "Check for NULL:\nchar* data = (char*)malloc(100);\nif (!data) { return ERROR; }",
            "cwe": "CWE-690"
        },
        {
            "file": "user_manager.cpp",
            "line": 21,
            "priority": "High",
            "category": "error_handling",
            "check_id": "memory_leak",
            "message": "Memory leak: 'data' allocated with malloc() is never freed before return.",
            "suggestion": "Free memory before return:\nfree(data);\nreturn 0;\n// OR use std::unique_ptr<char[]> data(new char[100]);"
        },
        {
            "file": "user_manager.cpp",
            "line": 22,
            "priority": "Critical",
            "category": "ub",
            "check_id": "uninitialized_vars",
            "message": "Variable 'result' is read (line 22) before being initialized. This is undefined behavior.",
            "suggestion": "Initialize at declaration:\nint result = 0;\n// OR assign before reading:\nint result = computeResult();",
            "cwe": "CWE-457"
        },
        {
            "file": "user_manager.cpp",
            "line": 13,
            "priority": "Medium",
            "category": "style",
            "check_id": "magic_numbers",
            "message": "Magic number: 100 in malloc(100) should be a named constant for maintainability.",
            "suggestion": "Use a named constant:\nconstexpr size_t BUFFER_SIZE = 100;\nchar* data = (char*)malloc(BUFFER_SIZE);"
        }
    ]
    
    summary = (
        "This PR introduces 7 issues across security, memory management, and error handling. "
        "3 CRITICAL issues (buffer overflow, format string, hardcoded secret) MUST be fixed before merge. "
        "2 HIGH issues (unchecked malloc, memory leak, uninitialized variable) should be fixed. "
        "1 MEDIUM issue (magic number) can be addressed in a follow-up."
    )
    
    return {
        "findings": findings,
        "summary": summary,
        "approval_recommendation": "request_changes",
        "critical_count": 4,
        "high_count": 2
    }


# ============================================================
# DEMO MAIN
# ============================================================
def main():
    print("=" * 70)
    print("🤖 AI C/C++ CODE REVIEWER - COMPLETE DEMO")
    print("    (No API Keys Required - Works Offline)")
    print("=" * 70)
    
    # Step 1: Show the checklist
    print("\n📋 CHECKLIST BEING USED (10 Categories):\n")
    all_checks = get_flat_checklist_count()
    critical_checks = get_critical_checks()
    print(f"   Total checks: {len(all_checks)} checks")
    print(f"   Critical/High: {len(critical_checks)} (block merge)")
    print(f"   Medium/Low: {len(all_checks) - len(critical_checks)} (follow-up)")
    
    # Step 2: Parse the diff
    print("\n" + "=" * 70)
    print("📥 STEP 1: Parse PR Diff")
    print("=" * 70 + "\n")
    
    files = parse_unified_diff(BUGGY_DIFF)
    reviewable = filter_reviewable_files(files)
    
    print(f"✅ Files found: {len(reviewable)}")
    for f in reviewable:
        print(f"   • {f.filename} ({f.language}) - {len(f.added_lines)} lines added")
    
    # Step 3: Pattern detection
    print("\n" + "=" * 70)
    print("🔎 STEP 2: Pattern Detection (Instant, Local)")
    print("=" * 70 + "\n")
    
    pattern_findings = []
    for f in reviewable:
        pattern_findings.extend(detect_patterns(f.added_lines))
    
    print(f"✅ Found {len(pattern_findings)} pattern-matched issues:\n")
    
    for i, finding in enumerate(pattern_findings, 1):
        severity_emoji = {"critical": "🚨", "high": "⚠️", "medium": "💡", "low": "ℹ️"}
        emoji = severity_emoji.get(finding["severity"], "•")
        print(f"   {i}. {emoji} [{finding['severity'].upper()}] {finding['file']}:{finding['line']}")
        print(f"      {finding['message']}")
        if finding.get("cwe"):
            print(f"      CWE: {finding['cwe']}")
        print()
    
    # Step 4: LLM Review (mocked)
    print("\n" + "=" * 70)
    print("🤖 STEP 3: AI Review (Mocked for Demo)")
    print("    In production: Uses Gemini/Claude/OpenAI")
    print("=" * 70 + "\n")
    
    llm_result = mock_llm_review(BUGGY_DIFF)
    
    findings = llm_result["findings"]
    
    # Print findings in a nice format
    severity_emoji = {"Critical": "🚨", "High": "⚠️", "Medium": "💡", "Low": "ℹ️"}
    
    for i, finding in enumerate(findings, 1):
        emoji = severity_emoji.get(finding["priority"], "•")
        print(f"\n{'-' * 70}")
        print(f"{emoji} FINDING {i}: [{finding['priority'].upper()}] {finding['category'].upper()}")
        print(f"{'-' * 70}")
        print(f"📁 File: {finding['file']}:{finding['line']}")
        print(f"🏷️  Check: {finding.get('check_id', 'N/A')}")
        if finding.get("cwe"):
            print(f"🔗 CWE: {finding['cwe']}")
        print(f"\n❌ Issue:\n   {finding['message']}")
        print(f"\n✅ Suggested Fix:")
        for line in finding["suggestion"].split("\n"):
            print(f"   {line}")
    
    # Summary
    print("\n\n" + "=" * 70)
    print("📊 REVIEW SUMMARY")
    print("=" * 70 + "\n")
    
    rec_emoji = {"approve": "✅", "request_changes": "❌", "comment": "💬"}
    rec = llm_result["approval_recommendation"]
    
    print(f"{rec_emoji.get(rec, '•')} Recommendation: {rec.upper().replace('_', ' ')}")
    print(f"\n📝 Summary:\n   {llm_result['summary']}\n")
    
    # Stats table
    print(f"+{'-' * 40}+")
    print(f"| {'PRIORITY':<15} | {'COUNT':>10} | {'STATUS':<10} |")
    print(f"+{'-' * 40}+")
    print(f"| 🚨 Critical      | {llm_result['critical_count']:>10} | {'BLOCK':<10} |")
    high_count = llm_result["high_count"]
    print(f"| ⚠️  High          | {high_count:>10} | {'BLOCK':<10} |")
    medium_count = sum(1 for f in findings if f["priority"] == "Medium")
    low_count = sum(1 for f in findings if f["priority"] == "Low")
    print(f"| 💡 Medium        | {medium_count:>10} | {'OK':<10} |")
    print(f"| ℹ️  Low           | {low_count:>10} | {'OK':<10} |")
    print(f"| {'TOTAL':<15} | {len(findings):>10} |           |")
    print(f"+{'-' * 40}+")
    
    # Final message
    print("\n" + "=" * 70)
    print("✅ DEMO COMPLETE!")
    print("=" * 70)
    print("\n💡 This demo shows the complete workflow.")
    print("   In production, the LLM call (Step 3) would use Gemini/Claude/OpenAI")
    print("   to find additional issues that pattern detection might miss.")
    print("\n📚 For the real LLM integration:")
    print("   1. Get free Gemini key: https://aistudio.google.com/app/apikey")
    print("   2. pip install google-generativeai")
    print("   3. Set $env:GEMINI_API_KEY='your-key'")
    print("   4. Run: python demo.py")


def get_flat_checklist_count():
    from cpp_checklist import get_flat_checklist
    return get_flat_checklist()


if __name__ == "__main__":
    main()

