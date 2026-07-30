"""Tests for pattern_detector."""
from analyzers.diff_parser import ChangedLine
from analyzers.pattern_detector import detect_patterns


def make(content, line=1):
    return ChangedLine("test.cpp", line, content, "added")


def test_detects_strcpy():
    findings = detect_patterns([make("    strcpy(buf, input);")])
    assert any("strcpy" in f["message"] for f in findings)
    assert any(f["severity"] == "critical" for f in findings)


def test_detects_gets():
    findings = detect_patterns([make("    gets(buf);")])
    assert any("gets" in f["message"] for f in findings)


def test_detects_format_string():
    findings = detect_patterns([make("    printf(userInput);")])
    assert any("format" in f["message"].lower() for f in findings)


def test_detects_hardcoded_secret():
    # Use "api_key" which is in the pattern list
    findings = detect_patterns([make('    const char* api_key = "sk-abc123def456";')])
    assert any("secret" in f["message"].lower() for f in findings)
    assert any(f["severity"] == "critical" for f in findings)


def test_no_false_positive_safe_code():
    code = ["std::vector<int> v;", "for (auto& x : v) {}", "std::cout << x;"]
    findings = detect_patterns([make(c) for c in code])
    assert not any(f["severity"] == "critical" for f in findings)
