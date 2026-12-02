"""CLI & local web preview server for PR & Docs Polish Agent Skill."""

from __future__ import annotations

import argparse
import html
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Optional

from .linter import analyze_draft


PREVIEW_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>PR & Docs Polish Preview</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 2rem auto; max-width: 1100px; padding: 0 1rem; background: #0f172a; color: #e2e8f0; }
    .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
    textarea { width: 100%; min-height: 300px; background: #1e293b; color: #f8fafc; border: 1px solid #334155; border-radius: 8px; padding: 0.75rem; font-family: monospace; }
    pre { background: #1e293b; padding: 1rem; border-radius: 8px; overflow-x: auto; white-space: pre-wrap; }
    button { background: #38bdf8; color: #0f172a; font-weight: 700; border: 0; border-radius: 6px; padding: 0.6rem 1.2rem; cursor: pointer; margin-top: 0.5rem; }
  </style>
</head>
<body>
  <h1>PR & Docs Polish Agent Skill — Local Preview</h1>
  <div class="grid">
    <div>
      <h3>Raw Agent Draft</h3>
      <textarea id="draft">## Summary\nWe delve into how this seamlessly integrates auth.\n\n## Testing\n- python -m unittest discover -s tests -v</textarea>
      <button onclick="runPolish()">Polish & Check</button>
    </div>
    <div>
      <h3>Polished Output & Findings</h3>
      <pre id="out">Click "Polish & Check" to inspect...</pre>
    </div>
  </div>
  <script>
    async function runPolish() {
      const res = await fetch('/api/polish', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ text: document.getElementById('draft').value, mode: 'pr' })
      });
      const data = await res.json();
      document.getElementById('out').textContent = JSON.stringify(data, null, 2);
    }
  </script>
</body>
</html>
"""


def _make_handler():
    class PreviewHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            body = PREVIEW_HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self) -> None:
            if self.path != "/api/polish":
                self.send_error(404)
                return
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8")
            payload = json.loads(raw or "{}")
            report = analyze_draft(payload.get("text", ""), mode=payload.get("mode", "pr"))
            body = json.dumps(report.to_dict(), indent=2).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args) -> None:  # noqa: A002
            return

    return PreviewHandler


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="pr-polish", description="Lint & polish coding-agent PRs and docs.")
    sub = parser.add_subparsers(dest="command", required=True)

    check_p = sub.add_parser("check", help="Check a Markdown draft for secrets, AI slop, and missing sections.")
    check_p.add_argument("file", help="Path to Markdown draft")
    check_p.add_argument("--mode", choices=["pr", "docs"], default="pr")
    check_p.add_argument("--format", choices=["text", "json"], default="text")
    check_p.add_argument("--strict", action="store_true", help="Exit non-zero if unsafe to publish")

    polish_p = sub.add_parser("polish", help="Output polished GitHub Markdown or Slack mrkdwn.")
    polish_p.add_argument("file", help="Path to Markdown draft")
    polish_p.add_argument("--target", choices=["github", "slack"], default="github")
    polish_p.add_argument("--mode", choices=["pr", "docs"], default="pr")

    serve_p = sub.add_parser("serve", help="Start local web preview server.")
    serve_p.add_argument("--host", default="127.0.0.1")
    serve_p.add_argument("--port", type=int, default=8765)
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "serve":
        server = ThreadingHTTPServer((args.host, args.port), _make_handler())
        print(f"Serving PR & Docs Polish preview on http://{args.host}:{args.port}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            server.server_close()
        return 0

    text = Path(args.file).read_text(encoding="utf-8")
    report = analyze_draft(text, mode=args.mode)

    if args.command == "check":
        if args.format == "json":
            print(json.dumps(report.to_dict(), indent=2))
        else:
            print(f"Readiness Score: {report.readiness_score}/100 | Safe: {report.safe_to_publish}")
            for f in report.findings:
                print(f"[{f.severity.upper()}] line {f.line} ({f.category}): {f.message} -> {f.suggestion}")
        if args.strict and not report.safe_to_publish:
            return 1
        return 0

    if args.command == "polish":
        output = report.slack_mrkdwn if args.target == "slack" else report.polished_markdown
        sys.stdout.write(output)
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
