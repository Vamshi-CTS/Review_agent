"""
Main Flask application — receives GitHub webhooks,
triggers review, posts comments.
"""
import os
import hmac
import hashlib
import json
from flask import Flask, request, jsonify
from github import Github
from dotenv import load_dotenv
from reviewer import review_pr

load_dotenv()

app = Flask(__name__)

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if not all([GITHUB_TOKEN, WEBHOOK_SECRET, OPENAI_API_KEY]):
    raise RuntimeError("Missing required env vars: GITHUB_TOKEN, WEBHOOK_SECRET, OPENAI_API_KEY")

gh = Github(GITHUB_TOKEN)


# ---------- Webhook Security ----------
def verify_signature(payload: bytes, signature: str) -> bool:
    if not signature:
        return False
    expected = "sha256=" + hmac.new(
        WEBHOOK_SECRET.encode(), payload, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


# ---------- Severity Helpers ----------
SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}
PRIORITY_TO_SEVERITY = {
    "Critical": "critical", "High": "high",
    "Medium": "medium", "Low": "low"
}

STATUS_EMOJI = {
    "critical": "🚨", "high": "⚠️",
    "medium": "💡", "low": "ℹ️"
}


# ---------- Post Comments ----------
def post_review(pr, review_result: dict):
    """Post findings as PR review comments."""

    findings = review_result.get("findings", [])

    # 1. Post inline comments for each finding
    posted_count = 0
    failed_count = 0

    for f in findings:
        severity = PRIORITY_TO_SEVERITY.get(f.get("priority", "Medium"), "medium")
        emoji = STATUS_EMOJI[severity]
        category = f.get("category", "general")
        check_id = f.get("check_id", "")
        cwe = f.get("cwe", "")

        body = (
            f"### {emoji} {f.get('priority', 'Medium').upper()} — {category}"
            f"{f' ({check_id})' if check_id else ''}\n\n"
            f"**Issue:** {f.get('message', 'No description')}\n\n"
        )

        if cwe:
            body += f"**Reference:** [{cwe}](https://cwe.mitre.org/data/definitions/{cwe.split('-')[1]}.html)\n\n"

        body += f"**Suggested Fix:**\n```cpp\n{f.get('suggestion', '// TODO: manual fix needed')}\n```"

        try:
            pr.create_review_comment(
                body=body,
                commit_id=pr.head.sha,
                path=f["file"],
                line=f.get("line", 1)
            )
            posted_count += 1
        except Exception as e:
            failed_count += 1
            print(f"  ⚠️ Could not post comment on {f['file']}:{f.get('line')} — {e}")

    # 2. Post summary comment
    summary = review_result.get("summary", "")
    recommendation = review_result.get("approval_recommendation", "comment")
    crit_count = review_result.get("critical_count", 0)
    high_count = review_result.get("high_count", 0)

    rec_emoji = {
        "approve": "✅",
        "request_changes": "❌",
        "comment": "💬"
    }[recommendation]

    summary_body = f"""## 🤖 AI Code Review Summary

{rec_emoji} **Recommendation:** `{recommendation.replace('_', ' ').title()}`

{summary}

### Findings Breakdown
| Priority | Count |
|----------|-------|
| 🚨 Critical | {crit_count} |
| ⚠️ High | {high_count} |
| 💡 Medium | {sum(1 for f in findings if f.get('priority') == 'Medium')} |
| ℹ️ Low | {sum(1 for f in findings if f.get('priority') == 'Low')} |
| **Total** | **{len(findings)}** |

✅ Posted: {posted_count} inline comments
{f'⚠️ Failed: {failed_count}' if failed_count else ''}

---
*Reviewed against 10-category C/C++ Quality Gate Checklist v1.0*
"""
    pr.create_issue_comment(summary_body)

    # 3. Set commit status (green/red)
    state = "success" if recommendation == "approve" else (
        "failure" if recommendation == "request_changes" else "pending"
    )
    description = (
        f"AI Review: {crit_count} critical, {high_count} high issues"
        if (crit_count or high_count) else
        f"AI Review: {len(findings)} issues found"
    )

    try:
        pr.head.repo.get_commit(pr.head.sha).create_status(
            state=state,
            description=description,
            context="AI Code Reviewer"
        )
    except Exception as e:
        print(f"  ⚠️ Could not set status: {e}")

    return posted_count, failed_count


# ---------- Routes ----------
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "cpp-ai-reviewer"}), 200


@app.route("/webhook", methods=["POST"])
def webhook():
    # Verify signature
    signature = request.headers.get("X-Hub-Signature-256")
    if not verify_signature(request.data, signature):
        return jsonify({"error": "unauthorized"}), 401

    # Only handle PR events
    event = request.headers.get("X-GitHub-Event")
    if event != "pull_request":
        return jsonify({"status": "ignored", "reason": f"event={event}"}), 200

    payload = request.json
    action = payload.get("action")

    if action not in ("opened", "synchronize", "reopened"):
        return jsonify({"status": "ignored", "reason": f"action={action}"}), 200

    # Skip draft PRs
    if payload["pull_request"].get("draft"):
        return jsonify({"status": "ignored", "reason": "draft PR"}), 200

    # Extract PR info
    repo_full = payload["repository"]["full_name"]
    pr_number = payload["number"]

    print(f"\n{'='*60}")
    print(f"📬 Webhook: {action} PR #{pr_number} in {repo_full}")
    print(f"{'='*60}")

    try:
        # Fetch PR
        repo = gh.get_repo(repo_full)
        pr = repo.get_pull(pr_number)

        # Run review
        result = review_pr(pr, repo_full)

        # Post results
        posted, failed = post_review(pr, result)

        print(f"✅ Done: {posted} comments posted, {failed} failed")

        return jsonify({
            "status": "reviewed",
            "pr": pr_number,
            "findings": len(result.get("findings", [])),
            "critical": result.get("critical_count", 0),
            "high": result.get("high_count", 0),
            "posted": posted,
            "failed": failed
        }), 200

    except Exception as e:
        print(f"❌ Webhook handler error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/test", methods=["POST"])
def test_review():
    """Manual testing endpoint — review a PR by URL."""
    data = request.json
    pr_url = data.get("pr_url")

    if not pr_url:
        return jsonify({"error": "pr_url required"}), 400

    try:
        # Parse URL: https://github.com/owner/repo/pull/123
        parts = pr_url.rstrip("/").split("/")
        owner, repo_name, _, pr_number = parts[-4], parts[-3], parts[-2], parts[-1]
        repo_full = f"{owner}/{repo_name}"

        repo = gh.get_repo(repo_full)
        pr = repo.get_pull(int(pr_number))

        result = review_pr(pr, repo_full)
        posted, failed = post_review(pr, result)

        return jsonify({
            "status": "reviewed",
            "findings": result.get("findings", []),
            "summary": result.get("summary"),
            "posted": posted
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
