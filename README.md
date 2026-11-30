# FollowThrough

**Hack After Hours 2026 · ACM-W · BITS Pilani Dubai**  
**Track:** Future of Work / Productivity  
**Tagline:** Meetings end. Work should not.

> Notes tools (Otter, Fireflies, etc.) stop at the transcript.  
> **FollowThrough** turns decisions into owned tasks, nudges people in Slack/email, and tracks work until it is done — with a human always in the loop.

---

## 1. Problem & track

**Track:** Future of Work / Productivity — internal workflow and collaboration tools.

**Problem**  
Teams talk for an hour, write notes, then next steps disappear. Research keeps repeating this:

- ~54% of meetings have no clear next step (Atlassian)
- Fewer than half of action items get finished (iBabs)
- Bad meetings cost companies on the order of **$130M / year** on average; many fail because next steps are unclear (Jabra)
- Microsoft Work Trend Index / HBR: overload + **no clear owner (DRI)** = stalled work

In Dubai and other multilingual workplaces, the problem is worse: meetings mix **English, Arabic, Hindi**, and code-switching. Most “AI note” tools are English-first. If the bot guesses a wrong owner or date from Arabic or mixed speech, trust collapses.

**Who is hurt:** startup and ops/product teams who close a call and still don’t know who owns what by when.

---

## 2. Solution & architecture

### What it does

1. **Consent** — nothing is ingested without an explicit gate  
2. **Ingest** — paste notes, or **upload** audio/video (we do **not** silently join/record your Zoom/Meet call)  
3. **Extract (AI)** — pull commitments: title, owner, deadline, **source quote**, confidence  
4. **UNCLEAR flags** — vague owner/deadline stay empty; we **never guess**  
5. **Human approve** — organiser fills gaps, then approves  
6. **Distribute** — Slack and/or email (or local outbox if credentials are missing)  
7. **Follow-through** — nudges → escalate if stuck → weekly recap  
8. **Outreach helper** — optional CSV → draft → approve → send → track replies  

**Privacy / compliance angle**  
Companies are wary of bots recording conversations. FollowThrough is **upload-first**: you bring a file or transcript you already control. Design direction: fingerprint uploads with **SHA-256** and a **hash chain** (previous hash + file hash) so you can prove what was processed, then optionally delete the raw file and keep the proof + approved tasks.

### Architecture (simple)

```
Browser UI (static HTML/JS)
        │
        ▼
FastAPI  (app/main.py)  ── SQLite (meetings, tasks, audit)
        │
        ├── extract service   (deterministic + optional OpenAI)
        ├── notify / Slack    (webhook or bot token)
        ├── nudge / escalate / recap
        └── outreach helper
```

| Layer | Choice |
|---|---|
| API | FastAPI |
| DB | SQLite |
| UI | Plain HTML/JS organiser workspace |
| Notify | Slack webhook/bot, SMTP, or `data/outbox/` |
| Optional AI | OpenAI chat extract + Whisper transcription |

**One command**

```bash
./run.sh
```

Open **http://127.0.0.1:8765**

```bash
# tests
source .venv/bin/activate
PYTHONPATH=. pytest -q
```

Pitch deck (PDF/PPTX): see `/pitch` (also on Desktop: `FollowThrough_Pitch.pptx`).

---

## 3. AI / data component (mandatory)

### What it does

The **commitment extractor** is the core AI/data piece — not a cosmetic add-on.

It reads a meeting transcript (any of the languages below) and outputs structured tasks:

- `title`, `owner_name`, `deadline`
- `source_quote` (exact line from the meeting — for trust)
- **Fused `confidence`** via Dempster-Shafer Noisy-OR (lexicon + n-gram phrase bank + quote integrity + clarity)
- `unclear_fields` (`owner`, `deadline`, …) when talk is vague
- **XAI breakdown** (trigger spans, reasoning matrix, suggested action)
- **Verifier verdict** — `commit` | `needs_confirm` | `ignore` before a task is created

**SafeO patterns adapted for Future of Work** (not a WAF copy — same *pipeline ideas*):

| Layer | What it does here |
|---|---|
| N-gram phrase banks | Cosine similarity to commitment / hedge / deadline / named-owner corpora (EN·HI·AR) |
| DS Noisy-OR fusion | Independent evidence → one bounded confidence (not naive averaging) |
| Tiered intelligence | Heuristics first; LLM only in gray zone · `/api/ml/stats` shows `llm_savings_pct` |
| Verifier meta-judge | Rejects ungrounded owners & soft hedges |
| XAI audit | Why this is (or isn’t) a commitment |
| PSI-lite drift | Watches confidence distribution shift |
| Feedback loop | Organiser patches → weight tweaks (`correct` / `false_commitment` / `missed_commitment`) |
| SHA-256 hash-chain | Tamper-evident ingest → extract → approve receipts |

**Rules baked in**

- **Final decision wins** — later corrections override earlier talk  
- **Never invent** an owner or date  
- Arabic/Hindi vague words (e.g. أحد, قريباً, jaldi, ASAP) → **UNCLEAR**, not a fake name  
- **LLM skipped** when tier-1 fusion is already high-confidence (cost + honesty)

### Why we chose this

Judges need a **central** AI/data feature. Extracting *actionable* commitments (with quotes + multi-signal confidence + UNCLEAR + XAI) is the decision layer that turns raw meeting text into work people can act on. Novelty is **ensemble + explainability + cost control**, not “we wrapped a giant model.”

### How we tested it (SafeO-style: fixed set + reported misses)

One reproducible command (deterministic engine, no API key):

```bash
PYTHONPATH=. python scripts/extract_benchmark.py
```

**Fixed test set** (hand-built · same files every run)

| Lang | Transcript | Gold labels |
|---|---|---|
| English | `sample_data/meeting_en.txt` | `expected_tasks_en.json` |
| Hindi + English | `sample_data/meeting_hi_en.txt` | `expected_tasks_hi_en.json` |
| Arabic (MSA) | `sample_data/meeting_ar.txt` | `expected_tasks_ar.json` |

**Measured results (latest run)**

| Metric | FollowThrough (deterministic) | Naive regex baseline |
|---|---|---|
| Gold tasks hit | **10 / 10 (100%)** | n/a (no gold matching) |
| Owner match (when gold names owner) | **7 / 7 (100%)** | n/a |
| UNCLEAR correct | **3 / 3 (100%)** | **0** (cannot mark UNCLEAR) |
| False owner inventions | **0** | guesses freely |
| Raw “will / I'll” lines counted | — | **14** (over-counts; no flip-flop collapse) |

**Known misses / limitations (reported)**

- On this fixed set: no gold misses and **0** invented owners.
- **Not claimed:** dialectal Arabic / Arabizi beyond the MSA sample.
- Soft corrections **without** an explicit “final decision” line may keep an earlier owner.
- Optional OpenAI LLM path is **not** scored here (deterministic only).
- Naive regex over-counts commitment-ish lines and cannot mark UNCLEAR.

> Small hand-built sets = **regression baseline, not a production accuracy claim** (same honesty posture as SafeO’s fixed attack/benign benchmark).

Also covered by: `tests/test_unclear.py`, `tests/test_extract.py`, `tests/test_extract_benchmark.py`, live demo path.

**Languages we claim (tested with fixtures):** English · Hindi+English code-switch · Arabic MSA sample.  
We do **not** claim every dialect. More languages = same pattern: sample → gold JSON → benchmark.

### Multilingual (stressed for Dubai / MENA)

- UI: **Arabic** sample button loads `meeting_ar.txt`  
- Extractor prompt and deterministic rules know Arabic/Hindi vague phrases  
- Source quotes keep the **original language** (Arabic stays Arabic) so organisers can verify  
- Mixed meetings are first-class (Arabic decision + English confirmation in the same file)  

---

## 4. Datasets, models, libraries & APIs (credit / licenses)

### Datasets (ours — synthetic for the hack)

| Asset | Purpose | License |
|---|---|---|
| `sample_data/meeting_en.txt` | English standup (final-decision + UNCLEAR) | Team-authored demo text |
| `sample_data/meeting_hi_en.txt` | Hindi+English code-switch meeting | Team-authored demo text |
| `sample_data/meeting_ar.txt` | Arabic MSA + English confirm meeting | Team-authored demo text |
| `sample_data/expected_tasks_*.json` | Fixed gold labels for extract benchmark | Team-authored |
| `sample_data/vendors.csv` | Outreach demo contacts (Gmail/LI/IG) | Synthetic |

No third-party personal data. Samples are fake names and fake companies.

### Models / APIs (optional)

| Piece | Use | Notes |
|---|---|---|
| OpenAI `gpt-4o-mini` (configurable) | LLM extract when key present | Requires your key; never commit secrets |
| OpenAI Whisper (optional) | Audio → text, then audio discarded | Optional; demo also supports filename fixture |
| Deterministic extractor | Default offline engine | Always available |

### Libraries (main)

| Library | Role | Typical license |
|---|---|---|
| FastAPI / Uvicorn / Pydantic | API | MIT |
| SQLAlchemy | ORM / SQLite | MIT |
| httpx | Slack/HTTP | BSD |
| pytest | Tests | MIT |
| python-pptx / matplotlib | Pitch assets (dev) | MIT / PSF-style |

Full pins: see `requirements.txt`. Open-source reuse patterns credited in `REUSE.md` (fresh FastAPI implementation — not a copy-paste of licensed code).

**Secrets:** never commit `.env`. Use `.env.example` only.

---

## 5. Team members & roles

> Fill in real names before final GitHub submit (`hah26-teamname`).

| Name | Role |
|---|---|
| _TBD_ | Product / pitch |
| _TBD_ | Backend (extract, approve, Slack) |
| _TBD_ | Frontend / demo UX |
| _TBD_ | Multilingual samples, tests, privacy story |

---

## Demo (pitch-ready)

1. `./run.sh` → open http://127.0.0.1:8765  
2. Click **Arabic** (or Hindi+English) → Extract  
3. Show **source quotes** in Arabic/Hindi and any **UNCLEAR** pills  
4. Fill gaps → **Approve clear** → **Send to Slack** (or show outbox)  
5. **Send reminders** / escalate / recap  
6. Optional: **Run 2-min scripted demo**

See also `DEMO.md` and `SLACK_DEMO.md`.

---

## Privacy & trust (short)

- Consent before ingest  
- **No silent call recorder** on our platform — upload / paste only  
- Audio discarded after transcription when Whisper is used  
- Delete meeting data via UI / API  
- Audit log with correlation IDs  
- Roadmap: SHA-256 + hash-chain receipt for uploads  

---

## Judging map (brief alignment) → see `JUDGING.md` for 100/100 evidence

| Criterion | Weight | Where we show it |
|---|---:|---|
| Innovation & problem fit | 25 | Chat assigns named people; vs notes tools; multilingual |
| AI / data | 25 | Extractor + **fixed benchmark** + known limitations |
| Technical execution | 20 | `./run.sh` · pytest · Slack · outreach · chat |
| Impact & feasibility | 15 | Startup pricing · upload-only privacy · MENA languages |
| Pitch & demo | 15 | Live `/demo` → Chat → Outreach · `/pitch` deck |

---

## Repo layout (quick)

```
app/           FastAPI + services (extract, slack, nudge, recap)
static/        Organiser UI
sample_data/   English / HI-EN / Arabic fixtures
tests/         Extract, UNCLEAR, live path
pitch/         Pitch deck builder + diagrams
README.md      This document (also Desktop copy)
```

**Hack After Hours reminder:** one repo named `hah26-teamname`, pitch in `/pitch`, no secrets, commits after Day 1 kickoff, README covers the five sections above.
