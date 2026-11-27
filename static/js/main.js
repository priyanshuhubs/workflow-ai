/**
 * main.js
 * -------
 * WorkFlow.ai v2 Frontend Controller:
 *  1. Safe Markdown Renderer
 *  2. Inline Voice-to-Text Dictation (Mic -> Animated Waveform + Red Stop Square)
 *  3. Live Search for Saved Documents & Meeting Archive
 *  4. 6-Mode Writing Studio (Email, Smart Reply, Doc, Grammar, Tone, Translate)
 *  5. Meeting Hub (Sample Notes, Summary, Extracted Action Items, 1-Click Dashboard Import)
 */

function renderSimpleMarkdown(text) {
  if (!text) return "";
  const safe = text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const lines = safe.split("\n");
  let html = "";
  let inList = false;

  const inline = (s) =>
    s
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      .replace(/\*(.+?)\*/g, "<em>$1</em>")
      .replace(/`(.+?)`/g, "<code>$1</code>");

  for (const raw of lines) {
    const line = raw.trim();
    if (!line) {
      if (inList) { html += "</ul>"; inList = false; }
      continue;
    }
    if (line.startsWith("&gt; ")) {
      if (inList) { html += "</ul>"; inList = false; }
      html += `<blockquote>${inline(line.slice(5))}</blockquote>`;
    } else if (line.startsWith("### ")) {
      if (inList) { html += "</ul>"; inList = false; }
      html += `<h3>${inline(line.slice(4))}</h3>`;
    } else if (line.startsWith("## ") || line.startsWith("# ")) {
      if (inList) { html += "</ul>"; inList = false; }
      html += `<h2>${inline(line.replace(/^#+\s*/, ""))}</h2>`;
    } else if (line.startsWith("- ") || line.startsWith("* ")) {
      if (!inList) { html += "<ul>"; inList = true; }
      html += `<li>${inline(line.slice(2))}</li>`;
    } else {
      if (inList) { html += "</ul>"; inList = false; }
      html += `<p>${inline(line)}</p>`;
    }
  }
  if (inList) html += "</ul>";
  return html;
}

function downloadTextFile(filename, content) {
  const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".markdown-source").forEach((el) => {
    el.innerHTML = renderSimpleMarkdown(el.textContent);
  });

  initVoiceDictation();
  initLiveSearch("docSearchInput", "#savedDocsGrid .searchable-card");
  initLiveSearch("meetingSearchInput", "#savedMeetingsGrid .searchable-card");
  initActionFilters();
  initWritingStudio();
  initMeetingHub();
});

// ---------------------------------------------------------------------------
// Inline Voice-to-Text Dictation (Mic -> Animated Waves + Stop Square)
// ---------------------------------------------------------------------------
function initVoiceDictation() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;

  document.querySelectorAll("[data-voice-wrap]").forEach((wrap) => {
    const targetId = wrap.dataset.voiceWrap;
    const micBtn = wrap.querySelector(".voice-mic-btn");
    const activePill = wrap.querySelector(".voice-active-pill");
    const stopBtn = wrap.querySelector(".voice-stop-btn");
    if (!micBtn || !activePill || !stopBtn) return;

    // Small status hint right below the textarea wrapper for clear error feedback
    let hintEl = wrap.parentElement.querySelector(".voice-error-hint");
    if (!hintEl) {
      hintEl = document.createElement("span");
      hintEl.className = "tiny muted voice-error-hint";
      hintEl.style.marginTop = "0.25rem";
      wrap.parentElement.appendChild(hintEl);
    }

    if (!SpeechRecognition) {
      micBtn.style.opacity = "0.45";
      micBtn.addEventListener("click", () => {
        hintEl.textContent = "Voice dictation requires Chrome or Edge.";
      });
      return;
    }

    let recognition = null;
    let shouldListen = false;

    const resetUI = () => {
      shouldListen = false;
      activePill.style.display = "none";
      micBtn.style.display = "inline-flex";
    };

    const startRecognition = (textarea) => {
      recognition = new SpeechRecognition();
      recognition.lang = "en-IN";
      recognition.continuous = false; // More reliable on Android & Desktop Chrome
      recognition.interimResults = false;

      recognition.onstart = () => {
        hintEl.textContent = "";
        micBtn.style.display = "none";
        activePill.style.display = "inline-flex";
      };

      recognition.onresult = (event) => {
        let transcript = "";
        for (let i = event.resultIndex; i < event.results.length; i++) {
          if (event.results[i].isFinal) {
            transcript += event.results[i][0].transcript + " ";
          }
        }
        if (transcript) {
          textarea.value = (textarea.value ? textarea.value.trimEnd() + " " : "") + transcript.trim();
          textarea.dispatchEvent(new Event("input"));
        }
      };

      recognition.onerror = (event) => {
        if (event.error === "network") {
          hintEl.textContent = "Voice service blocked (Brave blocks speech API — please use Chrome or Edge).";
          resetUI();
        } else if (event.error === "not-allowed" || event.error === "service-not-allowed") {
          hintEl.textContent = "Microphone permission blocked. Allow mic access in browser settings.";
          resetUI();
        } else if (event.error !== "no-speech") {
          hintEl.textContent = `Voice error: ${event.error}`;
          resetUI();
        }
      };

      recognition.onend = () => {
        // Auto-restart smoothly until user taps the red Stop square
        if (shouldListen) {
          try {
            startRecognition(textarea);
          } catch (_) {
            resetUI();
          }
        } else {
          resetUI();
        }
      };

      try {
        recognition.start();
      } catch (_) {
        resetUI();
      }
    };

    micBtn.addEventListener("click", () => {
      const textarea = document.getElementById(targetId);
      if (!textarea) return;
      shouldListen = true;
      startRecognition(textarea);
    });

    stopBtn.addEventListener("click", () => {
      shouldListen = false;
      if (recognition) recognition.stop();
      resetUI();
    });
  });
}

// ---------------------------------------------------------------------------
// Live Search for Saved Cards
// ---------------------------------------------------------------------------
function initLiveSearch(inputId, cardSelector) {
  const input = document.getElementById(inputId);
  if (!input) return;
  input.addEventListener("input", () => {
    const q = input.value.trim().toLowerCase();
    document.querySelectorAll(cardSelector).forEach((card) => {
      const hay = (card.dataset.search || "") + " " + card.textContent.toLowerCase();
      card.style.display = hay.includes(q) ? "flex" : "none";
    });
  });
}

// ---------------------------------------------------------------------------
// Dashboard Action Filters
// ---------------------------------------------------------------------------
function initActionFilters() {
  const buttons = document.querySelectorAll(".filter-btn");
  const items = document.querySelectorAll("#actionList .task-item");
  if (!buttons.length) return;

  buttons.forEach((btn) => {
    btn.addEventListener("click", () => {
      buttons.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const filter = btn.dataset.filter;
      items.forEach((item) => {
        item.style.display = filter === "all" || item.dataset.status === filter ? "flex" : "none";
      });
    });
  });
}

// ---------------------------------------------------------------------------
// 6-Mode Writing & Email Studio
// ---------------------------------------------------------------------------
function initWritingStudio() {
  const form = document.getElementById("writingForm");
  if (!form) return;

  const modeInput = document.getElementById("writingMode");
  const formTitle = document.getElementById("writingFormTitle");
  const formHint = document.getElementById("writingFormHint");
  const titleLabel = document.getElementById("writingTitleLabel");
  const titleInput = document.getElementById("writingTitle");
  const toneSelect = document.getElementById("writingTone");
  const extraGroup = document.getElementById("extraFieldGroup");
  const extraLabel = document.getElementById("writingExtraLabel");
  const extraInput = document.getElementById("writingExtra");
  const langGroup = document.getElementById("languageFieldGroup");
  const langSelect = document.getElementById("writingLanguage");
  const inputLabel = document.getElementById("writingInputLabel");
  const textInput = document.getElementById("writingInput");
  const wordCountBadge = document.getElementById("wordCountBadge");
  const submitBtn = document.getElementById("writingSubmitBtn");

  const outputBox = document.getElementById("writingOutput");
  const actionBar = document.getElementById("writingActionBar");
  const copyBtn = document.getElementById("copyWritingBtn");
  const downloadBtn = document.getElementById("downloadWritingBtn");
  const mailtoBtn = document.getElementById("mailtoBtn");
  const compareBtn = document.getElementById("toggleCompareBtn");
  const compareBox = document.getElementById("compareBox");
  const compareBefore = document.getElementById("compareBefore");
  const compareAfter = document.getElementById("compareAfter");

  const modeConfig = {
    email: {
      title: "Generate Professional Email",
      hint: "Add your key points and recipient context to draft a ready-to-send email.",
      titleLabel: "Email Subject / Purpose",
      extraLabel: "Recipient Role",
      extraPlaceholder: "e.g., Manager, Client, HR",
      inputLabel: "Key Points / Rough Text",
      showLang: false,
    },
    reply: {
      title: "Smart Email Reply",
      hint: "Paste the email you received and tell AI how you want to respond.",
      titleLabel: "Original Subject",
      extraLabel: "Your Reply Goal",
      extraPlaceholder: "e.g., Accept meeting & ask for agenda",
      inputLabel: "Paste Received Email",
      showLang: false,
    },
    document: {
      title: "Convert Rough Notes to Document",
      hint: "Turn messy bullet notes into a formatted report, memo, or proposal.",
      titleLabel: "Document Title",
      extraLabel: "Document Format",
      extraPlaceholder: "e.g., Weekly Status Report, Memo, SOP",
      inputLabel: "Rough Notes",
      showLang: false,
    },
    grammar: {
      title: "Improve Grammar & Clarity",
      hint: "Fix grammar, flow, and conciseness with a Before vs. After comparison.",
      titleLabel: "Draft Label",
      extraLabel: "Context (Optional)",
      extraPlaceholder: "e.g., Slack update, Client email",
      inputLabel: "Draft Text to Polish",
      showLang: false,
    },
    tone: {
      title: "Adjust Communication Tone",
      hint: "Rewrite any message in Formal, Executive, Friendly, Persuasive, or Diplomatic tone.",
      titleLabel: "Message Topic",
      extraLabel: "Audience (Optional)",
      extraPlaceholder: "e.g., Senior Leadership, Teammate",
      inputLabel: "Original Message",
      showLang: false,
    },
    translate: {
      title: "Translate & Localize",
      hint: "Translate workplace emails or documents while keeping a natural business tone.",
      titleLabel: "Document / Email Topic",
      extraLabel: "",
      extraPlaceholder: "",
      inputLabel: "Text to Translate",
      showLang: true,
    },
  };

  function setMode(mode) {
    document.querySelectorAll("#writingTabs .tab-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.mode === mode);
    });
    const cfg = modeConfig[mode];
    modeInput.value = mode;
    formTitle.textContent = cfg.title;
    formHint.textContent = cfg.hint;
    titleLabel.textContent = cfg.titleLabel;
    inputLabel.textContent = cfg.inputLabel;
    extraGroup.style.display = cfg.showLang ? "none" : "flex";
    langGroup.style.display = cfg.showLang ? "flex" : "none";
    if (!cfg.showLang) {
      extraLabel.textContent = cfg.extraLabel;
      extraInput.placeholder = cfg.extraPlaceholder;
    }
    compareBox.style.display = "none";
  }

  document.querySelectorAll("#writingTabs .tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => setMode(btn.dataset.mode));
  });

  function updateStats() {
    const words = textInput.value.trim().split(/\s+/).filter(Boolean).length;
    const mins = Math.max(1, Math.ceil(words / 200));
    wordCountBadge.textContent = words ? `${words} words • ~${mins}m read` : "0 words • ~0m read";
  }
  textInput.addEventListener("input", updateStats);

  const presets = {
    followup: {
      mode: "email",
      title: "Follow-Up on Website Redesign Proposal",
      tone: "Formal",
      extra: "Client (Product Director)",
      text: "Sent proposal last Tuesday. Checking if they reviewed timeline and milestones. Available for a 15-minute call Thursday afternoon.",
    },
    reply: {
      mode: "reply",
      title: "Q4 Demo Schedule Confirmation",
      tone: "Executive & Concise",
      extra: "Confirm Friday 3 PM works and mention we will share the live Render link beforehand",
      text: "Hi Priyanshu, Can your team present the updated WorkFlow AI prototype this Friday at 3 PM? Please also confirm if the live deployment link will be ready.",
    },
    status: {
      mode: "document",
      title: "Sprint 5 Engineering Status Report",
      tone: "Executive & Concise",
      extra: "Weekly Status Report",
      text: "- Shipped mobile-first bottom nav and Carbon Glass dark theme\n- Added Voice-to-Text dictation and Smart Reply + Translator\n- Deployed live on Render with Gemini 3.5 Flash-Lite\n- Next: Final UAT testing with team",
    },
    polish: {
      mode: "grammar",
      title: "Project Update Note",
      tone: "Diplomatic & Apologetic",
      extra: "Client Email",
      text: "hi sir sorry for delay actually server had issue yesterday so we cant finish report today we will send tomorrow morning sure thanks",
    },
    translate: {
      mode: "translate",
      title: "Team Appreciation Email",
      tone: "Friendly & Collaborative",
      lang: "Hindi",
      text: "Thank you everyone for the great teamwork this week. Our project is now live and ready for the final presentation.",
    },
  };

  document.querySelectorAll(".preset-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      const p = presets[chip.dataset.preset];
      if (!p) return;
      setMode(p.mode);
      titleInput.value = p.title;
      toneSelect.value = p.tone;
      if (p.extra !== undefined) extraInput.value = p.extra;
      if (p.lang) langSelect.value = p.lang;
      textInput.value = p.text;
      updateStats();
    });
  });

  let latestOutput = "";
  let latestTitle = "workflow_output";

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    submitBtn.disabled = true;
    submitBtn.textContent = "Generating...";
    compareBox.style.display = "none";
    outputBox.innerHTML = `<div class="empty-state"><p>Generating with Gemini AI...</p></div>`;

    try {
      const res = await fetch("/api/writing/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          mode: modeInput.value,
          title: titleInput.value,
          tone: toneSelect.value,
          extra_context: extraInput.value,
          target_language: langSelect.value,
          input_text: textInput.value,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        outputBox.innerHTML = `<div class="flash flash-error">${data.error || "Generation failed."}</div>`;
        return;
      }

      latestOutput = data.output;
      latestTitle = (data.title || "workflow_output").toLowerCase().replace(/[^a-z0-9]+/g, "_");
      outputBox.innerHTML = renderSimpleMarkdown(data.output);
      actionBar.style.display = "flex";

      if (data.mode === "email" || data.mode === "reply") {
        mailtoBtn.href = `mailto:?subject=${encodeURIComponent(data.title || "WorkFlow.ai Draft")}&body=${encodeURIComponent(data.output)}`;
        mailtoBtn.style.display = "inline-flex";
      } else {
        mailtoBtn.style.display = "none";
      }

      if (data.mode === "grammar" || data.mode === "tone" || data.mode === "translate") {
        compareBefore.textContent = data.input_text;
        compareAfter.textContent = data.output;
        compareBtn.style.display = "inline-flex";
      } else {
        compareBtn.style.display = "none";
      }
    } catch (err) {
      outputBox.innerHTML = `<div class="flash flash-error">Network error. Make sure Flask is running.</div>`;
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = "Generate Output";
    }
  });

  compareBtn.addEventListener("click", () => {
    compareBox.style.display = compareBox.style.display === "none" ? "grid" : "none";
  });

  copyBtn.addEventListener("click", async () => {
    if (!latestOutput) return;
    await navigator.clipboard.writeText(latestOutput);
    copyBtn.textContent = "Copied";
    setTimeout(() => (copyBtn.textContent = "Copy"), 1500);
  });

  downloadBtn.addEventListener("click", () => {
    if (!latestOutput) return;
    downloadTextFile(`${latestTitle}.txt`, latestOutput);
  });
}

// ---------------------------------------------------------------------------
// Meeting Intelligence Hub
// ---------------------------------------------------------------------------
function initMeetingHub() {
  const form = document.getElementById("meetingForm");
  if (!form) return;

  const titleInput = document.getElementById("meetingTitle");
  const dateInput = document.getElementById("meetingDate");
  const notesInput = document.getElementById("meetingRawNotes");
  const sampleBtn = document.getElementById("loadSampleMeetingBtn");
  const submitBtn = document.getElementById("meetingSubmitBtn");

  const outputBox = document.getElementById("meetingOutput");
  const actionBar = document.getElementById("meetingActionBar");
  const copyBtn = document.getElementById("copyMeetingBtn");
  const downloadBtn = document.getElementById("downloadMeetingBtn");

  const extractedPanel = document.getElementById("extractedActionsPanel");
  const extractedList = document.getElementById("extractedActionsList");
  const importBtn = document.getElementById("importActionsBtn");
  const importMsg = document.getElementById("importStatusMsg");

  let latestSummary = "";
  let latestItems = [];
  let latestMeetingTitle = "Meeting";

  if (sampleBtn) {
    sampleBtn.addEventListener("click", () => {
      titleInput.value = "WorkFlow AI Final Demo Sync";
      dateInput.value = new Date().toISOString().split("T")[0];
      notesInput.value =
        "Attendees: Priyanshu Negi, Shreeshyam Rathore, Govind Chauhan, Anmol Gupta.\n" +
        "- Reviewed the new Carbon Glass mobile-first UI and bottom app navigation.\n" +
        "- Priyanshu will finalize the live Render deployment and verify Gemini 3.5 Flash-Lite responses by 2026-12-01 (High priority).\n" +
        "- Shreeshyam will test all 6 Writing Studio modes on Android mobile browsers by 2026-12-02 (High priority).\n" +
        "- Govind will prepare test cases and verify CSV export from the Dashboard by 2026-12-02 (Medium priority).\n" +
        "- Anmol will polish the project presentation slides and GitHub documentation by 2026-12-03 (Medium priority).";
    });
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    submitBtn.disabled = true;
    submitBtn.textContent = "Analyzing...";
    extractedPanel.style.display = "none";
    importMsg.textContent = "";
    outputBox.innerHTML = `<div class="empty-state"><p>Summarizing discussion and extracting action items...</p></div>`;

    try {
      const res = await fetch("/api/meetings/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: titleInput.value,
          meeting_date: dateInput.value,
          raw_notes: notesInput.value,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        outputBox.innerHTML = `<div class="flash flash-error">${data.error || "Analysis failed."}</div>`;
        return;
      }

      latestSummary = data.summary;
      latestItems = data.action_items || [];
      latestMeetingTitle = data.title || "Meeting";

      outputBox.innerHTML = renderSimpleMarkdown(data.summary);
      actionBar.style.display = "flex";

      extractedList.innerHTML = "";
      latestItems.forEach((item) => {
        const li = document.createElement("li");
        li.className = "task-item";
        const pClass = `badge-priority-${(item.priority || "medium").toLowerCase()}`;
        li.innerHTML = `
          <div class="task-details">
            <span class="task-title"></span>
            <div class="task-meta">
              <span class="badge badge-neutral"></span>
              <span class="badge ${pClass}"></span>
              ${item.due_date ? `<span class="muted tiny mono">${item.due_date}</span>` : ""}
            </div>
          </div>
        `;
        li.querySelector(".task-title").textContent = item.task;
        li.querySelector(".badge-neutral").textContent = item.owner || "Team";
        li.querySelector(`.${pClass}`).textContent = item.priority || "Medium";
        extractedList.appendChild(li);
      });

      extractedPanel.style.display = latestItems.length ? "block" : "none";
      importBtn.disabled = false;
      importBtn.textContent = "+ Save All to Dashboard";
    } catch (err) {
      outputBox.innerHTML = `<div class="flash flash-error">Network error. Make sure Flask is running.</div>`;
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = "Summarize & Extract Action Items";
    }
  });

  importBtn.addEventListener("click", async () => {
    if (!latestItems.length) return;
    importBtn.disabled = true;
    importBtn.textContent = "Saving...";
    try {
      const res = await fetch("/api/meetings/import-actions", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ meeting_title: latestMeetingTitle, items: latestItems }),
      });
      const data = await res.json();
      if (res.ok) {
        importBtn.textContent = "Saved to Dashboard";
        importMsg.textContent = `${data.saved_count} action item(s) imported into your Dashboard.`;
      } else {
        importBtn.disabled = false;
        importBtn.textContent = "+ Save All to Dashboard";
      }
    } catch (err) {
      importBtn.disabled = false;
      importBtn.textContent = "+ Save All to Dashboard";
    }
  });

  copyBtn.addEventListener("click", async () => {
    if (!latestSummary) return;
    await navigator.clipboard.writeText(latestSummary);
    copyBtn.textContent = "Copied";
    setTimeout(() => (copyBtn.textContent = "Copy"), 1500);
  });

  downloadBtn.addEventListener("click", () => {
    if (!latestSummary) return;
    const slug = latestMeetingTitle.toLowerCase().replace(/[^a-z0-9]+/g, "_");
    downloadTextFile(`${slug}_summary.md`, latestSummary);
  });
}