"""
gemini_helper.py
----------------
Google Gemini API integration for WorkFlow AI v2 using the official `google-genai` SDK.
Supports 6 Writing Studio modes (Email, Smart Reply, Structured Document, Grammar & Clarity,
Tone Adjuster, Translator) plus Meeting Summary & Structured Action Items Extraction.
Falls back cleanly to offline Demo Mode when GEMINI_API_KEY is not configured.
"""

import json
import os
import re

try:
    from google import genai
    GENAI_AVAILABLE = True
except ImportError:
    genai = None
    GENAI_AVAILABLE = False

DEFAULT_MODEL = "gemini-3.5-flash-lite"


def is_gemini_configured():
    """Returns True when google-genai is installed and a valid GEMINI_API_KEY is set."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    return bool(GENAI_AVAILABLE and api_key and api_key != "your_gemini_api_key_here")


def _call_gemini(prompt):
    """Calls the configured Gemini model and returns trimmed text."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model_name = os.getenv("GEMINI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=model_name,
        contents=prompt,
    )
    return (response.text or "").strip()


def generate_writing_output(mode, title, input_text, tone="Formal", extra_context="", target_language="Hindi"):
    """
    Generates workplace writing output for all 6 Writing Studio modes:
      - 'email'     : Draft a new professional email
      - 'reply'     : Smart reply to a received email
      - 'document'  : Convert rough notes into a structured workplace document
      - 'grammar'   : Improve grammar, clarity, and conciseness
      - 'tone'      : Rewrite communication in a target professional tone
      - 'translate' : Translate workplace communication accurately with tone preserved
    """
    clean_title = title.strip() or "Workplace Communication"
    clean_text = input_text.strip()
    clean_tone = tone.strip() or "Formal"
    clean_lang = target_language.strip() or "Hindi"

    prompts = {
        "email": (
            f"You are WorkFlow AI, an executive communication assistant.\n"
            f"Write a polished, ready-to-send professional email.\n"
            f"- Subject / Purpose: {clean_title}\n"
            f"- Tone: {clean_tone}\n"
            f"- Recipient / Context: {extra_context or 'Colleague / Manager'}\n\n"
            f"Key points:\n{clean_text}\n\n"
            f"Format cleanly with:\nSubject: <clear subject line>\n\n<concise email body with professional sign-off>."
        ),
        "reply": (
            f"You are WorkFlow AI, an executive email assistant.\n"
            f"Draft a clear, thoughtful reply to the received email below.\n"
            f"- Subject / Thread: {clean_title}\n"
            f"- Reply Tone: {clean_tone}\n"
            f"- My Reply Goal / Key Points: {extra_context or 'Acknowledge politely and propose clear next steps'}\n\n"
            f"Received Email:\n{clean_text}\n\n"
            f"Format cleanly with:\nSubject: Re: {clean_title}\n\n<ready-to-send reply body>."
        ),
        "document": (
            f"You are WorkFlow AI, a senior business writer.\n"
            f"Convert the rough notes below into a crisp, structured workplace document.\n"
            f"- Document Title: {clean_title}\n"
            f"- Format: {extra_context or 'Professional Report / Memo'}\n"
            f"- Tone: {clean_tone}\n\n"
            f"Rough Notes:\n{clean_text}\n\n"
            f"Use clear Markdown headings (## Executive Overview, ## Key Highlights, ## Recommendations & Next Steps)."
        ),
        "grammar": (
            f"You are WorkFlow AI, an expert corporate editor.\n"
            f"Fix grammar, spelling, clarity, and flow in the text below while keeping the original intent.\n"
            f"- Tone: {clean_tone}\n\n"
            f"Original Text:\n{clean_text}\n\n"
            f"Format with:\n## Improved Version\n<polished text>\n\n## Key Improvements\n- <3-4 short bullet points>"
        ),
        "tone": (
            f"You are WorkFlow AI, a workplace communication coach.\n"
            f"Rewrite the message below into a **{clean_tone}** tone while staying clear and respectful.\n"
            f"- Audience: {extra_context or 'Workplace team'}\n\n"
            f"Original Message:\n{clean_text}\n\n"
            f"Format with:\n## Rewritten ({clean_tone} Tone)\n<rewritten message>\n\n## Tone Shifts Made\n- <2-3 short bullet points>"
        ),
        "translate": (
            f"You are WorkFlow AI, a professional workplace translator.\n"
            f"Translate the communication below into **{clean_lang}** while keeping a **{clean_tone}** business tone.\n"
            f"- Context: {clean_title}\n\n"
            f"Source Text:\n{clean_text}\n\n"
            f"Format with:\n## Translation ({clean_lang} — {clean_tone})\n<natural, accurate translation>\n\n"
            f"## Cultural / Tone Note\n- <1-2 brief tips if relevant>"
        ),
    }

    prompt = prompts.get(mode, prompts["email"])

    if is_gemini_configured():
        try:
            return _call_gemini(prompt), True
        except Exception as err:
            fallback = _demo_writing_output(mode, clean_title, clean_text, clean_tone, extra_context, clean_lang)
            return f"> **Note:** Live Gemini API call failed ({err}). Showing Demo Mode output.\n\n" + fallback, False

    return _demo_writing_output(mode, clean_title, clean_text, clean_tone, extra_context, clean_lang), False


def analyze_meeting_notes(title, meeting_date, raw_notes):
    """Generates a structured meeting summary and extracts structured action items."""
    clean_title = title.strip() or "Team Sync Meeting"
    clean_date = meeting_date.strip() or "Not specified"
    clean_notes = raw_notes.strip()

    prompt = (
        f"You are WorkFlow AI, an executive meeting analyst.\n"
        f"Analyze the meeting notes below for '{clean_title}' (Date: {clean_date}).\n\n"
        f"Return your response in TWO parts:\n"
        f"PART 1 — Markdown summary with headings:\n"
        f"## Executive Summary\n## Key Decisions\n## Discussion Highlights\n\n"
        f"PART 2 — Immediately after `===ACTION_ITEMS_JSON===`, output ONLY a valid JSON array "
        f"where each object has keys: `task` (string), `owner` (string, default 'Team'), "
        f"`priority` ('High'|'Medium'|'Low'), `due_date` (YYYY-MM-DD or '').\n\n"
        f"Meeting Notes:\n{clean_notes}"
    )

    if is_gemini_configured():
        try:
            raw_response = _call_gemini(prompt)
            summary_md, items = _parse_meeting_response(raw_response, clean_title)
            return summary_md, items, True
        except Exception as err:
            summary_md, items = _demo_meeting_output(clean_title, clean_date, clean_notes)
            return f"> **Note:** Live Gemini API call failed ({err}). Showing Demo Mode output.\n\n" + summary_md, items, False

    summary_md, items = _demo_meeting_output(clean_title, clean_date, clean_notes)
    return summary_md, items, False


def _parse_meeting_response(raw_text, fallback_title):
    """Splits Gemini output into Markdown summary and parsed JSON action items."""
    marker = "===ACTION_ITEMS_JSON==="
    if marker in raw_text:
        summary_part, json_part = raw_text.split(marker, 1)
    else:
        summary_part, json_part = raw_text, "[]"

    json_clean = re.sub(r"^```(?:json)?\s*|\s*```$", "", json_part.strip(), flags=re.IGNORECASE)
    items = []
    try:
        parsed = json.loads(json_clean)
        if isinstance(parsed, list):
            for entry in parsed:
                if isinstance(entry, dict) and entry.get("task"):
                    priority = str(entry.get("priority", "Medium")).capitalize()
                    if priority not in {"High", "Medium", "Low"}:
                        priority = "Medium"
                    items.append({
                        "task": str(entry.get("task", "")).strip(),
                        "owner": str(entry.get("owner", "Team")).strip() or "Team",
                        "priority": priority,
                        "due_date": str(entry.get("due_date", "")).strip(),
                    })
    except Exception:
        items = []

    if not items:
        items = [{
            "task": f"Share summary and confirm next steps for {fallback_title}",
            "owner": "Team",
            "priority": "Medium",
            "due_date": "",
        }]

    return summary_part.strip(), items


def _demo_writing_output(mode, title, text, tone, extra_context, target_language):
    """Clean offline Demo Mode output when GEMINI_API_KEY is not set."""
    banner = "> **Demo Mode Active:** Add your `GEMINI_API_KEY` in `.env` for live Gemini AI output.\n\n"
    first_line = text.splitlines()[0].strip() if text.splitlines() else title

    if mode == "email":
        return (
            f"{banner}"
            f"Subject: {title}\n\n"
            f"Hi {extra_context or 'Team'},\n\n"
            f"I am reaching out regarding **{title}**.\n\n{text}\n\n"
            f"Please let me know your thoughts or if we should align on a quick call.\n\n"
            f"Best regards,\nPriyanshu"
        )

    if mode == "reply":
        return (
            f"{banner}"
            f"Subject: Re: {title}\n\n"
            f"Hi,\n\nThank you for your email. {extra_context or 'I have reviewed your note and will follow up promptly with the requested details.'}\n\n"
            f"Please let me know if you need anything else in the meantime.\n\n"
            f"Best regards,\nPriyanshu"
        )

    if mode == "document":
        return (
            f"{banner}"
            f"## {title} ({extra_context or 'Structured Report'})\n\n"
            f"### Executive Overview\nThis document summarizes **{title}** in a {tone.lower()} format.\n\n"
            f"### Key Highlights\n- {first_line}\n- Align deliverables with upcoming team milestones.\n\n"
            f"### Recommendations & Next Steps\n- Confirm owners and deadlines.\n- Circulate for team sign-off."
        )

    if mode == "grammar":
        cleaned = " ".join(text.split())
        if cleaned and cleaned[-1] not in ".!?":
            cleaned += "."
        return (
            f"{banner}"
            f"## Improved Version\n\n{cleaned}\n\n"
            f"## Key Improvements\n"
            f"- Improved sentence spacing and punctuation for clarity.\n"
            f"- Polished phrasing for a **{tone}** tone."
        )

    if mode == "translate":
        return (
            f"{banner}"
            f"## Translation ({target_language} — {tone})\n\n"
            f"[Live Gemini API required for accurate {target_language} translation]\n\n"
            f"Original text received: {text}"
        )

    return (
        f"{banner}"
        f"## Rewritten ({tone} Tone)\n\n"
        f"Regarding **{title}**: {text}\n\n"
        f"## Tone Shifts Made\n"
        f"- Adjusted structure and phrasing to match a **{tone}** workplace tone."
    )


def _demo_meeting_output(title, meeting_date, raw_notes):
    """Offline Demo Mode meeting summary & extracted action items."""
    lines = [ln.strip("-•* \t") for ln in raw_notes.splitlines() if ln.strip()]
    top_points = lines[:3] if lines else [f"Reviewed key priorities for {title}"]

    summary_md = (
        f"> **Demo Mode Active:** Add your `GEMINI_API_KEY` in `.env` for live Gemini meeting intelligence.\n\n"
        f"## Executive Summary\n"
        f"The **{title}** meeting ({meeting_date}) aligned stakeholders on deliverables, owners, and timelines.\n\n"
        f"## Key Decisions\n"
        f"- Confirmed priority scope and upcoming launch checklist.\n"
        f"- Assigned owners to track follow-up action items on WorkFlow AI.\n\n"
        f"## Discussion Highlights\n"
        + "\n".join(f"- {pt}" for pt in top_points)
    )

    items = [
        {"task": f"Follow up on: {top_points[0][:80]}", "owner": "Priyanshu", "priority": "High", "due_date": ""},
        {"task": f"Circulate finalized notes for {title}", "owner": "Team", "priority": "Medium", "due_date": ""},
    ]
    return summary_md, items
