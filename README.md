# PR & Docs Polish Agent Skill

[![CI](https://github.com/nazaa-arch/pr-docs-polish-agent-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/nazaa-arch/pr-docs-polish-agent-skill/actions/workflows/ci.yml) ![Update](https://img.shields.io/badge/label-update%20%7C%202026--12--19-2ea44f) ![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

Local web preview, deterministic linter, and Agent Skill (`SKILL.md`) for polishing coding-agent Pull Request descriptions and documentation before posting to GitHub or Slack.

## Tujuan

Coding agents sering menghasilkan deskripsi PR atau dokumentasi yang penuh frasa klise AI (*AI slop*), tautan placeholder (`TODO`), atau bahkan secara tidak sengaja membocorkan token/API key. Repositori ini menyediakan:
- **Agent Skill (`SKILL.md`)** siap pakai untuk alur kerja agentic.
- **Linter & Redactor** untuk mendeteksi secret/API key, frasa klise AI, struktur PR yang kurang (`Summary`, `Testing`), dan tautan rusak.
- **GitHub Markdown ↔ Slack `mrkdwn` Formatter**.
- **Local Web Preview** berbasis **TypeScript / Next.js** (`src/app/`) serta server pratinjau Python zero-dependency (`pr_polish`).

## Fitur Utama

- Deteksi & redaksi otomatis pola secret (`sk-...`, `ghp_...`, `AIza...`, `AKIA...`, `Bearer ...`).
- Filter AI-slop deterministik dengan saran perbaikan bahasa teknis yang ringkas.
- Skor kesiapan publikasi (`0–100`) dan flag `--strict` untuk gerbang CI/CD.
- Konversi otomatis ke format Slack `mrkdwn`.
- Antarmuka web Next.js App Router + API route `/api/polish`.

## Instalasi

### Python CLI & Preview Server (Zero Dependencies)
```bash
git clone https://github.com/nazaa-arch/pr-docs-polish-agent-skill.git
cd pr-docs-polish-agent-skill
python --version  # Python 3.10+
```

### Next.js Web UI (Opsional)
```bash
npm install
npm run dev
```

## Contoh Penggunaan

```bash
# 1. Periksa draf PR dan dapatkan laporan JSON
python -m pr_polish.cli check pr_draft.md --format json --strict

# 2. Hasilkan teks bersih untuk GitHub atau Slack
python -m pr_polish.cli polish pr_draft.md --target slack

# 3. Jalankan server pratinjau web lokal
python -m pr_polish.cli serve --port 8765
```

## Pengujian

```bash
python -m unittest discover -s tests -v
```

## Lisensi

[MIT](LICENSE)
