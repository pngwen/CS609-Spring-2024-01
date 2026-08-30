"""Build Globalscape_Story_Deck.pptx.

A 14-slide, 16:9 story deck for a non-technical audience.
Everything is drawn with python-pptx autoshapes -- no external images.

Run:  python3 build_globalscape_story_deck.py
"""

import json
import os

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

# ---------------------------------------------------------------- palette ---
# Two story colors, used the same way on every slide:
#   OLD  (warm terracotta) = the night watchman / the way things work today
#   NEW  (cool teal)       = the doorbell / Globalscape
COLORS = {
    "OLD":       RGBColor(0xC4, 0x55, 0x2F),
    "OLD_SOFT":  RGBColor(0xE3, 0xA3, 0x86),
    "OLD_PALE":  RGBColor(0xFA, 0xEE, 0xE8),
    "ALERT":     RGBColor(0x9E, 0x2B, 0x25),
    "NEW":       RGBColor(0x0E, 0x9A, 0x91),
    "NEW_SOFT":  RGBColor(0x84, 0xC8, 0xC2),
    "NEW_PALE":  RGBColor(0xE7, 0xF6, 0xF4),
    "INK":       RGBColor(0x33, 0x36, 0x3D),
    "MUTED":     RGBColor(0x7A, 0x7F, 0x87),
    "LINE":      RGBColor(0xD6, 0xD9, 0xDE),
    "PANEL":     RGBColor(0xF4, 0xF5, 0xF7),
    "DARK":      RGBColor(0x1F, 0x23, 0x28),
    "WHITE":     RGBColor(0xFF, 0xFF, 0xFF),
}

HEAD_FONT = "Cambria"   # storybook serif for headlines
BODY_FONT = "Calibri"   # safe, projector-friendly sans for everything else

SW, SH = 13.333, 7.5    # slide size in inches
MARGIN = 0.75           # side margin
TITLE_Y = 0.52
BODY_TOP = 1.85

# Records what text actually landed on each slide, for the self-check.
MANIFEST = []


# ------------------------------------------------------------- primitives ---
def new_slide(prs, bg=None):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    if bg is not None:
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = bg
    MANIFEST.append({"title": "", "bullets": [], "text": [], "notes": ""})
    return slide


def shape(slide, kind, x, y, w, h, fill=None, line=None, lw=1.5, rot=0, adj=None):
    s = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    s.shadow.inherit = False
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(lw)
    if rot:
        s.rotation = rot
    if adj is not None:
        try:
            s.adjustments[0] = adj
        except Exception:
            pass
    return s


def rect(slide, x, y, w, h, **kw):
    return shape(slide, MSO_SHAPE.RECTANGLE, x, y, w, h, **kw)


def card(slide, x, y, w, h, fill, line=None, adj=0.12, **kw):
    return shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h,
                 fill=fill, line=line, adj=adj, **kw)


def oval(slide, x, y, w, h, **kw):
    return shape(slide, MSO_SHAPE.OVAL, x, y, w, h, **kw)


def _bullet_char(paragraph, color):
    """Give a paragraph a real bullet (not a typed dot character)."""
    pPr = paragraph._p.get_or_add_pPr()
    pPr.set("marL", str(Inches(0.34)))
    pPr.set("indent", str(Inches(-0.34)))
    buClr = etree.SubElement(pPr, qn("a:buClr"))
    clr = etree.SubElement(buClr, qn("a:srgbClr"))
    clr.set("val", str(color))
    buFont = etree.SubElement(pPr, qn("a:buFont"))
    buFont.set("typeface", "Arial")
    buChar = etree.SubElement(pPr, qn("a:buChar"))
    buChar.set("char", "•")


def tb(slide, x, y, w, h, text, size=20, color=None, bold=False, italic=False,
       font=BODY_FONT, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
       spacing=1.05, space_after=0, bullet=None, record="text"):
    """Place a text box. `text` is a string or a list of paragraphs."""
    color = COLORS["INK"] if color is None else color
    lines = [text] if isinstance(text, str) else list(text)
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        if space_after:
            p.space_after = Pt(space_after)
        if bullet is not None:
            _bullet_char(p, bullet)
        run = p.add_run()
        run.text = line
        f = run.font
        f.name = font
        f.size = Pt(size)
        f.bold = bold
        f.italic = italic
        f.color.rgb = color
    if record:
        MANIFEST[-1][record].extend(lines)
    return box


def add_title(slide, text, color=None, size=36, y=TITLE_Y, x=MARGIN,
              w=SW - 2 * MARGIN, align=PP_ALIGN.LEFT):
    color = COLORS["INK"] if color is None else color
    box = tb(slide, x, y, w, 1.0, text, size=size, color=color, bold=True,
             font=HEAD_FONT, align=align, anchor=MSO_ANCHOR.TOP, record=None)
    MANIFEST[-1]["title"] = text
    return box


def add_body(slide, lines, x=MARGIN, y=BODY_TOP, w=SW - 2 * MARGIN, h=3.5,
             size=22, color=None, bullet=None, spacing=1.1, space_after=16):
    """The one bulleted-body helper. Every concept slide uses it."""
    color = COLORS["INK"] if color is None else color
    box = tb(slide, x, y, w, h, lines, size=size, color=color,
             spacing=spacing, space_after=space_after,
             bullet=COLORS["MUTED"] if bullet is None else bullet,
             record=None)
    MANIFEST[-1]["bullets"].extend(lines if isinstance(lines, list) else [lines])
    return box


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text
    MANIFEST[-1]["notes"] = text


# ------------------------------------------------------------------ icons ---
def mailbox(slide, x, y, s=1.0, has_mail=False, color=None, dim=False):
    """Simple geometric mailbox: rounded-top body, post, and flag."""
    c = COLORS["OLD"] if color is None else color
    if dim:
        c = COLORS["LINE"]
    w, h = 0.62 * s, 0.42 * s
    shape(slide, MSO_SHAPE.ROUND_2_SAME_RECTANGLE, x, y, w, h,
          fill=c if has_mail else COLORS["WHITE"], line=c, lw=2.0, adj=0.45)
    rect(slide, x + w / 2 - 0.035 * s, y + h, 0.07 * s, 0.30 * s,
         fill=c if has_mail else COLORS["LINE"])
    if has_mail:
        rect(slide, x + w - 0.02 * s, y - 0.22 * s, 0.06 * s, 0.30 * s, fill=c)
        rect(slide, x + w + 0.02 * s, y - 0.22 * s, 0.20 * s, 0.13 * s, fill=c)
    return w, h + 0.30 * s


def doorbell(slide, x, y, w, color=None, waves=True, lw=3.0):
    """Doorbell: plate, button, and sound waves."""
    c = COLORS["NEW"] if color is None else color
    h = w * 1.5
    shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h,
          fill=None, line=c, lw=lw, adj=0.26)
    ring = w * 0.60
    oval(slide, x + (w - ring) / 2, y + h * 0.24, ring, ring,
         fill=None, line=c, lw=lw * 0.8)
    dot = w * 0.32
    oval(slide, x + (w - dot) / 2, y + h * 0.24 + (ring - dot) / 2, dot, dot, fill=c)
    if waves:
        for i in range(3):
            cw = w * (0.16 + 0.07 * i)
            ch = h * (0.30 + 0.14 * i)
            shape(slide, MSO_SHAPE.CHEVRON,
                  x + w + 0.10 + i * (w * 0.20), y + h * 0.42 - ch / 2, cw, ch,
                  fill=None, line=c, lw=lw * 0.7, adj=0.5)
    return h


def truck(slide, x, y, s=1.0, color=None):
    c = COLORS["OLD"] if color is None else color
    rect(slide, x, y, 0.85 * s, 0.42 * s, fill=c)
    shape(slide, MSO_SHAPE.ROUND_2_SAME_RECTANGLE, x + 0.85 * s, y + 0.10 * s,
          0.40 * s, 0.32 * s, fill=c, adj=0.35)
    for cx in (x + 0.18 * s, x + 0.95 * s):
        oval(slide, cx, y + 0.36 * s, 0.24 * s, 0.24 * s,
             fill=COLORS["WHITE"], line=c, lw=2.0)


def person(slide, x, y, s=1.0, color=None):
    c = COLORS["INK"] if color is None else color
    oval(slide, x + 0.10 * s, y, 0.42 * s, 0.42 * s, fill=c)
    shape(slide, MSO_SHAPE.ROUND_2_SAME_RECTANGLE, x, y + 0.50 * s,
          0.62 * s, 0.80 * s, fill=c, adj=0.45)
    rect(slide, x + 0.13 * s, y + 1.30 * s, 0.13 * s, 0.55 * s, fill=c)
    rect(slide, x + 0.37 * s, y + 1.30 * s, 0.13 * s, 0.55 * s, fill=c)


def key_icon(slide, x, y, s=1.0, color=None):
    c = COLORS["OLD"] if color is None else color
    oval(slide, x, y, 0.62 * s, 0.62 * s, fill=None, line=c, lw=5.0)
    rect(slide, x + 0.58 * s, y + 0.24 * s, 1.35 * s, 0.15 * s, fill=c)
    rect(slide, x + 1.55 * s, y + 0.39 * s, 0.12 * s, 0.26 * s, fill=c)
    rect(slide, x + 1.80 * s, y + 0.39 * s, 0.12 * s, 0.26 * s, fill=c)


def fingerprint(slide, x, y, s=1.0, color=None):
    c = COLORS["NEW"] if color is None else color
    shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, 1.55 * s, 1.75 * s,
          fill=None, line=c, lw=3.0, adj=0.18)
    for i, d in enumerate((1.05, 0.75, 0.45)):
        oval(slide, x + (1.55 * s - d * s) / 2, y + (1.75 * s - d * 1.15 * s) / 2,
             d * s, d * 1.15 * s, fill=None, line=c, lw=3.0 - 0.5 * i)


def check_dot(slide, x, y, d, color=None):
    """Filled circle with a check mark built from two rotated bars."""
    c = COLORS["NEW"] if color is None else color
    oval(slide, x, y, d, d, fill=c)
    cx, cy = x + d / 2, y + d / 2
    th = 0.10 * d
    for cxo, cyo, ln, rot in ((-0.13, 0.09, 0.34, 45), (0.10, -0.02, 0.60, -45)):
        rect(slide, cx + cxo * d - ln * d / 2, cy + cyo * d - th / 2,
             ln * d, th, fill=COLORS["WHITE"], rot=rot)


def building(slide, x, y, w, h, color=None):
    c = COLORS["NEW"] if color is None else color
    rect(slide, x, y, w, h, fill=COLORS["WHITE"], line=c, lw=3.0)
    rect(slide, x - 0.12, y - 0.16, w + 0.24, 0.18, fill=c)
    ww, wh = w * 0.18, h * 0.13
    for r_i in range(2):
        for c_i in range(3):
            rect(slide, x + w * 0.12 + c_i * (ww + w * 0.11),
                 y + h * 0.16 + r_i * (wh + h * 0.13), ww, wh, fill=COLORS["NEW_SOFT"])
    rect(slide, x + w / 2 - w * 0.13, y + h * 0.66, w * 0.26, h * 0.34, fill=c)


# ----------------------------------------------------------------- slides ---
def slide_01_title(prs):
    s = new_slide(prs)
    tb(s, MARGIN + 0.15, 1.95, 7.1, 0.5, "A STORY ABOUT HOW OUR FILES ARRIVE",
       size=15, color=COLORS["NEW"], bold=True, spacing=1.0)
    tb(s, MARGIN + 0.15, 2.50, 7.4, 2.0, "From the Night Watchman\nto the Doorbell",
       size=44, color=COLORS["INK"], bold=True, font=HEAD_FONT, spacing=1.08)
    tb(s, MARGIN + 0.15, 4.42, 7.1, 0.6,
       "How Globalscape changes the way our files arrive",
       size=22, color=COLORS["MUTED"], italic=True)
    tb(s, MARGIN + 0.15, 5.62, 7.1, 0.9,
       ["Sainatha Reddy Siripireddy",
        "EDI Integration  ·  Fitness & Health Management"],
       size=17, color=COLORS["MUTED"], spacing=1.3)
    doorbell(s, 9.85, 2.35, 1.55, lw=3.5)
    notes(s, "Thanks for the few minutes. I want to explain a change we're making to "
             "the way files from our health plan partners reach us, and I promise there "
             "is no technology on any of these slides. The whole thing is one story: we "
             "used to have a night watchman, and now we have a doorbell. If you take one "
             "picture away today, take that one. Detail if anybody asks afterward: this "
             "is the move of inbound partner file transfers off the legacy Sweeper "
             "process on SD-P-SWEEP and onto Globalscape EFT.")


def slide_02_why_care(prs):
    s = new_slide(prs)
    add_title(s, "Why should you care?")
    add_body(s, [
        "Health plans send us files about their members every day.",
        "Those files are how we know who is covered.",
        "A file that is late or missed turns into a person turned away.",
        "So how the files reach us really does matter.",
    ], w=6.6, size=22, bullet=COLORS["OLD"])

    # A person standing at a gym door.
    gx, gy = 8.30, 1.95
    rect(s, gx, gy, 2.35, 4.30, fill=COLORS["PANEL"], line=COLORS["LINE"], lw=2.0)
    rect(s, gx + 1.16, gy, 0.05, 4.30, fill=COLORS["LINE"])
    oval(s, gx + 0.86, gy + 2.05, 0.16, 0.16, fill=COLORS["MUTED"])
    oval(s, gx + 1.34, gy + 2.05, 0.16, 0.16, fill=COLORS["MUTED"])
    tb(s, gx, gy - 0.52, 2.35, 0.4, "FITNESS CENTER", size=14, bold=True,
       color=COLORS["MUTED"], align=PP_ALIGN.CENTER)
    person(s, 11.40, gy + 2.25, 1.0, color=COLORS["INK"])
    card(s, 10.95, gy + 0.35, 1.88, 1.35, COLORS["OLD_PALE"], adj=0.25)
    tb(s, 11.05, gy + 0.50, 1.68, 1.05, "“You’re not\ncovered.”",
       size=17, color=COLORS["ALERT"], bold=True, align=PP_ALIGN.CENTER,
       anchor=MSO_ANCHOR.MIDDLE, spacing=1.15)
    notes(s, "Before any of the how, here is the why. Every day health plans send us "
             "files that say who their members are and what they are covered for, and "
             "those files feed the systems the fitness centers check against. When a "
             "file is late or gets skipped, the very real result is that somebody walks "
             "up to a front desk and gets told they are not covered, when they are. "
             "That is the whole reason the plumbing is worth ten minutes of your time.")


def slide_03_watchman(prs):
    s = new_slide(prs)
    add_title(s, "Meet the night watchman")
    add_body(s, [
        "One guard. One truck. One giant ring of keys.",
        "655 mailboxes scattered all over town.",
        "Every hour, on the hour, he drives the whole route.",
        "Most boxes are empty. He checks them anyway.",
    ], w=5.45, h=4.1, size=21, bullet=COLORS["OLD"])

    # The route: a dashed loop with mailboxes on it and a truck driving it.
    loop = oval(s, 7.05, 2.05, 5.35, 3.55, fill=None, line=COLORS["OLD_SOFT"], lw=2.5)
    loop.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    spots = [(7.42, 2.60), (11.30, 2.60), (12.05, 3.95), (11.30, 5.20),
             (9.35, 5.62), (7.42, 5.20), (6.72, 3.95)]
    for i, (x, y) in enumerate(spots):
        mailbox(s, x, y, 0.85, has_mail=(i == 2))
    truck(s, 9.10, 1.72, 1.15)
    tb(s, 7.05, 6.35, 5.35, 0.4, "the same loop, every single hour",
       size=16, color=COLORS["MUTED"], italic=True, align=PP_ALIGN.CENTER)
    notes(s, "So here is the picture I want in your head. Imagine one night watchman "
             "who is responsible for every mailbox in town. He has one truck, one giant "
             "ring of keys and a clipboard, and every hour on the hour he drives the "
             "entire route. He unlocks a box, looks inside, writes down what he found, "
             "locks it back up and moves to the next one. Most of those boxes are empty, "
             "and he checks them anyway, forever.")


def slide_04_reality(prs):
    s = new_slide(prs)
    add_title(s, "What the watchman really is")
    tb(s, MARGIN, 1.62, 4.95, 0.4, "THE STORY", size=14, bold=True,
       color=COLORS["OLD"], spacing=1.0)
    tb(s, 7.05, 1.62, 5.5, 0.4, "WHAT IT ACTUALLY IS", size=14, bold=True,
       color=COLORS["MUTED"], spacing=1.0)
    rows = [
        ("The watchman", "One old computer in our building — we call it “the Sweeper”"),
        ("His ring of keys", "One long list of every partner’s mailbox"),
        ("His hourly route", "It wakes up every hour and starts down that list"),
        ("His clipboard", "It writes down what it found, by hand"),
    ]
    y = 2.15
    for left, right in rows:
        card(s, MARGIN, y, 4.95, 1.02, COLORS["OLD_PALE"], adj=0.16)
        tb(s, MARGIN + 0.32, y + 0.24, 4.35, 0.6, left, size=21, bold=True,
           color=COLORS["OLD"], anchor=MSO_ANCHOR.MIDDLE)
        shape(s, MSO_SHAPE.RIGHT_ARROW, 5.98, y + 0.38, 0.78, 0.26,
              fill=COLORS["OLD_SOFT"])
        card(s, 7.05, y, 5.5, 1.02, COLORS["PANEL"], adj=0.16)
        tb(s, 7.35, y + 0.14, 4.95, 0.78, right, size=19, color=COLORS["INK"],
           anchor=MSO_ANCHOR.MIDDLE, spacing=1.1)
        y += 1.20
    notes(s, "Let me connect the story to the thing that is actually running. The "
             "watchman is a single older server sitting in our building, and the process "
             "on it is nicknamed the Sweeper; it runs on SD-P-SWEEP. The ring of keys is "
             "one long configuration list of every partner mailbox, which lives in the "
             "FTP_Process.dbo.inboundmanager table. The hourly route is a scheduled job "
             "that wakes up on the hour and walks that list top to bottom, and the "
             "clipboard is the log it writes as it goes.")


def slide_05_number(prs):
    s = new_slide(prs, bg=COLORS["DARK"])
    tb(s, MARGIN, 1.10, SW - 2 * MARGIN, 0.5, "MAILBOXES ON THE ROUTE", size=16, bold=True,
       color=COLORS["NEW_SOFT"], align=PP_ALIGN.CENTER, spacing=1.0)
    tb(s, MARGIN, 1.62, SW - 2 * MARGIN, 3.0, "655", size=190, bold=True, color=COLORS["OLD_SOFT"],
       font=HEAD_FONT, align=PP_ALIGN.CENTER, spacing=0.95)
    tb(s, 1.9, 4.88, SW - 3.8, 0.9,
       "That’s how many mailboxes are still on the watchman’s route today.",
       size=24, color=COLORS["WHITE"], align=PP_ALIGN.CENTER)
    tb(s, 1.9, 5.85, SW - 3.8, 0.5,
       "48 of them are on our list to get a doorbell.",
       size=19, color=COLORS["NEW_SOFT"], align=PP_ALIGN.CENTER, italic=True)
    notes(s, "This is the number that usually gets people's attention. There are six "
             "hundred and fifty-five partner mailboxes on that list today. That is not "
             "655 files, it is 655 stops on the route, and most of them are empty most "
             "of the time. Forty-eight of them are the ones on my Fitness inbound "
             "tracker, and those are the ones we are moving over to doorbells first. So "
             "the scale here is not theoretical, it is the actual list in "
             "FTP_Process.dbo.inboundmanager.")


def slide_06_empty(prs):
    s = new_slide(prs)
    add_title(s, "Problem 1: He checks empty boxes")
    add_body(s, [
        "Twenty stops on this pass. Two of them have mail.",
        "The other eighteen were wasted trips.",
        "Next hour, he makes the same eighteen trips again.",
    ], w=5.1, y=2.15, size=21, bullet=COLORS["OLD"])

    x0, y0 = 6.55, 1.95
    step_x, step_y = 1.55, 0.90
    full = {5, 14}
    for i in range(20):
        r, c = divmod(i, 4)
        mailbox(s, x0 + c * step_x, y0 + r * step_y, 0.95, has_mail=(i in full))
    tb(s, x0, y0 + 4 * step_y + 0.92, 4 * step_x, 0.4,
       "2 stops worth making  ·  18 that were not",
       size=16, color=COLORS["MUTED"], italic=True, align=PP_ALIGN.CENTER)
    notes(s, "Problem one is wasted effort. On a typical pass only a small handful of "
             "boxes have anything in them at all, so almost every stop produces nothing. "
             "And then we do the exact same thing an hour later, and an hour after that. "
             "Nobody is doing anything wrong here; checking is simply the only way the "
             "watchman can find out whether a box has something in it.")


def slide_07_wait(prs):
    s = new_slide(prs)
    add_title(s, "Problem 2: You wait for his route")
    add_body(s, [
        "A file shows up at 8:05.",
        "It sits there until he swings by at 9:00.",
        "Nobody is late — the schedule just is what it is.",
        "Like a school bus: ready at 7:15, bus comes at 7:40.",
    ], w=5.35, y=2.15, size=21, bullet=COLORS["OLD"])

    cx, cy, d = 6.85, 2.55, 1.95
    oval(s, cx, cy, d, d, fill=COLORS["WHITE"], line=COLORS["OLD"], lw=3.5)
    tb(s, cx, cy + 0.62, d, 0.7, "8:05", size=34, bold=True, color=COLORS["OLD"],
       align=PP_ALIGN.CENTER, font=HEAD_FONT)
    tb(s, cx - 0.35, cy + d + 0.18, d + 0.7, 0.4, "the file lands", size=16,
       color=COLORS["MUTED"], align=PP_ALIGN.CENTER)

    cx2 = 10.55
    oval(s, cx2, cy, d, d, fill=COLORS["WHITE"], line=COLORS["OLD"], lw=3.5)
    tb(s, cx2, cy + 0.62, d, 0.7, "9:00", size=34, bold=True, color=COLORS["OLD"],
       align=PP_ALIGN.CENTER, font=HEAD_FONT)
    tb(s, cx2 - 0.20, cy + d + 0.18, d + 0.40, 0.4, "he finally comes by", size=16,
       color=COLORS["MUTED"], align=PP_ALIGN.CENTER)

    shape(s, MSO_SHAPE.RIGHT_ARROW, cx + d + 0.20, cy + d / 2 - 0.17,
          cx2 - cx - d - 0.40, 0.34, fill=COLORS["OLD_SOFT"])
    tb(s, cx + d + 0.05, cy + d / 2 - 0.85, cx2 - cx - d - 0.10, 0.4,
       "sitting still", size=16, color=COLORS["OLD"], italic=True,
       align=PP_ALIGN.CENTER)
    notes(s, "Problem two is waiting. If a partner drops a file at 8:05 there is nothing "
             "wrong with that file, it just sits there until the route comes around at "
             "nine. Nobody is late, the schedule is simply the schedule. It is the school "
             "bus: you can be standing at the curb at 7:15 and the bus still comes at "
             "7:40. If somebody asks for the real number, the sweep runs hourly, so the "
             "worst case is close to a full hour of dead time.")


def slide_08_jam(prs):
    s = new_slide(prs)
    add_title(s, "Problem 3: One stuck lock holds up the line")
    add_body(s, [
        "He stops at a mailbox that will not open.",
        "He stands there jiggling the key.",
        "Every partner behind him waits their turn.",
    ], w=6.0, y=2.10, size=21, bullet=COLORS["OLD"])

    y = 4.15
    person(s, MARGIN + 0.15, y - 0.55, 0.95, color=COLORS["OLD"])
    mailbox(s, 1.95, y, 1.25, has_mail=False, color=COLORS["ALERT"])
    shape(s, MSO_SHAPE.MATH_MULTIPLY, 2.30, y + 0.02, 0.42, 0.42,
          fill=COLORS["ALERT"])
    tb(s, 1.55, y + 1.20, 1.85, 0.4, "stuck", size=16, bold=True,
       color=COLORS["ALERT"], align=PP_ALIGN.CENTER)

    box = card(s, 4.05, y - 0.55, 8.45, 1.70, None, line=COLORS["LINE"], adj=0.10)
    box.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    for i in range(5):
        mailbox(s, 4.45 + i * 1.62, y - 0.15, 1.1, has_mail=False, dim=True)
    tb(s, 4.05, y + 1.28, 8.45, 0.4, "everyone behind him waits", size=17,
       color=COLORS["MUTED"], italic=True, align=PP_ALIGN.CENTER)
    notes(s, "Problem three is that this is one line, not many. If a single mailbox will "
             "not open, because a password changed or the partner's side is down or the "
             "connection just hangs, the watchman stands there working on that one while "
             "every partner behind him waits their turn. One partner's bad morning "
             "quietly becomes everybody's delay. Technically the sweep is sequential, so "
             "a hung session can stall the whole pass.")


def slide_09_one_key(prs):
    s = new_slide(prs, bg=RGBColor(0xFD, 0xF6, 0xF3))
    add_title(s, "Problem 4: He only knows one kind of key")
    add_body(s, [
        "Our watchman knows exactly one trick: a password.",
        "Our partners are upgrading their locks.",
        "Centene switched to a fingerprint-style lock.",
    ], w=5.9, y=2.05, size=21, bullet=COLORS["OLD"])
    callout = card(s, MARGIN, 4.70, 5.9, 1.35, COLORS["WHITE"], line=COLORS["ALERT"],
                   lw=2.0, adj=0.14)
    tb(s, MARGIN + 0.35, 4.95, 5.2, 0.9,
       "Not slower. He could not get in at all.",
       size=23, bold=True, color=COLORS["ALERT"], anchor=MSO_ANCHOR.MIDDLE)

    key_icon(s, 7.15, 2.55, 1.0)
    tb(s, 6.85, 3.60, 2.55, 0.4, "the only key he has", size=16,
       color=COLORS["MUTED"], align=PP_ALIGN.CENTER)
    shape(s, MSO_SHAPE.MATH_MULTIPLY, 9.45, 2.55, 0.85, 0.85, fill=COLORS["ALERT"])
    fingerprint(s, 10.75, 2.05, 1.0)
    tb(s, 10.40, 3.95, 2.25, 0.7, "the new lock on the door", size=16,
       color=COLORS["MUTED"], align=PP_ALIGN.CENTER)
    notes(s, "This is the one that actually forced the change, so I want to slow down "
             "here. Our watchman knows exactly one way to open a lock, and that is a "
             "password. Partners are modernizing their security, and when Centene moved "
             "to a key-based sign-in the watchman did not get slower, he simply could not "
             "get in at all. That is zero files, not late files. If anyone asks: that is "
             "SSH key authentication, which the legacy sweeper does not support.")


def slide_10_doorbell(prs):
    s = new_slide(prs, bg=COLORS["NEW_PALE"])
    add_title(s, "Enter the doorbell", color=COLORS["NEW"])
    add_body(s, [
        "The file arrives. The bell rings. We go get that one file.",
        "Every partner gets their own doorbell.",
        "Each doorbell can have its own kind of lock.",
        "No route. No empty stops. No waiting for the hour.",
    ], w=6.0, y=2.05, size=21, bullet=COLORS["NEW"])
    tb(s, MARGIN, 5.90, 6.0, 0.5, "This is what Globalscape gives us.",
       size=19, color=COLORS["NEW"], italic=True)

    doorbell(s, 7.10, 2.75, 1.15, lw=3.5)
    tb(s, 6.70, 5.05, 1.95, 0.4, "the file lands", size=16, color=COLORS["MUTED"],
       align=PP_ALIGN.CENTER)
    shape(s, MSO_SHAPE.RIGHT_ARROW, 9.50, 3.42, 1.30, 0.40, fill=COLORS["NEW"])
    tb(s, 9.35, 2.85, 1.60, 0.4, "right away", size=16, color=COLORS["NEW"],
       italic=True, align=PP_ALIGN.CENTER)
    building(s, 11.15, 2.60, 1.55, 1.95)
    tb(s, 11.15, 5.05, 1.55, 0.4, "us", size=16, color=COLORS["MUTED"],
       align=PP_ALIGN.CENTER)
    notes(s, "So here is the doorbell. Instead of one guard driving a route, every "
             "mailbox gets a bell wired straight through to our office. A file lands, the "
             "bell rings, and we go get that one file right then, and nothing else. Every "
             "partner gets their own doorbell with whatever kind of lock they want on "
             "their door, so nobody is stuck with our one key. Under the hood this is "
             "Globalscape EFT with an event rule per partner instead of one hourly sweep.")


def slide_11_side_by_side(prs):
    s = new_slide(prs)
    add_title(s, "Side by side")
    rows = [
        ("What starts it", "The clock", "The file showing up"),
        ("How many at once", "Everyone, in one big pass", "Just that one partner"),
        ("If one gets stuck", "The whole line waits", "Only that one is affected"),
        ("Kinds of locks it opens", "One", "As many as we need"),
        ("Where he lives", "An old machine in our building",
         "A modern, backed-up system in the cloud"),
        ("If he gets sick", "Everything stops", "A twin picks up instantly"),
    ]
    left, top = MARGIN, 1.72
    width = SW - 2 * MARGIN
    tbl = s.shapes.add_table(len(rows) + 1, 3, Inches(left), Inches(top),
                             Inches(width), Inches(0.6)).table
    tbl.first_row = True
    tbl.horz_banding = False
    tbl.columns[0].width = Inches(3.05)
    tbl.columns[1].width = Inches(4.35)
    tbl.columns[2].width = Inches(4.43)
    headers = ["", "Night Watchman (today)", "Doorbell (Globalscape)"]
    fills = [COLORS["WHITE"], COLORS["OLD"], COLORS["NEW"]]
    for c, text in enumerate(headers):
        cell = tbl.cell(0, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = fills[c]
        cell.margin_left = cell.margin_right = Inches(0.18)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER if c else PP_ALIGN.LEFT
        r = p.add_run()
        r.text = text
        r.font.size = Pt(19)
        r.font.bold = True
        r.font.name = BODY_FONT
        r.font.color.rgb = COLORS["WHITE"]
    tbl.rows[0].height = Inches(0.62)
    for i, row in enumerate(rows, start=1):
        tbl.rows[i].height = Inches(0.72)
        for c, text in enumerate(row):
            cell = tbl.cell(i, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = (COLORS["PANEL"] if c == 0
                                        else COLORS["WHITE"])
            cell.margin_left = cell.margin_right = Inches(0.18)
            cell.margin_top = cell.margin_bottom = Inches(0.04)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT
            r = p.add_run()
            r.text = text
            r.font.size = Pt(18)
            r.font.bold = (c == 0)
            r.font.name = BODY_FONT
            r.font.color.rgb = (COLORS["INK"] if c != 1 else COLORS["OLD"])
            if c == 2:
                r.font.color.rgb = COLORS["NEW"]
        MANIFEST[-1]["text"].extend(row)
    MANIFEST[-1]["text"].extend(headers[1:])
    notes(s, "This is the whole talk on one slide, so I will not read it to you. Left is "
             "the watchman, right is the doorbell. The row I would point at is 'if one "
             "gets stuck', because today one problem partner slows down everybody, and "
             "with doorbells it stays contained to that one partner. The bottom two rows "
             "are the boring but important ones: this moves off an aging box in our "
             "building onto an Azure-hosted, high-availability pair.")


def slide_12_proof(prs):
    s = new_slide(prs)
    add_title(s, "It already works", color=COLORS["NEW"])
    tb(s, MARGIN, 1.60, SW - 2 * MARGIN, 0.5,
       "These partners are on a doorbell today — not a plan, a fact.",
       size=20, color=COLORS["MUTED"])
    names = ["Centene", "Molina", "Verda",
             "Imperial Health", "VillageCareMAX", "VIVA Health"]
    bw, bh = 3.65, 1.55
    gx, gy = MARGIN + 0.15, 2.45
    for i, name in enumerate(names):
        r, c = divmod(i, 3)
        x = gx + c * (bw + 0.32)
        y = gy + r * (bh + 0.40)
        card(s, x, y, bw, bh, COLORS["NEW_PALE"], line=COLORS["NEW_SOFT"],
             lw=1.5, adj=0.14)
        check_dot(s, x + 0.30, y + bh / 2 - 0.28, 0.56)
        tb(s, x + 1.02, y + bh / 2 - 0.28, bw - 1.30, 0.6, name, size=21,
           bold=True, color=COLORS["INK"], anchor=MSO_ANCHOR.MIDDLE)
    tb(s, MARGIN, 6.35, SW - 2 * MARGIN, 0.5,
       "Files are landing correctly. No issues reported.",
       size=21, color=COLORS["NEW"], bold=True, align=PP_ALIGN.CENTER)
    notes(s, "This part is a report, not a proposal. Six partners are already running "
             "through doorbells today: Centene, Molina, Verda, Imperial Health, "
             "VillageCareMAX and VIVA Health. Files are landing correctly and we have had "
             "no issues reported back from any of them. The one I would call out again is "
             "Centene, because that is the partner that could not work at all before, and "
             "it is working now.")


def slide_13_honest(prs):
    s = new_slide(prs)
    add_title(s, "The honest part")
    add_body(s, [
        "Doorbell files don’t show up on the old to-do list yet.",
        "So we watch for the doorbell’s email instead.",
        "It’s a temporary step while we connect the two.",
    ], w=6.0, y=2.05, size=21, bullet=COLORS["MUTED"])
    tb(s, MARGIN, 5.35, 6.0, 0.6, "Worth saying out loud. Then we move on.",
       size=19, color=COLORS["MUTED"], italic=True)

    bx, by, bw, bh = 7.15, 2.35, 2.35, 1.45
    card(s, bx, by, bw, bh, COLORS["NEW_PALE"], line=COLORS["NEW"], lw=2.0, adj=0.14)
    tb(s, bx + 0.18, by + 0.30, bw - 0.36, 0.9, "The doorbell", size=19, bold=True,
       color=COLORS["NEW"], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    bx2 = 10.35
    card(s, bx2, by, bw, bh, COLORS["OLD_PALE"], line=COLORS["OLD"], lw=2.0, adj=0.14)
    tb(s, bx2 + 0.18, by + 0.30, bw - 0.36, 0.9, "The old to-do list", size=19,
       bold=True, color=COLORS["OLD"], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    link = rect(s, bx + bw + 0.05, by + bh / 2 - 0.02, bx2 - bx - bw - 0.10, 0.04,
                fill=None, line=COLORS["MUTED"], lw=2.0)
    link.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    tb(s, bx + bw, by + bh / 2 + 0.12, bx2 - bx - bw, 0.4, "not yet", size=15,
       color=COLORS["MUTED"], italic=True, align=PP_ALIGN.CENTER)

    ex, ey = 8.85, 4.55
    rect(s, ex, ey, 1.35, 0.90, fill=COLORS["WHITE"], line=COLORS["MUTED"], lw=2.0)
    shape(s, MSO_SHAPE.ISOSCELES_TRIANGLE, ex + 0.06, ey + 0.06, 1.23, 0.52,
          fill=None, line=COLORS["MUTED"], lw=2.0, rot=180)
    tb(s, 7.55, ey + 1.10, 4.0, 0.5, "for now, we watch this email", size=17,
       color=COLORS["MUTED"], align=PP_ALIGN.CENTER)
    notes(s, "One honest trade-off and then I will move on. Files that come in through a "
             "doorbell do not post to the old tracking list yet, so the team watches the "
             "notification email instead of the old report. It is a manual step, I do not "
             "love it, and it is temporary while we wire the two sides together. I would "
             "rather you hear that from me now than find it later. The detail is that the "
             "Globalscape side does not write back to the inboundmanager table yet.")


def slide_14_future(prs):
    s = new_slide(prs, bg=COLORS["DARK"])
    add_title(s, "Where this goes", color=COLORS["WHITE"])
    add_body(s, [
        "Swap mailboxes for doorbells, one partner at a time.",
        "Eventually the watchman retires.",
        "Fewer wasted trips. Faster files. Locks we can actually open.",
    ], w=6.3, y=2.05, size=22, color=COLORS["WHITE"], bullet=COLORS["NEW_SOFT"])
    tb(s, MARGIN, 5.15, 6.3, 1.0,
       "“We’re not replacing a person.\nWe’re replacing a route.”",
       size=24, italic=True, color=COLORS["NEW_SOFT"], font=HEAD_FONT, spacing=1.25)

    shape(s, MSO_SHAPE.TRAPEZOID, 7.55, 3.05, 4.85, 3.10,
          fill=RGBColor(0x2B, 0x30, 0x37), rot=180, adj=0.36)
    for i, (w, y) in enumerate(((0.16, 5.55), (0.13, 4.80), (0.10, 4.20), (0.08, 3.72))):
        rect(s, 9.98 - w / 2, y, w, 0.42 - 0.07 * i, fill=COLORS["MUTED"])
    doorbell(s, 9.62, 1.90, 0.58, color=COLORS["NEW_SOFT"], waves=True, lw=2.0)
    tb(s, 7.55, 6.35, 4.85, 0.4, "one partner at a time", size=16,
       color=COLORS["MUTED"], italic=True, align=PP_ALIGN.CENTER)
    notes(s, "Where this goes is pretty simple. We keep swapping mailboxes for "
             "doorbells, one partner at a time, starting with the ones on the Fitness "
             "list, and eventually the watchman has nothing left on his route and he "
             "retires. What we get out of it is fewer wasted trips, files that arrive "
             "when they arrive instead of on the hour, and the important one, locks we "
             "can actually open as partners keep modernizing. We are not replacing a "
             "person, we are replacing a route. Happy to take questions.")


def build(path):
    prs = Presentation()
    prs.slide_width = Inches(SW)
    prs.slide_height = Inches(SH)
    for fn in (slide_01_title, slide_02_why_care, slide_03_watchman,
               slide_04_reality, slide_05_number, slide_06_empty,
               slide_07_wait, slide_08_jam, slide_09_one_key,
               slide_10_doorbell, slide_11_side_by_side, slide_12_proof,
               slide_13_honest, slide_14_future):
        fn(prs)
    prs.save(path)
    with open(os.path.join(os.path.dirname(os.path.abspath(path)),
                           "deck_manifest.json"), "w") as fh:
        json.dump(MANIFEST, fh, indent=1)
    return prs


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, "Globalscape_Story_Deck.pptx")
    build(out)
    print("saved", out, "with", len(MANIFEST), "slides")
