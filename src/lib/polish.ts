export interface Finding {
  severity: "critical" | "warning" | "info";
  category: "secret" | "ai-slop" | "structure" | "links";
  message: string;
  suggestion: string;
}

export interface PolishResult {
  readinessScore: number;
  safeToPublish: boolean;
  findings: Finding[];
  polishedMarkdown: string;
  slackMrkdwn: string;
}

const SECRET_PATTERNS: Array<[string, RegExp]> = [
  ["OpenAI/API Secret Key", /\bsk-[A-Za-z0-9_-]{16,}\b/g],
  ["GitHub Token", /\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b/g],
  ["Google API Key", /\bAIza[0-9A-Za-z_-]{25,}\b/g],
];

const SLOP_RULES: Array<[RegExp, string, string]> = [
  [/\bdelve(?:\s+deeply)?\s+into\b/gi, "examine", "AI filler verb"],
  [/\bcomprehensive\s+tapestry\b/gi, "system", "AI cliché"],
  [/\bseamlessly\s+integrates?\b/gi, "integrates", "Unnecessary adverb"],
  [/\bleverage\b/gi, "use", "Corporate/AI jargon"],
];

export function toSlackMrkdwn(markdown: string): string {
  return markdown
    .split("\n")
    .map((line) => {
      const heading = line.match(/^#{1,6}\s+(.*)$/);
      if (heading) return `*${heading[1].trim()}*`;
      return line
        .replace(/\*\*([^*]+)\*\*/g, "*$1*")
        .replace(/\[([^\]]+)\]\((https?:\/\/[^)]+)\)/g, "<$2|$1>")
        .replace(/^(\s*)[-*]\s+/, "$1• ");
    })
    .join("\n")
    .trim();
}

export function analyzeDraft(input: string, mode: "pr" | "docs" = "pr"): PolishResult {
  const findings: Finding[] = [];
  let text = input;

  for (const [label, pattern] of SECRET_PATTERNS) {
    if (pattern.test(text)) {
      findings.push({
        severity: "critical",
        category: "secret",
        message: `Detected ${label}`,
        suggestion: "Remove secret and rotate key before pushing.",
      });
      text = text.replace(pattern, "[REDACTED_SECRET]");
    }
  }

  for (const [pattern, replacement, reason] of SLOP_RULES) {
    if (pattern.test(text)) {
      findings.push({
        severity: "warning",
        category: "ai-slop",
        message: `${reason} matched`,
        suggestion: `Replace with '${replacement}'`,
      });
      text = text.replace(pattern, replacement);
    }
  }

  if (mode === "pr" && !/^#{1,3}\s+.*(summary|overview)/im.test(input)) {
    findings.push({
      severity: "warning",
      category: "structure",
      message: "Missing Summary section",
      suggestion: "Add a ## Summary heading.",
    });
  }

  if (mode === "pr" && !/^#{1,3}\s+.*(test|verification)/im.test(input)) {
    findings.push({
      severity: "warning",
      category: "structure",
      message: "Missing Testing section",
      suggestion: "Add a ## Testing heading with executed checks.",
    });
  }

  const penalty = findings.reduce(
    (sum, f) => sum + (f.severity === "critical" ? 50 : f.severity === "warning" ? 10 : 4),
    0
  );
  const readinessScore = Math.max(0, 100 - penalty);
  const hasCritical = findings.some((f) => f.severity === "critical");

  return {
    readinessScore,
    safeToPublish: !hasCritical && readinessScore >= 70,
    findings,
    polishedMarkdown: text.trim(),
    slackMrkdwn: toSlackMrkdwn(text),
  };
}
