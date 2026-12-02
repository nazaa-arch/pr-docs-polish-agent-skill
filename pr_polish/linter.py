"""Deterministic PR & docs linter, AI-slop filter, secret redactor, and GitHub/Slack formatter."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import List, Tuple

SECRET_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    ("OpenAI/API Secret Key", re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b")),
    ("GitHub Personal Token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("Google API Key", re.compile(r"\bAIza[0-9A-Za-z_-]{25,}\b")),
    ("AWS Access Key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Bearer Token", re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._-]{20,}\b")),
]

AI_SLOP_REPLACEMENTS: List[Tuple[re.Pattern[str], str, str]] = [
    (re.compile(r"\bdelve(?:\s+deeply)?\s+into\b", re.IGNORECASE), "examine", "AI filler verb"),
    (re.compile(r"\bcomprehensive\s+tapestry\b", re.IGNORECASE), "system", "AI cliché"),
    (re.compile(r"\bserves\s+as\s+a\s+testament\s+to\b", re.IGNORECASE), "demonstrates", "Wordy AI phrasing"),
    (re.compile(r"\bseamlessly\s+integrates?\b", re.IGNORECASE), "integrates", "Unnecessary adverb"),
    (re.compile(r"\brobust\s+and\s+scalable\b", re.IGNORECASE), "reliable", "Generic buzzword pair"),
    (re.compile(r"\bleverage\b", re.IGNORECASE), "use", "Corporate/AI jargon"),
    (re.compile(r"\bin\s+conclusion,?\s*", re.IGNORECASE), "", "Redundant summary lead-in"),
]

REQUIRED_PR_SECTIONS = {
    "summary": re.compile(r"^#{1,3}\s+.*(?:summary|overview|ringkasan|what\s+changed)", re.IGNORECASE | re.MULTILINE),
    "testing": re.compile(r"^#{1,3}\s+.*(?:test|verification|pengujian|checks)", re.IGNORECASE | re.MULTILINE),
}


@dataclass
class Finding:
    severity: str  # "critical" | "warning" | "info"
    category: str  # "secret" | "ai-slop" | "structure" | "links"
    message: str
    line: int
    suggestion: str = ""


@dataclass
class PolishReport:
    readiness_score: int
    safe_to_publish: bool
    findings: List[Finding] = field(default_factory=list)
    polished_markdown: str = ""
    slack_mrkdwn: str = ""
    stats: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


def _line_number(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def redact_secrets(text: str) -> Tuple[str, List[Finding]]:
    """Redact credential patterns and return findings."""
    findings: List[Finding] = []
    cleaned = text
    for label, pattern in SECRET_PATTERNS:
        for match in pattern.finditer(text):
            findings.append(
                Finding(
                    severity="critical",
                    category="secret",
                    message=f"Detected {label} in draft",
                    line=_line_number(text, match.start()),
                    suggestion="Remove credential and rotate token immediately.",
                )
            )
        cleaned = pattern.sub("[REDACTED_SECRET]", cleaned)
    return cleaned, findings


def strip_ai_slop(text: str) -> Tuple[str, List[Finding]]:
    """Replace common LLM filler phrases with direct technical prose."""
    findings: List[Finding] = []
    polished = text
    for pattern, replacement, reason in AI_SLOP_REPLACEMENTS:
        for match in pattern.finditer(text):
            findings.append(
                Finding(
                    severity="warning",
                    category="ai-slop",
                    message=f"{reason}: '{match.group(0)}'",
                    line=_line_number(text, match.start()),
                    suggestion=f"Replace with '{replacement}'" if replacement else "Delete filler phrase",
                )
            )
        polished = pattern.sub(replacement, polished)
    polished = re.sub(r"[ \t]{2,}", " ", polished)
    polished = re.sub(r"\n{3,}", "\n\n", polished).strip() + "\n"
    return polished, findings


def check_structure(text: str, mode: str = "pr") -> List[Finding]:
    """Check structural completeness and placeholder links."""
    findings: List[Finding] = []
    if mode == "pr":
        if not REQUIRED_PR_SECTIONS["summary"].search(text):
            findings.append(
                Finding(
                    severity="warning",
                    category="structure",
                    message="Missing a Summary / What Changed heading",
                    line=1,
                    suggestion="Add a '## Summary' section explaining intent.",
                )
            )
        if not REQUIRED_PR_SECTIONS["testing"].search(text):
            findings.append(
                Finding(
                    severity="warning",
                    category="structure",
                    message="Missing a Testing / Verification heading",
                    line=1,
                    suggestion="Add a '## Testing' section with executed commands.",
                )
            )

    for match in re.finditer(r"\[([^\]]+)\]\(([^)]*)\)", text):
        url = match.group(2).strip()
        if not url or url in {"#", "TODO", "TBD", "http://example.com", "https://example.com"}:
            findings.append(
                Finding(
                    severity="warning",
                    category="links",
                    message=f"Unresolved placeholder link target '{url}' for [{match.group(1)}]",
                    line=_line_number(text, match.start()),
                    suggestion="Replace with a valid commit, issue, or documentation URL.",
                )
            )

    for match in re.finditer(r"\b(?:TODO|FIXME|TBD)\b", text):
        findings.append(
            Finding(
                severity="info",
                category="structure",
                message=f"Unresolved marker '{match.group(0)}' remaining in draft",
                line=_line_number(text, match.start()),
                suggestion="Resolve placeholder before posting.",
            )
        )
    return findings


def format_for_slack(markdown_text: str) -> str:
    """Convert GitHub-flavored Markdown into clean Slack mrkdwn."""
    lines: List[str] = []
    in_code = False
    for raw_line in markdown_text.splitlines():
        if raw_line.strip().startswith("```"):
            in_code = not in_code
            lines.append("```")
            continue
        if in_code:
            lines.append(raw_line)
            continue

        line = raw_line
        heading = re.match(r"^(#{1,6})\s+(.*)$", line)
        if heading:
            lines.append(f"*{heading.group(2).strip()}*")
            continue

        line = re.sub(r"\*\*([^*]+)\*\*", r"*\1*", line)
        line = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r"<\2|\1>", line)
        line = re.sub(r"^(\s*)[-*]\s+", r"\1• ", line)
        lines.append(line)
    return "\n".join(lines).strip() + "\n"


def polish_markdown(text: str) -> str:
    """Return secret-redacted, AI-slop-cleaned markdown."""
    redacted, _ = redact_secrets(text)
    cleaned, _ = strip_ai_slop(redacted)
    return cleaned


def analyze_draft(text: str, mode: str = "pr") -> PolishReport:
    """Analyze a PR or documentation draft and produce a readiness report."""
    redacted, secret_findings = redact_secrets(text)
    polished, slop_findings = strip_ai_slop(redacted)
    structure_findings = check_structure(text, mode=mode)
    all_findings = secret_findings + slop_findings + structure_findings

    penalty = 0
    for f in all_findings:
        if f.severity == "critical":
            penalty += 50
        elif f.severity == "warning":
            penalty += 10
        else:
            penalty += 4

    score = max(0, 100 - penalty)
    safe = len(secret_findings) == 0 and score >= 70
    slack_text = format_for_slack(polished)

    return PolishReport(
        readiness_score=score,
        safe_to_publish=safe,
        findings=all_findings,
        polished_markdown=polished,
        slack_mrkdwn=slack_text,
        stats={
            "words": len(text.split()),
            "lines": len(text.splitlines()),
            "critical_count": sum(1 for f in all_findings if f.severity == "critical"),
            "warning_count": sum(1 for f in all_findings if f.severity == "warning"),
        },
    )
