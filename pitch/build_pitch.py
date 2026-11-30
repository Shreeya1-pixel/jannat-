#!/usr/bin/env python3
"""Build FollowThrough Hack After Hours pitch deck (black / red)."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import nsmap
from pptx.oxml import parse_xml
from pptx.util import Inches, Pt, Emu

ROOT = Path(__file__).resolve().parent
IMG = ROOT / "img"
OUT = ROOT / "FollowThrough_Pitch.pptx"
DESKTOP = Path.home() / "Desktop" / "FollowThrough_Pitch.pptx"

# Theme
BG = RGBColor(0x0A, 0x0A, 0x0A)
BG_CARD = RGBColor(0x16, 0x16, 0x16)
RED = RGBColor(0xE1, 0x06, 0x00)
RED_SOFT = RGBColor(0xFF, 0x4D, 0x4D)
WHITE = RGBColor(0xF5, 0xF5, 0xF5)
GRAY = RGBColor(0xA8, 0xA8, 0xA8)
MUTED = RGBColor(0x6E, 0x6E, 0x6E)

W, H = Inches(13.333), Inches(7.5)


def _set_run(run, size=18, bold=False, color=WHITE, name="Arial"):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = name


def add_bg(slide, color=BG):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, H)
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    # send to back
    spTree = slide.shapes._spTree
    sp = shape._element
    spTree.remove(sp)
    spTree.insert(2, sp)
    return shape


def accent_bar(slide, top=Inches(0), height=Inches(0.08)):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, top, W, height)
    bar.fill.solid()
    bar.fill.fore_color.rgb = RED
    bar.line.fill.background()
    return bar


def red_line(slide, left, top, width):
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, Pt(3))
    line.fill.solid()
    line.fill.fore_color.rgb = RED
    line.line.fill.background()
    return line


def textbox(slide, left, top, width, height, text, size=18, bold=False, color=WHITE, align=PP_ALIGN.LEFT, name="Arial"):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    _set_run(run, size=size, bold=bold, color=color, name=name)
    return box


def bullets(slide, left, top, width, height, items, size=16, color=WHITE, spacing=8):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.space_after = Pt(spacing)
        run = p.add_run()
        run.text = f"•  {item}"
        _set_run(run, size=size, bold=False, color=color)
    return box


def card(slide, left, top, width, height, fill=BG_CARD, border=RED):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.color.rgb = border
    shape.line.width = Pt(1.5)
    try:
        shape.adjustments[0] = 0.08
    except Exception:
        pass
    return shape


def stat_card(slide, left, top, width, height, number, label):
    card(slide, left, top, width, height, fill=BG_CARD, border=RED)
    textbox(slide, left + Inches(0.15), top + Inches(0.25), width - Inches(0.3), Inches(0.9),
            number, size=36, bold=True, color=RED, align=PP_ALIGN.CENTER)
    textbox(slide, left + Inches(0.15), top + Inches(1.15), width - Inches(0.3), Inches(0.9),
            label, size=13, bold=False, color=GRAY, align=PP_ALIGN.CENTER)


def section_title(slide, title, subtitle=None):
    accent_bar(slide)
    textbox(slide, Inches(0.6), Inches(0.35), Inches(12), Inches(0.6),
            title, size=32, bold=True, color=WHITE)
    red_line(slide, Inches(0.6), Inches(0.95), Inches(1.4))
    if subtitle:
        textbox(slide, Inches(0.6), Inches(1.1), Inches(12), Inches(0.45),
                subtitle, size=16, bold=False, color=GRAY)


def footer(slide, page, total=14):
    textbox(slide, Inches(0.5), Inches(7.05), Inches(6), Inches(0.3),
            "FollowThrough  ·  Hack After Hours  ·  Future of Work", size=10, color=MUTED)
    textbox(slide, Inches(11.5), Inches(7.05), Inches(1.3), Inches(0.3),
            f"{page}/{total}", size=10, color=MUTED, align=PP_ALIGN.RIGHT)


def add_picture_safe(slide, path, left, top, width=None, height=None):
    p = Path(path)
    if not p.exists():
        return None
    kwargs = {}
    if width is not None:
        kwargs["width"] = width
    if height is not None:
        kwargs["height"] = height
    return slide.shapes.add_picture(str(p), left, top, **kwargs)


def build():
    prs = Presentation()
    prs.slide_width = W
    prs.slide_height = H
    blank = prs.slide_layouts[6]
    total = 25
    page = 0

    def next_page():
        nonlocal page
        page += 1
        return page

    # ---------- 1 Title ----------
    s = prs.slides.add_slide(blank)
    add_bg(s)
    add_picture_safe(s, IMG / "ft_hero.jpg", 0, 0, width=W)
    overlay = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, H)
    overlay.fill.solid()
    overlay.fill.fore_color.rgb = RGBColor(0x08, 0x08, 0x08)
    left_panel = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(7.2), H)
    left_panel.fill.solid()
    left_panel.fill.fore_color.rgb = RGBColor(0x0A, 0x0A, 0x0A)
    left_panel.line.fill.background()
    accent_bar(s)
    textbox(s, Inches(0.7), Inches(1.8), Inches(6), Inches(0.4),
            "HACK AFTER HOURS  ·  FUTURE OF WORK", size=12, bold=True, color=RED)
    textbox(s, Inches(0.7), Inches(2.3), Inches(6.2), Inches(1.2),
            "FollowThrough", size=54, bold=True, color=WHITE)
    textbox(s, Inches(0.7), Inches(3.5), Inches(6), Inches(1.0),
            "Meetings end. Work should not.\nAI that turns talk into done.", size=20, color=GRAY)
    textbox(s, Inches(0.7), Inches(5.2), Inches(6), Inches(0.4),
            "Consent → Extract → Approve → Nudge → Done", size=14, bold=True, color=RED_SOFT)
    footer(s, next_page(), total)

    # ---------- 2 Problem + news ----------
    s = prs.slides.add_slide(blank)
    add_bg(s)
    section_title(s, "The problem", "Great meetings. Weak follow-up. Real news.")
    bullets(s, Inches(0.6), Inches(1.7), Inches(6.4), Inches(3.8), [
        "CNBC / Microsoft Work Trend Index: people drown in meetings and chat — then lose the next steps.",
        "BBC & Harvard Business Review keep saying the same thing: no clear owner = nothing happens.",
        "Jabra research: bad meetings cost companies about $130M a year on average — and 66% of people say meetings fail because next steps are unclear.",
        "Atlassian: about 54% of meetings have no clear next step.",
        "iBabs: fewer than half of action items get finished.",
        "Calendly: teams lose ~40% of time to weak scheduling and follow-up.",
    ], size=15, color=WHITE, spacing=10)
    news = [
        ("Microsoft Work Trend Index", "Meetings + messages pile up. Follow-up falls through."),
        ("HBR: Who owns this?", "If no one is named DRI, work stalls."),
        ("Jabra Meeting Score", "$130M waste / year. Unclear next steps."),
    ]
    for i, (t, b) in enumerate(news):
        top = Inches(1.7) + Inches(i * 1.55)
        card(s, Inches(7.3), top, Inches(5.4), Inches(1.4))
        textbox(s, Inches(7.5), top + Inches(0.2), Inches(5.0), Inches(0.4), t, size=14, bold=True, color=RED)
        textbox(s, Inches(7.5), top + Inches(0.65), Inches(5.0), Inches(0.6), b, size=13, color=GRAY)
    footer(s, next_page(), total)

    # ---------- 3 Faces of the problem (news imagery) ----------
    s = prs.slides.add_slide(blank)
    add_bg(s)
    section_title(s, "What it looks like at work", "The same story the research keeps telling.")
    pics = [
        (IMG / "ft_news_meeting.jpg", "Long meeting. Vague next steps."),
        (IMG / "ft_news_overload.jpg", "Chat pile-up. Follow-up lost."),
        (IMG / "ft_news_forgotten.jpg", "Board empty. No owners."),
        (IMG / "ft_news_no_owner.jpg", "HBR truth: no DRI = stall."),
    ]
    for i, (path, caption) in enumerate(pics):
        col, row = i % 2, i // 2
        left = Inches(0.5) + Inches(col * 6.4)
        top = Inches(1.45) + Inches(row * 2.7)
        add_picture_safe(s, path, left, top, width=Inches(6.1))
        shade = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top + Inches(2.05), Inches(6.1), Inches(0.4))
        shade.fill.solid()
        shade.fill.fore_color.rgb = RGBColor(0x0A, 0x0A, 0x0A)
        shade.line.fill.background()
        textbox(s, left + Inches(0.15), top + Inches(2.08), Inches(5.8), Inches(0.35),
                caption, size=13, bold=True, color=RED)
    footer(s, next_page(), total)

    # ---------- 4 Mermaid: broken loop ----------
    s = prs.slides.add_slide(blank)
    add_bg(s)
    section_title(s, "The broken loop", "Mermaid: meeting → forget → rework → more meetings.")
    add_picture_safe(s, IMG / "mermaid_problem.png", Inches(0.6), Inches(1.4), height=Inches(5.3))
    bullets(s, Inches(5.5), Inches(1.8), Inches(7.2), Inches(4.5), [
        "Talk happens. Notes happen. Ownership does not.",
        "Work slips → blame → another meeting.",
        "News + research describe this loop every year.",
        "Tools that only write notes leave you stuck here.",
        "FollowThrough exists to break this cycle.",
    ], size=16, spacing=14)
    footer(s, next_page(), total)

    # ---------- 5 Numbers chart ----------
    s = prs.slides.add_slide(blank)
    add_bg(s)
    section_title(s, "The numbers", "Easy to say. Hard to ignore.")
    add_picture_safe(s, IMG / "chart_stats.png", Inches(0.5), Inches(1.5), width=Inches(8.2))
    callouts = [
        ("92%", "ClickUp: workers want AI to help with follow-up"),
        ("$130M", "Average yearly cost of bad meetings (Jabra)"),
        ("<50%", "Action items that actually get done (iBabs)"),
    ]
    for i, (n, lab) in enumerate(callouts):
        top = Inches(1.7) + Inches(i * 1.6)
        card(s, Inches(9.0), top, Inches(3.8), Inches(1.4))
        textbox(s, Inches(9.15), top + Inches(0.2), Inches(3.5), Inches(0.5), n, size=28, bold=True, color=RED, align=PP_ALIGN.CENTER)
        textbox(s, Inches(9.15), top + Inches(0.75), Inches(3.5), Inches(0.5), lab, size=12, color=GRAY, align=PP_ALIGN.CENTER)
    footer(s, next_page(), total)

    # ---------- 6 Before / after flowchart ----------
    s = prs.slides.add_slide(blank)
    add_bg(s)
    section_title(s, "Before vs after", "Same meeting. Different ending.")
    add_picture_safe(s, IMG / "flow_before_after.png", Inches(0.5), Inches(1.5), width=Inches(12.2))
    footer(s, next_page(), total)

    # ---------- 7 What exists ----------
    s = prs.slides.add_slide(blank)
    add_bg(s)
    section_title(s, "What exists today", "Notes tools stop at the transcript.")
    add_picture_safe(s, IMG / "flow_compare.png", Inches(0.8), Inches(1.4), width=Inches(11.6))
    footer(s, next_page(), total)

    # ---------- 8 Why we win ----------
    s = prs.slides.add_slide(blank)
    add_bg(s)
    section_title(s, "Why FollowThrough wins", "We don’t stop at notes. We chase the work.")
    points = [
        ("Owner, not vibes", "Every item needs a person, a due date, and a clear ask."),
        ("Human in the loop", "AI drafts. You approve. No silent surprises."),
        ("Nudges that escalate", "Soft reminder → louder ping → manager escalate."),
        ("Lives where work is", "Slack + email first — not another lonely dashboard."),
        ("Flags unclear talk", "If the meeting was fuzzy, we mark UNCLEAR — not fake certainty."),
        ("Built for trust", "Consent before capture. You stay in control."),
    ]
    for i, (t, b) in enumerate(points):
        col = i % 3
        row = i // 3
        left = Inches(0.6) + Inches(col * 4.15)
        top = Inches(1.7) + Inches(row * 2.4)
        card(s, left, top, Inches(3.95), Inches(2.15))
        textbox(s, left + Inches(0.25), top + Inches(0.35), Inches(3.45), Inches(0.5), t, size=18, bold=True, color=RED)
        textbox(s, left + Inches(0.25), top + Inches(1.0), Inches(3.45), Inches(0.9), b, size=14, color=WHITE)
    footer(s, next_page(), total)

    # ---------- 9 Solution ----------
    s = prs.slides.add_slide(blank)
    add_bg(s)
    section_title(s, "The solution", "One simple promise: talk becomes done.")
    add_picture_safe(s, IMG / "ft_product.jpg", Inches(0.5), Inches(1.55), width=Inches(6.2))
    bullets(s, Inches(7.0), Inches(1.7), Inches(5.6), Inches(4.5), [
        "Paste notes or drop meeting audio.",
        "AI pulls action items and owners.",
        "You approve what goes out.",
        "Owners get Slack / email asks.",
        "Nudges until done — or escalate.",
        "Weekly recap: what moved, what didn’t.",
        "Outreach helper for cold follow-ups too.",
    ], size=16, spacing=12)
    footer(s, next_page(), total)

    # ---------- 10 How it works + mermaid product ----------
    s = prs.slides.add_slide(blank)
    add_bg(s)
    section_title(s, "How it works", "Flowchart + Mermaid product path.")
    add_picture_safe(s, IMG / "flow_core.png", Inches(0.4), Inches(1.4), width=Inches(12.4))
    add_picture_safe(s, IMG / "mermaid_product.png", Inches(0.5), Inches(4.4), width=Inches(12.2))
    footer(s, next_page(), total)

    # ---------- 11 Mermaid sequence: nudge ----------
    s = prs.slides.add_slide(blank)
    add_bg(s)
    section_title(s, "From talk to done", "Mermaid sequence: AI suggests, humans decide, Slack delivers.")
    add_picture_safe(s, IMG / "mermaid_nudge.png", Inches(0.8), Inches(1.4), height=Inches(5.4))
    bullets(s, Inches(8.0), Inches(1.8), Inches(4.8), Inches(4.5), [
        "Meeting → AI draft",
        "Human approves",
        "Owner gets Slack ask",
        "Nudges until done",
        "Escalate if stuck",
        "Weekly recap closes the loop",
    ], size=16, spacing=12)
    footer(s, next_page(), total)

    # ---------- 12 Escalate flowchart ----------
    s = prs.slides.add_slide(blank)
    add_bg(s)
    section_title(s, "If work stalls", "Clear ladder — soft nudge → escalate.")
    add_picture_safe(s, IMG / "flow_escalate.png", Inches(0.6), Inches(1.5), width=Inches(12))
    footer(s, next_page(), total)

    # ---------- AI + trust ----------
    s = prs.slides.add_slide(blank)
    add_bg(s)
    section_title(s, "AI + trust", "Required for this hack: real AI, real control.")
    add_picture_safe(s, IMG / "flow_trust.png", Inches(0.4), Inches(1.5), width=Inches(12.4))
    textbox(s, Inches(0.6), Inches(5.5), Inches(12), Inches(1.0),
            "AI suggests. Humans approve. We don’t silently record calls — upload only. SHA-256 hash chain proves what was processed.",
            size=15, color=GRAY, align=PP_ALIGN.CENTER)
    footer(s, next_page(), total)

    # ---------- AI benchmark (SafeO-style) ----------
    s = prs.slides.add_slide(blank)
    add_bg(s)
    section_title(s, "AI benchmark (fixed set)", "SafeO stack adapted: fusion · n-grams · XAI · verifier · tiered LLM.")
    metrics = [
        ("10/10", "Gold tasks hit\n(EN · HI-EN · AR)"),
        ("7/7", "Owner match\nwhen gold names one"),
        ("3/3", "UNCLEAR correct\nvague never invented"),
        ("0", "False owner\ninventions"),
    ]
    for i, (n, lab) in enumerate(metrics):
        left = Inches(0.5) + Inches(i * 3.2)
        card(s, left, Inches(1.55), Inches(3.0), Inches(2.35))
        textbox(s, left + Inches(0.15), Inches(1.75), Inches(2.7), Inches(0.7), n, size=32, bold=True, color=RED, align=PP_ALIGN.CENTER)
        textbox(s, left + Inches(0.15), Inches(2.55), Inches(2.7), Inches(1.1), lab, size=13, color=GRAY, align=PP_ALIGN.CENTER)
    bullets(s, Inches(0.6), Inches(4.15), Inches(12), Inches(2.5), [
        "Dempster-Shafer fusion + commitment n-gram banks + verifier + XAI on every task. LLM only in gray zone (/api/ml/stats).",
        "Reproduce: PYTHONPATH=. python scripts/extract_benchmark.py · pytest covers fusion, hash-chain, tiers.",
        "Known limits: dialectal Arabic / Arabizi not claimed; soft corrections without “final decision”; LLM path unscored here.",
        "Honesty: small hand-built set = regression baseline, not a production accuracy claim.",
    ], size=14, spacing=8)
    footer(s, next_page(), total)

    # ---------- 14 Outreach strategy (FOCUS) ----------
    s = prs.slides.add_slide(blank)
    add_bg(s)
    section_title(s, "Outreach strategy", "How we get in front of real teams — and stay there.")
    add_picture_safe(s, IMG / "ft_outreach.jpg", Inches(0.4), Inches(1.5), width=Inches(5.8))
    steps = [
        ("1. Find the pain", "Post short stories in Slack communities, LinkedIn, and founder Discords: “We closed the meeting… then nothing moved.”"),
        ("2. Show, don’t sell", "15-minute live demos. Upload a real messy note. Watch Slack light up with owners."),
        ("3. Land pilots", "Free 2-week pilots for ops / product teams of 5–30 people. One success metric: % of tasks done on time."),
        ("4. Turn users into reach", "Each pilot team gets a shareable recap. Referral = 1 free month. Content from real (anonymized) wins."),
    ]
    for i, (t, b) in enumerate(steps):
        top = Inches(1.5) + Inches(i * 1.25)
        card(s, Inches(6.5), top, Inches(6.3), Inches(1.15), border=RED if i == 0 else RGBColor(0x44, 0x44, 0x44))
        textbox(s, Inches(6.7), top + Inches(0.12), Inches(5.9), Inches(0.35), t, size=14, bold=True, color=RED)
        textbox(s, Inches(6.7), top + Inches(0.45), Inches(5.9), Inches(0.6), b, size=12, color=WHITE)
    footer(s, next_page(), total)

    # ---------- 15 Mermaid outreach loop ----------
    s = prs.slides.add_slide(blank)
    add_bg(s)
    section_title(s, "Outreach loop (Mermaid)", "Pain story → demo → pilot → referral → repeat.")
    add_picture_safe(s, IMG / "mermaid_outreach.png", Inches(0.5), Inches(1.35), height=Inches(5.5))
    bullets(s, Inches(5.2), Inches(1.8), Inches(7.5), Inches(4.5), [
        "Start where ops & PMs already hang out.",
        "Demo with their messy notes — not a fake script.",
        "One metric for pilots: % tasks done on time.",
        "Wins become anonymized stories → more reach.",
        "We dogfood our own outreach helper.",
    ], size=16, spacing=14)
    footer(s, next_page(), total)

    # ---------- 16 Funnel numbers ----------
    s = prs.slides.add_slide(blank)
    add_bg(s)
    section_title(s, "Outreach funnel", "Simple plan. Clear targets.")
    add_picture_safe(s, IMG / "flow_funnel.png", Inches(1.5), Inches(1.35), width=Inches(10))
    footer(s, next_page(), total)

    # ---------- 17 Channels + tactics ----------
    s = prs.slides.add_slide(blank)
    add_bg(s)
    section_title(s, "Where we reach people", "Meet teams in the tools they already open.")
    channels = [
        ("Slack communities", "Product Hunt makers, Indie Hackers Slack, ops manager groups. Weekly “action item autopsy” posts."),
        ("LinkedIn", "Short clips: messy notes → approved tasks → Slack ping. Tag ops & PMs. 3 posts / week."),
        ("Warm intros", "Hack mentors, university alumni, agency partners who run client standups."),
        ("Content loop", "Public “meeting → done” playbook. Free checklist → waitlist → demo booking."),
        ("Pilot playbook", "One champion per team. We join 1 standup. Prove lift in 14 days."),
        ("Outbound helper", "Our own outreach agent drafts polite follow-ups — dogfooding the product."),
    ]
    for i, (t, b) in enumerate(channels):
        col = i % 3
        row = i // 3
        left = Inches(0.5) + Inches(col * 4.2)
        top = Inches(1.65) + Inches(row * 2.45)
        card(s, left, top, Inches(4.0), Inches(2.25))
        textbox(s, left + Inches(0.2), top + Inches(0.3), Inches(3.6), Inches(0.4), t, size=16, bold=True, color=RED)
        textbox(s, left + Inches(0.2), top + Inches(0.85), Inches(3.6), Inches(1.2), b, size=13, color=WHITE)
    footer(s, next_page(), total)

    # ---------- Privacy / compliance ----------
    s = prs.slides.add_slide(blank)
    add_bg(s)
    section_title(s, "Privacy first", "Companies are nervous about recorded conversations. We get that.")
    add_picture_safe(s, IMG / "flow_privacy.png", Inches(0.4), Inches(1.4), width=Inches(12.4))
    footer(s, next_page(), total)

    # ---------- SHA-256 hash chain ----------
    s = prs.slides.add_slide(blank)
    add_bg(s)
    section_title(s, "Compliance by design", "We don’t record your calls. You upload. We hash.")
    add_picture_safe(s, IMG / "mermaid_privacy.png", Inches(0.3), Inches(1.45), width=Inches(12.6))
    bullets(s, Inches(0.7), Inches(4.6), Inches(12), Inches(2.2), [
        "No silent bot sitting in Zoom/Meet/Teams on our side — you keep recording where you already trust it.",
        "Upload audio, video, or paste notes when you want help. Consent stays with your team.",
        "Each file gets a SHA-256 fingerprint. We chain hashes (previous hash + this file) so you can prove what was processed — without endless raw tape sitting in our cloud.",
        "After extract + approve, you can delete the raw file and keep the hash proof + the approved tasks.",
    ], size=14, spacing=8)
    footer(s, next_page(), total)

    # ---------- Revenue model ----------
    s = prs.slides.add_slide(blank)
    add_bg(s)
    section_title(s, "Revenue model", "Start with startups. Grow with teams that feel the pain daily.")
    add_picture_safe(s, IMG / "mermaid_revenue.png", Inches(0.4), Inches(1.4), height=Inches(5.4))
    tiers = [
        ("Starter — free trial", "Startups & tiny teams. Upload notes/audio. See the loop work."),
        ("Team — ~$8–12 / seat / mo", "Slack + email nudges, recaps, basic hash-chain proof."),
        ("Growth — ~$18–25 / seat / mo", "Outreach helper, escalate rules, longer retention controls."),
        ("Company (later)", "SSO, admin audit logs, custom delete policies, invoice billing."),
    ]
    for i, (t, b) in enumerate(tiers):
        top = Inches(1.5) + Inches(i * 1.25)
        card(s, Inches(5.0), top, Inches(7.8), Inches(1.1))
        textbox(s, Inches(5.2), top + Inches(0.15), Inches(7.4), Inches(0.35), t, size=15, bold=True, color=RED)
        textbox(s, Inches(5.2), top + Inches(0.55), Inches(7.4), Inches(0.45), b, size=13, color=WHITE)
    footer(s, next_page(), total)

    # ---------- Who pays ----------
    s = prs.slides.add_slide(blank)
    add_bg(s)
    section_title(s, "Who buys first", "Startups first — then scaling ops / product teams.")
    buyers = [
        ("Early startups", "5–30 people. Chaos after every standup. Need done-work, not more tools."),
        ("Product & ops leads", "Own the “who said they’d do what” problem. Budget for seats."),
        ("Agencies / founders", "Client calls + internal follow-up. Upload recordings they already have."),
        ("Why this order", "Fast sales cycles. Loud pain. Easy pilots. Case studies → bigger teams."),
    ]
    for i, (t, b) in enumerate(buyers):
        col, row = i % 2, i // 2
        left = Inches(0.5) + Inches(col * 6.4)
        top = Inches(1.7) + Inches(row * 2.4)
        card(s, left, top, Inches(6.1), Inches(2.15))
        textbox(s, left + Inches(0.3), top + Inches(0.35), Inches(5.5), Inches(0.45), t, size=18, bold=True, color=RED)
        textbox(s, left + Inches(0.3), top + Inches(0.95), Inches(5.5), Inches(0.9), b, size=14, color=WHITE)
    footer(s, next_page(), total)

    # ---------- What's built ----------
    s = prs.slides.add_slide(blank)
    add_bg(s)
    section_title(s, "What’s live today", "Working demo — not just slides.")
    stats = [
        ("Live", "Local web app + Slack webhook"),
        ("AI", "Extract owners, due dates, flags"),
        ("HITL", "Approve before anything sends"),
        ("Loop", "Nudge → escalate → recap"),
    ]
    for i, (n, lab) in enumerate(stats):
        left = Inches(0.5) + Inches(i * 3.2)
        stat_card(s, left, Inches(1.7), Inches(3.0), Inches(2.2), n, lab)
    bullets(s, Inches(0.7), Inches(4.3), Inches(11.5), Inches(2.2), [
        "Consent-first flow, multilingual-ready extraction, UNCLEAR when talk is fuzzy.",
        "Upload path — we don’t silently record calls on our platform.",
        "Distribution to Slack and email; accept / decline; weekly recap.",
        "Demo: upload sample meeting audio → approve → Slack message lands in channel.",
    ], size=15, spacing=8)
    footer(s, next_page(), total)

    # ---------- Next steps ----------
    s = prs.slides.add_slide(blank)
    add_bg(s)
    section_title(s, "Next steps", "What we do after tonight.")
    roadmap = [
        ("Week 1–2", "Polish demo UX. Ship SHA-256 hash-chain receipt for uploads. Waitlist."),
        ("Month 1", "10 startup pilots via Slack + LinkedIn. Measure % tasks done."),
        ("Month 2–3", "Optional raw-file auto-delete. Stronger Slack bot. Starter billing."),
        ("Month 4–6", "Team + Growth plans. Referral program. Case studies."),
        ("Year 1", "50 paying teams (startup → scale-up). Company tier with SSO + audit logs."),
    ]
    for i, (when, what) in enumerate(roadmap):
        top = Inches(1.55) + Inches(i * 0.95)
        dot = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.7), top + Inches(0.25), Inches(0.28), Inches(0.28))
        dot.fill.solid()
        dot.fill.fore_color.rgb = RED
        dot.line.fill.background()
        if i < len(roadmap) - 1:
            line = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.81), top + Inches(0.55), Pt(3), Inches(0.7))
            line.fill.solid()
            line.fill.fore_color.rgb = RGBColor(0x44, 0x10, 0x10)
            line.line.fill.background()
        card(s, Inches(1.3), top, Inches(11.3), Inches(0.85), border=RGBColor(0x33, 0x33, 0x33))
        textbox(s, Inches(1.5), top + Inches(0.22), Inches(2.2), Inches(0.45), when, size=16, bold=True, color=RED)
        textbox(s, Inches(3.8), top + Inches(0.22), Inches(8.5), Inches(0.5), what, size=15, color=WHITE)
    footer(s, next_page(), total)

    # ---------- Close ----------
    s = prs.slides.add_slide(blank)
    add_bg(s)
    accent_bar(s)
    add_picture_safe(s, IMG / "ft_news_meeting.jpg", Inches(7.5), Inches(1.3), width=Inches(5.4))
    textbox(s, Inches(0.7), Inches(2.0), Inches(6.5), Inches(0.5),
            "THE ASK", size=14, bold=True, color=RED)
    textbox(s, Inches(0.7), Inches(2.5), Inches(6.5), Inches(1.2),
            "Help us make follow-up\nimpossible to forget.", size=32, bold=True, color=WHITE)
    bullets(s, Inches(0.7), Inches(4.0), Inches(6.5), Inches(2.0), [
        "Pilot with your startup / team for 2 weeks.",
        "Intros to ops / product leads.",
        "Feedback on privacy + hash-chain trust.",
    ], size=16, spacing=10)
    textbox(s, Inches(0.7), Inches(6.2), Inches(6.5), Inches(0.4),
            "FollowThrough  ·  talk → own → do", size=16, bold=True, color=RED)
    footer(s, next_page(), total)

    prs.save(OUT)
    prs.save(DESKTOP)
    print(f"Saved: {OUT}")
    print(f"Saved: {DESKTOP}")


if __name__ == "__main__":
    build()
