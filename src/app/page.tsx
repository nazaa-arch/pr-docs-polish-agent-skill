"use client";

import { useMemo, useState } from "react";
import { analyzeDraft } from "@/lib/polish";

const SAMPLE_DRAFT = `## Summary
We delve into how this PR seamlessly integrates token validation.

## Testing
- python -m unittest discover -s tests -v`;

export default function HomePage() {
  const [draft, setDraft] = useState(SAMPLE_DRAFT);
  const [mode, setMode] = useState<"pr" | "docs">("pr");
  const report = useMemo(() => analyzeDraft(draft, mode), [draft, mode]);

  return (
    <main style={{ maxWidth: 1120, margin: "2rem auto", padding: "0 1rem" }}>
      <h1 style={{ marginBottom: "0.25rem" }}>PR &amp; Docs Polish Agent Skill</h1>
      <p style={{ color: "#94a3b8", marginTop: 0 }}>
        Preview, redact secrets, strip AI slop, and export clean GitHub Markdown or Slack mrkdwn.
      </p>

      <div style={{ marginBottom: "1rem", display: "flex", gap: "1rem", alignItems: "center" }}>
        <label>
          Mode:{" "}
          <select value={mode} onChange={(e) => setMode(e.target.value as "pr" | "docs")}>
            <option value="pr">Pull Request</option>
            <option value="docs">Documentation</option>
          </select>
        </label>
        <span>
          Readiness: <strong>{report.readinessScore}/100</strong> (
          {report.safeToPublish ? "Safe to publish" : "Needs review"})
        </span>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
        <textarea
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          rows={16}
          style={{
            width: "100%",
            background: "#1e293b",
            color: "#f8fafc",
            border: "1px solid #334155",
            borderRadius: 8,
            padding: "0.75rem",
            fontFamily: "monospace",
          }}
        />
        <div style={{ background: "#1e293b", padding: "1rem", borderRadius: 8 }}>
          <h3 style={{ marginTop: 0 }}>Slack mrkdwn Preview</h3>
          <pre style={{ whiteSpace: "pre-wrap" }}>{report.slackMrkdwn}</pre>
          <h3>Findings ({report.findings.length})</h3>
          <ul>
            {report.findings.map((f, idx) => (
              <li key={idx}>
                <strong>[{f.severity}]</strong> {f.message} — {f.suggestion}
              </li>
            ))}
          </ul>
        </div>
      </div>
    </main>
  );
}
