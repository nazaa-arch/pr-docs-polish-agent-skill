import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "PR & Docs Polish Agent Skill",
  description: "Local preview and linter for coding-agent PRs and docs before publishing to GitHub or Slack.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body style={{ fontFamily: "system-ui, sans-serif", margin: 0, background: "#0b1120", color: "#e2e8f0" }}>
        {children}
      </body>
    </html>
  );
}
