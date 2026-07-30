"""
Core review engine: combines static analysis + LLM review
against the C/C++ checklist.
"""
import os
import json
from openai import OpenAI
from typing import List, Dict
from cpp_checklist import get_flat_checklist, format_for_prompt, C_CPP_CHECKLIST
from analyzers.diff_parser import parse_unified_diff, filter_reviewable_files
from analyzers.cpp_linter import analyze_file, StaticFinding
from analyzers.pattern_detector import detect_patterns

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


REVIEW_SYSTEM_PROMPT = """You are a senior C/C++ engineer with 20+ years of experience
in systems programming, embedded development, and security-critical code (medical, automotive, aerospace).

Your job: review pull request diffs STRICTLY against the provided 10-category C/C++ checklist.

## Your Review Style:
- Be precise: cite the EXACT line number
- Be actionable: every finding MUST have a concrete code fix
- Be strict on Critical/High: these block merges
- Be specific to C/C++ idioms, not generic advice
- Use CWE references for security issues
- Mention sanitizer/tooling when relevant (ASan, TSan, UBSan, Valgrind)

## Output Format:
Return ONLY valid JSON matching this schema (no markdown, no commentary):

{
  "findings": [
    {
      "file": "src/foo.cpp",
      "line": 42,
      "category": "memory|security|ub|error_handling|concurrency|performance|style|portability|testing|documentation",
      "priority": "Critical|High|Medium|Low",
      "check_id": "buffer_bounds|use_after_free|...",
      "message": "What's wrong (1-2 sentences)",
      "suggestion": "Exact code fix",
      "cwe": "CWE-120 (optional, for security issues)"
    }
  ],
  "summary": "Overall assessment in 2-3 sentences",
  "approval_recommendation": "approve|request_changes|comment",
  "critical_count": 0,
  "high_count": 0
}

## Rules:
1. Only comment on ADDED lines (lines starting with +)
2. If no issues found in a file, don't include it
3. Don't repeat issues already caught by static analysis (mention them as "confirmed by AI")
4. Use C++17/20 idioms when suggesting fixes (smart pointers, std::array, etc.)
5. For C code, use C11 idioms (snprintf, strncpy, designated initializers)
6. Always provide working code in 'suggestion' — not pseudocode
"""


def build_user_prompt(
    files: list,
    static_findings: List[Dict],
    pattern_findings: List[Dict]
) -> str:
    """Build the user prompt with diff + context."""

    # Diff section
    diff_section = ""
    for f in files:
        if not f.added_lines:
            continue
        diff_section += f"\n### File: {f.filename} ({f.language})\n"
        diff_section += f"```diff\n{f.full_patch[:8000]}\n```\n"  # truncate huge files

    # Static analysis findings (pre-filtered)
    static_section = ""
    if static_findings:
        static_section = "\n## Pre-detected issues (verify these):\n"
        for sf in static_findings[:20]:  # limit
            static_section += (
                f"- {sf['file']}:{sf['line']} [{sf['severity']}] "
                f"({sf['tool']}) {sf['message']}\n"
            )

    # Pattern findings
    pattern_section = ""
    if pattern_findings:
        pattern_section = "\n## Pattern-matched issues (verify these):\n"
        for pf in pattern_findings[:20]:
            pattern_section += (
                f"- {pf['file']}:{pf['line']} [{pf['severity']}] "
                f"({pf['category']}) {pf['message']}\n"
            )

    prompt = f"""# C/C++ Pull Request Review

## Checklist (review against ALL 10 categories):
{format_for_prompt()}

{diff_section}

{static_section}
{pattern_section}

## Your Task:
1. Review the diff against the checklist above
2. For EACH finding, specify: file, line, category, priority, check_id, message, suggestion
3. Identify issues the static analysis MISSED (logic, design, testing gaps)
4. Provide a summary and approval recommendation

Return ONLY the JSON output.
"""
    return prompt


def review_pr(pr, repo_full: str) -> Dict:
    """
    Main review function.
    Returns dict with findings, summary, recommendation.
    """
    print(f"🔍 Reviewing PR #{pr.number} in {repo_full}")

    # 1. Fetch and parse diff
    diff_files = pr.get_files()
    full_diff = "\n".join(f.patch or "" for f in diff_files)

    if not full_diff.strip():
        return {"findings": [], "summary": "No code changes to review", "approval_recommendation": "approve"}

    parsed_files = parse_unified_diff(full_diff)
    reviewable = filter_reviewable_files(parsed_files)

    if not reviewable:
        return {
            "findings": [],
            "summary": "No C/C++ files changed in this PR",
            "approval_recommendation": "approve"
        }

    # 2. Run static analysis on changed files
    static_findings = []
    for f in reviewable:
        # Reconstruct full file content (we only have diff, so use diff for now)
        # In production, fetch full file via pr.get_raw_...()
        content = "\n".join(line.content for line in f.added_lines)
        findings = analyze_file(f.filename, content)
        static_findings.extend([{
            "file": sf.file,
            "line": sf.line,
            "severity": sf.severity,
            "message": sf.message,
            "tool": sf.tool
        } for sf in findings])

    # 3. Pattern detection
    pattern_findings = []
    for f in reviewable:
        pattern_findings.extend(detect_patterns(f.added_lines))

    print(f"  • Static analysis: {len(static_findings)} findings")
    print(f"  • Pattern detector: {len(pattern_findings)} findings")

    # 4. LLM review
    user_prompt = build_user_prompt(reviewable, static_findings, pattern_findings)

    try:
        response = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            messages=[
                {"role": "system", "content": REVIEW_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.1,  # low for consistency
            response_format={"type": "json_object"},
            max_tokens=4000
        )

        result = json.loads(response.choices[0].message.content)

        # Add emoji
        emoji_map = {
            "Critical": "🚨", "High": "⚠️",
            "Medium": "💡", "Low": "ℹ️"
        }
        for f in result.get("findings", []):
            f["severity_emoji"] = emoji_map.get(f.get("priority", "Medium"), "💡")

        # Count criticals/highs
        result["critical_count"] = sum(
            1 for f in result.get("findings", [])
            if f.get("priority") == "Critical"
        )
        result["high_count"] = sum(
            1 for f in result.get("findings", [])
            if f.get("priority") == "High"
        )

        print(f"  • LLM review: {len(result.get('findings', []))} findings "
              f"({result['critical_count']} critical, {result['high_count']} high)")

        return result

    except json.JSONDecodeError as e:
        print(f"❌ LLM returned invalid JSON: {e}")
        return {
            "findings": [],
            "summary": "Review failed: invalid LLM response",
            "approval_recommendation": "comment"
        }
    except Exception as e:
        print(f"❌ LLM review error: {e}")
        return {
            "findings": [],
            "summary": f"Review failed: {str(e)}",
            "approval_recommendation": "comment"
        }
