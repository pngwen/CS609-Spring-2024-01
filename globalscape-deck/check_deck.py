"""Self-check for Globalscape_Story_Deck.pptx (see task section 7)."""
import json, re, sys
from pptx import Presentation
from pptx.util import Emu

DECK = "Globalscape_Story_Deck.pptx"
BANNED = ["inboundmanager", "event rule", "polling", "authentication", "SSH key",
          "idempotent", "HA", "FIPS", "TLS", "SFTP", "endpoint", "ingestion"]
SW, SH = 13.333, 7.5

prs = Presentation(DECK)
manifest = json.load(open("deck_manifest.json"))
fails = []

print("slides:", len(prs.slides.__iter__.__self__._sldIdLst))
n = len(prs.slides._sldIdLst)
if n != 14: fails.append(f"expected 14 slides, got {n}")

def slide_texts(slide):
    out = []
    for sh in slide.shapes:
        if sh.has_text_frame:
            for p in sh.text_frame.paragraphs:
                t = "".join(r.text for r in p.runs).strip()
                if t: out.append(t)
        if getattr(sh, "has_table", False) and sh.has_table:
            for row in sh.table.rows:
                for cell in row.cells:
                    t = cell.text.strip()
                    if t: out.append(t)
    return out

for i, slide in enumerate(prs.slides, 1):
    texts = slide_texts(slide)
    blob = " ".join(texts)
    # 2. banned terms in body text (notes are exempt)
    for term in BANNED:
        pat = (r"\b" + re.escape(term) + r"\b")
        flags = 0 if term.isupper() or term == "SSH key" else re.I
        if re.search(pat, blob, flags):
            fails.append(f"slide {i}: banned term {term!r} in slide text")
    # 3. bullet rules
    bl = manifest[i-1]["bullets"]
    if len(bl) > 4: fails.append(f"slide {i}: {len(bl)} bullets (max 4)")
    for b in bl:
        w = len(b.split())
        if w > 15: fails.append(f"slide {i}: bullet {w} words: {b!r}")
    # 5. notes present
    if not slide.has_notes_slide or not slide.notes_slide.notes_text_frame.text.strip():
        fails.append(f"slide {i}: missing speaker notes")
    else:
        sents = [s for s in re.split(r"(?<=[.!?]) +",
                 slide.notes_slide.notes_text_frame.text.strip()) if s]
        if not (3 <= len(sents) <= 8):
            fails.append(f"slide {i}: notes have {len(sents)} sentences")
    # 6. nothing off-slide
    for sh in slide.shapes:
        try:
            l, t = Emu(sh.left).inches, Emu(sh.top).inches
            r, b = l + Emu(sh.width).inches, t + Emu(sh.height).inches
        except TypeError:
            continue
        if l < -0.01 or t < -0.01 or r > SW + 0.01 or b > SH + 0.01:
            fails.append(f"slide {i}: shape off-slide "
                         f"({l:.2f},{t:.2f})-({r:.2f},{b:.2f}) {sh.shape_type}")
    # margins for text boxes
    for sh in slide.shapes:
        if sh.has_text_frame and sh.text_frame.text.strip():
            l, t = Emu(sh.left).inches, Emu(sh.top).inches
            r = l + Emu(sh.width).inches
            if l < 0.49 or r > SW - 0.49:
                fails.append(f"slide {i}: text box past 0.5in margin "
                             f"({l:.2f}..{r:.2f}): {sh.text_frame.text[:30]!r}")

print("\n".join(fails) if fails else "ALL CHECKS PASSED")
sys.exit(1 if fails else 0)
