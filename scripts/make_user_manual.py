#!/usr/bin/env python3
"""Build the Ostade user manual as a PowerPoint deck, PDF and standalone HTML page.

The manual is generated from one palette and one set of copy so the deck, the
PDF and the HTML stay in sync. It is a build helper only: it is not imported by
the app and adds no runtime dependency. ``python-pptx`` and ``reportlab`` are
required (pip install python-pptx reportlab).

Usage:
    python scripts/make_user_manual.py
    python scripts/make_user_manual.py --out manual
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import html as htmlmod
import re
from pathlib import Path
from typing import Iterable, Sequence

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
LOGO = ROOT / "scripts" / "ostade-icon-512.png"

NAVY = RGBColor(0x0C, 0x15, 0x24)
NAVY_2 = RGBColor(0x17, 0x23, 0x38)
NAVY_3 = RGBColor(0x22, 0x33, 0x4F)
GOLD = RGBColor(0xDF, 0xB2, 0x38)
GOLD_DEEP = RGBColor(0xC9, 0xA2, 0x27)
SURFACE = RGBColor(0xF8, 0xFA, 0xFC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SLATE = RGBColor(0x47, 0x55, 0x69)
SLATE_LIGHT = RGBColor(0x64, 0x74, 0x8B)
LINE = RGBColor(0xE2, 0xE8, 0xF0)
GREEN = RGBColor(0x0F, 0x76, 0x6E)
AMBER = RGBColor(0xB4, 0x53, 0x09)

HEAD_FONT = "Georgia"
BODY_FONT = "Segoe UI"

SW, SH = 13.333, 7.5

VERSION = "1.1.0"
TODAY = dt.date.today().strftime("%d %B %Y")


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------
def rgb_hex(color: RGBColor) -> str:
    return f"#{color[0]:02x}{color[1]:02x}{color[2]:02x}"


def rect(slide, x, y, w, h, fill, line=None, radius=False, line_w=1.0):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if radius:
        try:
            shape.adjustments[0] = 0.06
        except Exception:
            pass
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(line_w)
    shape.shadow.inherit = False
    return shape


def circle(slide, x, y, d, fill, line=None):
    shape = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(1)
    shape.shadow.inherit = False
    return shape


def tb(
    slide,
    text,
    x,
    y,
    w,
    h,
    size=12,
    color=SLATE,
    bold=False,
    font=BODY_FONT,
    align=PP_ALIGN.LEFT,
    anchor=MSO_ANCHOR.TOP,
    italic=False,
    spacing=1.0,
    space_after=0,
):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = 0
    frame.margin_right = 0
    frame.margin_top = 0
    frame.margin_bottom = 0
    frame.vertical_anchor = anchor
    lines = text.split("\n") if isinstance(text, str) else list(text)
    for i, line in enumerate(lines):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        p.space_after = Pt(space_after)
        run = p.add_run()
        run.text = line
        run.font.name = font
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = color
    return box


def bullets(slide, items: Sequence[str], x, y, w, h, size=12.5, color=SLATE, gap=7, bullet_color=None):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = 0
    frame.margin_right = 0
    frame.margin_top = 0
    frame.margin_bottom = 0
    for i, item in enumerate(items):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.line_spacing = 1.08
        p.space_after = Pt(gap)
        dot = p.add_run()
        dot.text = "\u25aa  "
        dot.font.name = BODY_FONT
        dot.font.size = Pt(size)
        dot.font.bold = True
        dot.font.color.rgb = bullet_color or GOLD_DEEP
        run = p.add_run()
        run.text = item
        run.font.name = BODY_FONT
        run.font.size = Pt(size)
        run.font.color.rgb = color
    return box


def pic(slide, x, y, w, h=None):
    if not LOGO.exists():
        return None
    return slide.shapes.add_picture(str(LOGO), Inches(x), Inches(y), Inches(w), Inches(h) if h else None)


def bg(slide, color=NAVY):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def footer(slide, page, total, dark=False):
    color = RGBColor(0x9F, 0xB4, 0xD6) if dark else RGBColor(0x94, 0xA3, 0xB8)
    tb(slide, "Ostade  \u00b7  User Manual", 0.75, 7.08, 5, 0.3, size=8.5, color=color)
    tb(slide, f"{page:02d} / {total:02d}", 11.9, 7.08, 0.7, 0.3, size=8.5, color=color, align=PP_ALIGN.RIGHT)
    if not dark:
        rect(slide, 0.75, 7.02, 11.83, 0.01, LINE)


# ---------------------------------------------------------------------------
# slide templates
# ---------------------------------------------------------------------------
def cover(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg(slide, NAVY)
    circle(slide, 9.4, -2.2, 6.4, RGBColor(0x12, 0x20, 0x36))
    circle(slide, 11.1, 4.9, 4.2, RGBColor(0x10, 0x1C, 0x30))
    rect(slide, 0, 0, 0.09, 7.5, GOLD)

    plate = rect(slide, 0.95, 0.95, 1.5, 1.5, WHITE, radius=True)
    plate.adjustments[0] = 0.22
    pic(slide, 1.12, 1.12, 1.16, 1.16)

    tb(slide, "M I Z A N", 0.98, 2.95, 7, 0.4, size=13, color=GOLD, bold=True)
    tb(slide, "The legal operating\nsystem for Algeria", 0.92, 3.3, 8.6, 2.0, size=44, color=WHITE, bold=True, font=HEAD_FONT, spacing=0.95)
    tb(
        slide,
        "Practice management, an Algerian-law AI assistant and a complete\nfile toolkit \u2014 in one private workspace.",
        0.98,
        5.32,
        7.6,
        0.85,
        size=14.5,
        color=RGBColor(0xCB, 0xD5, 0xE1),
        spacing=1.15,
    )
    rect(slide, 0.98, 6.28, 1.6, 0.045, GOLD)
    tb(slide, "USER MANUAL", 0.98, 6.46, 3, 0.3, size=11, color=WHITE, bold=True)
    tb(slide, f"Version {VERSION}   \u00b7   {TODAY}", 3.3, 6.46, 4, 0.3, size=11, color=RGBColor(0x9F, 0xB4, 0xD6))
    tb(
        slide,
        "Windows  \u00b7  macOS  \u00b7  Linux  \u00b7  Web / PWA  \u00b7  Android",
        0.98,
        6.82,
        8.5,
        0.3,
        size=10,
        color=RGBColor(0x9F, 0xB4, 0xD6),
    )
    notes(slide, "Cover. This USB contains the clean source, the Windows installers and this manual.")
    return slide


def section(prs, number, title, lead, page, total):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg(slide, NAVY)
    rect(slide, 0, 0, 0.09, 7.5, GOLD)
    tb(slide, f"{number:02d}", 0.95, 1.55, 3.4, 1.4, size=92, color=RGBColor(0x2A, 0x3B, 0x57), bold=True, font=HEAD_FONT)
    tb(slide, title, 1.0, 3.05, 10.6, 1.05, size=36, color=WHITE, bold=True, font=HEAD_FONT, spacing=1.0)
    rect(slide, 1.02, 4.35, 1.4, 0.045, GOLD)
    tb(slide, lead, 1.02, 4.6, 9.6, 1.2, size=14, color=RGBColor(0xB6, 0xC4, 0xD6), spacing=1.15)
    footer(slide, page, total, dark=True)
    return slide


def content(prs, kicker, title, page, total, accent=GOLD):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg(slide, SURFACE)
    rect(slide, 0, 0, SW, 1.28, NAVY)
    rect(slide, 0, 1.28, SW, 0.055, accent)
    tb(slide, kicker.upper(), 0.75, 0.22, 9, 0.3, size=9.5, color=accent, bold=True)
    tb(slide, title, 0.73, 0.47, 11.8, 0.65, size=25, color=WHITE, bold=True, font=HEAD_FONT)
    footer(slide, page, total)
    return slide


def card(slide, x, y, w, h, title, body, number=None, fill=WHITE, title_color=NAVY_2, body_size=11.5):
    rect(slide, x, y, w, h, fill, line=LINE, radius=True)
    if number is not None and h < 2.2:
        # Compact card: the number sits beside the title so the body still has room.
        circle(slide, x + 0.3, y + 0.19, 0.34, NAVY, line=None)
        tb(slide, str(number), x + 0.3, y + 0.245, 0.34, 0.24, size=10, color=GOLD, bold=True, align=PP_ALIGN.CENTER)
        tb(slide, title, x + 0.78, y + 0.2, w - 1.08, 0.35, size=13, color=title_color, bold=True)
        tb(slide, body, x + 0.32, y + 0.7, w - 0.64, h - 1.15, size=body_size, color=SLATE, spacing=1.1)
        return y + 0.7
    top = y + 0.34
    if number is not None:
        circle(slide, x + 0.32, top, 0.46, NAVY, line=None)
        tb(slide, str(number), x + 0.32, top + 0.075, 0.46, 0.3, size=13, color=GOLD, bold=True, align=PP_ALIGN.CENTER)
        top += 0.62
    tb(slide, title, x + 0.32, top, w - 0.64, 0.4, size=13.5, color=title_color, bold=True)
    tb(slide, body, x + 0.32, top + 0.42, w - 0.64, h - (top - y) - 0.6, size=body_size, color=SLATE, spacing=1.12)
    return top


def stat(slide, x, y, w, h, value, label, note="", value_color=NAVY, fill=WHITE):
    rect(slide, x, y, w, h, fill, line=LINE, radius=True)
    tb(slide, value, x + 0.28, y + 0.28, w - 0.56, 0.65, size=30, color=value_color, bold=True, font=HEAD_FONT)
    tb(slide, label, x + 0.3, y + 1.02, w - 0.6, 0.35, size=11.5, color=NAVY_2, bold=True)
    if note:
        tb(slide, note, x + 0.3, y + 1.4, w - 0.6, h - 1.6, size=9.8, color=SLATE_LIGHT, spacing=1.1)


def chip(slide, x, y, text, fill=GOLD, color=NAVY):
    w = max(0.9, 0.095 * len(text) + 0.4)
    rect(slide, x, y, w, 0.3, fill, radius=True)
    tb(slide, text, x, y + 0.045, w, 0.22, size=8.6, color=color, bold=True, align=PP_ALIGN.CENTER)


# ---------------------------------------------------------------------------
# the deck
# ---------------------------------------------------------------------------
def build_deck(out: Path) -> Path:
    prs = Presentation()
    prs.slide_width = Inches(SW)
    prs.slide_height = Inches(SH)
    total = 21

    cover(prs)

    # 2 ---------------------------------------------------------------- what is
    s = content(prs, "01 \u00b7 Overview", "What Ostade is", 2, total)
    tb(
        s,
        "Ostade is a private practice platform for lawyers. It combines the three things a\n"
        "legal office uses every day \u2014 case management, legal research and document work \u2014\n"
        "in one workspace that runs on the web, on the desktop and offline.",
        0.78,
        1.62,
        11.7,
        0.95,
        size=13,
        color=SLATE,
        spacing=1.18,
    )
    items = [
        ("Practice manager", "Matters, clients, hearings, deadlines, documents and team roles \u2014 matter-centric, not folder-centric."),
        ("Ostade assistant", "An Algerian-law AI that cites its sources, reads your documents and works in Arabic, French and English."),
        ("Client experience", "A branded intake page, a private client portal, invoices and e-signature \u2014 without email attachments."),
        ("File toolkit", "Arabic OCR, scanning, image clean-up and PDF, Office, audio and video conversion built into the desktop app."),
    ]
    for i, (title, body) in enumerate(items):
        x = 0.78 + (i % 2) * 6.02
        y = 2.72 + (i // 2) * 1.9
        card(s, x, y, 5.72, 1.8, title, body, number=i + 1, body_size=10.2)
    tb(
        s,
        "One account. One data set. The interface is translated into Arabic, French and English, including right-to-left layout.",
        0.78,
        6.62,
        11.6,
        0.4,
        size=10.5,
        color=SLATE_LIGHT,
        italic=True,
    )
    notes(s, "Ostade is not a generic chatbot bolted onto a document store. The matter is the centre.")

    # 3 ---------------------------------------------------------------- audience
    s = content(prs, "01 \u00b7 Overview", "Who it is for", 3, total)
    card(s, 0.78, 1.7, 3.72, 4.5, "Solo lawyers", "Run the whole office alone: intake, files, deadlines, billing and research. Ostade drafts and explains while you keep control of every decision.", number=1, body_size=11.5)
    card(s, 4.8, 1.7, 3.72, 4.5, "Law firms", "Invite colleagues with roles, share matters, assign documents, and keep a firm-wide view of hearings, work and invoices.", number=2, body_size=11.5)
    card(s, 8.82, 1.7, 3.72, 4.5, "Clients & guests", "Request a consultation, follow their file in a private portal, download documents and pay invoices \u2014 no account juggling.", number=3, body_size=11.5)
    rect(s, 0.78, 6.42, 11.76, 0.02, LINE)
    tb(s, "The legal feed, the colleague directory and verified bar profiles make Ostade a professional network as well as a practice tool.", 0.78, 6.55, 11.6, 0.4, size=10.4, color=SLATE_LIGHT, italic=True)
    notes(s, "Guests can read the feed and contact lawyers; lawyers get the full practice workspace.")

    # 4 ---------------------------------------------------------------- platforms
    s = content(prs, "01 \u00b7 Overview", "One workspace, every device", 4, total)
    platforms = [
        ("Web app", "Open in any modern browser. Nothing to install; data stays on your server.", "Login \u2192 your usual browser"),
        ("Desktop app", "Windows, macOS and Linux. Bundles the backend, the offline model and the file toolkit.", "No internet required"),
        ("Installable PWA", "Add Ostade to the home screen or desktop. The shell is cached for offline opening.", "Install from the browser"),
        ("Android shell", "Capacitor project included in the source for a native Android wrapper.", "Build in Android Studio"),
    ]
    for i, (title, body, tag) in enumerate(platforms):
        x = 0.78 + (i % 2) * 6.05
        y = 1.75 + (i // 2) * 2.35
        card(s, x, y, 5.68, 2.1, title, body, number=i + 1, body_size=10.6)
        chip(s, x + 0.32, y + 1.66, tag)
    tb(s, "Same account, same matters, same assistant \u2014 whichever screen you pick up.", 0.78, 6.55, 11.5, 0.35, size=11, color=NAVY_2, bold=True)
    notes(s, "The desktop build is the only one that can run fully offline with the bundled model.")

    # 5 ---------------------------------------------------------------- section
    section(prs, 2, "Ostade", "An Algerian-law assistant that shows its sources, reads your files and speaks your language.", 5, total)

    # 6 ---------------------------------------------------------------- ostade
    s = content(prs, "02 \u00b7 Ostade", "What Ostade can do", 6, total)
    rows = [
        ("Answer legal questions", "Explains procedures, contracts, deadlines and concepts under Algerian law, then lists the legislation and web sources it used."),
        ("Read your documents", "Attach a PDF, DOCX, TXT or a photo. Ostade extracts the text, summarises it, finds dates and obligations, and answers questions about it."),
        ("Work in three languages", "Arabic, French and English \u2014 including voice input, spoken answers and right-to-left text. Arabic is detected automatically."),
        ("Prepare actions you confirm", "Suggests next steps such as opening a matter, adding a hearing or drafting a note. Nothing is written until you confirm."),
    ]
    for i, (title, body) in enumerate(rows):
        y = 1.72 + i * 1.22
        rect(s, 0.78, y, 11.76, 1.06, WHITE, line=LINE, radius=True)
        rect(s, 0.78, y, 0.06, 1.06, GOLD)
        tb(s, title, 1.08, y + 0.17, 3.2, 0.35, size=12.5, color=NAVY_2, bold=True)
        tb(s, body, 4.35, y + 0.16, 7.95, 0.8, size=10.6, color=SLATE, spacing=1.1)
    tb(s, "Every answer ends with its sources \u2014 Official Journal references, the curated law base, or the web pages used.", 0.78, 6.62, 11.6, 0.35, size=10.2, color=SLATE_LIGHT, italic=True)
    notes(s, "Ostade never invents a citation silently; the answer card lists the sources it used.")

    # 7 ---------------------------------------------------------------- fast mode
    s = content(prs, "02 \u00b7 Ostade", "Fast mode and local AI", 7, total)
    rect(s, 0.78, 1.72, 5.72, 4.09, WHITE, line=GOLD, radius=True, line_w=1.5)
    chip(s, 1.05, 1.95, "DEFAULT", fill=GOLD, color=NAVY)
    tb(s, "Fast", 1.05, 2.32, 3, 0.5, size=30, color=NAVY, bold=True, font=HEAD_FONT)
    tb(s, "Law base + saved web sources. No model in memory.", 1.05, 2.88, 5.1, 0.5, size=11.2, color=SLATE)
    bullets(s, ["First answer in about 1\u20133 seconds", "Repeat questions about 0.02 seconds", "Uses almost no RAM or CPU", "Best for everyday questions"], 1.05, 3.48, 5.0, 1.8, size=10.8, gap=6)
    rect(s, 6.82, 1.72, 5.72, 4.09, NAVY, line=None, radius=True)
    chip(s, 7.09, 1.95, "OPTIONAL", fill=RGBColor(0x33, 0x44, 0x60), color=WHITE)
    tb(s, "AI on", 7.09, 2.32, 3, 0.5, size=30, color=WHITE, bold=True, font=HEAD_FONT)
    tb(s, "The bundled 2.5 GB model runs on your own machine.", 7.09, 2.88, 5.1, 0.5, size=11.2, color=RGBColor(0xCB, 0xD5, 0xE1))
    bullets(s, ["Deeper, longer, more reasoned answers", "First answer 30\u201360 seconds on CPU", "Uses 2\u20133 GB of RAM while loaded", "Unloads after 2 minutes idle, or instantly"], 7.09, 3.48, 5.0, 1.8, size=10.8, gap=6, color=RGBColor(0xD7, 0xDF, 0xEA), bullet_color=GOLD)
    tb(s, "The Fast / AI on switch is in the Ostade header. Fast is the default, so Ostade opens light and never slows the PC until you ask for AI.", 0.78, 6.18, 11.6, 0.6, size=10.6, color=SLATE_LIGHT)
    notes(s, "Performance slide: explain that the model is not loaded at startup any more.")

    # 8 ---------------------------------------------------------------- flow
    s = content(prs, "02 \u00b7 Ostade", "How a conversation works", 8, total)
    steps = [
        ("Ask", "Type, speak or photograph a document. Choose Normal for a focused answer or Complex for a deep dossier."),
        ("Research", "Ostade searches the curated Algerian-law base and, when needed, public web sources, then merges the citations."),
        ("Read", "You get a structured answer with the reasoning, practical steps and a source list. Streamed word by word."),
        ("Act", "Accept a suggested action to create a matter, event or note \u2014 or ask a follow-up. The context is kept."),
    ]
    for i, (title, body) in enumerate(steps):
        x = 0.78 + i * 3.02
        circle(s, x + 0.2, 1.86, 0.62, NAVY if i < 3 else GOLD)
        tb(s, str(i + 1), x + 0.2, 1.99, 0.62, 0.35, size=15, color=WHITE if i < 3 else NAVY, bold=True, align=PP_ALIGN.CENTER)
        tb(s, title, x, 2.72, 2.7, 0.42, size=17, color=NAVY_2, bold=True, font=HEAD_FONT)
        tb(s, body, x, 3.2, 2.66, 1.9, size=10.8, color=SLATE, spacing=1.12)
        if i < 3:
            tb(s, "\u2192", x + 2.72, 2.0, 0.3, 0.4, size=18, color=GOLD, bold=True)
    rect(s, 0.78, 5.55, 11.76, 0.98,RGBColor(0xFD, 0xF9, 0xEC), line=RGBColor(0xF4, 0xDF, 0x92), radius=True)
    tb(s, "Voice mode", 1.04, 5.72, 2, 0.3, size=11, color=GOLD_DEEP, bold=True)
    tb(s, "Hands-free conversation: speak your question, hear the answer, and the microphone reopens automatically for the next question.", 2.55, 5.7, 9.7, 0.65, size=10.6, color=SLATE)
    notes(s, "Normal vs Complex changes depth and token budget; the source merge is identical.")

    # 9 ---------------------------------------------------------------- section
    section(prs, 3, "The practice", "Files, clients, invoices, signatures and the people you work with \u2014 organised around the matter.", 9, total)

    # 10 --------------------------------------------------------------- practice
    s = content(prs, "03 \u00b7 Practice", "Matters and documents", 10, total)
    tb(s, "Every piece of work belongs to a matter: the client, the opposing party, the court, the documents, the hearings, the time and the money.", 0.78, 1.62, 11.6, 0.55, size=12.2, color=SLATE)
    features = [
        ("Matter file", "Status, reference, court, parties and responsible lawyer in one header."),
        ("Document vault", "Upload, version and classify files. Preview PDFs and images inside the app."),
        ("Hearings & deadlines", "Court dates and limitation periods with reminders, plus a calendar view."),
        ("Notes & activity", "A timestamped record of calls, filings and decisions, shared with the team."),
        ("Search", "One query across matters, documents, invoices, people and posts."),
        ("Portal link", "Publish selected documents to the client's private portal."),
    ]
    for i, (title, body) in enumerate(features):
        x = 0.78 + (i % 3) * 3.96
        y = 2.3 + (i // 3) * 1.98
        card(s, x, y, 3.7, 1.76, title, body, number=None, body_size=10.6)
    tb(s, "Ostade is matter-centric: nothing is stored in loose folders that only one person understands.", 0.78, 6.55, 11.5, 0.35, size=10.4, color=SLATE_LIGHT, italic=True)
    notes(s, "Show the matters list, then one matter with its tabs.")

    # 11 --------------------------------------------------------------- clients
    s = content(prs, "03 \u00b7 Practice", "Clients, intake and the portal", 11, total)
    stages = [
        ("Intake", "The client sends a request from your public intake page. It arrives with contacts, subject and description."),
        ("Convert", "Accept the request and Ostade creates the client and the matter in one step \u2014 no re-typing."),
        ("Portal", "The client receives a private link to follow documents, hearings and invoices \u2014 no account required."),
        ("Stay in sync", "Documents you publish appear instantly; questions come back into the matter inbox."),
    ]
    for i, (title, body) in enumerate(stages):
        y = 1.78 + i * 1.12
        rect(s, 0.78, y, 0.06, 1.0, GOLD if i < 3 else GREEN)
        tb(s, f"0{i + 1}", 1.05, y + 0.18, 0.6, 0.35, size=12, color=GOLD_DEEP, bold=True)
        tb(s, title, 1.7, y + 0.13, 2.2, 0.35, size=13, color=NAVY_2, bold=True)
        tb(s, body, 3.95, y + 0.12, 8.35, 0.8, size=10.8, color=SLATE, spacing=1.1)
    rect(s, 0.78, 6.12, 11.76, 0.72, RGBColor(0xEC, 0xFD, 0xF5), line=RGBColor(0xA7, 0xF3, 0xD0), radius=True)
    tb(s, "The portal is the client's window into the file \u2014 not a copy of your workspace. You decide what is visible.", 1.0, 6.32, 11.3, 0.35, size=10.6, color=RGBColor(0x06, 0x5F, 0x46), bold=True)
    notes(s, "The intake page doubles as a consultation request form for guests.")

    # 12 --------------------------------------------------------------- invoices
    s = content(prs, "03 \u00b7 Practice", "Invoices and billing", 12, total)
    card(s, 0.78, 1.72, 3.7, 2.5, "Bill the matter", "Create an invoice from the matter, add line items, taxes and discounts, and keep the numbering sequential.", number=1, body_size=10.8)
    card(s, 4.74, 1.72, 3.7, 2.5, "Send and track", "Send by email or share a link. See drafts, sent, paid and overdue at a glance.", number=2, body_size=10.8)
    card(s, 8.7, 1.72, 3.84, 2.5, "Record payment", "Mark a payment, add a reference and keep a clean history for the client and your accounts.", number=3, body_size=10.8)
    rect(s, 0.78, 4.55, 11.76, 1.55, WHITE, line=LINE, radius=True)
    tb(s, "Plans", 1.06, 4.78, 2, 0.35, size=12.5, color=NAVY_2, bold=True)
    tb(s, "Free trial", 1.06, 5.18, 2.2, 0.35, size=11, color=SLATE)
    tb(s, "Pro \u2014 2,000 DZD / month", 3.5, 5.18, 3.2, 0.35, size=11, color=SLATE)
    tb(s, "Enterprise \u2014 5,000 DZD / month", 7.0, 5.18, 3.6, 0.35, size=11, color=SLATE)
    tb(s, "Ostade and the practice workspace are included in Pro and Enterprise. Manage the plan from Plans & billing.", 0.78, 6.35, 11.5, 0.35, size=10.4, color=SLATE_LIGHT, italic=True)
    notes(s, "Billing is per account; client payments are recorded, not processed by Ostade.")

    # 13 --------------------------------------------------------------- signature
    s = content(prs, "03 \u00b7 Practice", "E-signature", 13, total)
    tb(s, "Send engagement letters, settlements and authorisations for signature without printing, scanning or chasing paper.", 0.78, 1.62, 11.6, 0.55, size=12.2, color=SLATE)
    steps = [("Prepare", "Write or paste the text, or attach a document from the matter."), ("Send", "Add the signer's name, email and an expiry date."), ("Sign", "The signer opens a secure link and signs on any device."), ("File", "The signed copy is stored on the matter with an audit trail.")]
    for i, (title, body) in enumerate(steps):
        x = 0.78 + i * 3.02
        rect(s, x, 2.55, 2.72, 2.3, WHITE, line=LINE, radius=True)
        circle(s, x + 0.26, 2.78, 0.5, GOLD if i == 2 else NAVY)
        tb(s, str(i + 1), x + 0.26, 2.89, 0.5, 0.3, size=13, color=NAVY if i == 2 else WHITE, bold=True, align=PP_ALIGN.CENTER)
        tb(s, title, x + 0.26, 3.48, 2.2, 0.35, size=13.5, color=NAVY_2, bold=True)
        tb(s, body, x + 0.26, 3.88, 2.2, 0.85, size=10.4, color=SLATE, spacing=1.1)
        if i < 3:
            tb(s, "\u2192", x + 2.74, 3.4, 0.3, 0.4, size=16, color=GOLD, bold=True)
    rect(s, 0.78, 5.32, 11.76, 0.92, RGBColor(0xFD, 0xF9, 0xEC), line=RGBColor(0xF4, 0xDF, 0x92), radius=True)
    tb(s, "Signature links expire automatically and every open, view and signature is recorded, so you always know where a document stands.", 1.0, 5.58, 11.3, 0.4, size=10.6, color=SLATE)
    notes(s, "The signed PDF stays attached to the matter; nothing is sent as an email attachment.")

    # 14 --------------------------------------------------------------- firm
    s = content(prs, "03 \u00b7 Practice", "Firm, network and messages", 14, total)
    card(s, 0.78, 1.72, 3.72, 4.5, "Firm & team", "Invite colleagues by email, assign lawyer, associate or secretary roles, and share the practice without sharing passwords.", number=1, body_size=11)
    card(s, 4.8, 1.72, 3.72, 4.5, "Directory & profiles", "Find colleagues by bar, city and practice area. Verified bar profiles make introductions trustworthy.", number=2, body_size=11)
    card(s, 8.82, 1.72, 3.72, 4.5, "Feed & messages", "Post legal updates, follow the profession and message colleagues or clients inside the platform.", number=3, body_size=11)
    tb(s, "Verification", 0.78, 6.42, 2, 0.3, size=10.5, color=GOLD_DEEP, bold=True)
    tb(s, "Lawyer profiles can be verified against bar membership. Verifications are reviewed from the verification area before the badge is shown.", 2.2, 6.42, 10.2, 0.35, size=10.2, color=SLATE_LIGHT)
    notes(s, "Firm invitations create roles, not shared accounts. That keeps the audit trail clean.")

    # 15 --------------------------------------------------------------- schedule
    s = content(prs, "03 \u00b7 Practice", "Schedule and reminders", 15, total)
    tb(s, "Your week, across every matter.", 0.78, 1.62, 8, 0.6, size=26, color=NAVY_2, bold=True, font=HEAD_FONT)
    tb(s, "The schedule pulls hearings, deadlines, meetings and tasks from every matter into one calendar. Reminders arrive as native desktop notifications and stay visible in the app.", 0.78, 2.28, 6.0, 1.2, size=11.6, color=SLATE, spacing=1.15)
    bullets(s, ["Hearing and limitation dates per matter", "Native Windows / macOS notifications", "Click a reminder to open the matter", "Month, week and agenda views"], 0.78, 3.75, 5.7, 1.9, size=11.2, gap=8)
    # mini calendar
    rect(s, 7.15, 1.75, 5.39, 4.35, WHITE, line=LINE, radius=True)
    tb(s, "NOVEMBER", 7.45, 1.98, 3, 0.3, size=10, color=GOLD_DEEP, bold=True)
    days = ["S", "M", "T", "W", "T", "F", "S"]
    for i, d in enumerate(days):
        tb(s, d, 7.55 + i * 0.68, 2.35, 0.5, 0.25, size=8.5, color=SLATE_LIGHT, align=PP_ALIGN.CENTER)
    for week in range(5):
        for d in range(7):
            n = week * 7 + d + 1
            if n < 1 or n > 30:
                continue
            x = 7.52 + d * 0.68
            y = 2.68 + week * 0.64
            if n == 12:
                circle(s, x, y, 0.48, GOLD)
                tb(s, str(n), x, y + 0.08, 0.48, 0.25, size=9, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
            elif n in (5, 19, 26):
                circle(s, x, y, 0.48, RGBColor(0xE7, 0xEC, 0xF6))
                tb(s, str(n), x, y + 0.08, 0.48, 0.25, size=9, color=NAVY_2, align=PP_ALIGN.CENTER)
            else:
                tb(s, str(n), x, y + 0.08, 0.48, 0.25, size=9, color=SLATE, align=PP_ALIGN.CENTER)
    rect(s, 7.45, 5.9, 4.8, 0.01, LINE)
    tb(s, "12 Nov \u00b7 09:30  Hearing \u2014 Tribunal de Sidi M'Hamed", 7.45, 5.98, 4.8, 0.3, size=8.5, color=SLATE)
    notes(s, "Reminders are only useful if they reach the person; the desktop app uses native notifications.")

    # 16 --------------------------------------------------------------- toolkit
    s = content(prs, "04 \u00b7 Toolkit", "The built-in file toolkit", 16, total)
    tb(s, "The conversion engine that started Ostade is still there, now one click from the matter.", 0.78, 1.62, 11.4, 0.5, size=12.2, color=SLATE)
    boxes = [
        ("Arabic OCR", "Recognise scanned Arabic and French documents, including multi-page PDFs."),
        ("Scan & camera", "Photograph a page, crop it, straighten it and clean the background."),
        ("PDF tools", "Merge, split, rotate, compress and protect PDFs; extract images or text."),
        ("Office & images", "Convert DOCX, XLSX, PPTX, HTML, Markdown, CSV and common image formats."),
        ("Audio & video", "Transcode, trim and extract audio; prepare files for filing or review."),
        ("Batch work", "Queue several files and watch progress; results land in the processed folder."),
    ]
    for i, (title, body) in enumerate(boxes):
        x = 0.78 + (i % 2) * 6.02
        y = 2.25 + (i // 2) * 1.46
        rect(s, x, y, 5.72, 1.28, WHITE, line=LINE, radius=True)
        rect(s, x, y, 0.06, 1.28, GOLD if i < 4 else GREEN)
        tb(s, title, x + 0.3, y + 0.18, 2.4, 0.35, size=12.5, color=NAVY_2, bold=True)
        tb(s, body, x + 2.55, y + 0.15, 2.95, 1.0, size=9.8, color=SLATE, spacing=1.08)
    tb(s, "Everything runs locally. Files are not uploaded to a third party for OCR or conversion.", 0.78, 6.7, 11.6, 0.3, size=10, color=SLATE_LIGHT, italic=True)
    notes(s, "The toolkit is desktop-only; the web build focuses on the practice workspace.")

    # 17 --------------------------------------------------------------- privacy
    s = content(prs, "05 \u00b7 Trust", "Privacy, offline use and AI providers", 17, total)
    card(s, 0.78, 1.72, 3.72, 4.45, "Your data stays yours", "The desktop app writes only to your user folder (%APPDATA%\\Ostade). The database, uploads, processed files and web cache live there \u2014 not in the install folder.", number=1, body_size=10.8)
    card(s, 4.8, 1.72, 3.72, 4.45, "Offline-first", "The law base, saved web sources and the optional local model work without internet. The PWA caches only the shell and static files \u2014 never API responses.", number=2, body_size=10.8)
    card(s, 8.82, 1.72, 3.72, 4.45, "Bring your own AI", "Use Ostade Core, connect a hosted provider with your own key, or add a local server such as Ollama, LM Studio, llama.cpp, vLLM, Jan or KoboldCpp. Keys are stored per account and never shared.", number=3, body_size=10.8)
    tb(s, "Private by default", 0.78, 6.4, 2.2, 0.3, size=10.5, color=GOLD_DEEP, bold=True)
    tb(s, "A lawyer's obligations of confidentiality are not optional. Choose local AI when the material cannot leave the office.", 2.55, 6.4, 9.9, 0.35, size=10.2, color=SLATE_LIGHT)
    notes(s, "The service worker intentionally skips desktop-shell API caching; do not cache legal answers in the PWA.")

    # 18 --------------------------------------------------------------- install
    s = content(prs, "06 \u00b7 Getting started", "Install on Windows", 18, total)
    install_steps = [
        ("Run the installer", "Open installers\\windows\\Ostade-Setup-1.1.0.exe from this USB. It installs per user \u2014 no administrator prompt."),
        ("Wait for the model", "The full setup includes the 2.5 GB local AI model, so installation takes a few minutes. The lite installer omits it."),
        ("Open Ostade", "Use the desktop shortcut. The app starts in Fast mode, so it opens light even on a modest laptop."),
    ]
    for i, (title, body) in enumerate(install_steps):
        y = 1.78 + i * 1.35
        circle(s, 0.86, y + 0.16, 0.56, NAVY)
        tb(s, str(i + 1), 0.86, y + 0.28, 0.56, 0.3, size=14, color=GOLD, bold=True, align=PP_ALIGN.CENTER)
        tb(s, title, 1.68, y + 0.1, 3.4, 0.4, size=14.5, color=NAVY_2, bold=True)
        tb(s, body, 1.68, y + 0.5, 10.7, 0.7, size=11, color=SLATE, spacing=1.12)
    rect(s, 0.78, 5.92, 11.76, 0.78, RGBColor(0xFD, 0xF9, 0xEC), line=RGBColor(0xF4, 0xDF, 0x92), radius=True)
    tb(s, "Installed to", 1.02, 6.1, 1.5, 0.3, size=9, color=GOLD_DEEP, bold=True)
    tb(s, "%LOCALAPPDATA%\\Programs\\Ostade\\Ostade.exe      \u00b7      Data: %APPDATA%\\Ostade", 2.3, 6.08, 9.9, 0.3, size=10, color=SLATE)
    tb(s, "Only one shortcut is needed. If an older all-users shortcut points to C:\\Program Files\\Ostade, use the desktop shortcut instead.", 0.78, 6.82, 11.6, 0.25, size=9, color=SLATE_LIGHT)
    notes(s, "USB paths may differ if the drive letter changes. Use the shortcut created by the installer.")

    # 19 --------------------------------------------------------------- platforms table
    s = content(prs, "06 \u00b7 Getting started", "Builds for every platform", 19, total)
    tb(s, "Windows installers are included on this USB. macOS, Linux and Android builds are produced natively from the included source and scripts.", 0.78, 1.6, 11.7, 0.55, size=11.5, color=SLATE)
    cols = [("Platform", 2.3), ("Artifact", 3.4), ("How to get it", 6.0)]
    x0 = 0.78
    rect(s, x0, 2.28, 11.76, 0.44, NAVY)
    cx = x0
    for name, width in cols:
        tb(s, name, cx + 0.16, 2.36, width, 0.3, size=9.5, color=GOLD, bold=True)
        cx += width
    rows = [
        ("Windows x64", "Ostade-Setup-1.1.0.exe", "Included \u2014 full install with the local AI model."),
        ("Windows x64 (lite)", "Ostade-...-NO-AI-MODEL.exe", "Included \u2014 small installer, uses providers or web."),
        ("Windows portable", "Ostade-1.1.0-win-x64.zip", "Build with scripts\\build_desktop.py --with-model."),
        ("macOS x64 / arm64", ".dmg and .zip", "Build on a Mac: ./scripts/build_all.sh --with-model."),
        ("Linux x64 / arm64", ".AppImage and .deb", "Build on Linux: ./scripts/build_all.sh --with-model."),
        ("Android", "APK / AAB", "Capacitor project in frontend/android; build in Android Studio."),
    ]
    for i, (a, b, c) in enumerate(rows):
        y = 2.78 + i * 0.62
        if i % 2 == 0:
            rect(s, x0, y, 11.76, 0.62, WHITE)
        else:
            rect(s, x0, y, 11.76, 0.62, RGBColor(0xF1, 0xF5, 0xF9))
        tb(s, a, x0 + 0.16, y + 0.17, 2.1, 0.3, size=9.8, color=NAVY_2, bold=True)
        tb(s, b, x0 + 2.46, y + 0.17, 3.3, 0.3, size=9.7, color=SLATE)
        tb(s, c, x0 + 5.86, y + 0.17, 5.75, 0.3, size=9.4, color=SLATE_LIGHT)
    tb(s, "Windows on ARM64 is not supported yet: OpenCV and PyMuPDF have no win_arm64 wheels. The x64 build runs under emulation.", 0.78, 6.62, 11.6, 0.4, size=9.6, color=SLATE_LIGHT, italic=True)
    notes(s, "Native builds are a hard requirement because PyInstaller cannot cross-compile the Python backend.")

    # 20 --------------------------------------------------------------- start
    s = content(prs, "07 \u00b7 First run", "Your first ten minutes", 20, total)
    left = [
        ("Open the app", "Launch Ostade from the desktop shortcut. Fast mode is on by default."),
        ("Sign in or register", "Create a lawyer account, or try a demo account from the next slide."),
        ("Create a client and a matter", "Clients \u2192 new client, then Matters \u2192 new matter."),
        ("Ask Ostade", "Open Ostade, ask a question, then try attaching a PDF."),
        ("Add a hearing", "Open the matter \u2192 events \u2192 add hearing; check Schedule."),
    ]
    for i, (title, body) in enumerate(left):
        y = 1.7 + i * 1.02
        circle(s, 0.86, y + 0.12, 0.42, GOLD if i == 0 else NAVY)
        tb(s, str(i + 1), 0.86, y + 0.21, 0.42, 0.25, size=10.5, color=NAVY if i == 0 else WHITE, bold=True, align=PP_ALIGN.CENTER)
        tb(s, title, 1.48, y + 0.06, 4.6, 0.32, size=12.2, color=NAVY_2, bold=True)
        tb(s, body, 1.48, y + 0.4, 4.9, 0.6, size=10, color=SLATE, spacing=1.08)
    rect(s, 6.72, 1.7, 5.82, 4.95, NAVY, radius=True)
    tb(s, "Demo accounts", 7.02, 1.98, 4.8, 0.4, size=16, color=WHITE, bold=True, font=HEAD_FONT)
    tb(s, "Password for all: mizan12345", 7.02, 2.4, 4.8, 0.3, size=9.8, color=GOLD)
    demos = [
        ("amina@mizan.demo", "Lawyer \u00b7 full workspace"),
        ("karim@mizan.demo", "Lawyer \u00b7 matters and billing"),
        ("yasmine@mizan.demo", "Lawyer \u00b7 firm team"),
        ("nadia@mizan.demo", "Guest \u00b7 client experience"),
        ("omar@mizan.demo", "Guest \u00b7 intake and portal"),
    ]
    for i, (mail, role) in enumerate(demos):
        y = 2.85 + i * 0.68
        tb(s, mail, 7.02, y, 3.0, 0.28, size=10.4, color=WHITE, bold=True)
        tb(s, role, 9.95, y, 2.35, 0.28, size=9.2, color=RGBColor(0xB6, 0xC4, 0xD6))
        if i < len(demos) - 1:
            rect(s, 7.02, y + 0.47, 5.2, 0.01, RGBColor(0x2A, 0x3B, 0x57))
    tb(s, "Change demo passwords before using real client data.", 7.02, 6.05, 5.2, 0.35, size=8.8, color=GOLD)
    notes(s, "Demo data is seeded so the workspace is not empty on first run.")

    # 21 --------------------------------------------------------------- USB
    s = content(prs, "08 \u00b7 This USB", "What is on this USB", 21, total)
    items = [
        ("START-HERE.txt", "Quick start for every platform, demo accounts and safety notes."),
        ("manual\\", "This manual as PowerPoint, PDF and a standalone HTML page."),
        ("installers\\windows\\", "Full setup with the AI model, plus the small lite installer."),
        ("installers\\macos\\  \u00b7  linux\\", "Native build instructions and the scripts to run."),
        ("source\\", "Clean source: no node_modules, builds, databases, models, caches or secrets."),
        ("SHA256SUMS.txt", "Checksum for every file, so you can confirm the copy is intact."),
    ]
    for i, (path, body) in enumerate(items):
        y = 1.7 + i * 0.78
        rect(s, 0.78, y, 6.24, 0.68, WHITE, line=LINE, radius=True)
        rect(s, 0.78, y, 0.05, 0.68, GOLD if i in (0, 1, 5) else NAVY)
        tb(s, path, 1.02, y + 0.1, 2.5, 0.28, size=10.2, color=NAVY_2, bold=True)
        tb(s, body, 1.02, y + 0.37, 5.85, 0.26, size=9.2, color=SLATE)
    rect(s, 7.26, 1.7, 5.28, 3.1, NAVY, radius=True)
    tb(s, "Check a file", 7.52, 1.94, 4.6, 0.35, size=15, color=WHITE, bold=True, font=HEAD_FONT)
    tb(s, "Open PowerShell in the USB folder:", 7.52, 2.36, 4.6, 0.3, size=9.6, color=RGBColor(0xB6, 0xC4, 0xD6))
    tb(s, "Get-FileHash .\\manual\\Ostade-User-Manual.pptx", 7.52, 2.72, 4.8, 0.3, size=8.7, color=GOLD)
    tb(s, "Compare the hash with the line in SHA256SUMS.txt.", 7.52, 3.2, 4.7, 0.6, size=9.6, color=RGBColor(0xD7, 0xDF, 0xEA), spacing=1.15)
    tb(s, "Copy the folder to a PC before running the installer; USB drives are slower and can be removed too early.", 7.52, 3.95, 4.7, 0.65, size=9.2, color=RGBColor(0xB6, 0xC4, 0xD6), spacing=1.15)
    rect(s, 7.26, 4.98, 5.28, 1.5, RGBColor(0xFD, 0xF9, 0xEC), line=RGBColor(0xF4, 0xDF, 0x92), radius=True)
    tb(s, "Keep this USB as the master copy", 7.52, 5.2, 4.7, 0.35, size=12.5, color=NAVY_2, bold=True, font=HEAD_FONT)
    tb(s, "It contains everything needed to rebuild Ostade on Windows, macOS, Linux or Android. Practice data is never copied here.", 7.52, 5.58, 4.8, 0.75, size=9.4, color=SLATE, spacing=1.12)
    notes(s, "The source archive is clean by construction; point this out during hand-over.")

    prs.save(str(out))
    return out


# ---------------------------------------------------------------------------
# HTML and PDF manual
# ---------------------------------------------------------------------------
def manual_sections():
    """Chapter data shared by the HTML and PDF manual.

    Each entry is ``(anchor, number, title, lead, [(heading, body), ...])``.
    """
    return [
        (
            "what",
            "01",
            "What Ostade is",
            "A private practice platform for lawyers: the office, the research and the paperwork in one workspace.",
            [
                ("Three layers, one workspace", "Ostade combines a matter-centric practice manager, Ostade (an Algerian-law AI assistant) and a complete document toolkit. The same account and the same data are available on the web, as an installable app, and in the offline desktop application."),
                ("Built around the matter", "A client, a court date, a contract, an invoice and a document are not separate silos. They belong to a matter, and every screen lets you move between them without losing context."),
                ("Designed for Algerian practice", "The law base covers the Civil Code, commercial and company law, family law, procedure, real estate, labour and social security, with references to the Official Journal. The interface is available in Arabic, French and English, including right-to-left layout."),
            ],
        ),
        (
            "audience",
            "02",
            "Who it is for",
            "Solo lawyers, firms, and the clients who need to follow their file.",
            [
                ("Solo lawyers", "Run the whole office: intake, files, hearings, deadlines, billing and research. Ostade drafts and explains while you keep every decision."),
                ("Law firms", "Invite colleagues with roles, share matters, assign documents and keep a firm-wide view of hearings, work and invoices. Invitations create roles, not shared passwords, so the audit trail stays clean."),
                ("Clients and guests", "Send a consultation request, follow the file in a private portal, download documents and view invoices. Guests can read the legal feed and contact lawyers."),
            ],
        ),
        (
            "platforms",
            "03",
            "Every device, one account",
            "Web, desktop, installable PWA and an Android shell.",
            [
                ("Web app", "Open Ostade in any modern browser. Nothing to install. The server holds the database and the files."),
                ("Desktop app", "Windows, macOS and Linux. It bundles the Python backend, the file toolkit and the optional local AI model. This is the only build that works fully offline."),
                ("Installable PWA", "Add Ostade to the home screen or desktop. The application shell and static files are cached; API responses are deliberately not cached."),
                ("Android shell", "A Capacitor project is included in the source for a native Android wrapper. Build it in Android Studio."),
            ],
        ),
        (
            "ostade",
            "04",
            "Ostade, the legal assistant",
            "Ask in Arabic, French or English, attach a document, and get an answer with its sources.",
            [
                ("Research with citations", "Ostade searches the curated Algerian-law base and, when the question goes beyond it, public web sources. It merges the citations and labels each one: Algerian law base, Official Journal, or web source."),
                ("Read your documents", "Attach a PDF, DOCX, TXT or a photograph. Ostade extracts the text, summarises it, finds dates and obligations, and answers questions about the file."),
                ("Voice, hands-free", "Speak the question and hear the answer. In hands-free mode the microphone reopens after each answer so you can continue the conversation."),
                ("Actions you confirm", "Ostade can suggest opening a matter, adding a hearing or writing a note. Nothing is written to the practice until you confirm the action."),
            ],
        ),
        (
            "fast",
            "05",
            "Fast mode and local AI",
            "Why Ostade now opens light, and when to turn the model on.",
            [
                ("Fast mode is the default", "The 2.5 GB local model is not loaded when the app starts. Answers come from the curated law base and saved web results: about 1\u20133 seconds for a first lookup and about 0.02 seconds for a repeated or folded question."),
                ("AI on", "The Fast / AI on switch in the Ostade header loads Ostade Core 4B, the bundled on-device model, on demand for deeper, longer answers. The first answer takes roughly 30\u201360 seconds on a CPU."),
                ("It unloads itself", "The model is released after two minutes of inactivity, or immediately when you switch back to Fast. When it is loaded, llama.cpp is capped at four threads and runs at below-normal priority so Windows stays responsive."),
            ],
        ),
        (
            "practice",
            "06",
            "Matters and documents",
            "Every file, document, hearing, deadline, note and invoice in one place.",
            [
                ("The matter file", "Status, reference, court, parties and responsible lawyer in one header. Documents, events, notes, time and invoices are tabs on the same matter."),
                ("Document vault", "Upload, classify and version files. Preview PDFs and images inside the app. Publish selected documents to the client portal when they are ready to be seen."),
                ("Hearings and deadlines", "Court dates and limitation periods, with reminders and a calendar. Click a reminder to open the matter directly."),
                ("Search", "One query across matters, documents, invoices, people and legal posts."),
            ],
        ),
        (
            "portal",
            "07",
            "Clients, intake and the portal",
            "From a public request to a private client window.",
            [
                ("Intake", "The client sends a request from your public intake page. It arrives with contacts, subject and description, and is reviewed for conflicts before anything is opened."),
                ("Convert", "Accept the request and Ostade creates the client and the matter in one step. No re-typing."),
                ("Portal", "The client receives a private link to follow documents, hearings and invoices. No account is required, and the portal is not a copy of your workspace: you decide what is visible."),
            ],
        ),
        (
            "billing",
            "08",
            "Invoices and billing",
            "Bill the matter, send it, and record the payment.",
            [
                ("Create", "Create an invoice from the matter, add line items, taxes and discounts, and keep the numbering sequential."),
                ("Send and track", "Send by email or share a link. Drafts, sent, paid and overdue are visible at a glance."),
                ("Record", "Record a payment with a reference and keep a clean history for the client and your accounts."),
                ("Plans", "The free trial covers evaluation. Ostade and the practice workspace are included in Pro (2,000 DZD/month) and Enterprise (5,000 DZD/month). Manage the plan in Plans & billing."),
            ],
        ),
        (
            "signature",
            "09",
            "E-signature",
            "Engagement letters, settlements and authorisations without paper.",
            [
                ("Prepare", "Write or paste the text, or attach a document from the matter."),
                ("Send", "Add the signer's name, email and an expiry date. The signer receives a secure link."),
                ("Sign and file", "The signer signs on any device. The signed copy is stored on the matter with an audit trail of opens, views and signatures."),
            ],
        ),
        (
            "network",
            "10",
            "Firm, network and messages",
            "The professional side of the platform.",
            [
                ("Firm and team", "Invite colleagues by email and assign lawyer, associate or secretary roles. Share the practice without sharing passwords."),
                ("Directory and profiles", "Find colleagues by bar, city and practice area. Verified bar profiles make introductions trustworthy."),
                ("Feed and messages", "Post legal updates, follow the profession and message colleagues or clients inside the platform."),
                ("Verification", "Profiles can be verified against bar membership. Verifications are reviewed before the badge appears."),
            ],
        ),
        (
            "schedule",
            "11",
            "Schedule and reminders",
            "Your week, across every matter.",
            [
                ("One calendar", "Hearings, deadlines, meetings and tasks from every matter are collected in one calendar."),
                ("Native reminders", "Desktop notifications arrive even when Ostade is in the background. Clicking one opens the matter."),
                ("Views", "Month, week and agenda views make it easy to prepare the next court day."),
            ],
        ),
        (
            "toolkit",
            "12",
            "The built-in file toolkit",
            "The conversion engine that started Ostade, now one click from the matter.",
            [
                ("Arabic OCR", "Recognise scanned Arabic and French documents, including multi-page PDFs."),
                ("Scan and clean", "Photograph a page, crop, straighten and clean the background."),
                ("Convert", "PDF merge, split, rotate, compress and protect; DOCX, XLSX, PPTX, HTML, Markdown, CSV and image conversion; audio and video transcoding."),
                ("Batch", "Queue several files, watch progress, and collect the results in the processed folder. Everything runs locally."),
            ],
        ),
        (
            "trust",
            "13",
            "Privacy, offline use and providers",
            "Confidentiality is a professional obligation, not a feature.",
            [
                ("Where data lives", "The desktop app writes only to your user folder: %APPDATA%\\Ostade on Windows, ~/Library/Application Support/Ostade on macOS, ~/.config/Ostade on Linux. The database, uploads, processed files and web cache stay there, not in the install folder."),
                ("Offline", "The law base and saved web sources work without a network. The local model makes Ostade fully offline-capable when AI is on. The PWA caches only the shell and static files, never API responses."),
                ("Bring your own AI", "Use Ostade Core, connect a hosted provider with your own key, or add a local server such as Ollama, LM Studio, llama.cpp, vLLM, Jan or KoboldCpp. The app detects the models that server exposes; keys are stored per account and never shared."),
            ],
        ),
        (
            "install",
            "14",
            "Install on Windows",
            "Per user, no administrator prompt, no UAC.",
            [
                ("Run the installer", "Open installers\\windows\\Ostade-Setup-1.1.0.exe from the USB. It installs to %LOCALAPPDATA%\\Programs\\Ostade and creates a desktop shortcut."),
                ("The full setup includes the model", "The local AI model is about 2.5 GB, so installation takes a few minutes. The lite NSIS installer omits the model and uses the law base, web sources or your own provider."),
                ("First start", "Ostade opens in Fast mode. Use the desktop shortcut. If an older all-users shortcut still points to C:\\Program Files\\Ostade, ignore it and use the shortcut created by this installer."),
            ],
        ),
        (
            "builds",
            "15",
            "Builds for every platform",
            "The Windows artifacts are on this USB; macOS, Linux and Android are built natively from the source.",
            [
                ("Windows x64", "Full Inno Setup installer with the model, a lite NSIS installer without it, and a portable ZIP built with scripts\\build_desktop.py --with-model."),
                ("macOS x64 / arm64", "Run ./scripts/build_all.sh --with-model on a Mac to produce .dmg and .zip. Signing and notarisation require an Apple developer certificate."),
                ("Linux x64 / arm64", "Run ./scripts/build_all.sh --with-model on Linux to produce .AppImage and .deb."),
                ("Android", "Open frontend/android in Android Studio and build an APK or AAB from the Capacitor project."),
                ("Why not cross-compile?", "The Python backend is packaged with PyInstaller, which cannot cross-compile. Each OS and CPU needs its own native build. Windows on ARM64 is blocked because OpenCV and PyMuPDF have no win_arm64 wheels; the x64 build runs under emulation."),
            ],
        ),
        (
            "firstrun",
            "16",
            "Your first ten minutes",
            "A short checklist, plus demo accounts.",
            [
                ("Checklist", "1. Open Ostade from the desktop shortcut. 2. Sign in or register a lawyer account. 3. Create a client, then a matter. 4. Open Ostade and ask a question. 5. Attach a PDF. 6. Add a hearing and check the schedule."),
                ("Demo accounts", "amina@mizan.demo, karim@mizan.demo, yasmine@mizan.demo (lawyers); nadia@mizan.demo, omar@mizan.demo (guests). Password for all: mizan12345. Change the passwords before using real client data."),
            ],
        ),
        (
            "trouble",
            "17",
            "Troubleshooting",
            "The quick fixes that solve most first-week problems.",
            [
                ("The answer is short or generic", "Confirm the shortcut you use starts %LOCALAPPDATA%\\Programs\\Ostade\\Ostade.exe, not an old C:\\Program Files\\Ostade copy. In Fast mode, answers come from the law base and web; turn AI on for a deeper answer."),
                ("The PC is slow", "Leave Fast mode on. If you turned AI on, switch it back: the model is released immediately and after two minutes of inactivity anyway."),
                ("No internet results", "The web lookup needs a network. Saved results are reused for 30 days and shown with their date; stale results are better than nothing when offline."),
                ("Ports", "The desktop backend listens on 127.0.0.1:9876 and llama-server on 8790. Another program using those ports will prevent the local services from starting."),
            ],
        ),
        (
            "usb",
            "18",
            "What is on this USB",
            "Everything needed to install, read and rebuild.",
            [
                ("START-HERE.txt", "The quick start for every platform, the demo accounts and the safety notes."),
                ("manual\\", "This manual as PowerPoint, PDF and a standalone HTML page that works without internet."),
                ("installers\\windows\\", "The full Inno Setup installer with the AI model, plus the small lite NSIS installer without it."),
                ("installers\\macos\\ and installers\\linux\\", "README files with the native build steps; the actual installers must be produced on those systems."),
                ("source\\", "The clean source tree: no node_modules, build outputs, databases, models, caches, logs, binaries or secrets."),
                ("SHA256SUMS.txt", "A checksum for every file. Compare with Get-FileHash (PowerShell) or shasum -a 256 (macOS/Linux)."),
                ("Copy before running", "Copy the folder to the PC first; USB drives are slower and can be removed too early. Keep the USB as the master copy."),
            ],
        ),
    ]


def build_html(out: Path) -> Path:
    logo64 = base64.b64encode(LOGO.read_bytes()).decode("ascii") if LOGO.exists() else ""
    sections = manual_sections()

    toc = "\n".join(
        f'<li><a href="#{sid}"><span>{num}</span>{title}</a></li>' for sid, num, title, _, _ in sections
    )
    body_parts = []
    for sid, num, title, lead, blocks in sections:
        cards = "\n".join(
            f'<article class="card"><h3>{bt}</h3><p>{bp}</p></article>' for bt, bp in blocks
        )
        body_parts.append(
            f'<section id="{sid}" class="chapter">'
            f'<div class="chapter-head"><span class="num">{num}</span><div><h2>{title}</h2><p class="lead">{lead}</p></div></div>'
            f'<div class="cards">{cards}</div></section>'
        )
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ostade \u2014 User Manual</title>
<style>
:root {{
  --navy:{rgb_hex(NAVY)}; --navy2:{rgb_hex(NAVY_2)}; --navy3:{rgb_hex(NAVY_3)};
  --gold:{rgb_hex(GOLD)}; --gold2:{rgb_hex(GOLD_DEEP)}; --surface:{rgb_hex(SURFACE)};
  --slate:{rgb_hex(SLATE)}; --muted:{rgb_hex(SLATE_LIGHT)}; --line:{rgb_hex(LINE)};
}}
* {{ box-sizing:border-box; }}
html {{ scroll-behavior:smooth; }}
body {{ margin:0; background:var(--surface); color:var(--slate); font-family:"Segoe UI",system-ui,-apple-system,Arial,sans-serif; line-height:1.6; }}
a {{ color:inherit; }}
.layout {{ display:grid; grid-template-columns:290px minmax(0,1fr); min-height:100vh; }}
aside {{ position:sticky; top:0; align-self:start; height:100vh; overflow:auto; background:var(--navy); color:#cbd5e1; padding:28px 22px 34px; }}
.brand {{ display:flex; align-items:center; gap:12px; margin-bottom:26px; }}
.brand img {{ width:48px; height:48px; background:#fff; border-radius:12px; padding:6px; }}
.brand strong {{ display:block; color:#fff; font-family:Georgia,serif; font-size:20px; letter-spacing:.02em; }}
.brand span {{ font-size:10.5px; text-transform:uppercase; letter-spacing:.14em; color:var(--gold); }}
aside h4 {{ margin:0 0 10px; font-size:10px; letter-spacing:.16em; text-transform:uppercase; color:#8fa3bd; font-weight:600; }}
nav ol {{ list-style:none; margin:0; padding:0; }}
nav li a {{ display:flex; gap:10px; padding:7px 9px; border-radius:8px; text-decoration:none; font-size:12.5px; color:#cbd5e1; }}
nav li a span {{ color:#7f93ad; font-variant-numeric:tabular-nums; }}
nav li a:hover {{ background:rgba(255,255,255,.07); color:#fff; }}
.side-foot {{ margin-top:26px; padding-top:18px; border-top:1px solid rgba(255,255,255,.12); font-size:10.5px; color:#8fa3bd; }}
main {{ padding:0 0 60px; }}
.hero {{ background:var(--navy); color:#fff; padding:64px clamp(24px,5vw,70px) 56px; position:relative; overflow:hidden; }}
.hero:before {{ content:""; position:absolute; right:-140px; top:-160px; width:460px; height:460px; border-radius:50%; background:#132139; }}
.hero:after {{ content:""; position:absolute; left:0; top:0; width:6px; height:100%; background:var(--gold); }}
.hero .eyebrow {{ position:relative; color:var(--gold); letter-spacing:.28em; font-size:11px; font-weight:700; }}
.hero h1 {{ position:relative; margin:14px 0 12px; font-family:Georgia,serif; font-size:clamp(38px,5vw,62px); line-height:1.02; letter-spacing:-.02em; }}
.hero p {{ position:relative; max-width:640px; margin:0; color:#c8d4e2; font-size:16px; }}
.hero .meta {{ position:relative; margin-top:26px; display:flex; flex-wrap:wrap; gap:10px; }}
.pill {{ border:1px solid rgba(255,255,255,.18); color:#dbe4ef; border-radius:999px; padding:5px 12px; font-size:11px; }}
.chapter {{ padding:54px clamp(24px,5vw,70px) 8px; max-width:1120px; }}
.chapter-head {{ display:flex; gap:20px; align-items:flex-start; border-bottom:1px solid var(--line); padding-bottom:20px; margin-bottom:26px; }}
.chapter-head .num {{ font-family:Georgia,serif; font-size:38px; color:#c4cfdd; line-height:1; }}
.chapter-head h2 {{ margin:0 0 6px; font-family:Georgia,serif; font-size:29px; color:var(--navy2); letter-spacing:-.01em; }}
.lead {{ margin:0; color:var(--muted); font-size:13.5px; max-width:720px; }}
.cards {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(290px,1fr)); gap:14px; }}
.card {{ background:#fff; border:1px solid var(--line); border-radius:14px; padding:20px 22px; box-shadow:0 1px 2px rgba(15,23,42,.03); }}
.card h3 {{ margin:0 0 8px; font-size:14.5px; color:var(--navy2); }}
.card p {{ margin:0; font-size:13px; color:var(--slate); }}
.callout {{ margin:26px clamp(24px,5vw,70px) 0; background:#fdf9ec; border:1px solid #f4df92; border-radius:14px; padding:18px 22px; color:#6b5119; font-size:13px; max-width:1060px; }}
.footer {{ margin:60px clamp(24px,5vw,70px) 0; border-top:1px solid var(--line); padding-top:18px; color:var(--muted); font-size:11.5px; }}
@media (max-width:900px) {{
  .layout {{ grid-template-columns:1fr; }}
  aside {{ position:relative; height:auto; }}
  nav ol {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:2px; }}
  .hero {{ padding-top:42px; }}
}}
@media print {{
  aside {{ display:none; }}
  .layout {{ display:block; }}
  body {{ background:#fff; }}
  .chapter {{ page-break-inside:avoid; padding-top:28px; }}
  .hero {{ -webkit-print-color-adjust:exact; print-color-adjust:exact; }}
}}
</style>
</head>
<body>
<div class="layout">
<aside>
  <div class="brand">
    {f'<img src="data:image/png;base64,{logo64}" alt="Ostade">' if logo64 else ''}
    <div><strong>Ostade</strong><span>User Manual</span></div>
  </div>
  <h4>Contents</h4>
  <nav><ol>{toc}</ol></nav>
  <div class="side-foot">Version {VERSION} \u00b7 {TODAY}<br>Windows \u00b7 macOS \u00b7 Linux<br>Web / PWA \u00b7 Android</div>
</aside>
<main>
  <header class="hero">
    <div class="eyebrow">USER MANUAL \u00b7 VERSION {VERSION}</div>
    <h1>The legal operating<br>system for Algeria</h1>
    <p>Practice management, an Algerian-law AI assistant and a complete file toolkit \u2014 in one private workspace for lawyers, firms and their clients.</p>
    <div class="meta"><span class="pill">Arabic \u00b7 French \u00b7 English</span><span class="pill">Offline-capable desktop app</span><span class="pill">Your data stays with you</span></div>
  </header>
  {''.join(body_parts)}
  <div class="callout"><strong>Where to start:</strong> run <code>installers\\windows\\Ostade-Setup-1.1.0.exe</code>, open Ostade from the desktop shortcut, and try a demo account from chapter 16. Fast mode is on by default, so the app stays light.</div>
  <div class="footer">Ostade \u00b7 User Manual \u00b7 Version {VERSION} \u00b7 Generated {TODAY}. Source code, installers and build instructions are included on this USB.</div>
</main>
</div>
</body>
</html>
"""
    out.write_text(html, encoding="utf-8")
    return out


# ---------------------------------------------------------------------------
# PDF manual
# ---------------------------------------------------------------------------
WIN_FONT_DIR = Path(r"C:\Windows\Fonts")


def _register_pdf_fonts():
    """Register Segoe UI and Georgia when available, otherwise built-ins.

    Returns a dict of family/style names used by the PDF styles. The manual is
    generated on Windows for this release; the fallback keeps the script usable
    on a Mac or Linux build machine without the Microsoft fonts.
    """
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    families = {
        "sans": (
            ["segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf", "segoeuiz.ttf"],
            ["Helvetica", "Helvetica-Bold", "Helvetica-Oblique", "Helvetica-BoldOblique"],
        ),
        "serif": (
            ["georgia.ttf", "georgiab.ttf", "georgiai.ttf", "georgiaz.ttf"],
            ["Times-Roman", "Times-Bold", "Times-Italic", "Times-BoldItalic"],
        ),
    }
    registered = {}
    for key, (files, fallbacks) in families.items():
        names = [f"Ostade-{key}-{suffix}" for suffix in ("regular", "bold", "italic", "bolditalic")]
        available = all((WIN_FONT_DIR / name).exists() for name in files)
        if available:
            for path_name, font_name in zip(files, names):
                pdfmetrics.registerFont(TTFont(font_name, str(WIN_FONT_DIR / path_name)))
            pdfmetrics.registerFontFamily(names[0], normal=names[0], bold=names[1], italic=names[2], boldItalic=names[3])
            registered[key] = names[0]
            registered[key + "_bold"] = names[1]
        else:
            family = "Helvetica" if key == "sans" else "Times-Roman"
            registered[key] = family
            registered[key + "_bold"] = "Helvetica-Bold" if key == "sans" else "Times-Bold"
    return registered


def build_pdf(out: Path) -> Path:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import (
        BaseDocTemplate,
        Flowable,
        Frame,
        KeepTogether,
        NextPageTemplate,
        PageBreak,
        PageTemplate,
        Paragraph,
        Spacer,
        Table,
        TableStyle,
    )

    fonts = _register_pdf_fonts()
    sans = fonts["sans"]
    sans_bold = fonts["sans_bold"]
    serif = fonts["serif"]
    serif_bold = fonts["serif_bold"]

    def col(color: RGBColor) -> colors.Color:
        return colors.HexColor(rgb_hex(color))

    navy = col(NAVY)
    navy_2 = col(NAVY_2)
    gold = col(GOLD)
    gold_deep = col(GOLD_DEEP)
    surface = col(SURFACE)
    slate = col(SLATE)
    muted = col(SLATE_LIGHT)
    line = col(LINE)
    white = col(WHITE)

    styles = {
        "body": ParagraphStyle(
            "body", fontName=sans, fontSize=9.6, leading=14.2, textColor=slate, alignment=TA_LEFT
        ),
        "lead": ParagraphStyle(
            "lead", fontName=sans, fontSize=10.2, leading=15, textColor=muted, alignment=TA_LEFT
        ),
        "h1": ParagraphStyle(
            "h1", fontName=serif_bold, fontSize=30, leading=35, textColor=navy_2
        ),
        "toc_num": ParagraphStyle(
            "toc_num", fontName=serif, fontSize=13, leading=17, textColor=gold_deep
        ),
        "toc_title": ParagraphStyle(
            "toc_title", fontName=sans, fontSize=10.2, leading=13.4, textColor=navy_2
        ),
        "banner_num": ParagraphStyle(
            "banner_num", fontName=serif, fontSize=26, leading=30, textColor=gold
        ),
        "banner_title": ParagraphStyle(
            "banner_title", fontName=serif_bold, fontSize=19, leading=23, textColor=white
        ),
        "banner_lead": ParagraphStyle(
            "banner_lead", fontName=sans, fontSize=9.8, leading=14, textColor=colors.HexColor("#B6C4D6")
        ),
        "card_head": ParagraphStyle(
            "card_head", fontName=serif_bold, fontSize=11, leading=14, textColor=navy_2
        ),
        "card_body": ParagraphStyle(
            "card_body", fontName=sans, fontSize=9.1, leading=13.2, textColor=slate
        ),
        "callout_head": ParagraphStyle(
            "callout_head", fontName=serif_bold, fontSize=12, leading=15, textColor=navy_2
        ),
        "callout_body": ParagraphStyle(
            "callout_body", fontName=sans, fontSize=9.3, leading=13.6, textColor=colors.HexColor("#6B5119")
        ),
        "small": ParagraphStyle(
            "small", fontName=sans, fontSize=8, leading=11, textColor=muted, alignment=1
        ),
    }

    page_w, page_h = A4
    margin = 1.9 * cm

    def draw_cover(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(navy)
        canvas.rect(0, 0, page_w, page_h, fill=1, stroke=0)
        canvas.setFillColor(colors.HexColor("#122036"))
        canvas.circle(page_w + 34, page_h - 82, 188, fill=1, stroke=0)
        canvas.setFillColor(colors.HexColor("#101C30"))
        canvas.circle(page_w - 40, 86, 122, fill=1, stroke=0)
        canvas.setFillColor(gold)
        canvas.rect(0, 0, 7, page_h, fill=1, stroke=0)

        # Logo on a white plate.
        if LOGO.exists():
            canvas.setFillColor(white)
            canvas.roundRect(58, page_h - 210, 96, 96, 18, fill=1, stroke=0)
            canvas.drawImage(str(LOGO), 68, page_h - 200, 76, 76, mask="auto")

        canvas.setFillColor(gold)
        canvas.setFont(serif_bold, 12)
        canvas.drawString(60, page_h - 246, "M I Z A N")

        canvas.setFillColor(white)
        canvas.setFont(serif_bold, 35)
        canvas.drawString(56, page_h - 318, "The legal operating")
        canvas.drawString(56, page_h - 362, "system for Algeria")

        canvas.setFillColor(colors.HexColor("#CBD5E1"))
        canvas.setFont(sans, 12.2)
        canvas.drawString(58, page_h - 410, "Practice management, an Algerian-law AI assistant and a complete")
        canvas.drawString(58, page_h - 429, "file toolkit \u2014 in one private workspace.")

        canvas.setFillColor(gold)
        canvas.rect(58, page_h - 474, 76, 3, fill=1, stroke=0)
        canvas.setFillColor(white)
        canvas.setFont(sans_bold, 10.5)
        canvas.drawString(58, page_h - 500, "USER MANUAL")
        canvas.setFillColor(colors.HexColor("#9FB4D6"))
        canvas.setFont(sans, 10.5)
        canvas.drawString(160, page_h - 500, f"Version {VERSION}   \u00b7   {TODAY}")
        canvas.drawString(58, page_h - 522, "Windows  \u00b7  macOS  \u00b7  Linux  \u00b7  Web / PWA  \u00b7  Android")
        canvas.setFont(sans, 9)
        canvas.drawString(58, 64, "Ostade \u00b7 User Manual")
        canvas.drawRightString(page_w - 58, 64, "ostade.app")
        canvas.restoreState()

    def draw_body(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(line)
        canvas.setLineWidth(0.6)
        canvas.line(margin, page_h - 58, page_w - margin, page_h - 58)
        canvas.setFillColor(muted)
        canvas.setFont(sans, 8)
        canvas.drawString(margin, page_h - 48, "Ostade  \u00b7  User Manual")
        canvas.drawRightString(page_w - margin, page_h - 48, f"Version {VERSION}  \u00b7  {TODAY}")
        canvas.line(margin, 48, page_w - margin, 48)
        canvas.drawString(margin, 33, "Ostade \u00b7 User Manual")
        canvas.drawRightString(page_w - margin, 33, str(canvas.getPageNumber()))
        canvas.restoreState()

    class ChapterBanner(Flowable):
        def __init__(self, anchor, number, title, lead):
            super().__init__()
            self.anchor = anchor
            self.number = number
            self.plain_title = title
            self.title_p = Paragraph(htmlmod.escape(title), styles["banner_title"])
            self.lead_p = Paragraph(htmlmod.escape(lead), styles["banner_lead"])

        def wrap(self, availWidth, availHeight):
            self.width = availWidth
            inner = availWidth - 16 - 64
            _, title_h = self.title_p.wrap(inner, availHeight)
            _, lead_h = self.lead_p.wrap(inner, availHeight)
            self._title_h = title_h
            self._lead_h = lead_h
            self.height = 16 + title_h + 7 + lead_h + 16
            return self.width, self.height

        def draw(self):
            canvas = self.canv
            canvas.saveState()
            canvas.setFillColor(navy)
            canvas.rect(0, 0, self.width, self.height, fill=1, stroke=0)
            canvas.setFillColor(gold)
            canvas.rect(0, 0, 4, self.height, fill=1, stroke=0)
            canvas.restoreState()

            canvas.bookmarkPage(self.anchor)
            canvas.addOutlineEntry(self.plain_title, self.anchor, level=0, closed=False)

            title_y = self.height - 16 - self._title_h
            canvas.setFillColor(gold)
            canvas.setFont(serif_bold, 26)
            canvas.drawString(16, title_y + self._title_h - 25, self.number)
            self.title_p.drawOn(canvas, 64, title_y)
            self.lead_p.drawOn(canvas, 64, title_y - 7 - self._lead_h)

    def card(heading, body, width):
        inner = [
            Paragraph(htmlmod.escape(heading), styles["card_head"]),
            Spacer(1, 3),
            Paragraph(htmlmod.escape(body), styles["card_body"]),
        ]
        table = Table([["", inner]], colWidths=[4, width - 4])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, 0), gold),
                    ("BACKGROUND", (1, 0), (1, 0), white),
                    ("BOX", (0, 0), (-1, -1), 0.6, line),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (0, 0), 0),
                    ("RIGHTPADDING", (0, 0), (0, 0), 0),
                    ("TOPPADDING", (0, 0), (0, 0), 0),
                    ("BOTTOMPADDING", (0, 0), (0, 0), 0),
                    ("LEFTPADDING", (1, 0), (1, 0), 12),
                    ("RIGHTPADDING", (1, 0), (1, 0), 12),
                    ("TOPPADDING", (1, 0), (1, 0), 10),
                    ("BOTTOMPADDING", (1, 0), (1, 0), 10),
                ]
            )
        )
        return table

    def cards_grid(blocks):
        gap = 12
        card_w = (doc.width - gap) / 2
        rows = []
        for i in range(0, len(blocks), 2):
            left = card(blocks[i][0], blocks[i][1], card_w)
            right = card(blocks[i + 1][0], blocks[i + 1][1], card_w) if i + 1 < len(blocks) else ""
            rows.append([left, "", right])
        grid = Table(rows, colWidths=[card_w, gap, card_w])
        grid.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 11),
                ]
            )
        )
        return grid

    doc = BaseDocTemplate(
        str(out),
        pagesize=A4,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=2.3 * cm,
        bottomMargin=1.9 * cm,
        title="Ostade \u2014 User Manual",
        author="Ostade",
        subject=f"Ostade {VERSION} user manual",
    )
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="body", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    cover_frame = Frame(2 * cm, 2 * cm, page_w - 4 * cm, page_h - 4 * cm, id="cover", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates(
        [
            PageTemplate(id="cover", frames=[cover_frame], onPage=draw_cover),
            PageTemplate(id="body", frames=[frame], onPage=draw_body),
        ]
    )

    sections = manual_sections()
    story = [NextPageTemplate("body"), Spacer(1, 1), PageBreak()]

    # Contents -----------------------------------------------------------
    story.append(Paragraph("Contents", styles["h1"]))
    story.append(Spacer(1, 5))
    story.append(Paragraph("Eighteen chapters on the workspace, the assistant, the toolkit and the way in.", styles["lead"]))
    story.append(Spacer(1, 6))
    rule = Table([[""]], colWidths=[doc.width], rowHeights=[3])
    rule.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), gold)]))
    story.append(rule)
    story.append(Spacer(1, 14))

    half = (len(sections) + 1) // 2
    toc_rows = []
    for i in range(half):
        left = sections[i]
        right = sections[i + half] if i + half < len(sections) else None
        row = [
            Paragraph(f'<a href="#{left[0]}" color="{rgb_hex(GOLD_DEEP)}">{left[1]}</a>', styles["toc_num"]),
            Paragraph(f'<a href="#{left[0]}" color="{rgb_hex(NAVY_2)}">{htmlmod.escape(left[2])}</a>', styles["toc_title"]),
        ]
        if right:
            row += [
                Paragraph(f'<a href="#{right[0]}" color="{rgb_hex(GOLD_DEEP)}">{right[1]}</a>', styles["toc_num"]),
                Paragraph(f'<a href="#{right[0]}" color="{rgb_hex(NAVY_2)}">{htmlmod.escape(right[2])}</a>', styles["toc_title"]),
            ]
        else:
            row += ["", ""]
        toc_rows.append(row)

    toc = Table(
        toc_rows,
        colWidths=[1.0 * cm, (doc.width - 2.0 * cm - 16) / 2, 1.0 * cm, (doc.width - 2.0 * cm - 16) / 2 + 16],
    )
    toc.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LINEBELOW", (0, 0), (-1, -1), 0.4, line),
            ]
        )
    )
    story.append(toc)

    story.append(Spacer(1, 18))
    note = Table(
        [
            [
                [
                    Paragraph("Where to start", styles["callout_head"]),
                    Spacer(1, 4),
                    Paragraph(
                        "Install Ostade on Windows from installers\\windows\\Ostade-Setup-1.1.0.exe, open it from the "
                        "desktop shortcut and try a demo account (chapter 16). Fast mode is on by default, so the "
                        "app stays light. macOS, Linux and Android are built natively from the source on this USB.",
                        styles["callout_body"],
                    ),
                ]
            ]
        ],
        colWidths=[doc.width],
    )
    note.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FDF9EC")),
                ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#F4DF92")),
                ("LEFTPADDING", (0, 0), (-1, -1), 14),
                ("RIGHTPADDING", (0, 0), (-1, -1), 14),
                ("TOPPADDING", (0, 0), (-1, -1), 12),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
            ]
        )
    )
    story.append(note)
    story.append(PageBreak())

    # Chapters -----------------------------------------------------------
    for index, (anchor, number, title, lead, blocks) in enumerate(sections):
        group = [ChapterBanner(anchor, number, title, lead), Spacer(1, 13), cards_grid(blocks)]
        story.append(KeepTogether(group))
        story.append(Spacer(1, 20))

    story.append(Spacer(1, 4))
    story.append(
        Paragraph(
            f"Ostade \u00b7 User Manual \u00b7 Version {VERSION} \u00b7 Generated {TODAY}. "
            "Source code, installers and build instructions are included on this USB.",
            styles["small"],
        )
    )

    doc.build(story)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the Ostade user manual (PPTX, PDF + HTML).")
    parser.add_argument("--out", default="manual", help="output folder (default: manual)")
    parser.add_argument("--no-pdf", action="store_true", help="skip the PDF (no reportlab installed)")
    args = parser.parse_args()

    out_dir = (ROOT / args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    pptx_path = build_deck(out_dir / "Ostade-User-Manual.pptx")
    html_path = build_html(out_dir / "Ostade-User-Manual.html")

    print(f"PowerPoint: {pptx_path} ({pptx_path.stat().st_size / 1024:.0f} KB)")
    print(f"HTML:       {html_path} ({html_path.stat().st_size / 1024:.0f} KB)")

    if not args.no_pdf:
        try:
            pdf_path = build_pdf(out_dir / "Ostade-User-Manual.pdf")
            print(f"PDF:        {pdf_path} ({pdf_path.stat().st_size / 1024:.0f} KB)")
        except ImportError:
            print("PDF skipped: install reportlab (pip install reportlab) or pass --no-pdf.")


if __name__ == "__main__":
    main()
