# Complete Antigravity Prompt – WorkFlow.ai v2 (Ultra-Pro)

Build a complete, GitHub-ready and Render-ready mini project called **WorkFlow.ai – Professional Communication Assistant** using **Python, Flask, HTML Templates (Jinja2), CSS, Vanilla JavaScript, SQLite**, and the **Google Gemini API (`google-genai` Python SDK)**.

## Problem Statement
Employees frequently spend time drafting professional emails, meeting summaries, reports, and workplace documentation. Develop an application that assists users in preparing professional communication using AI.

## Core & Advanced Features
1. **Generate professional emails** (with subject line, recipient context, tone selector, and 1-click `mailto:` launch).
2. **Smart Email Reply** (paste a received email + reply intent to generate a ready-to-send response).
3. **Convert rough notes into structured documents** (reports, memos, proposals, SOPs).
4. **Improve grammar and clarity** (with Before vs. After comparison).
5. **Adjust communication tone** (Formal, Executive & Concise, Friendly & Collaborative, Persuasive, Diplomatic & Apologetic).
6. **Translate & Localize** (Hindi, English, Spanish, French, German, Japanese with workplace tone preserved).
7. **Create meeting summaries & generate action items from meeting notes** (structured JSON extraction with 1-click "Save All to Dashboard").
8. **Voice-to-Text Dictation** (Web Speech API mic button on Writing Studio and Meeting Hub).
9. **Executive Dashboard**: Bento metrics grid, completion progress bar, Pending/Done filters, CSV export, and live search on saved libraries.

## Design & Architecture Requirements
- **Mobile-First Carbon Glass & Electric Cobalt Dark Theme**: Deep carbon surfaces (`#06080d`, `#0e131f`), Electric Cobalt (`#3b82f6`) & Mint (`#10b981`) accents, `Plus Jakarta Sans` & `JetBrains Mono` fonts, unique bespoke SVG favicon (`static/favicon.svg`) and inline SVG icons (zero generic AI-slop icons), fixed native-app bottom tab bar on mobile (`< 768px`), and full desktop top navigation (`>= 768px`).
- **Gemini AI Integration**: `google-genai` reading `GEMINI_API_KEY` and `GEMINI_MODEL=gemini-3.5-flash-lite` from `.env`, with an offline Demo Mode fallback.
- **Deployment & Credits**: Include `gunicorn>=21.0.0` in `requirements.txt`, safe `.env.example`, `.gitignore`, and owner/team footer crediting Priyanshu Negi (Lead), Shreeshyam Rathore, Govind Chauhan, and Anmol Gupta.
