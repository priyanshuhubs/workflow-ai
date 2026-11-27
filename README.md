# WorkFlow.ai — Professional Communication Assistant

An AI-powered workplace communication web application built with **Python**, **[Flask](https://flask.palletsprojects.com/en/stable/quickstart/)**, **HTML/CSS/JavaScript**, **SQLite**, and the **[Google Gemini API](https://aistudio.google.com/docs/get-started)** (`google-genai`).

Crafted **mobile-first** with a **Carbon Glass & Electric Cobalt** dark theme, native mobile bottom tab navigation, bespoke SVG icons and favicon, and full desktop responsiveness.

## Problem Statement

Employees frequently spend time drafting professional emails, meeting summaries, reports, and workplace documentation. **WorkFlow.ai** streamlines professional writing, tone adjustment, grammar refinement, translation, voice dictation, and meeting action-item tracking in one unified application.

## Key Features

- **6-Mode Writing & Email Studio (`/writing-studio`)**:
  - **Generate Professional Emails** with subject line, recipient context, tone control, and 1-click **Open Mail (`mailto:`)**.
  - **Smart Email Reply**: Paste a received email + your reply intent to generate a ready-to-send response.
  - **Convert Rough Notes into Structured Documents** (reports, memos, proposals, SOPs).
  - **Improve Grammar & Clarity** with a **Before vs. After** comparison view.
  - **Adjust Communication Tone** (*Formal, Executive & Concise, Friendly & Collaborative, Persuasive, Diplomatic & Apologetic*).
  - **Translate & Localize** into Hindi, English, Spanish, French, German, or Japanese while preserving workplace tone.
- **Voice-to-Text Mic Dictation**: Built-in Web Speech API microphone button on both Writing Studio and Meeting Hub to dictate notes hands-free.
- **Meeting Intelligence Hub (`/meetings`)**:
  - **Create Meeting Summaries** (Executive Summary, Key Decisions, Discussion Highlights).
  - **Generate Action Items from Meeting Notes** (Task, Owner, Priority, Due Date) with **1-Click Save All to Dashboard**.
- **Executive Command Center (`/dashboard`)**:
  - Bento metrics grid, execution progress bar, Pending/Done filters, and **CSV Export** (`workflow_action_items.csv`).
- **Live Library Search, Quick Demo Presets & Demo Mode Fallback**.

## Wireframe (5 Pages)

| # | Page | Route | Description |
|---|------|-------|-------------|
| 1 | Sign In | `/login` | User authentication |
| 2 | Create Account | `/signup` | New account registration |
| 3 | Dashboard | `/dashboard` | Metrics, progress bar, action-item tracker & CSV export |
| 4 | Writing Studio | `/writing-studio` | 6-mode AI workbench, voice mic, presets, compare & searchable library |
| 5 | Meeting Hub | `/meetings` | Meeting summaries, action-item extractor & searchable archive |

## Team Members

| # | Name | Role | Contact / Profile |
|---|------|------|-------------------|
| 1 | **Priyanshu Negi** *(Project Lead & Creator)* | Full-Stack Architecture, Gemini AI Integration, UI/UX & Deployment | [GitHub](https://github.com/priyanshuhubs) &bull; [LinkedIn](https://www.linkedin.com/in/priyanshu-negi-a26a76384/) &bull; [Instagram](https://www.instagram.com/priyanshunegi.uk/) |
| 2 | **Sishank Rathore** | Frontend Templates & Mobile Testing | https://github.com/sishank10368xlld-eng |
| 3 | **Govind Chauhan** | Database Testing & Quality Assurance | https://github.com/govindrrajput |
| 4 | **Anmol Gupta** | Documentation & Presentation | https://github.com/anmolg-codes |

**Contact (Lead Developer):** [priyanshunegi242@gmail.com](mailto:priyanshunegi242@gmail.com) &bull; +91 8057944866

## Run Locally (VS Code)

```bash
cd workflow-ai
copy .env.example .env
pip install -r requirements.txt
```

Add your key from [Google AI Studio](https://aistudio.google.com/docs/get-started) into **`.env`** (never `.env.example`):

```env
GEMINI_API_KEY=your_actual_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
SECRET_KEY=workflow-secret-2026
```

Start the server:

```bash
python app.py
```

Open `http://127.0.0.1:5000`.

## Deploy Live on Render

1. Push the project to GitHub (`https://github.com/priyanshuhubs/workflow-ai`).
2. On [Render](https://render.com/docs/deploy-flask), create a **Web Service**:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
3. Add Environment Variables: `GEMINI_API_KEY`, `GEMINI_MODEL=gemini-3.5-flash-lite`, `SECRET_KEY`.
4. Click **Deploy Web Service**.
